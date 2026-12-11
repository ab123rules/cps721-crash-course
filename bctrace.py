"""A small back-chaining interpreter that records evaluation trees in the course's notation.

Used by build.py only. Each tree node is the whole remaining query (a conjunction of goals),
edges carry the values retrieved for the query's variables ("Y = b4"), a failed branch ends in
a cross, and backtracking returns to the most recent node with an untried clause. Clause variables
that clash with variables already in the query are renamed (Y becomes Y1), as in the lecture notes.
Negation `not G` opens a side derivation for G: if G cannot be proved, `not G` succeeds.

The answers this interpreter finds are compared with Tau Prolog's at build time.
"""
import itertools
import re

# ------------------------------------------------------------------ terms


class Var:
    _ids = itertools.count(1)

    def __init__(self, name):
        self.name = name
        self.id = next(Var._ids)


class Atom:
    def __init__(self, name):
        self.name = name

    def __eq__(self, o):
        return isinstance(o, Atom) and o.name == self.name

    def __hash__(self):
        return hash(("a", self.name))


class Struct:
    def __init__(self, name, args):
        self.name = name
        self.args = list(args)


NIL = Atom("[]")
COMPARE = {"<", ">", "=<", ">=", "=:=", "=\\="}
INFIX = {":-": (1200, "xfx"), ",": (1000, "xfy"), "=": (700, "xfx"), "\\=": (700, "xfx"), "is": (700, "xfx"),
         "<": (700, "xfx"), ">": (700, "xfx"), "=<": (700, "xfx"), ">=": (700, "xfx"), "=:=": (700, "xfx"),
         "=\\=": (700, "xfx"), "==": (700, "xfx"), "\\==": (700, "xfx"), "+": (500, "yfx"), "-": (500, "yfx"),
         "*": (400, "yfx"), "/": (400, "yfx"), "//": (400, "yfx"), "mod": (400, "yfx")}
PREFIX = {"not": (900, "fy"), "\\+": (900, "fy"), "-": (200, "fy")}

# ------------------------------------------------------------------ parser

TOKEN = re.compile(r"""
    (?P<ws>\s+|%[^\n]*|/\*.*?\*/)
  | (?P<num>\d+\.\d+|\d+)
  | (?P<var>[A-Z_][A-Za-z0-9_]*)
  | (?P<atom>[a-z][A-Za-z0-9_]*)
  | (?P<q>'[^']*')
  | (?P<punct>[()\[\],|])
  | (?P<sym>[-+*/\\^<>=~:.?@#&$]+)
""", re.X | re.S)


def tokenize(src):
    out, pos = [], 0
    while pos < len(src):
        m = TOKEN.match(src, pos)
        if not m:
            raise SyntaxError("bad character at " + src[pos:pos + 20])
        kind = m.lastgroup
        text = m.group(kind)
        if kind != "ws":
            out.append([kind, text, False])
        elif out:
            out[-1][2] = True  # whitespace follows this token
        pos = m.end()
    return out


