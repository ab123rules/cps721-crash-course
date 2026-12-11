/* Shared Prolog test runner for the CPS721 crash course.
   The same file runs in the page (Tau Prolog from jsDelivr) and under Node in build.py
   (tools/check.js), so every model answer is checked with exactly the logic students see.

   Tau Prolog vs the course's ECLiPSe Prolog:
   - ECLiPSe has `not` as a prefix operator (`not X = Y`, `not (a, b)`). Tau Prolog has only `\+`,
     so the prelude declares `not` as a prefix operator and defines not/1 with `\+`.
   - "text" in ECLiPSe is a string; Tau reads it as a code list by default. The prelude sets
     double_quotes to atom so write("The colour is ") prints the text, as on the lab machines.
   - The lists library (append/3, member/2, length/2 ...) is loaded, and your own definitions of
     these predicates replace the library ones, as when you write member/2 yourself in a CSP. */
(function (root) {
  "use strict";
  const PRELUDE = [
    ":- set_prolog_flag(double_quotes, atom).",
    ":- op(900, fy, not).",
    ":- use_module(library(lists)).",
    "not(G) :- \\+ G.",
    "'$cps_same'(A, B, _) :- A == B, !.",
    "'$cps_same'(A, B, approx) :- number(A), number(B), !, D is abs(A - B), D =< 0.000001.",
    "'$cps_same'([A|As], [B|Bs], approx) :- !, '$cps_same'(A, B, approx), '$cps_same'(As, Bs, approx).",
    "'$cps_same'(A, B, approx) :- compound(A), compound(B), A =.. [F|As], B =.. [F|Bs], '$cps_same'(As, Bs, approx).",
    "'$cps_check'(all, T, G, Exp, Ap, R) :- findall(T, G, L0), sort(L0, L), sort(Exp, E), ( '$cps_same'(L, E, Ap) -> R = pass ; R = fail(L0) ).",
    "'$cps_check'(ordered, T, G, Exp, Ap, R) :- findall(T, G, L), ( '$cps_same'(L, Exp, Ap) -> R = pass ; R = fail(L) ).",
    "'$cps_check'(first, T, G, Exp, Ap, R) :- ( call(G) -> L = [T] ; L = [] ), ( '$cps_same'(L, Exp, Ap) -> R = pass ; R = fail(L) ).",
    "'$cps_check'(yes, _, G, _, _, R) :- ( call(G) -> R = pass ; R = fail(no) ).",
    "'$cps_check'(no, _, G, _, _, R) :- ( call(G) -> R = fail(yes) ; R = pass ).",
    ""
  ].join("\n");
  const DEFAULT_LIMIT = 400000;
  /* Tau copies the whole remaining goal at every step, so a runaway recursion (left recursion, or a
     recursive call that never gets smaller) uses time and memory that grow with the square of its depth.
     Run in chunks and stop early when the goal list or the stack of choice points gets this deep. The
     chunk size adapts: large while the search stays shallow, small as it approaches the cap. */
  const CHUNK = 200, MAX_DEPTH = 500, MAX_GOAL = 6000;

  const DEEP_MSG = "Stopped: the recursion went more than " + MAX_DEPTH + " calls deep. That almost always means an infinite loop, for example left recursion (the recursive goal first in the body) or a recursive call on something that does not get smaller.";

  function lineCount(s) { return String(s).split("\n").length; }

  /* Turn Tau's error terms into short messages a student can act on. */
  function humanError(text, offset) {
    let m = text.match(/existence_error\(procedure,\s*'?([^,()']+)'?\/(\d+)\)/);
    if (m) return `Undefined predicate ${m[1]}/${m[2]}. Check the spelling and the number of arguments, or define it.`;
    m = text.match(/syntax_error\((.*?)\),\[line\((\d+)\),column\((\d+)\)/);
    if (m) {
      const line = +m[2] - (offset || 0);
      return `Syntax error${line > 0 ? " on line " + line + " of your code" : ""}: ${m[1].replace(/_/g, " ")}. Check for a missing period, comma or bracket.`;
    }
    if (/instantiation_error/.test(text)) return "Instantiation error: a variable had no value where Prolog needed one (for example on the right of `is`, in a comparison, or inside not).";
    m = text.match(/type_error\(evaluable,\s*'?([^,()']+)'?\/(\d+)\)/);
    if (m) return `Type error: ${m[1]} is not an arithmetic function. Did you call a predicate inside an expression?`;
    if (/type_error/.test(text)) return "Type error: " + text.replace(/^.*?type_error/, "type_error").slice(0, 160);
    if (/permission_error/.test(text)) return "Permission error: you redefined a built-in predicate. Give your predicate a different name. (" + text.slice(0, 120) + ")";
    return text.length > 220 ? text.slice(0, 217) + "..." : text;
  }

  function newSession(pl, limit) {
    const s = pl.create(CHUNK);   /* s.limit is adjusted per chunk in answerOnce */
    s.__total = limit || DEFAULT_LIMIT;
    s.__out = "";
    try {
      const stream = new pl.type.Stream({ put: t => { if (s.__out.length < 20000) s.__out += t; return true; }, flush: () => true }, "append", "user_output", "text", false, "reset");
      s.standard_output = stream;
      s.set_current_output(stream);
    } catch (e) { /* output capture is optional */ }
    return s;
  }
  function consult(s, text) {
    return new Promise(res => s.consult(text, { url: false, file: false, html: false, script: false, success: () => res(null), error: e => res(e && e.toString ? e.toString() : String(e)) }));
  }
  /* Number of compound-term nodes in the current goal, counted up to MAX_GOAL. */
  function goalSize(goal) {
    let n = 0;
    const stack = [goal];
    while (stack.length && n <= MAX_GOAL) {
      const g = stack.pop();
      if (g && g.args && g.args.length) { n++; for (let i = 0; i < g.args.length; i++) stack.push(g.args[i]); }
    }
    return n;
  }
  function answerOnce(s) {
    let used = 0;
    s.limit = CHUNK;
    return new Promise(res => {
      const go = () => s.answer({
        success: a => res({ kind: "ok", answer: a }),
        fail: () => res({ kind: "fail" }),
        error: e => res({ kind: "error", msg: s.format_answer(e) }),
        limit: () => {
          used += s.limit;
          /* catch/3 runs its goal in a nested thread (point.catch): measure the innermost one */
          let th = s.thread, pts = 0, head = null;
          for (let guard = 0; th && guard < 50; guard++) {
            pts += th.points ? th.points.length : 0;
            head = th.points && th.points.length ? th.points[th.points.length - 1] : null;
            if (head && head.catch) th = head.catch; else break;
          }
          const size = head ? goalSize(head.goal) : 0;
          if (pts > MAX_DEPTH || size > MAX_GOAL) { res({ kind: "deep" }); return; }
          if (used >= s.__total) { res({ kind: "limit" }); return; }
          const room = Math.min(MAX_DEPTH - pts, Math.floor((MAX_GOAL - size) / 12));
          s.limit = Math.max(25, Math.min(room, s.__total - used));
          go();
        }
      });
      go();
    });
  }
  function query(s, goal) {
    return new Promise(res => s.query(goal, { success: () => res(null), error: e => res(e && e.toString ? e.toString() : String(e)) }));
  }

  /* Strip a leading ?- and the final period from a query the student typed. */
  function cleanQuery(q) {
    let t = String(q || "").replace(/%[^\n]*/g, "").replace(/\/\*[\s\S]*?\*\//g, "").trim();
    t = t.replace(/^\?-\s*/, "").trim();
    while (t.endsWith(".")) t = t.slice(0, -1).trim();
    return t;
  }

  /* Load prelude + program. Returns {session} or {error}. */
  async function load(pl, program, limit, codeOffset) {
    const s = newSession(pl, limit);
    let err = await consult(s, PRELUDE);
    if (err) return { error: "Internal prelude error: " + err };
    err = await consult(s, program);
    if (err) return { error: humanError(err, codeOffset) };
    return { session: s };
  }

  function templateOf(vars) {
    if (!vars || !vars.length) return "true";
    return vars.length === 1 ? vars[0] : "[" + vars.join(",") + "]";
  }
  function modeOf(t) {
    if (t.expect === true) return "yes";
    if (t.expect === false) return "no";
    return t.ordered ? "ordered" : t.first ? "first" : "all";
  }

  /* Run one test. program: full program text (kb + code); goal: the goal text.
     Returns {ok, detail, got}. */
  async function runOne(pl, program, goal, t, codeOffset) {
    const L = await load(pl, program, t.limit, codeOffset);
    if (L.error) return { ok: false, detail: L.error, fatal: true };
    const s = L.session;
    const mode = modeOf(t);
    const exp = mode === "yes" || mode === "no" ? "[]" : t.expect;
    const q = `catch('$cps_check'(${mode}, ${templateOf(t.vars)}, (${goal}), ${exp}, ${t.approx ? "approx" : "exact"}, CPS__R), CPS__E, CPS__R = error(CPS__E)).`;
    const qerr = await query(s, q);
    if (qerr) return { ok: false, detail: humanError(qerr) + (t.isQuery ? "" : ""), fatal: !!t.isQuery };
    const a = await answerOnce(s);
    if (a.kind === "limit") return { ok: false, detail: `Stopped after ${(t.limit || DEFAULT_LIMIT).toLocaleString("en-US")} inference steps: an infinite loop${t.limit ? ", or a search that is not efficient enough (this test needs interleaving of generate and test)" : " or a search that never ends"}.` };
    if (a.kind === "deep") return { ok: false, detail: DEEP_MSG };
    if (a.kind === "fail") return { ok: false, detail: "The test goal failed unexpectedly." };
    if (a.kind === "error") return { ok: false, detail: humanError(a.msg) };
    const r = a.answer.links["CPS__R"];
    const txt = r ? r.toString({ quoted: true, session: s }) : "?";
    if (txt === "pass") return { ok: true, detail: "", out: s.__out };
    if (txt.startsWith("error(")) return { ok: false, detail: humanError(txt.slice(6, -1)), out: s.__out };
    const got = txt.replace(/^fail\(/, "").replace(/\)$/, "");
    let detail;
    if (mode === "yes") detail = "Expected the goal to succeed, but it failed.";
    else if (mode === "no") detail = "Expected the goal to fail, but it succeeded.";
    else detail = `Got ${got === "[]" ? "no answers (false)" : got}, expected ${t.expect === "[]" ? "no answers (false)" : t.expect}`;
    return { ok: false, detail, got, out: s.__out };
  }

  /* ex: {kind: "rules"|"query", kb}. code: what the student wrote. tests: list. */
  async function runTests(pl, ex, code, tests) {
    const result = { error: null, tests: [] };
    const isQuery = ex.kind === "query";
    const qtext = isQuery ? cleanQuery(code) : null;
    if (isQuery && !qtext) { result.error = "Write a query first."; return result; }
    for (const t of tests) {
      const kb = t.kb !== undefined ? t.kb : (ex.kb || "");
      const program = isQuery ? kb : kb + "\n" + code;
      const offset = isQuery ? 0 : lineCount(kb);
      const goal = isQuery ? qtext : t.goal;
      const r = await runOne(pl, program, goal, Object.assign({ isQuery }, t), offset);
      if (r.fatal && !result.tests.length) { result.error = r.detail; return result; }
      result.tests.push({ ok: r.ok, detail: r.detail || "" });
    }
    return result;
  }

  /* "Try a query": up to max answers, formatted like the ECLiPSe top level. */
  async function runQuery(pl, program, goalText, max, codeOffset) {
    const L = await load(pl, program, DEFAULT_LIMIT, codeOffset);
    if (L.error) return { error: L.error, answers: [], out: "" };
    const s = L.session;
    const g = cleanQuery(goalText);
    if (!g) return { error: "Type a query first.", answers: [], out: "" };
    const qerr = await query(s, g + ".");
    if (qerr) return { error: humanError(qerr), answers: [], out: "" };
    const answers = [];
    let end = "no";
    for (let i = 0; i < (max || 20); i++) {
      const a = await answerOnce(s);
      if (a.kind === "ok") { answers.push(s.format_answer(a.answer, { quoted: true })); continue; }
      end = a.kind === "fail" ? "no" : a.kind === "limit" ? "limit" : a.kind === "deep" ? "error: " + DEEP_MSG : "error: " + humanError(a.msg);
      break;
    }
    if (answers.length >= (max || 20)) end = "more";
    return { error: null, answers, end, out: s.__out };
  }

  /* Build-time helper: every solution of goal (as quoted strings of the template). */
  async function solutions(pl, program, goal, vars, limit) {
    const L = await load(pl, program, limit);
    if (L.error) return { error: L.error };
    const s = L.session;
    const q = `catch(findall(${templateOf(vars)}, (${goal}), CPS__L), CPS__E, CPS__L = error(CPS__E)).`;
    const qerr = await query(s, q);
    if (qerr) return { error: qerr };
    const a = await answerOnce(s);
    if (a.kind !== "ok") return { error: a.kind + (a.msg ? " " + a.msg : "") };
    return { value: a.answer.links["CPS__L"].toString({ quoted: true, session: s }), out: s.__out };
  }

  const API = { PRELUDE, runTests, runQuery, solutions, cleanQuery, humanError };
  if (typeof module !== "undefined" && module.exports) module.exports = API;
  else root.CPSPL = API;
})(typeof window !== "undefined" ? window : this);
