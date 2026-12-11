"""Build index.html: verify every answer key with real engines, then inject content.

Checks (the build stops on the first list of failures):
- Prolog exercises: the model solution passes every visible and hidden test, and the stub fails at
  least one, run by engine.js under Node with the same Tau Prolog version the page loads.
- Back-chaining trees: recorded by bctrace.py; the answers must equal Tau Prolog's answers.
- "Predict the next node" quizzes: the keyed option must be the node the recorder produced.
- Quizzes with a `tau` check: the Prolog behaviour they describe is run in Tau Prolog.
- Situation-calculus tracing rows: each keyed answer is run in Tau Prolog.
- Bayesian-network answers are computed here by enumeration (bn.py).
- Parse-tree answers come from all parses under the course grammar (nlparse.py).
- Quiz answer indices in range, ids unique, every exercise has labelled hidden tests.
"""
import base64
import hashlib
import os
import html
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import content  # noqa: E402
import bctrace  # noqa: E402
import nlparse  # noqa: E402
import bn  # noqa: E402

ENGINE_SRC = (HERE / "engine.js").read_text(encoding="utf-8")
PROBLEMS = []


def problem(msg):
    PROBLEMS.append(msg)
    print("PROBLEM:", msg)

# ------------------------------------------------------------------ notes markup


def inline(text):
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    return text


def md(src):
    out, para, items, rows = [], [], [], []
    lines = src.strip("\n").split("\n")
    i = 0

    def flush():
        nonlocal para, items, rows
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para = []
        if items:
            out.append("<ul>" + "".join("<li>" + inline(x) + "</li>" for x in items) + "</ul>")
            items = []
        if rows:
            head, body = rows[0], rows[1:]
            t = '<div class="table-wrap"><table><thead><tr>' + "".join("<th>" + inline(c) + "</th>" for c in head) + "</tr></thead><tbody>"
            for r in body:
                t += "<tr>" + "".join("<td>" + inline(c) + "</td>" for c in r) + "</tr>"
            out.append(t + "</tbody></table></div>")
            rows = []

    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if s.startswith("```"):
            flush()
            j = i + 1
            block = []
            while not lines[j].strip().startswith("```"):
                block.append(lines[j])
                j += 1
            out.append('<pre class="code"><code>' + html.escape("\n".join(block), quote=False) + "</code></pre>")
            i = j + 1
            continue
        if not s:
            flush()
        elif s.startswith("## "):
            flush()
            out.append("<h3>" + inline(s[3:]) + "</h3>")
        elif s.startswith("!! "):
            flush()
            out.append('<div class="callout trap"><span class="callout-label">Trap</span><p>' + inline(s[3:]) + "</p></div>")
        elif s.startswith("TIP: "):
            flush()
            out.append('<div class="callout tip"><span class="callout-label">Tip</span><p>' + inline(s[5:]) + "</p></div>")
        elif s.startswith("TRACE: "):
            flush()
            name = s[7:].strip()
            if name not in content.TRACE_DEMOS:
                problem("unknown TRACE demo " + name)
            out.append('<div class="trace-slot" data-trace="' + html.escape(name) + '"></div>')
        elif s.startswith("PARSE: "):
            flush()
            name = s[7:].strip()
            if name not in content.PARSE_DEMOS:
                problem("unknown PARSE demo " + name)
            out.append('<div class="parse-slot" data-parse="' + html.escape(name) + '"></div>')
        elif s.startswith("- "):
            if para:
                out.append("<p>" + inline(" ".join(para)) + "</p>")
                para = []
            items.append(s[2:])
        elif re.match(r"^\d+\. ", s):
            flush()
            ol = []
            while i < len(lines) and re.match(r"^\d+\. ", lines[i].strip()):
                ol.append(re.sub(r"^\d+\. ", "", lines[i].strip()))
                i += 1
            out.append("<ol>" + "".join("<li>" + inline(x) + "</li>" for x in ol) + "</ol>")
            continue
        elif s.startswith("|"):
            if para or items:
                p, it = para, items
                para, items = [], []
                if p:
                    out.append("<p>" + inline(" ".join(p)) + "</p>")
                if it:
                    out.append("<ul>" + "".join("<li>" + inline(x) + "</li>" for x in it) + "</ul>")
            rows.append([c.strip() for c in s.strip("|").split("|")])
        else:
            para.append(s)
        i += 1
    flush()
    return "\n".join(out)