class Parser:
    def __init__(self, src):
        self.toks = tokenize(src)
        self.i = 0
        self.vars = {}

    def peek(self, k=0):
        return self.toks[self.i + k] if self.i + k < len(self.toks) else ["eof", "", False]

    def take(self, text=None):
        t = self.peek()
        if text is not None and t[1] != text:
            raise SyntaxError("expected %r got %r" % (text, t[1]))
        self.i += 1
        return t

    def clauses(self):
        out = []
        while self.peek()[0] != "eof":
            self.vars = {}
            t = self.term(1200)
            self.take(".")
            out.append(t)
        return out

    def primary(self, maxp):
        kind, text, sp = self.take()
        if kind == "num":
            return float(text) if "." in text else int(text)
        if kind == "var":
            if text == "_":
                return Var("_")
            if text not in self.vars:
                self.vars[text] = Var(text)
            return self.vars[text]
        if text == "(":
            t = self.term(1200)
            self.take(")")
            return t
        if text == "[":
            if self.peek()[1] == "]":
                self.take("]")
                return NIL
            items = [self.term(999)]
            while self.peek()[1] == ",":
                self.take(",")
                items.append(self.term(999))
            tail = NIL
            if self.peek()[1] == "|":
                self.take("|")
                tail = self.term(999)
            self.take("]")
            for it in reversed(items):
                tail = Struct(".", [it, tail])
            return tail
        if kind in ("atom", "sym", "q"):
            name = text[1:-1] if kind == "q" else text
            if self.peek()[1] == "(" and not sp:
                self.take("(")
                args = [self.term(999)]
                while self.peek()[1] == ",":
                    self.take(",")
                    args.append(self.term(999))
                self.take(")")
                return Struct(name, args)
            if name in PREFIX and self.peek()[0] != "eof" and self.peek()[1] not in (")", ",", ".", "|", "]"):
                p, typ = PREFIX[name]
                arg = self.term(p if typ == "fy" else p - 1)
                if name == "-" and isinstance(arg, (int, float)):
                    return -arg
                return Struct(name, [arg])
            return Atom(name)
        raise SyntaxError("unexpected " + text)

    def term(self, maxp):
        left = self.primary(maxp)
        leftp = 0
        while True:
            kind, text, _ = self.peek()
            if text not in INFIX or kind not in ("sym", "atom", "punct"):
                break
            if text == "," and maxp < 1000:
                break
            p, typ = INFIX[text]
            if p > maxp:
                break
            la = p - 1 if typ in ("xfx", "xfy") else p
            ra = p if typ == "xfy" else p - 1
            if leftp > la:
                break
            self.take()
            right = self.term(ra)
            left = Struct(text, [left, right])
            leftp = p
        return left


def parse_program(src):
    return Parser(src).clauses()


def parse_query(src):
    src = src.strip()
    src = re.sub(r"^\?-\s*", "", src)
    if not src.endswith("."):
        src += "."
    p = Parser(src)
    t = p.term(1200)
    p.take(".")
    return t, p.vars

# ------------------------------------------------------------------ substitution


def walk(t, s):
    while isinstance(t, Var) and t.id in s:
        t = s[t.id]
    return t


def resolve(t, s):
    t = walk(t, s)
    if isinstance(t, Struct):
        return Struct(t.name, [resolve(a, s) for a in t.args])
    return t


def unify(a, b, s):
    """a comes from the query, b from the clause: a clause variable is bound to the query term."""
    a, b = walk(a, s), walk(b, s)
    if isinstance(a, Var) and isinstance(b, Var) and a.id == b.id:
        return s
    if isinstance(b, Var):
        return {**s, b.id: a}
    if isinstance(a, Var):
        return {**s, a.id: b}
    if isinstance(a, Atom) and isinstance(b, Atom):
        return s if a.name == b.name else None
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return s if a == b else None
    if isinstance(a, Struct) and isinstance(b, Struct):
        if a.name != b.name or len(a.args) != len(b.args):
            return None
        for x, y in zip(a.args, b.args):
            s = unify(x, y, s)
            if s is None:
                return None
        return s
    return None


def vars_in(t, acc=None):
    acc = [] if acc is None else acc
    if isinstance(t, Var):
        if all(v.id != t.id for v in acc):
            acc.append(t)
    elif isinstance(t, Struct):
        for a in t.args:
            vars_in(a, acc)
    return acc


def evaluate(t, s):
    t = walk(t, s)
    if isinstance(t, (int, float)):
        return t
    if isinstance(t, Var):
        raise ValueError("instantiation error")
    if isinstance(t, Struct):
        if len(t.args) == 2:
            x, y = evaluate(t.args[0], s), evaluate(t.args[1], s)
            op = t.name
            if op == "+":
                return x + y
            if op == "-":
                return x - y
            if op == "*":
                return x * y
            if op == "/":
                return x / y if (isinstance(x, float) or isinstance(y, float) or x % y) else x // y
            if op == "//":
                return int(x / y)
            if op == "mod":
                return x % y
        if len(t.args) == 1:
            x = evaluate(t.args[0], s)
            if t.name == "-":
                return -x
            if t.name == "abs":
                return abs(x)
    raise ValueError("cannot evaluate " + show(t))

