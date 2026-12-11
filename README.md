# CPS721 Crash Course

## What it is

A one-page review site for the CPS721 (Introduction to Artificial Intelligence) final exam. There are eight topic pages: Prolog queries, back-chaining, terms and lists, recursion, CSPs, NLU, planning and Bayesian networks. Each page has notes, a back-chaining tree player, multiple-choice checks, and exercises that run in the browser on Tau Prolog. Prolog exercises are marked by visible and hidden tests. "Exam level" items are modelled on the sample midterms and the sample final, and you can drill them on their own. There is also a timed mock exam that follows the sample final's structure. Progress is saved in the browser under the `cps721cc:` prefix.

## Rebuild

Run `py build.py`. It checks every answer key with Node and Tau Prolog: model solutions must pass, stubs must fail, traces must agree, and the MC banks are checked for answer leaks. It then writes `index.html` and the standalone `public/index.html`. Before the first build, run `npm install` in `tools/`.

To deploy on Netlify, set the publish directory to `public` and leave the build command empty.