# ------------------------------------------------------------------ Node / Tau Prolog jobs


JOBS, CALLBACKS = [], []


def job(j, cb):
    JOBS.append(j)
    CALLBACKS.append(cb)


def run_jobs():
    with tempfile.TemporaryDirectory() as d:
        jf, rf = Path(d) / "jobs.json", Path(d) / "results.json"
        jf.write_text(json.dumps(JOBS), encoding="utf-8")
        if os.environ.get("CPS_DEBUG"):
            (HERE / "tools" / "last_jobs.json").write_text(json.dumps(JOBS), encoding="utf-8")
        node_dir = HERE / "tools" / "node_modules" / "tau-prolog"
        if not node_dir.exists():
            sys.exit("tau-prolog is missing: run `npm install` in tools/ first (see README).")
        r = subprocess.run(["node", str(HERE / "tools" / "check.js"), str(jf), str(rf)], capture_output=True, text=True, encoding="utf-8")
        if r.returncode != 0:
            sys.exit("Node check failed:\n" + r.stdout + r.stderr)
        results = json.loads(rf.read_text(encoding="utf-8"))
    for cb, res in zip(CALLBACKS, results):
        cb(res)

# ------------------------------------------------------------------ exercises


def ex_kind(ex):
    return ex.get("type", "prolog")


def check_prolog_exercise(ex, where):
    if not ex.get("hidden"):
        problem("NO HIDDEN TESTS " + ex["id"])
    if any(not t.get("label") for t in ex.get("hidden", [])):
        problem("HIDDEN TEST WITHOUT LABEL " + ex["id"])
    if any(t.get("label") for t in ex["tests"]):
        problem("VISIBLE TEST WITH A LABEL (would leak nothing, but suggests a mix-up) " + ex["id"])
    every = ex["tests"] + ex.get("hidden", [])
    exinfo = {"kind": ex.get("kind", "rules"), "kb": ex.get("kb", "")}

    def on_solution(res):
        bad = [(t, r) for t, r in zip(every, res["tests"]) if not r["ok"]]
        if res["error"] or bad or len(res["tests"]) != len(every):
            problem("MODEL SOLUTION FAILS %s (%s): %s %s" % (ex["id"], where, res["error"], [(t.get("goal") or t.get("label") or t.get("expect"), r["detail"]) for t, r in bad]))

    def on_stub(res):
        if not res["error"] and all(r["ok"] for r in res["tests"]):
            problem("STUB PASSES (tests too weak) " + ex["id"])
    job({"type": "tests", "ex": exinfo, "code": ex["solution"], "tests": every}, on_solution)
    job({"type": "tests", "ex": exinfo, "code": ex["stub"], "tests": every}, on_stub)
    for extra in ex.get("wrong", []):   # known-wrong answers that must be caught
        def on_wrong(res, extra=extra):
            if not res["error"] and all(r["ok"] for r in res["tests"]):
                problem("A KNOWN-WRONG ANSWER PASSES %s: %r" % (ex["id"], extra[:80]))
        job({"type": "tests", "ex": exinfo, "code": extra, "tests": every}, on_wrong)