# ------------------------------------------------------------------ printing (course style)


def show(t, s=None, prec=1200):
    if s is not None:
        t = resolve(t, s)
    if isinstance(t, Var):
        return t.name
    if isinstance(t, bool):
        return str(t).lower()
    if isinstance(t, (int, float)):
        return repr(t)
    if isinstance(t, Atom):
        return t.name
    if t.name == "." and len(t.args) == 2:
        items, cur = [], t
        while isinstance(cur, Struct) and cur.name == "." and len(cur.args) == 2:
            items.append(show(cur.args[0], None, 999))
            cur = cur.args[1]
        tail = "" if (isinstance(cur, Atom) and cur.name == "[]") else "|" + show(cur, None, 999)
        return "[" + ",".join(items) + tail + "]"
    if t.name in PREFIX and len(t.args) == 1:
        p, _ = PREFIX[t.name]
        inner = show(t.args[0], None, p)
        txt = ("not " if t.name == "not" else t.name + (" " if t.name == "\\+" else "")) + inner
        return "(" + txt + ")" if p > prec else txt
    if t.name in INFIX and len(t.args) == 2:
        p, typ = INFIX[t.name]
        lp = p - 1 if typ in ("xfx", "xfy") else p
        rp = p if typ == "xfy" else p - 1
        sep = ", " if t.name == "," else (" %s " % t.name if p >= 700 or t.name == "mod" else t.name)
        txt = show(t.args[0], None, lp) + sep + show(t.args[1], None, rp)
        return "(" + txt + ")" if p > prec else txt
    return t.name + "(" + ",".join(show(a, None, 999) for a in t.args) + ")"


def goals_text(goals, s):
    return ", ".join(show(g, s, 999) for g in goals) + "." if goals else "success"


def flatten_conj(t):
    if isinstance(t, Struct) and t.name == "," and len(t.args) == 2:
        return flatten_conj(t.args[0]) + flatten_conj(t.args[1])
    if isinstance(t, Atom) and t.name == "true":
        return []
    return [t]

# ------------------------------------------------------------------ program


class Clause:
    def __init__(self, term, number, src):
        if isinstance(term, Struct) and term.name == ":-" and len(term.args) == 2:
            self.head, self.body = term.args[0], flatten_conj(term.args[1])
        else:
            self.head, self.body = term, []
        self.number = number
        self.src = src

    def key(self):
        h = self.head
        return (h.name, len(h.args)) if isinstance(h, Struct) else (h.name, 0)


def split_clause_sources(src):
    """Clause texts in program order (for numbering and narration)."""
    clean = re.sub(r"/\*.*?\*/", "", src, flags=re.S)
    clean = re.sub(r"%[^\n]*", "", clean)
    parts, cur, depth, quote = [], "", 0, False
    for i, ch in enumerate(clean):
        cur += ch
        if ch == "'":
            quote = not quote
        elif not quote and ch in "([":
            depth += 1
        elif not quote and ch in ")]":
            depth -= 1
        elif not quote and ch == "." and depth == 0 and (i + 1 == len(clean) or clean[i + 1].isspace()):
            parts.append(" ".join(cur.split()))
            cur = ""
    return parts


def term_key(t):
    if isinstance(t, Struct):
        return (t.name, len(t.args))
    if isinstance(t, Atom):
        return (t.name, 0)
    return None


BUILTIN = {"=", "\\=", "is", "==", "\\=="} | COMPARE


