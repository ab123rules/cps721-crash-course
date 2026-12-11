// Build-time bridge: runs engine.js under Node with the same Tau Prolog version as the page.
// Usage: node tools/check.js jobs.json results.json   (set CPS_DEBUG=1 to log each job)
const fs = require("fs");
const path = require("path");
const pl = require(path.join(__dirname, "node_modules", "tau-prolog"));
require(path.join(__dirname, "node_modules", "tau-prolog", "modules", "lists"))(pl);
const E = require(path.join(__dirname, "..", "engine.js"));

(async () => {
  const jobs = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
  const out = [];
  for (const [i, j] of jobs.entries()) {
    if (process.env.CPS_DEBUG) process.stderr.write(i + " " + JSON.stringify(j).slice(0, 200) + "\n");
    if (j.type === "tests") out.push(await E.runTests(pl, j.ex, j.code, j.tests));
    else if (j.type === "solutions") out.push(await E.solutions(pl, j.program, j.goal, j.vars || [], j.limit));
    else out.push({ error: "unknown job " + j.type });
  }
  fs.writeFileSync(process.argv[3], JSON.stringify(out));
})().catch(e => { console.error(e); process.exit(1); });