def check_sc(ex):
    for i, row in enumerate(ex["rows"]):
        if "options" in row:
            def cb(res, row=row, i=i):
                if res.get("error"):
                    problem("SC ROW ERROR %s #%d %s" % (ex["id"], i, res["error"]))
                    return
                want = "[" + row["options"][row["answer"]] + "]"
                if res["value"] != want:
                    problem("SC ROW KEY WRONG %s #%d: Tau gives %s, key %s" % (ex["id"], i, res["value"], want))
            job({"type": "solutions", "program": ex["program"], "goal": row["goal"], "vars": [row["var"]]}, cb)
        else:
            def cb(res, row=row, i=i):
                if res.get("error"):
                    problem("SC ROW ERROR %s #%d %s" % (ex["id"], i, res["error"]))
                    return
                got = res["value"] != "[]"
                if got != row["expect"]:
                    problem("SC ROW KEY WRONG %s #%d (%s): Tau says %s" % (ex["id"], i, row["goal"], got))
            job({"type": "solutions", "program": ex["program"], "goal": "once(" + row["goal"] + ")", "vars": []}, cb)


def export_bn(ex):
    out = {k: v for k, v in ex.items() if k not in ("net",)}
    parts = []
    for p in ex["parts"]:
        q = dict(p)
        if p.get("count") == "bn":
            q["value"], q["steps"] = bn.count_params(ex["net"])[0], ["Add, for each node, (rows of its table) × (values − 1)."]
        elif p.get("count") == "full":
            q["value"], q["steps"] = bn.count_params(ex["net"])[1], ["A full joint table over these variables has (product of value counts) − 1 independent entries."]
        else:
            q["value"], q["steps"] = bn.answer(ex["net"], p["query"], p.get("evidence"))
        if "expect" in p and abs(p["expect"] - q["value"]) > 1e-9:
            problem("BN HAND KEY DISAGREES %s %s: computed %s" % (ex["id"], p["ask"], q["value"]))
        q.pop("query", None)
        q.pop("evidence", None)
        q.setdefault("tol", 0.001 if not p.get("count") else 0)
        parts.append(q)
    out["parts"] = parts
    out["tables"] = bn_tables(ex["net"])
    return out


def bn_tables(net):
    """CPTs as rows for display."""
    tabs = []
    for v, vals in net["vars"].items():
        ps = net["parents"].get(v, [])
        rows = []
        for key, entry in net["cpt"][v].items():
            pv = key.split(",") if key else []
            if isinstance(entry, dict):
                rows.append(pv + [bn.fmt(entry[x]) for x in vals])
            else:
                rows.append(pv + [bn.fmt(entry)])
        head = ps + (["P(%s=%s)" % (v, x) for x in vals] if isinstance(next(iter(net["cpt"][v].values())), dict) else ["P(%s=t)" % v])
        tabs.append({"var": v, "parents": ps, "head": head, "rows": rows, "values": vals})
    return tabs


def export_parse(ex):
    lex = parse_lex(ex["lexicon"])
    trees = nlparse.all_trees(ex.get("cat", "S"), ex["words"], lex)
    need = ex.get("need", 1)
    if len(trees) < need:
        problem("PARSE %s has %d trees, needs %d" % (ex["id"], len(trees), need))
    if "count" in ex and ex["count"] != len(trees):
        problem("PARSE %s count key %d but grammar gives %d" % (ex["id"], ex["count"], len(trees)))
    out = dict(ex)
    out["trees"] = trees
    out["seqs"] = [nlparse.rule_sequence(t) for t in trees]
    return out


def parse_lex(text):
    lex = {}
    for line in text.strip().split("\n"):
        cat, words = line.split(":")
        for w in words.split(","):
            w = w.strip()
            if w:
                lex.setdefault(w, []).append(cat.strip())
    return lex


def check_exercise(ex, where):
    k = ex_kind(ex)
    if ex.get("trace") and ex["trace"] not in content.TRACE_DEMOS:
        problem("EXERCISE %s: trace %s missing" % (ex["id"], ex["trace"]))
    if k == "selfmark" and not ex.get("points"):
        problem("SELF-MARKED EXERCISE WITHOUT MARKING POINTS " + ex["id"])
    if where == "mock" and k == "selfmark" and abs(sum(m for _, m in ex["points"]) - ex["marks"]) > 1e-9:
        problem("MOCK %s: marking points do not add up to its marks" % ex["id"])
    if k == "prolog":
        check_prolog_exercise(ex, where)
    elif k == "sc":
        check_sc(ex)