class Tracer:
    def __init__(self, program_src, max_steps=400):
        texts = split_clause_sources(program_src)
        terms = parse_program(program_src)
        assert len(texts) == len(terms), "clause split mismatch"
        self.clauses = [Clause(t, i + 1, txt) for i, (t, txt) in enumerate(zip(terms, texts))]
        self.max_steps = max_steps
        self.nodes = []
        self.steps = []

    # ----- recording
    def node(self, parent, text, kind="goal", edge=""):
        nid = len(self.nodes)
        self.nodes.append({"id": nid, "p": parent, "t": text, "k": kind, "e": edge})
        return nid

    def step(self, say, nid=None, back=None, mark=None):
        if len(self.steps) >= self.max_steps:
            raise RuntimeError("trace too long")
        st = {"say": say, "n": len(self.nodes)}
        if nid is not None:
            st["at"] = nid
        if back is not None:
            st["back"] = back
        if mark:
            st["mark"] = mark
        self.steps.append(st)

    # ----- renaming
    def rename(self, clause, goals, s):
        used = {v.name for g in goals for v in vars_in(resolve(g, s))}
        mapping, renamed = {}, []
        own = {v.name for v in vars_in(Struct("c", [clause.head] + list(clause.body)))}

        def copy(t):
            if isinstance(t, Var):
                if t.id not in mapping:
                    name = t.name
                    if name == "_":
                        nv = Var("_")
                    else:
                        if name in used:
                            base = name.rstrip("0123456789") or name
                            k = 1
                            while base + str(k) in used or base + str(k) in own:
                                k += 1
                            renamed.append((name, base + str(k)))
                            name = base + str(k)
                        used.add(name)
                        nv = Var(name)
                    mapping[t.id] = nv
                return mapping[t.id]
            if isinstance(t, Struct):
                return Struct(t.name, [copy(a) for a in t.args])
            return t
        return copy(clause.head), [copy(b) for b in clause.body], renamed

    @staticmethod
    def labels(goals, s_before, s_after):
        out = []
        for v in vars_in(resolve(Struct("g", goals), s_before)):
            if v.name == "_":
                continue
            val = walk(v, s_after)
            if isinstance(val, Var) and val.id == v.id:
                continue
            val = resolve(val, s_after)
            if isinstance(val, Var):
                continue
            out.append("%s = %s" % (v.name, show(val)))
        return ", ".join(out)

    # ----- the algorithm
    def solve(self, goals, s, nid):
        if not goals:
            yield s
            return
        first = walk(goals[0], s)
        rest = goals[1:]
        gtxt = show(first, s, 999)
        if isinstance(first, Struct) and first.name in ("not", "\\+") and len(first.args) == 1:
            inner = first.args[0]
            sub = self.node(nid, goals_text(flatten_conj(resolve(inner, s)), s), "neg", "not")
            self.step("`%s`: to decide this, Prolog tries to prove `%s` in a separate derivation. If that succeeds, the not fails." % (gtxt, show(inner, s, 999)), sub)
            proved = False
            for _ in self.solve(flatten_conj(inner), s, sub):
                proved = True
                break
            if proved:
                f = self.node(nid, "✗", "fail", "")
                self.step("`%s` was proved, so `%s` fails: this branch fails." % (show(inner, s, 999), gtxt), f, mark="fail")
                self.last_leaf = f
                return
            child = self.node(nid, goals_text(rest, s), "success" if not rest else "goal", "not succeeds")
            self.step("`%s` cannot be proved, so `%s` succeeds%s." % (show(inner, s, 999), gtxt, "" if rest else ": every goal is done"), child, mark="success" if not rest else None)
            yield from self.solve(rest, s, child)
            return
        if isinstance(first, Struct) and first.name in BUILTIN and len(first.args) == 2:
            a, b = first.args
            ok, s2 = False, s
            try:
                if first.name == "=":
                    s2 = unify(a, b, s)
                    ok = s2 is not None
                elif first.name == "\\=":
                    ok = unify(a, b, s) is None
                elif first.name == "is":
                    s2 = unify(a, evaluate(b, s), s)
                    ok = s2 is not None
                elif first.name == "==":
                    ok = show(a, s) == show(b, s)
                elif first.name == "\\==":
                    ok = show(a, s) != show(b, s)
                else:
                    x, y = evaluate(a, s), evaluate(b, s)
                    ok = {"<": x < y, ">": x > y, "=<": x <= y, ">=": x >= y, "=:=": x == y, "=\\=": x != y}[first.name]
            except ValueError as e:
                raise RuntimeError("builtin error in trace: %s (%s)" % (gtxt, e))
            if not ok:
                f = self.node(nid, "✗", "fail", "")
                self.step("`%s` is false: this branch fails." % gtxt, f, mark="fail")
                self.last_leaf = f
                return
            lab = self.labels(goals, s, s2) if s2 is not s else ""
            child = self.node(nid, goals_text(rest, s2), "success" if not rest else "goal", lab)
            self.step("`%s` is true%s.%s" % (gtxt, " with " + lab if lab else "", " Every goal is done: success." if not rest else ""), child, mark="success" if not rest else None)
            yield from self.solve(rest, s2, child)
            return
        key = term_key(first)
        cands = [c for c in self.clauses if c.key() == key]
        tried = 0
        for c in cands:
            head, body, renamed = self.rename(c, goals, s)
            s2 = unify(first, head, s)
            if s2 is None:
                continue
            if tried:
                self.step("Backtrack to `%s` and try the next clause for `%s`." % (self.nodes[nid]["t"], gtxt), nid, back=self.last_leaf)
            tried += 1
            new_goals = body + rest
            lab = self.labels(goals, s, s2)
            child = self.node(nid, goals_text(new_goals, s2), "success" if not new_goals else "goal", lab)
            note = ""
            shown_names = {v.name for v in vars_in(resolve(Struct("g", new_goals), s2))}
            renamed = [r for r in renamed if r[1] in shown_names]
            if renamed:
                note = " The clause's " + ", ".join("%s is renamed %s" % r for r in renamed) + " because the tree already uses that name."
            if body:
                say = "Match `%s` with the head of clause %d, `%s`, and replace it by the body.%s%s" % (gtxt, c.number, c.src, (" Values: " + lab + ".") if lab else "", note)
            else:
                say = "`%s` matches fact %d, `%s`%s.%s" % (gtxt, c.number, c.src, (": " + lab) if lab else "", " Every goal is done: success." if not new_goals else "")
            self.step(say, child, mark="success" if not new_goals else None)
            yield from self.solve(new_goals, s2, child)
        if not tried:
            f = self.node(nid, "✗", "fail", "")
            self.step("No fact or rule head in the program matches `%s`: this branch fails." % gtxt, f, mark="fail")
            self.last_leaf = f
        else:
            self.last_leaf = self.last_leaf_of(nid)

    def last_leaf_of(self, nid):
        # deepest most recent node under nid (where the dashed backtracking line starts)
        kids = [n for n in self.nodes if n["p"] == nid]
        return self.last_leaf_of(kids[-1]["id"]) if kids else nid

    def run(self, query_src, all_answers=False):
        q, qvars = parse_query(query_src)
        goals = flatten_conj(q)
        root = self.node(None, goals_text(goals, {}), "goal", "")
        self.step("The query is the root of the tree: `%s`" % goals_text(goals, {}), root)
        self.last_leaf = root
        answers = []
        names = [n for n in qvars if not n.startswith("_")]
        for s in self.solve(goals, {}, root):
            vals = {n: show(resolve(qvars[n], s)) for n in names}
            answers.append(vals)
            self.last_leaf = self.last_leaf_of(root)
            if not all_answers:
                break
            if names:
                self.step("Answer: %s. Typing ; asks Prolog to backtrack for another answer." % ", ".join("%s = %s" % kv for kv in vals.items()), self.last_leaf)
        if not answers:
            self.step("Every branch has failed and no clauses are left to try: Prolog answers no.", root, mark="no")
        elif not all_answers:
            ans = ", ".join("%s = %s" % kv for kv in answers[0].items())
            self.step("Prolog answers yes%s." % (", with " + ans if ans else ""), self.last_leaf, mark="yes")
        else:
            self.step("No clauses are left to try, so after these answers Prolog says no.", root, mark="no")
        return {"nodes": self.nodes, "steps": self.steps, "answers": answers, "vars": names,
                "program": [c.src for c in self.clauses], "query": query_src.strip()}


def answers_only(program_src, query_src):
    """All answers in order, without recording (for comparing with Tau Prolog)."""
    t = Tracer(program_src, max_steps=100000)
    r = t.run(query_src, all_answers=True)
    return r["answers"], r["vars"]