def export_ex(ex):
    k = ex_kind(ex)
    if k == "prolog":
        out = {kk: v for kk, v in ex.items() if kk not in ("hidden", "wrong")}
        out["hidden_labels"] = [t["label"] for t in ex["hidden"]]
        out["hidden_tests_enc"] = base64.b64encode(json.dumps(ex["hidden"]).encode("utf-8")).decode("ascii")
        return out
    if k == "bn":
        return export_bn(ex)
    if k == "parse":
        return export_parse(ex)
    return dict(ex)

# ------------------------------------------------------------------ quizzes and traces


TRACES = {}


def record_traces():
    for name, d in content.TRACE_DEMOS.items():
        try:
            t = bctrace.Tracer(d["program"], max_steps=d.get("max_steps", 160))
            tr = t.run(d["query"], all_answers=d.get("all", False))
        except Exception as e:  # noqa: BLE001
            problem("TRACE %s failed: %s" % (name, e))
            continue
        tr["title"] = d.get("title", "")
        TRACES[name] = tr
        if d.get("first_only"):   # the program can loop after its first answer (left recursion)
            ans, names = tr["answers"][:1], tr["vars"]
        else:
            ans, names = bctrace.answers_only(d["program"], d["query"])
        mine = "[" + ",".join(("[" + ",".join(a[n] for n in names) + "]") if len(names) > 1 else (a[names[0]] if names else "true") for a in ans) + "]"

        def cb(res, name=name, mine=mine):
            if res.get("error"):
                problem("TRACE %s: Tau error %s" % (name, res["error"]))
            elif res["value"] != mine:
                problem("TRACE %s disagrees with Tau Prolog: tracer %s, Tau %s" % (name, mine, res["value"]))
        goal = bctrace.re.sub(r"^\?-\s*|\.\s*$", "", d["query"].strip())
        job({"type": "solutions", "program": d["program"], "goal": "once((%s))" % goal if d.get("first_only") else goal, "vars": names}, cb)


def check_quiz(q, where):
    ans = q["answer"]
    idx = ans if isinstance(ans, list) else [ans]
    if not all(0 <= a < len(q["options"]) for a in idx):
        problem("QUIZ ANSWER OUT OF RANGE in %s: %s" % (where, q.get("ask", q.get("code", ""))[:60]))
    if len(set(q["options"])) != len(q["options"]):
        problem("DUPLICATE QUIZ OPTIONS in %s: %s" % (where, q["options"]))
    if "tau" in q:
        t = q["tau"]

        def cb(res, t=t):
            if res.get("error"):
                problem("QUIZ TAU ERROR in %s: %s" % (where, res["error"]))
            elif res["value"] != t["expect"]:
                problem("QUIZ TAU MISMATCH in %s: %s gives %s, quiz says %s" % (where, t["goal"], res["value"], t["expect"]))
        job({"type": "solutions", "program": t["program"], "goal": t["goal"], "vars": t.get("vars", [])}, cb)
    if "predict" in q:
        pr = q["predict"]
        tr = TRACES.get(pr["trace"])
        if not tr:
            problem("PREDICT: unknown trace " + pr["trace"])
            return
        node = next((n for n in tr["nodes"] if n["t"] == pr["node"]), None)
        if not node:
            problem("PREDICT: node %r not in trace %s" % (pr["node"], pr["trace"]))
            return
        kids = [n for n in tr["nodes"] if n["p"] == node["id"]]
        which = pr.get("child", 0)
        child = kids[which]["t"] if len(kids) > which else None
        if child == "✗":
            child = "✗ (this branch fails)"
        if q["options"][q["answer"]] != child:
            problem("PREDICT KEY WRONG (%s after %r): trace gives %r, key %r" % (pr["trace"], pr["node"], child, q["options"][q["answer"]]))


def export_quiz(q):
    return {k: v for k, v in q.items() if k not in ("tau",)}

# ------------------------------------------------------------------ option order and answer-leak checks

LETTER_REF = re.compile(r"\b(?:[Oo]ptions?\s+[A-D]\b|[A-D]:\s|[A-D](?:, [A-D])*,? and [A-D]\b|[A-D] (?:is|are|has|says|finds|gives|would|needs|only|misuses|calls|requires) )")


def _num(o):
    try:
        return float(o.strip("` ").replace(",", ""))
    except ValueError:
        return None


def _h(*parts):
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


def shuffle_group(name, quizzes):
    """Stable option order keyed by the question text. Single-answer questions get their correct option
    at positions that cycle evenly (in an order fixed by the group's name); numeric options are sorted."""
    cycle = 0
    for q in quizzes:
        n = len(q["options"])
        key = q.get("ask", "") + "|" + q.get("code", "")
        nums = [_num(o) for o in q["options"]]
        if all(v is not None for v in nums):
            order = sorted(range(n), key=lambda i: nums[i])
        else:
            order = sorted(range(n), key=lambda i: _h(key, str(i)))
            if not isinstance(q["answer"], list):
                slots = sorted(range(n), key=lambda i: _h(name, "slots", str(n), str(i)))
                target = slots[cycle % n]
                cycle += 1
                order.remove(q["answer"])
                order.insert(target, q["answer"])
        new_index = {old: new for new, old in enumerate(order)}
        q["options"] = [q["options"][i] for i in order]
        if isinstance(q["answer"], list):
            q["answer"] = sorted(new_index[a] for a in q["answer"])
        else:
            q["answer"] = new_index[q["answer"]]


def leak_stats(name, quizzes):
    singles = [q for q in quizzes if not isinstance(q["answer"], list)]
    longest = sum(1 for q in singles if all(len(q["options"][q["answer"]]) > len(o) for j, o in enumerate(q["options"]) if j != q["answer"]))
    pos = [0, 0, 0, 0, 0, 0]
    for q in singles:
        pos[q["answer"]] += 1
    rate = longest / len(singles) if singles else 0
    print("   %-10s %2d single-answer MC: correct option strictly longest %2d (%.0f%%), positions A-D %s" % (name, len(singles), longest, 100 * rate, pos[:4]))
    if rate > 0.35:
        problem("ANSWER LEAK in %s: the correct option is strictly longest in %.0f%% of questions" % (name, 100 * rate))
    if len(singles) >= 12 and max(pos) > 0.45 * len(singles):
        problem("ANSWER LEAK in %s: one position holds %d of %d answers" % (name, max(pos), len(singles)))
    for q in quizzes:
        if LETTER_REF.search(q.get("why", "")):
            problem("EXPLANATION REFERS TO AN OPTION LETTER in %s: %s" % (name, q["why"][:90]))

# ------------------------------------------------------------------ main


def main():
    for t in content.TOPICS:
        shuffle_group(t["id"], t["quizzes"])
    shuffle_group("mock", content.MOCK["mc"])
    # stable order for the options of "pick the value" rows in tracing tables
    for ex in [e for t in content.TOPICS for e in t["exercises"]] + content.MOCK["written"]:
        for row in ex.get("rows", []):
            if "options" in row:
                key = ex["id"] + "|" + row["ask"]
                order = sorted(range(len(row["options"])), key=lambda i: _h(key, str(i)))
                row["answer"] = order.index(row["answer"])
                row["options"] = [row["options"][i] for i in order]
    print("Answer-leak checks:")
    for t in content.TOPICS:
        leak_stats(t["id"], t["quizzes"])
    leak_stats("mock", content.MOCK["mc"])
    record_traces()
    ids = []
    for t in content.TOPICS:
        for ex in t["exercises"]:
            check_exercise(ex, t["id"])
            ids.append(ex["id"])
        for q in t["quizzes"]:
            check_quiz(q, t["id"])
    for q in content.MOCK["mc"]:
        check_quiz(q, "mock")
    for item in content.MOCK["written"]:
        ids.append(item["id"])
        check_exercise(item, "mock")
    if len(ids) != len(set(ids)):
        problem("DUPLICATE EXERCISE IDS: %s" % sorted({i for i in ids if ids.count(i) > 1}))
    for name, d in content.PARSE_DEMOS.items():
        trees = nlparse.all_trees(d.get("cat", "S"), d["words"], parse_lex(d["lexicon"]))
        if len(trees) != d["count"]:
            problem("PARSE DEMO %s: %d trees, expected %d" % (name, len(trees), d["count"]))
    run_jobs()
    if PROBLEMS:
        sys.exit("Verification failed with %d problem(s)." % len(PROBLEMS))

    n_ex = sum(len(t["exercises"]) for t in content.TOPICS)
    n_q = sum(len(t["quizzes"]) for t in content.TOPICS)
    n_prolog = sum(1 for t in content.TOPICS for e in t["exercises"] if ex_kind(e) == "prolog")
    n_notes = sum(len(re.findall(r"^## ", t["notes"], re.M)) for t in content.TOPICS)
    print("Verified: %d exercises (%d Prolog with visible + hidden tests), %d quiz questions, %d notes sections," % (n_ex, n_prolog, n_q, n_notes))
    print("          %d back-chaining traces (%d steps) agree with Tau Prolog, mock exam %d MC + %d written items." % (
        len(TRACES), sum(len(t["steps"]) for t in TRACES.values()), len(content.MOCK["mc"]), len(content.MOCK["written"])))
    for t in content.TOPICS:
        print("   %-10s notes %2d  quizzes %2d (exam level %2d)  exercises %2d (exam level %2d)" % (
            t["id"], len(re.findall(r"^## ", t["notes"], re.M)), len(t["quizzes"]), sum(1 for q in t["quizzes"] if q.get("exam")),
            len(t["exercises"]), sum(1 for e in t["exercises"] if e.get("exam"))))
    print("   mock: Part A %d items, %s marks; Part B %d MC" % (len(content.MOCK["written"]), sum(w["marks"] for w in content.MOCK["written"]), len(content.MOCK["mc"])))

    parses = {}
    for name, d in content.PARSE_DEMOS.items():
        trees = nlparse.all_trees(d.get("cat", "S"), d["words"], parse_lex(d["lexicon"]))
        parses[name] = {"words": d["words"], "trees": trees, "seqs": [nlparse.rule_sequence(x) for x in trees], "caption": d.get("caption", "")}
    data = {
        "topics": [dict({k: v for k, v in t.items() if k not in ("exercises", "quizzes", "notes")},
                        notes=md(t["notes"]), quizzes=[export_quiz(q) for q in t["quizzes"]],
                        exercises=[export_ex(e) for e in t["exercises"]]) for t in content.TOPICS],
        "mock": {"minutes": content.MOCK["minutes"], "intro": content.MOCK.get("intro", ""),
                 "mc": [export_quiz(q) for q in content.MOCK["mc"]],
                 "written": [export_ex(w) if w["type"] in ("prolog", "bn", "parse", "sc") else dict(w) for w in content.MOCK["written"]]},
        "traces": TRACES,
        "parses": parses,
        "grammar": nlparse.GRAMMAR_TEXT,
    }
    blob = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    tpl = (HERE / "template.html").read_text(encoding="utf-8")
    page = tpl.replace("/*__DATA__*/null", blob).replace("/*__ENGINE__*/", ENGINE_SRC.replace("</", "<\\/"))
    (HERE / "index.html").write_text(page, encoding="utf-8")
    print("Wrote index.html", len(page) // 1024, "KB")

    standalone = (
        '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        "<style>:root{color-scheme:light;padding-top:env(safe-area-inset-top,0px);"
        "padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0;font-size:14px;"
        "font-family:system-ui,sans-serif}img{max-width:100%}[hidden]{display:none!important}</style>\n"
        "</head>\n<body>\n" + page + "\n</body>\n</html>\n"
    )
    (HERE / "public").mkdir(exist_ok=True)
    (HERE / "public" / "index.html").write_text(standalone, encoding="utf-8")
    print("Wrote public/index.html", len(standalone) // 1024, "KB")


if __name__ == "__main__":
    main()
