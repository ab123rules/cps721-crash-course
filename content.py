"""Course content for the CPS721 crash course. build.py verifies every answer key here.

Original questions throughout. The style follows the course (Levesque's "Thinking as Computation"
notation, Soutchanski/Valenzano lecture notation): `not`, situations as lists, poss/2, successor-state
axioms with persistence rules, the noun-phrase parser with np/np2/mods/pp.

Prolog exercise tests: {"goal", "vars", "expect"} where expect is a Prolog list of answers (compared
as a set unless "ordered" or "first"), or True/False for succeed/fail. "approx" compares numbers with a
tolerance, "limit" caps inference steps (used to demand interleaving). Query exercises ("kind": "query")
run the student's query as the goal; a test can swap in another knowledge base with "kb".
"""
import re

# ====================================================================== back-chaining demos

TRACE_DEMOS = {
    "anc": {
        "title": "Two clauses, one backtrack",
        "program": """parent(ann, bob).
parent(bob, cal).
parent(bob, dee).
ancestor(X, Y) :- parent(X, Y).
ancestor(X, Y) :- parent(X, Z), ancestor(Z, Y).""",
        "query": "ancestor(ann, dee).",
    },
    "neg": {
        "title": "Negation opens a side derivation",
        "program": """student(ben).
student(amy).
works(ben).
free(X) :- student(X), not works(X).""",
        "query": "free(X).",
    },
    "old": {
        "title": "A superlative: who is the oldest?",
        "program": """age(kim, 20).
age(lee, 25).
age(max, 22).
oldest(X) :- age(X, A), not (age(Y, B), B > A).""",
        "query": "oldest(X).",
    },
    "len": {
        "title": "Recursion on a list, with renaming",
        "program": """len([], 0).
len([_|T], N) :- len(T, N1), N is N1 + 1.""",
        "query": "len([a, b], N).",
    },
    "route": {
        "title": "Conjunctive query with a dead end",
        "program": """road(a, c).
road(a, b).
road(b, d).
road(c, e).
toll(e).
free_trip(X, Y) :- road(X, Z), road(Z, Y), not toll(Y).""",
        "query": "free_trip(a, Y).",
    },
    "mock_tree": {
        "title": "Mock exam: the model tree",
        "program": """likes(pat, tea).
likes(sue, tea).
likes(sue, coffee).
drinks(pat, tea).
drinks(sue, tea).
picky(X) :- likes(X, D), not drinks(X, D).""",
        "query": "picky(X).",
    },
    "sit": {
        "title": "A fluent checked over a situation",
        "program": """holding(key, [pick(key)|S]).
holding(X, [A|S]) :- not A = drop(X), holding(X, S).""",
        "query": "holding(key, [walk, pick(key)]).",
    },
}

# ====================================================================== parse-tree demos

LEX_PARK = """article: a, the
adjective: big, small, red
common_noun: man, woman, dog, park, hat, telescope
proper_noun: kim, ravi
preposition: in, with, near, on
copula_verb: is
transitive_verb: saw, likes
intransitive_verb: sleeps, runs"""

PARSE_DEMOS = {
    "simple": {
        "words": ["kim", "is", "in", "the", "park"],
        "lexicon": LEX_PARK,
        "count": 1,
        "caption": "One parse tree: rule 2 (copula verb) and a PP that modifies the verb phrase.",
    },
    "scope": {
        "words": ["ravi", "saw", "the", "man", "with", "a", "telescope"],
        "lexicon": LEX_PARK,
        "count": 2,
        "caption": "Two parse trees. In tree 1 the PP is one of the man's modifiers (the man has the telescope); in tree 2 it modifies the verb phrase (Ravi used the telescope).",
    },
    "mods2": {
        "words": ["a", "small", "dog", "in", "the", "park", "runs"],
        "lexicon": LEX_PARK,
        "count": 1,
        "caption": "Adjectives use rule 7 again and again; the Mods list after the noun ends with rule 9.",
    },
}

# ====================================================================== topic 1: queries

KB_CLUB = """% person(Name, Age, City)
person(ava, 19, toronto).
person(ben, 23, ottawa).
person(cara, 21, toronto).
person(dev, 23, montreal).
person(eli, 18, ottawa).
% plays(Name, Sport)
plays(ava, chess).
plays(ben, tennis).
plays(cara, chess).
plays(cara, tennis).
plays(dev, soccer).
plays(eli, chess).
% coaches(Coach, Player)
coaches(ben, ava).
coaches(ben, eli).
coaches(dev, cara).
coaches(dev, ben)."""

KB_CLUB2 = """person(ava, 19, ottawa).
person(ben, 23, toronto).
person(cara, 30, toronto).
person(dev, 30, toronto).
person(eli, 18, toronto).
plays(ava, chess).
plays(ben, chess).
plays(ben, tennis).
plays(cara, soccer).
plays(dev, chess).
plays(eli, tennis).
coaches(cara, ava).
coaches(cara, ben).
coaches(eli, dev)."""

KB_CLUB3 = """person(ava, 20, toronto).
person(ben, 20, ottawa).
person(cara, 25, ottawa).
person(dev, 22, toronto).
person(eli, 31, montreal).
plays(ava, tennis).
plays(ben, chess).
plays(cara, chess).
plays(dev, chess).
plays(eli, soccer).
plays(eli, chess).
coaches(eli, ava).
coaches(eli, ben).
coaches(cara, dev)."""

QUERIES = {
    "id": "queries", "group": "prolog", "nav": "Queries and negation", "weight": 10,
    "title": "Queries with negation and superlatives",
    "blurb": "Conjunctive queries, not, and the oldest / youngest / only patterns.",
    "summary": "Most exam queries are a conjunction of facts joined by shared variables, plus one not. Get the order of goals right and the superlative pattern right, and these marks are safe.",
    "notes": r"""
## Facts, rules and queries
A knowledge base is a list of **facts** (`plays(ava, chess).`) and **rules** (`head :- body.`). Constants start with a small letter, variables with a capital letter or `_`. A query is a conjunction of goals separated by commas, and the comma means "and". Prolog answers by finding values for the variables that make every goal true, trying facts in the order they are written. Typing `;` asks for the next answer.

## Shared variables do the joining
Use the same variable in two goals to say "the same thing". "Which Toronto people play chess?" is `person(X, _, toronto), plays(X, chess)`. The `_` means "some value I do not care about", and two `_` are two different variables.

| English | Query |
|---|---|
| X lives in Toronto and plays chess | `person(X, _, toronto), plays(X, chess)` |
| X and Y play the same sport | `plays(X, S), plays(Y, S), not X = Y` |
| X is coached by someone from Ottawa | `coaches(C, X), person(C, _, ottawa)` |

## Negation as failure
`not G` succeeds exactly when Prolog **cannot prove** G. That is the closed-world assumption: what is not in the knowledge base is taken as false. The course writes `not X = Y` for "X and Y are different" (you may also see `X \= Y`).

!! `not` never binds variables. If G still has unbound variables when the `not` runs, it asks "is there no value at all that makes G true?". `not plays(X, golf), person(X, _, _)` and `person(X, _, _), not plays(X, golf)` mean different things. Put the goals that give X a value first, then the not.

TRACE: neg

## Superlatives: the oldest, the youngest, the cheapest
"X is the oldest" means: X has some age A, and there is **no** Y with an age B bigger than A.

```
person(X, A, _), not (person(Y, B, _), B > A)
```

Read it as "find X and A, then check that nobody beats A". Ties give several answers, which is correct: if two people share the top age, both are the oldest. To restrict to a group, put the restriction both outside and inside the not: the oldest person in Toronto is `person(X, A, toronto), not (person(_, B, toronto), B > A)`.

!! Use a strict comparison inside the not. With `B >= A` every candidate is beaten by itself (B = A), so the query always fails.

TRACE: old

## Every and only: double negation
"Every player that ben coaches plays chess" means there is **no** player of ben who does **not** play chess: `not (coaches(ben, P), not plays(P, chess))`. To find all such coaches, generate the coach first: `coaches(X, _), not (coaches(X, P), not plays(P, chess))`. The same shape gives "only": X plays only chess is `plays(X, chess), not (plays(X, S), not S = chess)`.

TIP: To read a query aloud, translate each goal in order and say "and" for every comma. If a `not` contains a variable you have not seen before, say "there is no ... such that". If that sounds wrong in English, the goal order is wrong.

## Answering on paper
- Name each variable once and reuse it to connect goals.
- Write the query with `?-` and finish with a period.
- Check one answer by hand against the facts, then check one non-answer.
- When the question says "use only the given predicates", do not invent helper rules: the sample final asks for queries, not programs.
""",
    "quizzes": [
        {"ask": "With the club knowledge base, what does `?- not plays(X, chess), person(X, _, _).` answer?",
         "options": ["X = ben ; X = dev", "No (it fails)", "X = ben ; X = dev ; X = cara", "An error, because X is unbound"],
         "answer": 1,
         "why": "The not runs first, while X is unbound. `plays(X, chess)` can be proved (X = ava), so `not plays(X, chess)` fails and the whole query fails. Swap the goals to get ben and dev.",
         "tau": {"program": KB_CLUB, "goal": "not plays(X, chess), person(X, _, _)", "vars": ["X"], "expect": "[]"}},
        {"ask": "Which query finds the oldest person (ties allowed)?",
         "options": ["`person(X, A, _), not (person(Y, B, _), B > A)`", "`person(X, A, _), not (person(Y, B, _), B >= A)`", "`not (person(Y, B, _), B > A), person(X, A, _)`", "`person(X, A, _), person(Y, B, _), A > B`"],
         "answer": 0,
         "why": "Bind A first, then check that nobody has a larger age. With >= every person beats themselves. With the not first, the age has no value yet when the comparison runs (an instantiation error). The last one finds anyone older than someone, not the oldest.",
         "tau": {"program": KB_CLUB, "goal": "person(X, A, _), not (person(Y, B, _), B > A)", "vars": ["X"], "expect": "[ben,dev]"}},
        {"ask": "In the club knowledge base ben and dev are both 23, the top age. How many answers does the oldest-person query give?",
         "options": ["Two: ben and dev", "One: ben, the first in the file", "None, because of the tie", "Four, each one twice"],
         "answer": 0,
         "why": "For ben, nobody is strictly older, so ben is an answer; the same holds for dev. The pattern returns every person tied for the maximum."},
        {"ask": "What does `not X = Y` mean when X and Y are both already bound, for example X = ava, Y = cara?",
         "options": ["It succeeds, because ava and cara do not match", "It fails, because X and Y are two different variable names", "It binds X to Y", "It binds X to cara, so the two become equal"],
         "answer": 0,
         "why": "`X = Y` tries to match ava with cara, which fails, so `not X = Y` succeeds. This is the course's way of saying two things are different.",
         "tau": {"program": "", "goal": "X = ava, Y = cara, not X = Y", "vars": [], "expect": "[true]"}},
        {"ask": "What does `?- coaches(X, Y), not X = Y.` do if you move the not to the front: `?- not X = Y, coaches(X, Y).`?",
         "options": ["It fails: two unbound variables always match, so `X = Y` succeeds and the not fails", "It gives the same answers, because goal order never changes the meaning", "It gives only the pairs where X equals Y, since the not is checked first", "It loops forever"],
         "answer": 0,
         "why": "Unbound X and Y can always be matched, so `X = Y` is provable and `not X = Y` fails before coaches is ever tried.",
         "tau": {"program": KB_CLUB, "goal": "not X = Y, coaches(X, Y)", "vars": ["X"], "expect": "[]"}},
        {"ask": "The club knowledge base has no fact about golf. What does `?- not plays(cara, golf).` answer, and why?",
         "options": ["Yes: what cannot be proved is treated as false (closed world)", "No: Prolog cannot know whether cara plays golf, so it refuses", "An error: golf appears nowhere in the knowledge base at all", "Yes, but only because cara plays two sports"],
         "answer": 0,
         "why": "Negation as failure: `plays(cara, golf)` cannot be proved, so its negation succeeds.",
         "tau": {"program": KB_CLUB, "goal": "not plays(cara, golf)", "vars": [], "expect": "[true]"}},
        {"ask": "Which query lists the people who play **only** chess?",
         "options": ["`plays(X, chess), not (plays(X, S), not S = chess)`", "`plays(X, chess), not plays(X, S)`", "`not (plays(X, S), not S = chess), plays(X, chess)`", "`plays(X, chess), plays(X, S), S = chess`"],
         "answer": 0,
         "why": "X plays chess and there is no sport S that X plays which is not chess. Writing `not plays(X, S)` fails for everyone, because S = chess itself is provable. Putting the not first runs it with X unbound. Adding `plays(X, S), S = chess` just repeats plays(X, chess).",
         "tau": {"program": KB_CLUB, "goal": "plays(X, chess), not (plays(X, S), not S = chess)", "vars": ["X"], "expect": "[ava,eli]"}},
        {"ask": "Select every query that has cara among its answers (club knowledge base).",
         "options": ["`person(X, _, toronto), plays(X, tennis)`", "`person(X, A, toronto), not (person(_, B, toronto), B > A)`", "`coaches(C, X), plays(C, tennis)`", "`plays(X, chess), not plays(X, tennis)`"],
         "answer": [0, 1],
         "why": "cara lives in Toronto and plays tennis, and at 21 she is the oldest in Toronto. The coach query gives ava and eli (ben coaches them and plays tennis); cara's coach dev plays soccer. In the chess-but-not-tennis query the not fails for cara, who plays tennis."},
        {"ask": "What is the difference between `X = 3 + 2` and `X is 3 + 2`?",
         "options": ["`=` matches, so X becomes the term 3+2; `is` evaluates, so X becomes 5", "Both evaluate the sum, so X becomes 5 in either case", "`=` evaluates so X becomes 5; `is` matches so X becomes the term 3+2", "`X = 3 + 2` is a syntax error"],
         "answer": 0,
         "why": "`=` only matches terms. `is` computes the arithmetic value on its right and matches it with the left.",
         "tau": {"program": "", "goal": "X = 3 + 2, Y is 3 + 2", "vars": ["X", "Y"], "expect": "[[3+2,5]]"}},
        {"ask": "Which English sentence matches `?- coaches(C, P), person(P, _, ottawa), not plays(P, chess).`?",
         "options": ["Which coach C has a player P from Ottawa who does not play chess?", "Which coach C from Ottawa has a player P who does not play chess?", "Which players from Ottawa have no coach?", "Which coaches C have no player P at all who plays chess, in Ottawa?"],
         "answer": 0,
         "why": "Read the goals in order: C coaches P, P lives in Ottawa, and P does not play chess. Only P is constrained by the city and the not."},
        {"ask": "Which query finds the person who is **second** oldest, assuming no ties?",
         "options": ["`person(X, A, _), person(Y, B, _), B > A, not (person(Z, C, _), C > A, not Z = Y)`", "`person(X, A, _), not (person(Y, B, _), B > A)`", "`person(X, A, _), not (person(Y, B, _), B > A, person(Z, C, _), C > B)`", "`person(X, A, _), person(Y, B, _), B > A, not (person(Z, C, _), C > B, not Z = Y)`"],
         "answer": 0,
         "why": "The correct query says someone Y is older than X and nobody other than Y is older than X, so exactly one person is older. The plain superlative finds the oldest. Saying nobody older than X is beaten by someone else is also true of the oldest person (nobody is older at all), so it returns the oldest too. The version comparing against Y instead says Y is the oldest, and returns everyone younger than Y.",
         "tau": {"program": "person(a, 10, x). person(b, 30, x). person(c, 20, x). person(d, 40, x).", "goal": "person(X, A, _), person(Y, B, _), B > A, not (person(Z, C, _), C > A, not Z = Y)", "vars": ["X"], "expect": "[b]"}},
        {"ask": "Why does the sample final insist on queries rather than new rules for these questions?",
         "options": ["Because a single conjunctive query with not can express them, and marking checks that skill", "Because rules are not allowed in Prolog", "Because rules would make Prolog run slower than one query does", "Because not can only be used in a query, never inside the body of a rule"],
         "answer": 0,
         "why": "The exam tests whether you can express the English question with the given predicates, equality, arithmetic and not. Rules are fine in Prolog, but not what that question asks for."},
    ],
    "exercises": [
        {"id": "q_toronto_chess", "kind": "query", "level": "warm-up", "title": "Toronto chess players",
         "prompt": "Write a query that finds every person X who lives in Toronto and plays chess. Use the variable X for the answer.",
         "kb": KB_CLUB, "stub": "% your query, for example:  ?- person(X, ...), ...\n",
         "solution": "?- person(X, _, toronto), plays(X, chess).",
         "hints": ["Two goals joined by a comma, sharing X.", "The city is the third argument of person/3."],
         "tests": [{"vars": ["X"], "expect": "[ava,cara]"}],
         "hidden": [{"label": "works on a different knowledge base", "kb": KB_CLUB2, "vars": ["X"], "expect": "[ben,dev]"},
                    {"label": "works on a third knowledge base", "kb": KB_CLUB3, "vars": ["X"], "expect": "[dev]"}],
         "wrong": ["?- plays(X, chess)."]},
        {"id": "q_chess_not_tennis", "kind": "query", "level": "core", "title": "Chess but not tennis",
         "prompt": "Write a query that finds every person X who plays chess but does not play tennis.",
         "kb": KB_CLUB, "stub": "?- \n",
         "solution": "?- plays(X, chess), not plays(X, tennis).",
         "hints": ["Give X a value first, then use not.", "`not plays(X, tennis)` only means what you want once X is bound."],
         "explain": "With the not first, X is unbound and `plays(X, tennis)` is provable, so the query fails.",
         "tests": [{"vars": ["X"], "expect": "[ava,eli]"}],
         "hidden": [{"label": "second knowledge base", "kb": KB_CLUB2, "vars": ["X"], "expect": "[ava,dev]"},
                    {"label": "third knowledge base", "kb": KB_CLUB3, "vars": ["X"], "expect": "[ben,cara,dev,eli]"}],
         "wrong": ["?- not plays(X, tennis), plays(X, chess)."]},
        {"id": "q_youngest", "kind": "query", "level": "core", "title": "The youngest person",
         "prompt": "Write a query that finds the youngest person X. If several people share the lowest age, each of them is an answer.",
         "kb": KB_CLUB, "stub": "?- \n",
         "solution": "?- person(X, A, _), not (person(_, B, _), B < A).",
         "hints": ["Find X with age A, then say that nobody is younger.", "Inside the not: `person(_, B, _), B < A`. Use a strict comparison."],
         "tests": [{"vars": ["X"], "expect": "[eli]"}],
         "hidden": [{"label": "a tie for the youngest gives both people", "kb": KB_CLUB3, "vars": ["X"], "expect": "[ava,ben]"},
                    {"label": "second knowledge base", "kb": KB_CLUB2, "vars": ["X"], "expect": "[eli]"}],
         "wrong": ["?- person(X, A, _), not (person(_, B, _), B =< A).", "?- person(X, 18, _)."]},
        {"id": "q_oldest_toronto", "kind": "query", "level": "challenge", "title": "Oldest in Toronto",
         "prompt": "Write a query that finds the oldest person X among the people who live in Toronto.",
         "kb": KB_CLUB, "stub": "?- \n",
         "solution": "?- person(X, A, toronto), not (person(_, B, toronto), B > A).",
         "hints": ["The city restriction has to appear twice: once for X and once inside the not.", "If the not ranges over everyone, ben (23, Ottawa) beats every Toronto person and you get no answers."],
         "tests": [{"vars": ["X"], "expect": "[cara]"}],
         "hidden": [{"label": "a tie in Toronto", "kb": KB_CLUB2, "vars": ["X"], "expect": "[cara,dev]"},
                    {"label": "third knowledge base", "kb": KB_CLUB3, "vars": ["X"], "expect": "[dev]"}],
         "wrong": ["?- person(X, A, toronto), not (person(_, B, _), B > A)."]},
        {"id": "q_share_sport", "kind": "query", "level": "core", "title": "Shares a sport",
         "prompt": "Write a query that finds every person X who plays at least one sport that some **other** person also plays. (It is fine if an answer appears more than once.)",
         "kb": KB_CLUB, "stub": "?- \n",
         "solution": "?- plays(X, S), plays(Y, S), not X = Y.",
         "hints": ["Two plays goals sharing the sport S.", "Without `not X = Y`, every person shares a sport with themselves."],
         "tests": [{"vars": ["X"], "expect": "[ava,ben,cara,eli]"}],
         "hidden": [{"label": "second knowledge base", "kb": KB_CLUB2, "vars": ["X"], "expect": "[ava,ben,dev,eli]"},
                    {"label": "third knowledge base", "kb": KB_CLUB3, "vars": ["X"], "expect": "[ben,cara,dev,eli]"}],
         "wrong": ["?- plays(X, S), plays(Y, S)."]},
        {"id": "q_all_chess", "kind": "query", "level": "challenge", "title": "Coaches of chess players only",
         "prompt": "Write a query that finds every coach X such that **every** player X coaches plays chess. (Repeated answers are fine.)",
         "kb": KB_CLUB, "stub": "?- \n",
         "solution": "?- coaches(X, _), not (coaches(X, P), not plays(P, chess)).",
         "hints": ["First make X a coach: `coaches(X, _)`.", "Every player plays chess = there is no player of X who does not play chess."],
         "explain": "Double negation: `not (coaches(X, P), not plays(P, chess))`. X must already be bound when the outer not runs.",
         "tests": [{"vars": ["X"], "expect": "[ben]"}],
         "hidden": [{"label": "second knowledge base", "kb": KB_CLUB2, "vars": ["X"], "expect": "[cara,eli]"},
                    {"label": "third knowledge base", "kb": KB_CLUB3, "vars": ["X"], "expect": "[cara]"}],
         "wrong": ["?- coaches(X, P), plays(P, chess).", "?- not (coaches(X, P), not plays(P, chess))."]},
        {"id": "q_rule_neighbours", "level": "core", "title": "same_city/2 as a rule",
         "prompt": "Now as a rule. Define `same_city(X, Y)`: X and Y are two different people who live in the same city.",
         "kb": KB_CLUB, "stub": "same_city(X, Y) :- \n    true.\n",
         "solution": "same_city(X, Y) :- person(X, _, C), person(Y, _, C), not X = Y.",
         "hints": ["Share the city variable between two person goals.", "End with `not X = Y`, after both are bound."],
         "tests": [{"goal": "same_city(ava, cara)", "expect": True},
                   {"goal": "same_city(ava, ava)", "expect": False},
                   {"goal": "same_city(ben, Y)", "vars": ["Y"], "expect": "[eli]"}],
         "hidden": [{"label": "dev has nobody in Montreal", "goal": "same_city(dev, Y)", "vars": ["Y"], "expect": "[]"},
                    {"label": "all pairs", "goal": "same_city(X, Y)", "vars": ["X", "Y"], "expect": "[[ava,cara],[ben,eli],[cara,ava],[eli,ben]]"}]},
    ],
}

# ====================================================================== topic 2: back-chaining

FAIL = "✗ (this branch fails)"

BACKCHAIN = {
    "id": "backchain", "group": "prolog", "nav": "Back-chaining trees", "weight": 10,
    "title": "Back-chaining and evaluation trees",
    "blurb": "How Prolog answers a query, drawn as a tree with bindings, failures and backtracking.",
    "summary": "You will draw at least one evaluation tree. The marks are for the exact procedure: leftmost goal first, clauses in program order, renamed variables, bindings on the edges, ✗ for failure, and backtracking to the most recent choice.",
    "notes": r"""
## The back-chaining procedure
To answer a query (a list of goals), Prolog repeats:
1. If the list is empty, it succeeds.
2. Take the **leftmost** goal. Find the **first** clause, in program order, whose head matches it.
3. Replace the goal by that clause's body (nothing, for a fact) and keep the rest of the goals after it. The values found by matching apply to all the goals.
4. If no clause matches, this branch fails: go back to the most recent goal that still has an untried clause, undo the values found since then, and try the next clause.

When nothing is left to try at the root, the answer is no.

## Drawing it the way the course does
- Every node is the **whole** list of remaining goals, written as a query ending with a period.
- An edge goes from a node to the node you get by resolving its leftmost goal. Label the edge with the values the match gives to variables of the node: `Z = bob`.
- A branch that cannot continue ends in ✗. A node with no goals left is `success`.
- Backtracking is drawn as a dashed line from the failure back to the node where a new clause is tried. The order you explore branches is left to right.
- Never copy rules into the tree. Only queries (nodes) and directed edges.

TRACE: anc

## Renaming variables
A clause is a template: each time you use it, its variables are fresh. If the clause uses a name that is already in the tree, rename it in your drawing (Z becomes Z1, N1 becomes N3). Otherwise two different variables end up with the same name and the tree becomes wrong.

TRACE: len

## Negation in a tree
For `not G`, Prolog starts a **separate** derivation for G, drawn as a side branch. If G succeeds, `not G` fails and the branch gets a ✗. If every way of proving G fails, `not G` succeeds and the main branch continues. No values come back out of a not.

TRACE: route

## Arithmetic and equality in a tree
- `X = t` matches X with t. It never computes.
- `N is E` computes E and matches the result with N. E must have no unbound variables, or you get an error.
- `A > B`, `A =< B` and friends need both sides bound to numbers.

!! Left recursion loops. With `route(X, Y) :- route(X, Z), road(Z, Y).` as the first clause, the leftmost goal is again route, so the tree grows forever without trying any facts. Put the non-recursive goal (`road(X, Z)`) first.

## Order changes the answers you see
Clause order decides which answer comes first. Goal order decides whether variables are bound in time for `not`, `is` and comparisons, and whether the search terminates. The meaning of the program in logic is the same, but the behaviour is not.

TIP: In the exam, draw the tree on the rough page first. Count the clauses for the leftmost goal before you start each node: that number is how many children that node can have.
""",
    "quizzes": [
        {"predict": {"trace": "anc", "node": "parent(ann,Z), ancestor(Z,dee)."},
         "ask": "In the `ancestor(ann, dee)` tree, Prolog resolves `parent(ann,Z)` with fact 1. What is the next node?",
         "options": ["ancestor(bob,dee).", "parent(bob,dee).", "ancestor(ann,dee).", FAIL],
         "answer": 0,
         "why": "`parent(ann,Z)` matches `parent(ann, bob)` with Z = bob. That goal is done, and the rest of the list becomes `ancestor(bob,dee).`"},
        {"predict": {"trace": "route", "node": "road(c,Y), not toll(Y)."},
         "ask": "Program: `road(a, c). road(a, b). road(b, d). road(c, e). toll(e).` and `free_trip(X, Y) :- road(X, Z), road(Z, Y), not toll(Y).` From the node `road(c,Y), not toll(Y).`, what comes next?",
         "options": ["not toll(e).", "not toll(Y).", "road(e,Y), not toll(Y).", FAIL],
         "answer": 0,
         "why": "`road(c,Y)` matches `road(c, e)`, so Y = e and the remaining goal is `not toll(e).`"},
        {"predict": {"trace": "route", "node": "not toll(e).", "child": 1},
         "ask": "Same program. The side derivation for `not toll(e).` reaches `success` (toll(e) is a fact). What goes under `not toll(e).` in the main tree?",
         "options": [FAIL, "success", "toll(e).", "road(b,Y), not toll(Y)."],
         "answer": 0,
         "why": "toll(e) was proved, so `not toll(e)` fails. Prolog then backtracks to `road(a,Z)` and tries Z = b."},
        {"predict": {"trace": "len", "node": "len([b],N1), N is N1+1."},
         "ask": "Program: `len([], 0).` and `len([_|T], N) :- len(T, N1), N is N1 + 1.` Query `len([a, b], N).` What is the node after `len([b],N1), N is N1+1.`?",
         "options": ["len([],N3), N1 is N3+1, N is N1+1.", "len([],N1), N is N1+1, N is N1+1.", "len([],N1), N1 is N1+1, N is N1+1.", "N1 is 0+1, N is N1+1."],
         "answer": 0,
         "why": "The rule is used again with fresh variables. N matches N1 from the node, and the rule's own N1 must get a new name (N3 here) because N1 is already in the tree. Reusing N1 for two different variables is the classic mistake."},
        {"predict": {"trace": "neg", "node": "student(X), not works(X).", "child": 1},
         "ask": "Program: `student(ben). student(amy). works(ben).` and `free(X) :- student(X), not works(X).` The branch with X = ben fails. What node does Prolog produce next from `student(X), not works(X).`?",
         "options": ["not works(amy).", "not works(X).", "works(amy).", FAIL],
         "answer": 0,
         "why": "Backtrack to the most recent choice: `student(X)` has a second fact, so X = amy and the remaining goal is `not works(amy).`"},
        {"predict": {"trace": "old", "node": "age(Y,B), B > 20.", "child": 1},
         "ask": "In the oldest-person tree, inside the side derivation `age(Y,B), B > 20.`, the first fact (kim, 20) gave `20 > 20.` and failed. What is the next node?",
         "options": ["25 > 20.", "22 > 20.", "age(Y,B), B > 25.", FAIL],
         "answer": 0,
         "why": "The next age fact is age(lee, 25): Y = lee, B = 25, leaving `25 > 20.`, which succeeds, so the not around it fails for kim."},
        {"ask": "What exactly is written in each node of a course-style evaluation tree?",
         "options": ["The entire list of goals still to prove, as a query ending with a period", "Only the goal being resolved", "The clause that was used, copied from the program, with its variables renamed", "The values found so far"],
         "answer": 0,
         "why": "Each node is the whole remaining query. Values go on the edges, and clauses are never copied into the tree."},
        {"ask": "A branch ends in ✗. Where does Prolog continue?",
         "options": ["At the most recent node whose leftmost goal still has an untried matching clause", "At the root of the tree, with the next clause for the original query", "At the parent of the ✗, always, whether or not it has clauses left", "Nowhere: the query answers no"],
         "answer": 0,
         "why": "Chronological backtracking: the most recent choice point with an alternative. Values bound after that point are undone."},
        {"ask": "Why must clause variables sometimes be renamed in the tree?",
         "options": ["Each use of a clause has fresh variables; reusing a name already in the tree would wrongly tie two variables together", "Because Prolog cannot store two variables with the same name, so the program would not run", "Only to make the tree shorter and easier to read; Prolog itself would behave the same without fresh variables", "Renaming is optional decoration"],
         "answer": 0,
         "why": "Renaming keeps separate uses of a clause separate. Without it the drawing claims a link between variables that Prolog does not make."},
        {"ask": "What does Prolog do with `?- N is M + 1.` when M has no value?",
         "options": ["Raises an instantiation error", "Answers N = M+1 as a term", "Fails quietly and answers no", "Binds M to 0"],
         "answer": 0,
         "why": "`is` must evaluate its right side, so every variable there must be bound.",
         "tau": {"program": "", "goal": "catch(N is M + 1, error(instantiation_error, _), true)", "vars": [], "expect": "[true]"}},
        {"ask": "`ancestor(X, Y) :- ancestor(X, Z), parent(Z, Y).` is written before the base clause. What happens with `?- ancestor(ann, dee).`?",
         "options": ["It recurses forever: the leftmost goal is always another ancestor goal", "It answers yes after trying the base clause, since ann is dee's ancestor", "It answers no", "It is a syntax error"],
         "answer": 0,
         "why": "Left recursion: the first clause keeps producing an ancestor goal on the left, and no fact is ever reached."},
        {"ask": "Select every statement that is true of `not G` in back-chaining.",
         "options": ["It is decided in a separate derivation for G", "It succeeds when G cannot be proved", "It can give values to the variables of G", "If G loops forever, `not G` loops too"],
         "answer": [0, 1, 3],
         "why": "The separate derivation, success when G cannot be proved, and looping along with G are all true. Giving values is false: whatever happens inside the not, no values come out of it."},
    ],
    "exercises": [
        {"id": "bc_route_loop", "level": "core", "title": "Fix the looping route/2",
         "prompt": "This definition of `route(X, Y)` (you can travel from X to Y using one or more roads) is correct in logic but loops forever in Prolog. Rewrite it so that every query terminates. The road network has no cycles.",
         "kb": "road(a, b).\nroad(b, c).\nroad(c, d).\nroad(b, e).",
         "stub": "route(X, Y) :- route(X, Z), road(Z, Y).\nroute(X, Y) :- road(X, Y).\n",
         "solution": "route(X, Y) :- road(X, Y).\nroute(X, Y) :- road(X, Z), route(Z, Y).\n",
         "hints": ["The recursive goal is on the left, so it is resolved before any fact is used.", "Take one road first, then recurse: `road(X, Z), route(Z, Y)`."],
         "tests": [{"goal": "route(a, d)", "expect": True},
                   {"goal": "route(a, Y)", "vars": ["Y"], "expect": "[b,c,d,e]"}],
         "hidden": [{"label": "a route that does not exist must fail, not loop", "goal": "route(d, a)", "expect": False},
                    {"label": "dead end e has no routes", "goal": "route(e, Y)", "vars": ["Y"], "expect": "[]"}]},
        {"id": "bc_can_vote", "level": "core", "title": "Goal order and not",
         "prompt": "`can_vote(X)` should hold for every person who is not a minor. The rule below works for `can_vote(ann)` but answers no to `can_vote(X)`. Fix it.",
         "kb": "person(ann).\nperson(bo).\nperson(cy).\nminor(bo).",
         "stub": "can_vote(X) :- not minor(X), person(X).\n",
         "solution": "can_vote(X) :- person(X), not minor(X).\n",
         "hints": ["When can_vote(X) is asked with X unbound, what does `minor(X)` do?", "Bind X with person(X) before the not."],
         "tests": [{"goal": "can_vote(ann)", "expect": True},
                   {"goal": "can_vote(X)", "vars": ["X"], "expect": "[ann,cy]"}],
         "hidden": [{"label": "a minor cannot vote", "goal": "can_vote(bo)", "expect": False},
                    {"label": "someone unknown cannot vote", "goal": "can_vote(zed)", "expect": False}]},
        {"id": "bc_predict", "type": "sc", "level": "challenge", "title": "Predict Prolog's answers",
         "prompt": "Work out each answer by back-chaining in your head (or on paper), then pick it. Remember: clauses in program order, leftmost goal first.",
         "kbLabel": "The program",
         "program": "link(a, b).\nlink(b, c).\nlink(c, a).\npath(X, Y) :- link(X, Y).\npath(X, Y) :- link(X, Z), link(Z, Y).\nfar(X) :- path(X, Y), not link(X, Y).",
         "rows": [
             {"goal": "path(a, c)", "expect": True, "why": "Clause 5: link(a, b), then link(b, c)."},
             {"goal": "path(a, a)", "expect": False, "why": "No direct link a to a, and the only two-step path from a ends at c."},
             {"ask": "All answers of `?- path(b, Y).`, in order", "goal": "path(b, Y)", "var": "Y", "options": ["c,a", "a,c", "c", "c,a,b"], "answer": 0,
              "why": "Clause 4 gives Y = c first. Clause 5 then gives link(b, c), link(c, a): Y = a."},
             {"goal": "not path(X, b)", "expect": False, "why": "With X unbound, path(X, b) is provable (X = a), so the not fails."},
             {"ask": "First answer of `?- far(X).`", "goal": "once(far(X))", "var": "X", "options": ["a", "b", "c", "none"], "answer": 0,
              "why": "X = a, Y = b from clause 4, but link(a, b) holds, so the not fails. Backtrack: clause 5 gives Y = c and link(a, c) is false, so far(a) succeeds."},
         ]},
    ],
}

# ====================================================================== topic 3: terms

TERMS = {
    "id": "terms", "group": "prolog", "nav": "Terms and structures", "weight": 10,
    "title": "Terms, structures and arithmetic",
    "blurb": "Compound terms, matching rules, trees as terms, = versus is versus ==.",
    "summary": "Structured data in Prolog is a term like date(2026, 12, 14) or tree(L, V, R). Know how matching works, how to take terms apart in the head of a rule, and which equality does what.",
    "notes": r"""
## Kinds of terms
- **Constants**: atoms like `ava`, `'New York'`, and numbers like `23`, `3.5`.
- **Variables**: `X`, `Total`, `_`.
- **Compound terms**: a functor applied to arguments, like `date(2026, 12, 14)` or `book(dune, author(frank, herbert))`. The functor and the number of arguments (arity) together name it: `date/3`.

A compound term is data, not a call. `date(2026, 12, 14)` is not "run"; it just sits inside a fact or a variable.

## Matching (unification)
Two terms match if they can be made identical by giving values to variables.

| Goal | Result |
|---|---|
| `f(X, b) = f(a, Y)` | X = a, Y = b |
| `f(X, X) = f(a, b)` | fails: X cannot be both |
| `date(Y, 12, _) = date(2026, M, 14)` | Y = 2026, M = 12 |
| `point(1, 2) = point(1, 2, 3)` | fails: different arity |
| `[H|T] = [a, b, c]` | H = a, T = [b, c] |
| `3 + 2 = 5` | fails: `3+2` is a term, not a number |

## Taking terms apart in the head
The cleanest way to use a structure is to match it in the head of a rule: `year(date(Y, _, _), Y).` Or in the body: `D = date(Y, M, _), M > 6`.

## Four kinds of equality
| Goal | Meaning |
|---|---|
| `X = Y` | match (may bind variables) |
| `X == Y` | already identical, binds nothing |
| `X is E` | evaluate E, then match the number with X |
| `A =:= B` | evaluate both sides and compare as numbers |

!! `X = 3 + 2` gives X the **term** `3+2`. Use `X is 3 + 2` to get 5. And `5 is 3 + X` is an error when X is unbound: `is` evaluates only its right side.

## Trees as terms
A binary tree can be `nil` (empty) or `tree(Left, Value, Right)`. Recursion follows the shape: one clause for `nil`, one for `tree(L, V, R)` that recurses on L and R.

```
tree_size(nil, 0).
tree_size(tree(L, _, R), N) :-
    tree_size(L, NL), tree_size(R, NR), N is NL + NR + 1.
```

## Lists are terms too
`[a, b, c]` is shorthand for a nested term with head a and tail `[b, c]`. That is why `[H|T]` can match it: matching works the same for lists as for any other term.

TIP: When a question gives you a term like `employee(Name, dept(D), salary(S))`, write the pattern you need in the head, with `_` for the parts you ignore. It is shorter and harder to get wrong than a chain of `=` goals.
""",
    "quizzes": [
        {"ask": "What does `?- f(X, g(Y)) = f(a, g(b)).` answer?",
         "options": ["X = a, Y = b", "No", "X = a, Y = g(b)", "X = f(a), Y = b"],
         "answer": 0, "why": "Match argument by argument: X with a, then g(Y) with g(b), so Y = b.",
         "tau": {"program": "", "goal": "f(X, g(Y)) = f(a, g(b))", "vars": ["X", "Y"], "expect": "[[a,b]]"}},
        {"ask": "What does `?- p(X, X) = p(a, Z).` answer?",
         "options": ["X = a, Z = a", "No", "X = a, Z unbound", "X = Z"],
         "answer": 0, "why": "X gets a from the first argument, then X (now a) matches Z, so Z = a.",
         "tau": {"program": "", "goal": "p(X, X) = p(a, Z)", "vars": ["X", "Z"], "expect": "[[a,a]]"}},
        {"ask": "Which goal succeeds?",
         "options": ["`7 =:= 3 + 4`", "`7 = 3 + 4`", "`7 == 3 + 4`", "`3 + 4 is 7 + 0`"],
         "answer": 0, "why": "Only =:= evaluates both sides. = and == compare the term 3+4 with the number 7. `3 + 4 is 7` evaluates 7 and tries to match 7 with the term 3+4, which fails.",
         "tau": {"program": "", "goal": "member(G, [(7 =:= 3 + 4), (7 = 3 + 4), (7 == 3 + 4), (3 + 4 is 7)]), call(G)", "vars": ["G"], "expect": "[7=:=3+4]"}},
        {"ask": "What is the arity of `book(dune, author(frank, herbert), 1965)`?",
         "options": ["3", "4", "2", "1"],
         "answer": 0, "why": "book has three arguments; author(frank, herbert) is a single argument."},
        {"ask": "What does `?- X = point(1, Y), Y = 5, X = point(A, B).` give for A and B?",
         "options": ["A = 1, B = 5", "A = 1, B = Y", "No", "A = point, B = 5"],
         "answer": 0, "why": "X holds point(1, Y) and Y became 5, so X is point(1, 5).",
         "tau": {"program": "", "goal": "X = point(1, Y), Y = 5, X = point(A, B)", "vars": ["A", "B"], "expect": "[[1,5]]"}},
        {"ask": "What happens with `?- X is Y * 2, Y = 3.`?",
         "options": ["An instantiation error", "X = 6, after Y = 3", "X = Y*2, as a term", "No"],
         "answer": 0, "why": "When `is` runs, Y is still unbound. Swap the goals to get X = 6.",
         "tau": {"program": "", "goal": "catch((X is Y * 2, Y = 3), error(instantiation_error, _), X = err)", "vars": ["X"], "expect": "[err]"}},
        {"ask": "Which head extracts the month from a term like `date(2026, 12, 14)`?",
         "options": ["`month(date(_, M, _), M).`", "`month(date, M) :- date(_, M, _).`", "`month(D, M) :- D is date(_, M, _).`", "`month(date(M), M).`"],
         "answer": 0, "why": "Match the structure directly in the head. The other heads call date/3 as if it were a predicate, misuse is, or use the wrong arity."},
        {"ask": "`tree(tree(nil, 3, nil), 5, nil)`: what is in its left subtree?",
         "options": ["A single node holding 3", "Nothing", "The single value 5 only", "Two nodes, 3 and 5"],
         "answer": 0, "why": "The first argument is tree(nil, 3, nil), one node with value 3."},
        {"ask": "What does `?- [a, b | T] = [a, b, c, d].` answer?",
         "options": ["T = [c, d]", "T = c", "T = [b, c, d]", "No"],
         "answer": 0, "why": "The first two elements match; T is the rest of the list.",
         "tau": {"program": "", "goal": "[a, b | T] = [a, b, c, d]", "vars": ["T"], "expect": "[[c,d]]"}},
        {"ask": "Select every goal that succeeds.",
         "options": ["`f(a, Y) = f(X, b)`", "`g(X) == g(X)`", "`h(1, 2) = h(1, 2, _)`", "`X = 2, X =:= 1 + 1`"],
         "answer": [0, 1, 3], "why": "`f(a, Y) = f(X, b)` matches with X = a, Y = b. `g(X) == g(X)` holds because the two terms are identical. h/2 and h/3 have different arity, so they never match. X = 2 and 2 equals 1 + 1 arithmetically."},
        {"ask": "What is `?- X = 2 + 3, Y is X * 2.`?",
         "options": ["X = 2+3, Y = 10", "X = 5, Y = 10", "An error", "X = 2+3, Y = 2+3*2"],
         "answer": 0, "why": "X holds the term 2+3. `is` evaluates X * 2, which is (2+3)*2 = 10. The term in X is not changed.",
         "tau": {"program": "", "goal": "X = 2 + 3, Y is X * 2", "vars": ["X", "Y"], "expect": "[[2+3,10]]"}},
    ],
    "exercises": [
        {"id": "t_later", "level": "warm-up", "title": "later/2 on dates",
         "prompt": "Dates are terms `date(Year, Month, Day)`. Define `later(D1, D2)`: D1 is a strictly later date than D2.",
         "kb": "", "stub": "later(date(Y1, M1, D1), date(Y2, M2, D2)) :- \n    fail.\n",
         "solution": "later(date(Y1, _, _), date(Y2, _, _)) :- Y1 > Y2.\nlater(date(Y, M1, _), date(Y, M2, _)) :- M1 > M2.\nlater(date(Y, M, D1), date(Y, M, D2)) :- D1 > D2.\n",
         "hints": ["Three cases: a later year; the same year and a later month; the same year and month and a later day.", "Use the same variable for the year in both dates to say \"same year\"."],
         "tests": [{"goal": "later(date(2026, 12, 14), date(2026, 3, 1))", "expect": True},
                   {"goal": "later(date(2025, 12, 31), date(2026, 1, 1))", "expect": False},
                   {"goal": "later(date(2026, 5, 9), date(2026, 5, 8))", "expect": True}],
         "hidden": [{"label": "a date is not later than itself", "goal": "later(date(2026, 5, 9), date(2026, 5, 9))", "expect": False},
                    {"label": "later year wins even with an earlier month", "goal": "later(date(2027, 1, 1), date(2026, 12, 31))", "expect": True},
                    {"label": "earlier day in the same month", "goal": "later(date(2026, 5, 1), date(2026, 5, 2))", "expect": False}]},
        {"id": "t_area", "level": "core", "title": "area/2 of shapes",
         "prompt": "Shapes are `circle(R)`, `rect(W, H)` and `square(S)`. Define `area(Shape, A)`. Use 3.14 for pi.",
         "kb": "", "stub": "area(circle(R), A) :- \n    fail.\n",
         "solution": "area(circle(R), A) :- A is 3.14 * R * R.\narea(rect(W, H), A) :- A is W * H.\narea(square(S), A) :- A is S * S.\n",
         "hints": ["One clause per shape, each matching the shape in the head.", "Use `is` to compute the area."],
         "tests": [{"goal": "area(rect(3, 4), A)", "vars": ["A"], "expect": "[12]", "approx": True},
                   {"goal": "area(circle(1), A)", "vars": ["A"], "expect": "[3.14]", "approx": True}],
         "hidden": [{"label": "square", "goal": "area(square(5), A)", "vars": ["A"], "expect": "[25]", "approx": True},
                    {"label": "circle of radius 2", "goal": "area(circle(2), A)", "vars": ["A"], "expect": "[12.56]", "approx": True},
                    {"label": "unknown shape fails", "goal": "area(triangle(1, 2), _)", "expect": False}]},
        {"id": "t_tree_sum", "level": "core", "title": "tree_sum/2",
         "prompt": "Binary trees are `nil` or `tree(Left, Value, Right)` with numbers as values. Define `tree_sum(T, S)`: S is the sum of all values in T.",
         "kb": "", "stub": "tree_sum(nil, 0).\ntree_sum(tree(L, V, R), S) :- \n    fail.\n",
         "solution": "tree_sum(nil, 0).\ntree_sum(tree(L, V, R), S) :- tree_sum(L, SL), tree_sum(R, SR), S is SL + V + SR.\n",
         "hints": ["Recurse on both subtrees.", "Add the two sums and V with `is`, after both recursive calls."],
         "tests": [{"goal": "tree_sum(nil, S)", "vars": ["S"], "expect": "[0]"},
                   {"goal": "tree_sum(tree(tree(nil, 2, nil), 5, tree(nil, 1, nil)), S)", "vars": ["S"], "expect": "[8]"}],
         "hidden": [{"label": "a deeper tree", "goal": "tree_sum(tree(tree(tree(nil, 4, nil), 2, nil), 5, tree(nil, 1, tree(nil, 3, nil))), S)", "vars": ["S"], "expect": "[15]"},
                    {"label": "negative values", "goal": "tree_sum(tree(nil, -3, tree(nil, 3, nil)), S)", "vars": ["S"], "expect": "[0]"}]},
        {"id": "t_tree_member", "level": "core", "title": "in_tree/2 for a search tree",
         "prompt": "In a binary **search** tree every value in Left is smaller than Value and every value in Right is larger. Define `in_tree(X, T)` so that it only searches the one subtree where X could be.",
         "kb": "", "stub": "in_tree(X, tree(_, X, _)).\n",
         "solution": "in_tree(X, tree(_, X, _)).\nin_tree(X, tree(L, V, _)) :- X < V, in_tree(X, L).\nin_tree(X, tree(_, V, R)) :- X > V, in_tree(X, R).\n",
         "hints": ["If X < V, look only in the left subtree; if X > V, only in the right one.", "nil contains nothing, so no clause is needed for it."],
         "tests": [{"goal": "in_tree(3, tree(tree(nil, 3, nil), 5, tree(nil, 8, nil)))", "expect": True},
                   {"goal": "in_tree(4, tree(tree(nil, 3, nil), 5, tree(nil, 8, nil)))", "expect": False}],
         "hidden": [{"label": "deep right branch", "goal": "in_tree(9, tree(nil, 1, tree(nil, 4, tree(nil, 9, nil))))", "expect": True},
                    {"label": "uses the ordering (a misplaced value is not found)", "goal": "in_tree(2, tree(nil, 5, tree(nil, 2, nil)))", "expect": False}]},
        {"id": "t_insert", "level": "challenge", "title": "insert/3 into a search tree",
         "prompt": "Define `insert(X, T, T2)`: T2 is the search tree T with X added as a new leaf in the right place. If X is already in T, then T2 is T.",
         "kb": "", "stub": "insert(X, nil, tree(nil, X, nil)).\n",
         "solution": "insert(X, nil, tree(nil, X, nil)).\ninsert(X, tree(L, X, R), tree(L, X, R)).\ninsert(X, tree(L, V, R), tree(L2, V, R)) :- X < V, insert(X, L, L2).\ninsert(X, tree(L, V, R), tree(L, V, R2)) :- X > V, insert(X, R, R2).\n",
         "hints": ["Build the result term in the head: only one subtree changes.", "Four cases: empty tree, X found, go left, go right."],
         "tests": [{"goal": "insert(4, tree(nil, 5, nil), T)", "vars": ["T"], "expect": "[tree(tree(nil,4,nil),5,nil)]"},
                   {"goal": "insert(7, tree(tree(nil, 2, nil), 5, nil), T)", "vars": ["T"], "expect": "[tree(tree(nil,2,nil),5,tree(nil,7,nil))]"}],
         "hidden": [{"label": "existing value leaves the tree unchanged", "goal": "insert(2, tree(tree(nil, 2, nil), 5, nil), T)", "vars": ["T"], "expect": "[tree(tree(nil,2,nil),5,nil)]"},
                    {"label": "into an empty tree", "goal": "insert(1, nil, T)", "vars": ["T"], "expect": "[tree(nil,1,nil)]"},
                    {"label": "two levels down", "goal": "insert(3, tree(tree(nil, 2, nil), 5, nil), T)", "vars": ["T"], "expect": "[tree(tree(nil,2,tree(nil,3,nil)),5,nil)]"}]},
    ],
}

# ====================================================================== topic 4: recursion and lists

RECURSION = {
    "id": "recursion", "group": "prolog", "nav": "Recursion and lists", "weight": 15,
    "title": "Recursion and lists",
    "blurb": "[H|T] matching, base case plus recursive case, accumulators, building output lists.",
    "summary": "Every list predicate is a base case for [] (or a one-element list) and a recursive case for [H|T]. Write those two clauses with care, keep arithmetic after the recursive call, and most list questions are routine.",
    "notes": r"""
## List notation
`[a, b, c]` is a list. `[H|T]` matches any non-empty list: H is the first element, T the list of the rest. `[]` is the empty list.

| Goal | Result |
|---|---|
| `[H|T] = [a, b, c]` | H = a, T = [b, c] |
| `[H|T] = [a]` | H = a, T = [] |
| `[H|T] = []` | fails |
| `[X, Y|T] = [1, 2, 3, 4]` | X = 1, Y = 2, T = [3, 4] |
| `[X] = [a, b]` | fails |

## The recursion pattern
1. **Base case**: what is true for `[]` (or the smallest case)?
2. **Recursive case**: assuming the predicate is true for T, what is true for `[H|T]`?

```
count([], 0).
count([_|T], N) :- count(T, N1), N is N1 + 1.
```

!! Put `N is N1 + 1` **after** the recursive call. Before it, N1 has no value yet and you get an instantiation error.

## The classic predicates (write them yourself in the exam)
```
member(X, [X|_]).
member(X, [_|T]) :- member(X, T).

append([], L, L).
append([H|T], L, [H|R]) :- append(T, L, R).
```
`append` works in every direction: `append(X, Y, [a, b])` splits a list in all possible ways. The NLU parser uses exactly that to split words into a PP and the rest.

## Accumulators: reverse with rev/3
The course's reverse uses a helper with an extra argument that collects the answer as you go:
```
reverse(L1, L2) :- rev(L1, [], L2).
rev([], L, L).
rev([X|L1], L2, L3) :- rev(L1, [X|L2], L3).
```
The accumulator works like a stack: each element is pushed on its front, so the first element ends up last. The planner uses reverse to print a plan in the order it is carried out.

## Building an output list
To compute a new list, describe its head in the head of the clause:
```
double([], []).
double([X|T], [Y|T2]) :- Y is 2 * X, double(T, T2).
```
To drop some elements, use two recursive clauses, one keeping H and one skipping it, with tests that do not overlap (for example `X > 0` and `X =< 0`).

TRACE: len

## max_length/2 from the planner
`max_length(L, N)` bounds the length of L. With the course's definition the base case needs N > 0, so L can have at most N − 1 elements. Called with L unbound it generates lists of length 0, 1, 2 and so on, which is how the planner bounds the length of a plan:
```
max_length([], N) :- N > 0.
max_length([_|L], M) :- M > 0, N is M - 1, max_length(L, N).
```

TIP: Test a list predicate on `[]`, on a one-element list and on a list with repeats before you trust it. Most wrong answers on the exam fail one of those three.
""",
    "quizzes": [
        {"ask": "What does `?- [H|T] = [[a, b], c].` give?",
         "options": ["H = [a, b], T = [c]", "H = a, T = [[b], c]", "H = [a, b], T = c only", "No"],
         "answer": 0, "why": "The first element is the list [a, b]; the tail is always a list, here [c].",
         "tau": {"program": "", "goal": "[H|T] = [[a, b], c]", "vars": ["H", "T"], "expect": "[[[a,b],[c]]]"}},
        {"ask": "How many answers does `?- append(X, Y, [a, b, c]).` have?",
         "options": ["4", "3", "6", "8"],
         "answer": 0, "why": "X can be [], [a], [a, b] or [a, b, c], with Y the rest each time.",
         "tau": {"program": "app([], L, L).\napp([H|T], L, [H|R]) :- app(T, L, R).", "goal": "findall(X, app(X, _, [a, b, c]), L), length(L, N)", "vars": ["N"], "expect": "[4]"}},
        {"ask": "With the course's `rev/3`, what is the accumulator after two steps of `rev([a, b, c], [], R)`?",
         "options": ["[b, a]", "[a, b]", "[c]", "[]"],
         "answer": 0, "why": "Step 1 pushes a: [a]. Step 2 pushes b on the front: [b, a]."},
        {"ask": "What goes wrong with `count([_|T], N) :- N is N1 + 1, count(T, N1).`?",
         "options": ["Instantiation error: N1 is unbound when `is` runs", "It counts one too many, because N is computed before the call", "It loops forever", "Nothing: the order of goals in a body does not matter"],
         "answer": 0, "why": "`is` needs N1's value, which the recursive call has not produced yet."},
        {"ask": "Which is a correct `last(L, X)` (X is the last element of L)?",
         "options": ["`last([X], X).` and `last([_|T], X) :- last(T, X).`", "`last([], X).` and `last([_|T], X) :- last(T, X).`", "`last([X|_], X).`", "`last(L, X) :- append(_, X, L), not L = [].`"],
         "answer": 0, "why": "The base case is the one-element list. A base case for [] accepts anything, `last([X|_], X)` finds the first element, and the append version needs `[X]`, not X."},
        {"ask": "`member(X, [a, b, a])`: how many answers?",
         "options": ["3: a, b, a", "2: a, b", "1: a", "Infinitely many"],
         "answer": 0, "why": "member succeeds once for every position, so a appears twice.",
         "tau": {"program": "mem(X, [X|_]).\nmem(X, [_|T]) :- mem(X, T).", "goal": "mem(X, [a, b, a])", "vars": ["X"], "expect": "[a,b,a]"}},
        {"ask": "What does `?- max_length(L, 2).` give, with the course's definition?",
         "options": ["L = [] ; L = [_] ; then no", "L = [] ; L = [_] ; L = [_, _] ; then no", "Infinitely many lists, longer and longer", "L = [_, _] only, the one list of length 2"],
         "answer": 0, "why": "Lists of length 0 and 1, in that order. The base case needs N > 0, so `max_length(L, N)` allows fewer than N elements. That is why `max_length(L, 5)` bounds a plan to at most 4 actions.",
         "tau": {"program": "max_length([], N) :- N > 0.\nmax_length([_|L], M) :- M > 0, N is M - 1, max_length(L, N).", "goal": "max_length(L, 2), length(L, K)", "vars": ["K"], "expect": "[0,1]"}},
        {"ask": "Why does `rev/3` need an extra argument at all?",
         "options": ["To collect the reversed prefix as it goes, so each step is a constant amount of work", "Because a Prolog predicate that builds a list needs at least three arguments", "To count the elements as it goes, so the result has the same length", "To avoid using []"],
         "answer": 0, "why": "The accumulator holds the elements seen so far, in reverse. When the input is empty, the accumulator is the answer."},
        {"ask": "Select every goal that succeeds.",
         "options": ["`[a|[b, c]] = [a, b, c]`", "`[a, b|[]] = [a, b]`", "`[X, X] = [1, 2]`", "`[_|T] = [a], T = []`"],
         "answer": [0, 1, 3], "why": "`[a|[b, c]]` and `[a, b|[]]` are just other ways to write the same lists. `[X, X] = [1, 2]` needs X to be both 1 and 2. The tail of a one-element list is []."},
        {"ask": "What does this return for `?- f([1, -2, 3], L).`? `f([], []).`, `f([X|T], [X|R]) :- X > 0, f(T, R).`, `f([X|T], R) :- X =< 0, f(T, R).`",
         "options": ["L = [1, 3]", "L = [-2]", "L = [1, -2, 3]", "No"],
         "answer": 0, "why": "It keeps the positive numbers and skips the others.",
         "tau": {"program": "f([], []).\nf([X|T], [X|R]) :- X > 0, f(T, R).\nf([X|T], R) :- X =< 0, f(T, R).", "goal": "f([1, -2, 3], L)", "vars": ["L"], "expect": "[[1,3]]"}},
        {"ask": "A recursive list predicate answers correctly, then on `;` loops forever. What is the most likely cause?",
         "options": ["A recursive clause that can still match after the base case, for example one with no test or no shrinking list", "A missing period at the end of the base case, so the clauses run together", "Using _ in the head", "Using is instead of = in the base case, which makes backtracking restart the list"],
         "answer": 0, "why": "On backtracking Prolog tries the other clauses. If one of them can call itself again without the list getting shorter, it never ends."},
    ],
    "exercises": [
        {"id": "r_sum", "level": "warm-up", "title": "sum/2",
         "prompt": "Define `sum(L, S)`: S is the sum of the numbers in list L. The sum of the empty list is 0.",
         "kb": "", "stub": "sum([], 0).\n",
         "solution": "sum([], 0).\nsum([H|T], S) :- sum(T, S1), S is S1 + H.\n",
         "hints": ["Recurse on T, then add H.", "`is` goes after the recursive call."],
         "tests": [{"goal": "sum([1, 2, 3], S)", "vars": ["S"], "expect": "[6]"}, {"goal": "sum([], S)", "vars": ["S"], "expect": "[0]"}],
         "hidden": [{"label": "negative numbers", "goal": "sum([5, -7, 2], S)", "vars": ["S"], "expect": "[0]"},
                    {"label": "only one answer", "goal": "findall(S, sum([4, 4], S), L)", "vars": ["L"], "expect": "[[8]]"}]},
        {"id": "r_count_occ", "level": "core", "title": "occurrences/3",
         "prompt": "Define `occurrences(X, L, N)`: N is the number of times X appears in L. It must give exactly one answer.",
         "kb": "", "stub": "occurrences(_, [], 0).\n",
         "solution": "occurrences(_, [], 0).\noccurrences(X, [X|T], N) :- occurrences(X, T, N1), N is N1 + 1.\noccurrences(X, [Y|T], N) :- not X = Y, occurrences(X, T, N).\n",
         "hints": ["Two recursive cases: the head is X, or it is not.", "Use `not X = Y` in the second case so that the cases do not overlap (otherwise `;` gives wrong counts)."],
         "tests": [{"goal": "occurrences(a, [a, b, a, c], N)", "vars": ["N"], "expect": "[2]"}, {"goal": "occurrences(z, [a, b], N)", "vars": ["N"], "expect": "[0]"}],
         "hidden": [{"label": "exactly one answer on backtracking", "goal": "occurrences(b, [b, b, a], N)", "vars": ["N"], "expect": "[2]", "ordered": True},
                    {"label": "empty list", "goal": "occurrences(a, [], N)", "vars": ["N"], "expect": "[0]", "ordered": True}],
         "wrong": ["occurrences(_, [], 0).\noccurrences(X, [X|T], N) :- occurrences(X, T, N1), N is N1 + 1.\noccurrences(X, [_|T], N) :- occurrences(X, T, N).\n"]},
        {"id": "r_reverse", "level": "core", "title": "my_reverse/2 with an accumulator",
         "prompt": "Define `my_reverse(L, R)` using a helper `rev/3` with an accumulator, as in the planning lectures. Do not use append.",
         "kb": "", "stub": "my_reverse(L, R) :- rev(L, [], R).\n",
         "solution": "my_reverse(L, R) :- rev(L, [], R).\nrev([], A, A).\nrev([X|T], A, R) :- rev(T, [X|A], R).\n",
         "hints": ["Base case: when the input is empty, the accumulator is the answer.", "Recursive case: push X on the front of the accumulator."],
         "tests": [{"goal": "my_reverse([a, b, c], R)", "vars": ["R"], "expect": "[[c,b,a]]"}, {"goal": "my_reverse([], R)", "vars": ["R"], "expect": "[[]]"}],
         "hidden": [{"label": "nested lists stay whole", "goal": "my_reverse([[1, 2], 3], R)", "vars": ["R"], "expect": "[[3,[1,2]]]"},
                    {"label": "checks a given answer", "goal": "my_reverse([x, y], [y, x])", "expect": True}]},
        {"id": "r_remove_all", "level": "core", "title": "remove_all/3",
         "prompt": "Define `remove_all(X, L, R)`: R is L with every occurrence of X removed. Exactly one answer.",
         "kb": "", "stub": "remove_all(_, [], []).\n",
         "solution": "remove_all(_, [], []).\nremove_all(X, [X|T], R) :- remove_all(X, T, R).\nremove_all(X, [Y|T], [Y|R]) :- not X = Y, remove_all(X, T, R).\n",
         "hints": ["If the head is X, skip it. Otherwise keep it in the output.", "Guard the keeping clause with `not X = Y`."],
         "tests": [{"goal": "remove_all(a, [a, b, a, c], R)", "vars": ["R"], "expect": "[[b,c]]"}],
         "hidden": [{"label": "one answer only", "goal": "remove_all(b, [b, a, b], R)", "vars": ["R"], "expect": "[[a]]", "ordered": True},
                    {"label": "nothing to remove", "goal": "remove_all(z, [a, b], R)", "vars": ["R"], "expect": "[[a,b]]", "ordered": True}]},
        {"id": "r_max", "level": "core", "title": "max_list/2",
         "prompt": "Define `max_of(L, M)`: M is the largest number in the non-empty list L. Exactly one answer.",
         "kb": "", "stub": "max_of([X], X).\n",
         "solution": "max_of([X], X).\nmax_of([H|T], M) :- T = [_|_], max_of(T, M1), bigger(H, M1, M).\nbigger(A, B, A) :- A >= B.\nbigger(A, B, B) :- A < B.\n",
         "hints": ["Base case: a one-element list. The recursive case needs a non-empty tail, or the two clauses overlap.", "A helper that picks the larger of two numbers keeps it tidy."],
         "tests": [{"goal": "max_of([3, 9, 2], M)", "vars": ["M"], "expect": "[9]"}, {"goal": "max_of([5], M)", "vars": ["M"], "expect": "[5]"}],
         "hidden": [{"label": "one answer, maximum first", "goal": "max_of([9, 1, 9], M)", "vars": ["M"], "expect": "[9]", "ordered": True},
                    {"label": "negative numbers", "goal": "max_of([-4, -2, -8], M)", "vars": ["M"], "expect": "[-2]", "ordered": True},
                    {"label": "empty list fails", "goal": "max_of([], _)", "expect": False}]},
        {"id": "r_pairs", "level": "challenge", "title": "zip_pairs/3",
         "prompt": "Define `zip_pairs(L1, L2, P)`: P pairs up the elements of two lists of the same length as terms `X-Y`. For example `zip_pairs([a, b], [1, 2], P)` gives `P = [a-1, b-2]`. Lists of different lengths fail.",
         "kb": "", "stub": "zip_pairs([], [], []).\n",
         "solution": "zip_pairs([], [], []).\nzip_pairs([X|T1], [Y|T2], [X-Y|P]) :- zip_pairs(T1, T2, P).\n",
         "hints": ["Build the output's head in the clause head: `[X-Y|P]`."],
         "tests": [{"goal": "zip_pairs([a, b], [1, 2], P)", "vars": ["P"], "expect": "[[a-1,b-2]]"}],
         "hidden": [{"label": "different lengths fail", "goal": "zip_pairs([a], [1, 2], _)", "expect": False},
                    {"label": "works backwards to split pairs", "goal": "zip_pairs(A, B, [x-1, y-2])", "vars": ["A", "B"], "expect": "[[[x,y],[1,2]]]"}]},
    ],
}

# ====================================================================== topic 5: CSPs

DIGITS = "dig(0). dig(1). dig(2). dig(3). dig(4). dig(5). dig(6). dig(7). dig(8). dig(9)."

CSP = {
    "id": "csp", "group": "prolog", "nav": "Constraint problems", "weight": 15,
    "title": "Constraint satisfaction problems",
    "blurb": "Variables, domains, constraints; generate and test versus interleaving; puzzles with hidden variables.",
    "summary": "A CSP answer is one solve(List) rule: generate each variable from its domain and test the constraints. Full marks need the right variables, every constraint (including the unstated ones), and tests placed as early as possible.",
    "notes": r"""
## What a CSP is
A **constraint satisfaction problem** has variables, a domain of possible values for each variable, and constraints that say which combinations are allowed. A solution gives every variable a value from its domain so that every constraint holds.

## Generate and test in Prolog
Write the domain as facts, then one rule that generates every variable and then tests the constraints:
```
colour(red). colour(green). colour(blue).
solve([A, B, C]) :-
    colour(A), colour(B), colour(C),
    not A = B, not B = C, not A = C.
```
Back-chaining does the search: when a test fails, Prolog backtracks into the most recent generator and tries its next value.

## Interleaving: test as early as you can
Pure generate and test makes every combination first: with 6 digit variables that is up to a million combinations. **Interleave** instead: put each test right after the last variable it mentions has been generated. A failing test then throws away a whole subtree of combinations at once.
```
solve([A, B, C]) :-
    colour(A), colour(B), not A = B,
    colour(C), not B = C, not A = C.
```
The answers are the same; only the amount of search changes.

!! A test placed before its variables are generated is wrong, not just slow: `not A = B` with B unbound fails, and comparisons raise errors.

## Which variable first?
Generate first the variables that take part in the most constraints (in a map, the region with the most neighbours), so that tests can run early. Draw the constraint graph: variables as nodes, an edge for each constraint between two variables.

## Cryptarithmetic with carries
Work column by column from the right, computing a digit and a carry:
```
solve([S, E, N, D, M, O, R, Y]) :-
    dig(D), dig(E), Y is (D + E) mod 10, C1 is (D + E) // 10, ...
```
Computing a digit with `is` (instead of generating it and testing) cuts the search further. Leading digits must not be 0, and all letters need different digits: add those constraints even though the puzzle may not state them.

## all_diff
```
all_diff([]).
all_diff([N|L]) :- not member(N, L), all_diff(L).
```
If you use member, write it too, unless the question says it is given.

## Puzzles with hidden variables
Logic puzzles ("the dog owner likes AI") need a variable for each attribute of each person: `PA, PR, PL` for the pets of amy, raj and lin, and `CA, CR, CL` for their courses. Each attribute group is all different. A sentence like "the dog owner likes AI" links two groups: whoever has the dog, that same person's course is ai. Write one helper per such sentence, or spell out the cases.

TIP: Comment every constraint in your solve rule with the sentence of the puzzle it comes from, and write a comment for the implicit ones ("all digits different", "leading digits nonzero"). The marking scheme checks that each constraint is present.
""",
    "quizzes": [
        {"ask": "Which statement about interleaving generate and test is true?",
         "options": ["It finds the same solutions as pure generate and test, usually with far less search", "It can find solutions that pure generate and test misses, because it prunes early", "It changes the order of the domain facts so that the most likely values are tried first", "It only works for map colouring"],
         "answer": 0, "why": "Moving a test earlier never changes which complete assignments pass; it only prunes failing partial assignments sooner."},
        {"ask": "`solve([A, B]) :- dig(A), A > B, dig(B).` What happens?",
         "options": ["An instantiation error: B has no value when A > B runs", "It finds every pair of digits with A > B, only more slowly than usual", "It fails silently, since B matches nothing yet", "It finds pairs with A < B"],
         "answer": 0, "why": "A test may only run after all of its variables are generated.",
         "tau": {"program": DIGITS + "\nsolve([A, B]) :- dig(A), A > B, dig(B).", "goal": "catch(solve(_), error(instantiation_error, _), true)", "vars": [], "expect": "[true]"}},
        {"ask": "Map with regions north, east, south, west around a centre that touches all four (each outer region touches its two neighbours). With 3 colours, which region is best to generate first?",
         "options": ["centre, because it is in the most constraints", "north, because it comes first in the alphabet", "Any order is equally fast", "The last region, so tests happen at the end"],
         "answer": 0, "why": "The most constrained variable first lets every later test check against it immediately."},
        {"ask": "How many complete combinations does pure generate and test try for 5 variables with domain size 3, in the worst case?",
         "options": ["243", "15", "125", "60"],
         "answer": 0, "why": "3 to the power 5 is 243."},
        {"ask": "In SEND + MORE = MONEY, why may M be computed as the final carry instead of generated?",
         "options": ["The sum of two 4-digit numbers is less than 20000, so M can only be 1: computing it avoids trying 10 values", "Because M is a vowel", "Because M appears twice in the puzzle, so its value is fixed by the first occurrence", "It cannot: every letter must be generated from dig/1 first, or Prolog may report wrong solutions"],
         "answer": 0, "why": "When the value is determined by others (a carry), computing it with `is` replaces a generator and its test."},
        {"ask": "Which all_diff definition is correct?",
         "options": ["`all_diff([]).` and `all_diff([N|L]) :- not member(N, L), all_diff(L).`", "`all_diff([N|L]) :- not member(N, L).`", "`all_diff([]).` and `all_diff([N|L]) :- member(N, L), not all_diff(L).`", "`all_diff([N|L]) :- not member(N, L).` and `all_diff([_]).`"],
         "answer": 0, "why": "Without the recursive call only the first element is checked; using member without not requires repeats; and every correct version needs the base case for []."},
        {"ask": "`colour(A), colour(B), colour(C), not A = B, not B = C` with 3 colours. Where should `not A = B` go for the best interleaving?",
         "options": ["Right after colour(B)", "Right after colour(A)", "At the end, where it is", "Before colour(A)"],
         "answer": 0, "why": "As soon as both colours have values. Any earlier and the second variable would still be unbound."},
        {"ask": "A puzzle says \"the person who owns the dog likes AI\". With pets PA, PR, PL and courses CA, CR, CL for three people, which constraint captures it?",
         "options": ["If PA = dog then CA = ai, and the same for R and L", "PA = dog and CA = ai, since amy is the first person listed", "PA = dog or PR = dog or PL = dog, and CA = ai", "CA = ai"],
         "answer": 0, "why": "The sentence links the two attributes of whoever owns the dog, without saying who that is."},
        {"ask": "Select every constraint that is usually **implicit** (not stated) in a cryptarithmetic puzzle.",
         "options": ["Different letters stand for different digits", "Leading letters are not 0", "The column sums with carries must hold", "Each letter is a digit from 0 to 9"],
         "answer": [0, 1, 3], "why": "The column sums are the puzzle itself. The other three are the unstated rules of the game, and the marking scheme looks for them."},
        {"ask": "Why does `not member(N, L)` in all_diff need L to be fully generated?",
         "options": ["Unbound elements match anything, so member would succeed and the not would fail", "member cannot handle numbers", "Because not only works on lists whose elements are all numbers", "It does not: member skips unbound elements, so the test works fine at any point"],
         "answer": 0, "why": "An unbound variable in L matches N, so N looks like a repeat. Call all_diff after the variables have values."},
        {"ask": "In a scheduling CSP each exam is assigned a pair `slot(Day, Time)`. What does that representation buy you?",
         "options": ["One variable per exam, and \"not at the same time\" becomes `not E1 = E2` on the pairs", "Faster arithmetic", "It removes the need for constraints, since each pair of values can only be used once", "It allows two exams in one slot without any extra not = tests"],
         "answer": 0, "why": "Aggregating two domains into a pair keeps one variable per exam, and comparing pairs compares both parts at once."},
    ],
    "exercises": [
        {"id": "c_all_diff", "level": "warm-up", "title": "all_diff/1",
         "prompt": "Define `all_diff(L)`: no element of L appears twice. Write your own membership helper `mem/2` too (do not rely on the library).",
         "kb": "", "stub": "all_diff([]).\n",
         "solution": "mem(X, [X|_]).\nmem(X, [_|T]) :- mem(X, T).\nall_diff([]).\nall_diff([N|L]) :- not mem(N, L), all_diff(L).\n",
         "hints": ["The head must not appear in the tail, and the tail must itself be all different."],
         "tests": [{"goal": "all_diff([1, 2, 3])", "expect": True}, {"goal": "all_diff([1, 2, 1])", "expect": False}],
         "hidden": [{"label": "empty list", "goal": "all_diff([])", "expect": True},
                    {"label": "a repeat at the end", "goal": "all_diff([a, b, c, d, c])", "expect": False},
                    {"label": "mem/2 works", "goal": "mem(b, [a, b])", "expect": True}]},
        {"id": "c_map", "level": "core", "title": "Colour the map",
         "prompt": "Five regions: centre touches north, east, south and west; around the edge, north touches east, east touches south, south touches west and west touches north. Write `solve([C, N, E, S, W])` that colours them with red, green and blue so that touching regions differ. Interleave the tests.",
         "kb": "colour(red).\ncolour(green).\ncolour(blue).",
         "stub": "solve([C, N, E, S, W]) :- \n    colour(C), colour(N), colour(E), colour(S), colour(W).\n",
         "solution": "solve([C, N, E, S, W]) :-\n    colour(C),\n    colour(N), not N = C,\n    colour(E), not E = C, not E = N,\n    colour(S), not S = C, not S = E,\n    colour(W), not W = C, not W = S, not W = N.\n",
         "hints": ["8 touching pairs: 4 with the centre, 4 around the edge.", "Generate C first: it is in the most constraints."],
         "tests": [{"goal": "findall(L, solve(L), All), length(All, K)", "vars": ["K"], "expect": "[6]"},
                   {"goal": "solve([red, green, blue, green, blue])", "expect": True}],
         "hidden": [{"label": "no solution gives north and east the same colour", "goal": "solve([_, N, E, _, _]), N = E", "expect": False},
                    {"label": "no solution reuses the centre colour", "goal": "solve([C, N, E, S, W]), (C = N ; C = E ; C = S ; C = W)", "expect": False},
                    {"label": "west and north differ", "goal": "solve([_, N, _, _, W]), N = W", "expect": False}]},
        {"id": "c_crypt", "level": "challenge", "title": "SEE + SEA = PLAY",
         "prompt": "Solve the cryptarithm SEE + SEA = PLAY with `solve([S, E, A, P, L, Y])`: different letters are different digits and leading digits are not 0. `dig/1` is given. Your program must be efficient: a test caps the number of inference steps, so plain generate and test of all six letters runs out. Write any helpers you use.",
         "kb": DIGITS,
         "stub": "solve([S, E, A, P, L, Y]) :-\n    dig(S), dig(E), dig(A), dig(P), dig(L), dig(Y),\n    S > 0, P > 0,\n    1000 * P + 100 * L + 10 * A + Y =:= 100 * S + 10 * E + E + 100 * S + 10 * E + A,\n    all_diff([S, E, A, P, L, Y]).\nall_diff([]).\nall_diff([N|L]) :- not member(N, L), all_diff(L).\n",
         "solution": "solve([S, E, A, P, L, Y]) :-\n    dig(E), dig(A), not A = E,\n    Y is (E + A) mod 10, C1 is (E + A) // 10,          % units column\n    A =:= (E + E + C1) mod 10, C2 is (E + E + C1) // 10, % tens column\n    dig(S), S > 0,\n    L is (S + S + C2) mod 10, P is (S + S + C2) // 10,  % hundreds column\n    P > 0,                                                % leading digit of PLAY\n    all_diff([S, E, A, P, L, Y]).\nall_diff([]).\nall_diff([N|L]) :- not member(N, L), all_diff(L).\n",
         "hints": ["Columns from the right: E + A gives Y and carry C1; E + E + C1 gives A and carry C2; S + S + C2 gives L and the carry P.", "Compute Y, L and P with `is` instead of generating them. Check the tens column as soon as E and A are known."],
         "explain": "Only E, A and S are generated. Y, L and P are computed from the columns, and the tens column is tested immediately, so very little is tried.",
         "tests": [{"goal": "findall(X, solve(X), All), length(All, K)", "vars": ["K"], "expect": "[13]", "limit": 250000},
                   {"goal": "solve([7, 6, 2, 1, 5, 8])", "expect": True, "limit": 250000}],
         "hidden": [{"label": "every solution adds up", "goal": "solve([S, E, A, P, L, Y]), 1000 * P + 100 * L + 10 * A + Y =\\= 200 * S + 20 * E + E + A", "expect": False, "limit": 250000},
                    {"label": "no solution repeats a digit", "goal": "solve(X), sort(X, U), length(U, K), K < 6", "expect": False, "limit": 250000},
                    {"label": "no leading zeros", "goal": "solve([S, _, _, P, _, _]), (S = 0 ; P = 0)", "expect": False, "limit": 250000}]},
        {"id": "c_pets", "level": "challenge", "title": "Pets and courses",
         "prompt": "amy, raj and lin each own a different pet (cat, dog, fish) and each has a different favourite course (ai, db, os). Facts: (1) raj does not own the cat. (2) The dog owner's favourite is ai. (3) amy's favourite is os. (4) lin does not own the fish. (5) The cat owner's favourite is not db. Write `solve([PA, PR, PL, CA, CR, CL])` (pets then courses of amy, raj, lin). Write any helpers you use.",
         "kb": "pet(cat).\npet(dog).\npet(fish).\ncourse(ai).\ncourse(db).\ncourse(os).",
         "stub": "solve([PA, PR, PL, CA, CR, CL]) :- \n    fail.\n",
         "solution": "solve([PA, PR, PL, CA, CR, CL]) :-\n    course(CA), CA = os,                               % (3)\n    course(CR), course(CL), diff3(CA, CR, CL),\n    pet(PA), pet(PR), not PR = cat,                    % (1)\n    pet(PL), not PL = fish,                            % (4)\n    diff3(PA, PR, PL),\n    rule(PA, CA, dog, ai), rule(PR, CR, dog, ai), rule(PL, CL, dog, ai),   % (2)\n    not (PA = cat, CA = db), not (PR = cat, CR = db), not (PL = cat, CL = db). % (5)\ndiff3(X, Y, Z) :- not X = Y, not X = Z, not Y = Z.\n% rule(P, C, Pet, Course): if P is Pet then C is Course\nrule(P, C, Pet, Course) :- not (P = Pet, not C = Course).\n",
         "hints": ["Pets all different and courses all different are implicit constraints.", "\"The dog owner's favourite is ai\": for each person, if their pet is dog then their course is ai. `not (P = dog, not C = ai)` says exactly that."],
         "tests": [{"goal": "solve(X)", "vars": ["X"], "expect": "[[cat,fish,dog,os,db,ai]]"}],
         "hidden": [{"label": "exactly one solution", "goal": "findall(X, solve(X), L), length(L, K)", "vars": ["K"], "expect": "[1]"},
                    {"label": "checks a wrong assignment", "goal": "solve([dog, fish, cat, os, db, ai])", "expect": False}]},
    ],
}

# ====================================================================== topic 6: natural language

ZOO_WORLD = """% the world
animal(leo). animal(mia). animal(oz). animal(pip).
species(leo, lion). species(mia, lion).
species(oz, bear). species(pip, parrot).
size(leo, big). size(mia, small). size(oz, big). size(pip, small).
colour(leo, gold). colour(mia, gold). colour(oz, brown). colour(pip, green).
keeper(sam). keeper(tia).
pen(pen1). pen(pen2). cage(cage1).
size(pen1, big). size(pen2, small). size(cage1, small).
in(leo, pen1). in(mia, pen1). in(oz, pen2). in(pip, cage1).
near(pen1, pen2).
feeds(sam, leo). feeds(sam, mia). feeds(tia, oz). feeds(tia, pip)."""

ZOO_NAMES = """article(a). article(the).
proper_noun(sam). proper_noun(tia). proper_noun(leo). proper_noun(mia).
proper_noun(oz). proper_noun(pip). proper_noun(pen1). proper_noun(pen2). proper_noun(cage1)."""

ZOO_LEXICON = """common_noun(animal, X) :- animal(X).
common_noun(lion, X) :- species(X, lion).
common_noun(bear, X) :- species(X, bear).
common_noun(parrot, X) :- species(X, parrot).
common_noun(keeper, X) :- keeper(X).
common_noun(pen, X) :- pen(X).
common_noun(cage, X) :- cage(X).
adjective(big, X) :- size(X, big).
adjective(small, X) :- size(X, small).
adjective(gold, X) :- colour(X, gold).
adjective(brown, X) :- colour(X, brown).
adjective(green, X) :- colour(X, green).
preposition(in, X, Y) :- in(X, Y).
preposition(near, X, Y) :- near(X, Y).
preposition(near, X, Y) :- near(Y, X).
preposition(with, X, Y) :- feeds(X, Y)."""

ZOO_PARSER = """who(Words, Ref) :- np(Words, Ref).
np([Name], Name) :- proper_noun(Name).
np([Art|Rest], Who) :- article(Art), np2(Rest, Who).
np2([Adj|Rest], Who) :- adjective(Adj, Who), np2(Rest, Who).
np2([Noun|Rest], Who) :- common_noun(Noun, Who), mods(Rest, Who).
mods([], _).
mods(Words, Who) :- append(Start, End, Words), pp(Start, Who), mods(End, Who).
pp([Prep|Rest], Who) :- preposition(Prep, Who, Who2), np(Rest, Who2)."""

ZOO_ALL = "\n".join([ZOO_WORLD, ZOO_NAMES, ZOO_LEXICON, ZOO_PARSER])

NLU = {
    "id": "nlu", "group": "lang", "nav": "Natural language", "weight": 20,
    "title": "Natural language understanding",
    "blurb": "The grammar, parse trees with rule numbers, the lexicon, and the np/np2/mods/pp parser.",
    "summary": "Two kinds of questions: draw parse trees for a sentence using the numbered grammar, and write or trace the Prolog that finds the referent of a noun phrase. Both reward care with the exact rules.",
    "notes": r"""
## The grammar
The course's grammar for simple sentences (the exam gives it to you, numbered):

| # | Rule |
|---|---|
| 1 | S → NP VP |
| 2 | VP → copula_verb Mods |
| 3 | VP → transitive_verb NP Mods |
| 4 | VP → intransitive_verb Mods |
| 5 | NP → proper_noun |
| 6 | NP → article NP2 |
| 7 | NP2 → adjective NP2 |
| 8 | NP2 → common_noun Mods |
| 9 | Mods → (nothing) |
| 10 | Mods → PP Mods |
| 11 | PP → preposition NP |

## Drawing a parse tree
- The root is S. Each inner node is a category; under it go the categories of the rule you used, and you write that rule's number next to the node.
- The leaves are the words of the sentence, in order. An empty Mods (rule 9) has no word under it.
- No ✗, no backtracking, no failed attempts: a parse tree shows only the final successful structure. That is the big difference from an evaluation tree.

PARSE: simple

## Ambiguity
A PP can attach to more than one place: to the noun before it (rule 8's Mods) or to the verb phrase (rule 2, 3 or 4's Mods), and in a chain of PPs to an earlier or a later noun. Each attachment is a different parse tree. When a question asks for two parse trees, look for a PP that can move.

PARSE: scope

PARSE: mods2

## The lexicon: words carry constraints
Each word in the lexicon says what it requires of the referent:
```
common_noun(lion, X) :- species(X, lion).
adjective(big, X) :- size(X, big).
preposition(in, X, Y) :- in(X, Y).
```
Parsing "the big lion in pen1" ends up asking the world `size(X, big), species(X, lion), in(X, pen1)`: the noun phrase becomes a query.

## The parser
```
who(Words, Ref) :- np(Words, Ref).
np([Name], Name) :- proper_noun(Name).
np([Art|Rest], Who) :- article(Art), np2(Rest, Who).
np2([Adj|Rest], Who) :- adjective(Adj, Who), np2(Rest, Who).
np2([Noun|Rest], Who) :- common_noun(Noun, Who), mods(Rest, Who).
mods([], _).
mods(Words, Who) :- append(Start, End, Words), pp(Start, Who), mods(End, Who).
pp([Prep|Rest], Who) :- preposition(Prep, Who, Who2), np(Rest, Who2).
```
- Each predicate corresponds to a grammar rule (np to rules 5 and 6, np2 to 7 and 8, mods to 9 and 10, pp to 11).
- `mods` uses append to try every way of splitting the words into a first PP and the rest.
- `pp` introduces a **new** referent Who2 for the noun phrase after the preposition, linked to Who by the preposition.

!! Every adjective and noun constrains the **same** variable Who. A preposition is the only place a second referent appears. Mixing them up (passing Who2 to an adjective) is the most common bug.

## Questions
Yes/no questions reuse the parser. The course's version: `ynq([Verb|Rest], Answer) :- copula_verb(Verb), append(W1, W2, Rest), np(W1, Ref), same_ref(W2, Ref, Answer).` where `same_ref` gives yes if W2 (an NP or a PP) describes Ref and no if it describes something else. Failure (the question makes no sense) is different from the answer no.

TIP: To check an NP by hand, write the conjunction of constraints it produces, then evaluate it against the facts. `a small animal in a pen` is `size(X, small), animal(X), in(X, P), pen(P)`.
""",
    "quizzes": [
        {"ask": "Which rule numbers appear in the parse tree of the noun phrase `kim` used as a subject?",
         "options": ["5", "6, 8, 9", "5, 9", "1, 5"],
         "answer": 0, "why": "A proper noun is a complete NP by rule 5. No Mods follows a proper noun in this grammar."},
        {"ask": "What must a parse tree **not** contain?",
         "options": ["Failed attempts and backtracking", "Rule numbers", "The words of the sentence as leaves", "Empty Mods nodes from rule 9"],
         "answer": 0, "why": "A parse tree shows only the successful structure. Empty Mods (rule 9) do appear, with no word under them."},
        {"ask": "How many parse trees does `ravi saw the man with a telescope` have under this grammar?",
         "options": ["2", "1", "3", "4"],
         "answer": 0, "why": "The PP `with a telescope` can modify `man` (rule 8's Mods) or the verb phrase (rule 3's Mods)."},
        {"ask": "In the zoo world, what does `?- who([a, small, animal, in, a, pen], X).` answer?",
         "options": ["X = mia", "X = mia ; X = pip", "X = pip", "No"],
         "answer": 0, "why": "Small animals are mia and pip. mia is in pen1, a pen; pip is in cage1, which is a cage, not a pen.",
         "tau": {"program": ZOO_ALL, "goal": "who([a, small, animal, in, a, pen], X)", "vars": ["X"], "expect": "[mia]"}},
        {"ask": "In the zoo world, what does `?- who([a, keeper, with, a, big, animal], X).` answer?",
         "options": ["X = sam ; X = tia", "X = sam ; X = sam", "X = tia ; X = sam", "No"],
         "answer": 0, "why": "sam feeds leo (big) and tia feeds oz (big).",
         "tau": {"program": ZOO_ALL, "goal": "who([a, keeper, with, a, big, animal], X)", "vars": ["X"], "expect": "[sam,tia]"}},
        {"ask": "In `pp([Prep|Rest], Who) :- preposition(Prep, Who, Who2), np(Rest, Who2).`, what is Who2?",
         "options": ["The referent of the noun phrase after the preposition", "Another name for Who, so both refer to the same thing", "The preposition word", "The rest of the sentence after the preposition word"],
         "answer": 0, "why": "The preposition relates two things: the one being described (Who) and the object of the preposition (Who2)."},
        {"ask": "Why does `mods` use `append(Start, End, Words)`?",
         "options": ["To try every split of the words into one PP and the remaining modifiers", "To add the words of each PP onto the end of the sentence", "To reverse the words", "To count the PPs so mods knows when to stop recursing"],
         "answer": 0, "why": "Prolog does not know where the first PP ends, so append proposes each split in turn and pp checks it."},
        {"ask": "Which is a correct lexicon entry for the adjective `gold`?",
         "options": ["`adjective(gold, X) :- colour(X, gold).`", "`adjective(X) :- colour(X, gold).`", "`gold(X) :- adjective(X).`", "`adjective(gold, X, Y) :- colour(X, Y).`"],
         "answer": 0, "why": "The lexicon pairs the word with the constraint it puts on the referent."},
        {"ask": "`?- who([a, X, lion], leo).` asks for an adjective that describes leo. What are the answers?",
         "options": ["X = big ; X = gold", "X = gold ; X = big", "X = big ; X = small", "No"],
         "answer": 0, "why": "np2 tries adjective(X, leo): size(leo, big), then colour(leo, gold). Then lion must describe leo, which it does.",
         "tau": {"program": ZOO_ALL, "goal": "who([a, X, lion], leo)", "vars": ["X"], "expect": "[big,gold]"}},
        {"ask": "Select every true statement about rule 10, Mods → PP Mods.",
         "options": ["It lets a noun take any number of PPs", "Its recursion ends with rule 9", "It can only be used after a common noun", "In the parser it corresponds to the second clause of mods"],
         "answer": [0, 1, 3], "why": "Mods also follows verbs (rules 2, 3, 4), so the claim about common nouns is false. The other three statements are true."},
        {"ask": "What is the difference between `ynq` failing and answering no?",
         "options": ["Failure means the question could not be parsed or its referents do not exist; no means it parsed but describes something else", "There is no difference: both mean the statement in the question is false", "No means the question had a syntax error; failure means the referents were found but differ", "Failure means the answer is yes"],
         "answer": 0, "why": "The course separates an ill-formed question (failure) from a well-formed one whose answer is no."},
        {"ask": "`?- who(L, leo).` with L unbound: what happens with the course parser?",
         "options": ["It gives some answers, then generates longer and longer adjective lists and never ends", "It answers no, because who/2 needs the words to be given", "It gives exactly one answer, L = [leo], because leo is a proper noun", "It is an error"],
         "answer": 0, "why": "Rule 7 is recursive: np2 can keep adding adjectives (big big big ...), so generation does not terminate. Bound the length of L to generate safely."},
    ],
    "exercises": [
        {"id": "n_lexicon", "level": "core", "title": "Write the lexicon",
         "prompt": "The world, the articles, the proper nouns and the parser are loaded. Write the lexicon entries so that these words work: nouns `animal`, `lion`, `keeper`, `pen`; adjectives `big`, `small`; prepositions `in` and `with` (\"a keeper with a lion\" is a keeper who feeds a lion).",
         "kb": "\n".join([ZOO_WORLD, ZOO_NAMES, ZOO_PARSER]), "kbOpen": False,
         "stub": "common_noun(animal, X) :- animal(X).\n",
         "solution": "common_noun(animal, X) :- animal(X).\ncommon_noun(lion, X) :- species(X, lion).\ncommon_noun(keeper, X) :- keeper(X).\ncommon_noun(pen, X) :- pen(X).\nadjective(big, X) :- size(X, big).\nadjective(small, X) :- size(X, small).\npreposition(in, X, Y) :- in(X, Y).\npreposition(with, X, Y) :- feeds(X, Y).\n",
         "hints": ["Each entry pairs the word with the facts it requires, for example `common_noun(lion, X) :- species(X, lion).`", "For `with`: the keeper is X, the animal is Y, and the fact is feeds(X, Y)."],
         "tests": [{"goal": "who([a, big, lion], X)", "vars": ["X"], "expect": "[leo]"},
                   {"goal": "who([the, keeper, with, a, small, lion], X)", "vars": ["X"], "expect": "[sam]"}],
         "hidden": [{"label": "an animal in a big pen", "goal": "who([a, small, animal, in, a, big, pen], X)", "vars": ["X"], "expect": "[mia]"},
                    {"label": "a pen with nothing that matches", "goal": "who([a, big, lion, in, pen2], X)", "vars": ["X"], "expect": "[]"},
                    {"label": "keepers of animals in pens", "goal": "who([a, keeper, with, a, animal, in, a, pen], X)", "vars": ["X"], "expect": "[sam,tia]"}]},
        {"id": "n_parser", "level": "challenge", "title": "Write the parser",
         "prompt": "The world and the full lexicon are loaded (articles, proper nouns, common nouns, adjectives, prepositions). Write `np/2`, `np2/2`, `mods/2` and `pp/2` for the grammar, so that `who(Words, Ref)` finds every referent of a noun phrase. You may use append/3.",
         "kb": "\n".join([ZOO_WORLD, ZOO_NAMES, ZOO_LEXICON]), "kbOpen": False,
         "stub": "who(Words, Ref) :- np(Words, Ref).\nnp([Name], Name) :- proper_noun(Name).\n",
         "solution": ZOO_PARSER + "\n",
         "hints": ["np: a proper noun, or an article followed by np2.", "np2: an adjective then np2 again, or a common noun then mods.", "mods: empty, or split the words with append into a PP and more mods. pp: a preposition linking Who to a new referent, then an np for it."],
         "tests": [{"goal": "who([pip], X)", "vars": ["X"], "expect": "[pip]"},
                   {"goal": "who([the, big, bear], X)", "vars": ["X"], "expect": "[oz]"},
                   {"goal": "who([a, lion, in, pen1], X)", "vars": ["X"], "expect": "[leo,mia]"}],
         "hidden": [{"label": "a PP whose NP has its own PP", "goal": "who([a, animal, in, a, pen, near, pen2], X)", "vars": ["X"], "expect": "[leo,mia]"},
                    {"label": "two PPs on one noun", "goal": "who([a, keeper, with, a, lion, with, a, bear], X)", "vars": ["X"], "expect": "[]"},
                    {"label": "several adjectives", "goal": "who([a, small, gold, lion], X)", "vars": ["X"], "expect": "[mia]"},
                    {"label": "a noun phrase that is not English fails", "goal": "who([big, the, lion], _)", "expect": False}]},
        {"id": "n_parse1", "type": "parse", "level": "core", "title": "Parse tree: a transitive sentence",
         "prompt": "Give the parse tree of this sentence as the sequence of rule numbers you apply, top-down and left to right (expand the leftmost unfinished category each time, and include 9 for every empty Mods).",
         "words": ["the", "small", "woman", "near", "kim", "likes", "a", "dog"], "lexicon": LEX_PARK, "need": 1, "count": 1},
        {"id": "n_parse2", "type": "parse", "level": "challenge", "title": "Two parse trees",
         "prompt": "This sentence is ambiguous. Give **two different** parse trees as rule sequences (top-down, left to right, 9 for every empty Mods).",
         "words": ["kim", "is", "near", "the", "man", "in", "the", "park"], "lexicon": LEX_PARK, "need": 2, "count": 2},
        {"id": "n_parse3", "type": "parse", "level": "core", "title": "Parse tree: an intransitive verb",
         "prompt": "Give one parse tree of this sentence as a rule sequence. (There is more than one; any valid tree is accepted.)",
         "words": ["a", "dog", "with", "a", "hat", "in", "the", "park", "runs"], "lexicon": LEX_PARK, "need": 1, "count": 2},
    ],
}

# ====================================================================== topic 7: planning

ROBOT_POSS = """loc(dock). loc(shelf). loc(desk).
% initial situation []
at(robot, dock, []).
at(parcel, shelf, []).
% precondition axioms
poss(go(L), S) :- loc(L), at(robot, R, S), not L = R.
poss(pick_up, S) :- at(robot, L, S), at(parcel, L, S), not holding(S).
poss(put_down, S) :- holding(S)."""

ROBOT_SSA_HOLD = """% successor-state axioms
holding([pick_up|S]).
holding([A|S]) :- not A = put_down, holding(S).
at(robot, L, [go(L)|S]).
at(robot, L, [A|S]) :- not A = go(L2), at(robot, L, S)."""

ROBOT_SSA_PARCEL = """at(parcel, L, [go(L)|S]) :- holding(S).
at(parcel, L, [A|S]) :- not holding(S), at(parcel, L, S).
at(parcel, L, [A|S]) :- holding(S), not A = go(L2), at(parcel, L, S)."""

ROBOT_GOAL = "goal_state(S) :- at(parcel, desk, S), not holding(S)."

PLANNER = """initial_state([]).
reachable(S, []) :- initial_state(S).
reachable(S1, [M|L]) :- reachable(S, L), legal_move(S1, M, S).
legal_move([A|S], A, S) :- poss(A, S).
solve_problem(L) :- reachable(S, L), goal_state(S)."""

MAX_LENGTH = """max_length([], N) :- N > 0.
max_length([_|L], M) :- M > 0, N is M - 1, max_length(L, N)."""

ROBOT_ALL = "\n".join([ROBOT_POSS, ROBOT_SSA_HOLD, ROBOT_SSA_PARCEL, ROBOT_GOAL])

PLANNING = {
    "id": "planning", "group": "lang", "nav": "Planning: situations", "weight": 20,
    "title": "Problem solving and planning with situations and fluents",
    "blurb": "Situations as action lists, precondition axioms, successor-state axioms, the reachable/legal_move planner.",
    "summary": "Expect to write precondition axioms and successor-state axioms for a new domain, trace whether a sequence of actions is possible, and explain the planner, bounded search and useless actions.",
    "notes": r"""
## Situations are lists of actions
The initial situation is `[]`. Doing action A in situation S gives the situation `[A|S]`. So the **most recent action is first**: `[put_down, go(desk), pick_up, go(shelf)]` means go(shelf) happened first.

## Fluents
A fluent is a property that can change; its last argument is a situation. `holding(S)`, `at(robot, L, S)`. The initial situation is described with facts about `[]`. Only write what is true initially: anything not stated is false.

## Precondition axioms
`poss(A, S)` says when action A is possible in situation S. One rule (or more) per action, using fluents in S:
```
poss(go(L), S) :- loc(L), at(robot, R, S), not L = R.
poss(pick_up, S) :- at(robot, L, S), at(parcel, L, S), not holding(S).
poss(put_down, S) :- holding(S).
```

## Successor-state axioms
For each fluent, say when it is true in `[A|S]`:
1. **Positive effect**: the action that makes it true. `holding([pick_up|S]).`
2. **Persistence**: it was true in S and A is not an action that makes it false. `holding([A|S]) :- not A = put_down, holding(S).`

There is no rule for "becomes false": a fluent is false in `[A|S]` simply when no rule proves it.
```
at(robot, L, [go(L)|S]).
at(robot, L, [A|S]) :- not A = go(L2), at(robot, L, S).
```
`not A = go(L2)` with L2 unbound means "A is not any go action".

!! Forgetting the persistence rule is the most common lost mark: without it, every fluent becomes false after any other action. The sample final explicitly asks for "when a fluent becomes true, and when it remains true".

## Conditional effects
Going somewhere moves the parcel only if the robot holds it:
```
at(parcel, L, [go(L)|S]) :- holding(S).
at(parcel, L, [A|S]) :- not holding(S), at(parcel, L, S).
at(parcel, L, [A|S]) :- holding(S), not A = go(L2), at(parcel, L, S).
```

TRACE: sit

## The planner
```
initial_state([]).
reachable(S, []) :- initial_state(S).
reachable(S1, [M|L]) :- reachable(S, L), legal_move(S1, M, S).
legal_move([A|S], A, S) :- poss(A, S).
solve_problem(L) :- reachable(S, L), goal_state(S).
```
`reachable(S, L)` means situation S is reachable with the list of moves L. With situations the state **is** the action list, so `legal_move` only checks the precondition. (In the state-based version, `legal_move(Next, M, State)` does two jobs: it checks the precondition and computes the effects.)

`solve_problem` works in two phases: it first unfolds `reachable` into a chain of legal_move goals, then picks an initial state and checks moves from it towards the goal. The plan comes out in reverse: use `reverse/2` to print it in order.

## Bounding the search
With L unbound, the planner tries plans of length 0, then 1, then 2 ... (iterative deepening), so it finds a shortest plan first. If no plan exists it runs forever, so bound it: `?- max_length(L, 5), solve_problem(L).`

| Search | Memory for depth n | Notes |
|---|---|---|
| Depth-first | grows like n | can get lost in deep branches |
| Breadth-first | grows like 2 to the n | finds shortest plans |
| Iterative deepening | like depth-first | shortest plans, repeats some work |

## Useless actions
`useless(A, Actions)` says doing A right after the history Actions makes no sense, and the planner skips it:
```
useless(put_down, [pick_up|_]).
reachable(S1, [M|L]) :- reachable(S, L), legal_move(S1, M, S), not useless(M, L).
```
These are declarative heuristics: they prune branches without changing which goals are reachable.

TIP: To trace "is this sequence possible?", read the list from the right (the first action) and check poss for each action in the situation before it, using the SSAs to work out the fluents. One failed poss and the sequence is impossible.
""",
    "quizzes": [
        {"ask": "In the situation `[c, b, a]`, which action was done first?",
         "options": ["a", "c", "b", "It depends on the domain"],
         "answer": 0, "why": "`[A|S]` puts the newest action at the front, so the last element is the first action."},
        {"ask": "Which pair is a complete successor-state axiom for `lit(S)`, where `turn_on` makes the lamp lit and `turn_off` makes it unlit?",
         "options": ["`lit([turn_on|S]).` and `lit([A|S]) :- not A = turn_off, lit(S).`", "`lit([turn_on|S]).` only", "`lit([A|S]) :- not A = turn_off, lit(S).` only", "`lit([turn_on|S]).` and `not lit([turn_off|S]) :- lit(S).`"],
         "answer": 0, "why": "Positive effect plus persistence. Prolog has no rules with not in the head, and being false needs no rule."},
        {"ask": "With the robot domain, is `[pick_up]` a possible sequence from `[]`?",
         "options": ["No: the robot is at the dock and the parcel is on the shelf", "Yes: the parcel is reachable, so pick_up is always possible", "Only if holding([]) is true, because pick_up needs an empty hand", "It cannot be decided"],
         "answer": 0, "why": "poss(pick_up, []) needs the robot and the parcel in the same place.",
         "tau": {"program": ROBOT_ALL, "goal": "poss(pick_up, [])", "vars": [], "expect": "[]"}},
        {"ask": "Robot domain: where is the parcel in `[go(desk), go(shelf)]`?",
         "options": ["shelf", "desk", "dock", "Nowhere"],
         "answer": 0, "why": "The robot never picked it up, so it stays where it was.",
         "tau": {"program": ROBOT_ALL, "goal": "at(parcel, L, [go(desk), go(shelf)])", "vars": ["L"], "expect": "[shelf]"}},
        {"ask": "Why does `solve_problem(L)` with unbound L find a shortest plan first?",
         "options": ["reachable builds L from [] upward, so all plans of length k are tried before length k + 1", "Prolog always finds the proof with the fewest steps before any other", "Because max_length makes Prolog sort the plans by length first", "Because of useless"],
         "answer": 0, "why": "The first clause of reachable gives length 0; each retry adds one more move: iterative deepening."},
        {"ask": "What happens with `?- solve_problem(L).` when no plan exists?",
         "options": ["It runs forever, trying longer and longer plans", "It answers no after trying every plan", "It returns []", "It raises an error when the list gets too long"],
         "answer": 0, "why": "Nothing stops reachable from adding moves. Bound it with max_length."},
        {"ask": "In the state-based planner, which two jobs does `legal_move(Next, M, State)` do?",
         "options": ["Checks the move's preconditions and computes its effects", "Checks the goal state and the initial state of the problem", "Generates moves and reverses the plan", "Prunes useless moves and counts the moves made so far"],
         "answer": 0, "why": "The course states it directly: each legal_move rule specifies preconditions and describes effects."},
        {"ask": "Which `useless` fact makes sense for the robot domain?",
         "options": ["`useless(put_down, [pick_up|_]).`", "`useless(pick_up, [go(shelf)|_]).`", "`useless(go(desk), []).`", "`useless(A, [A|_]) :- A = pick_up, fail.`"],
         "answer": 0, "why": "Putting down straight after picking up undoes it. Calling pick_up useless after go(shelf) would block the very move a plan needs."},
        {"ask": "Memory use of breadth-first search for a solution at depth n (branching 2) grows like:",
         "options": ["2 to the n", "n", "n squared", "a constant"],
         "answer": 0, "why": "BFS keeps the whole frontier; depth-first keeps one path, so it grows like n."},
        {"ask": "Select every true statement about `at(robot, L, [A|S]) :- not A = go(L2), at(robot, L, S).`",
         "options": ["It is a persistence rule", "`not A = go(L2)` means A is not any go action", "It makes the robot move", "Without it, the robot's location is unknown after a pick_up"],
         "answer": [0, 1, 3], "why": "It does not make the robot move: the positive-effect rule handles that."},
        {"ask": "Why use `reverse` on the plan returned by solve_problem?",
         "options": ["The plan list has the last action first", "Prolog stores every list backwards in memory", "To remove useless actions from the plan", "To make the plan shorter"],
         "answer": 0, "why": "The list is a situation: newest action first. Reversing gives the order in which to perform it."},
    ],
    "exercises": [
        {"id": "p_trace", "type": "sc", "level": "core", "title": "Trace preconditions and fluents",
         "prompt": "Use the robot domain to answer each question. Situations list the most recent action first.",
         "program": ROBOT_ALL,
         "rows": [
             {"goal": "poss(pick_up, [])", "expect": False, "why": "Robot at dock, parcel on shelf."},
             {"goal": "poss(pick_up, [go(shelf)])", "expect": True, "why": "After go(shelf) the robot is with the parcel and holds nothing."},
             {"goal": "poss(go(dock), [])", "expect": False, "why": "The robot is already at the dock (`not L = R` fails)."},
             {"ask": "Where is the robot in `[go(desk), pick_up, go(shelf)]`?", "goal": "at(robot, L, [go(desk), pick_up, go(shelf)])", "var": "L", "options": ["desk", "shelf", "dock"], "answer": 0, "why": "The last move was go(desk)."},
             {"ask": "Where is the parcel in `[go(desk), pick_up, go(shelf)]`?", "goal": "at(parcel, L, [go(desk), pick_up, go(shelf)])", "var": "L", "options": ["desk", "shelf", "dock"], "answer": 0, "why": "The robot held it while going to the desk (conditional effect)."},
             {"goal": "holding([put_down, go(desk), pick_up, go(shelf)])", "expect": False, "why": "put_down is the newest action, and holding has no rule for it."},
             {"goal": "poss(put_down, [go(desk), go(shelf)])", "expect": False, "why": "Nothing was picked up."},
         ]},
        {"id": "p_ssa", "level": "core", "title": "Successor-state axioms: holding and robot location",
         "prompt": "The locations, the initial situation and the precondition axioms are loaded. Write the successor-state axioms for `holding(S)` (pick_up makes it true, put_down makes it false) and `at(robot, L, S)` (go(L) moves the robot to L). Write both kinds of rules for each fluent.",
         "kb": ROBOT_POSS,
         "stub": "holding([pick_up|S]).\n",
         "solution": ROBOT_SSA_HOLD + "\n",
         "hints": ["For each fluent: one positive-effect rule and one persistence rule.", "Persistence for at(robot, ...): `not A = go(L2)` with a fresh L2."],
         "tests": [{"goal": "holding([go(desk), pick_up, go(shelf)])", "expect": True},
                   {"goal": "at(robot, L, [pick_up, go(shelf)])", "vars": ["L"], "expect": "[shelf]"},
                   {"goal": "at(robot, L, [])", "vars": ["L"], "expect": "[dock]"}],
         "hidden": [{"label": "put_down ends holding", "goal": "holding([put_down, pick_up, go(shelf)])", "expect": False},
                    {"label": "holding persists over two moves", "goal": "holding([go(dock), go(desk), pick_up, go(shelf)])", "expect": True},
                    {"label": "exactly one location after several moves", "goal": "at(robot, L, [go(desk), go(shelf), go(desk)])", "vars": ["L"], "expect": "[desk]", "ordered": True},
                    {"label": "nothing held initially", "goal": "holding([])", "expect": False}]},
        {"id": "p_parcel", "level": "challenge", "title": "A conditional effect: the parcel",
         "prompt": "Everything is loaded except the successor-state axiom for `at(parcel, L, S)`. The parcel moves to L when the robot does `go(L)` while holding it; otherwise it stays where it is. Write the rules.",
         "kb": ROBOT_POSS + "\n" + ROBOT_SSA_HOLD,
         "stub": "at(parcel, L, [go(L)|S]) :- holding(S).\n",
         "solution": ROBOT_SSA_PARCEL + "\n",
         "hints": ["Positive effect: go(L) while holding in S.", "Persistence has two cases: not holding (any action), or holding but the action is not a go."],
         "tests": [{"goal": "at(parcel, L, [go(desk), pick_up, go(shelf)])", "vars": ["L"], "expect": "[desk]"},
                   {"goal": "at(parcel, L, [go(desk), go(shelf)])", "vars": ["L"], "expect": "[shelf]"}],
         "hidden": [{"label": "stays after put_down and another move", "goal": "at(parcel, L, [go(dock), put_down, go(desk), pick_up, go(shelf)])", "vars": ["L"], "expect": "[desk]", "ordered": True},
                    {"label": "initial location", "goal": "at(parcel, L, [])", "vars": ["L"], "expect": "[shelf]"},
                    {"label": "pick_up alone does not move it", "goal": "at(parcel, L, [pick_up, go(shelf)])", "vars": ["L"], "expect": "[shelf]", "ordered": True}]},
        {"id": "p_planner", "level": "challenge", "title": "Write the planner",
         "prompt": "The whole robot domain, `goal_state/1` and `max_length/2` are loaded. Write `initial_state/1`, `reachable/2`, `legal_move/3` and `solve_problem/1` in the course's situation-based form, so that `max_length(L, 5), solve_problem(L)` finds a plan.",
         "kb": ROBOT_ALL + "\n" + MAX_LENGTH, "kbOpen": False,
         "stub": "initial_state([]).\n",
         "solution": PLANNER + "\n",
         "hints": ["reachable(S, []) holds for the initial state.", "reachable(S1, [M|L]) :- reachable(S, L), legal_move(S1, M, S).", "With situations, legal_move([A|S], A, S) just checks poss(A, S)."],
         "tests": [{"goal": "max_length(L, 5), solve_problem(L)", "vars": ["L"], "expect": "[[put_down,go(desk),pick_up,go(shelf)]]", "first": True},
                   {"goal": "reachable(S, [go(shelf)])", "vars": ["S"], "expect": "[[go(shelf)]]"}],
         "hidden": [{"label": "impossible moves are not reachable", "goal": "reachable(_, [pick_up])", "expect": False},
                    {"label": "no plan of 3 moves or fewer", "goal": "max_length(L, 4), solve_problem(L)", "expect": False},
                    {"label": "legal_move checks poss", "goal": "legal_move(S, put_down, [pick_up, go(shelf)])", "vars": ["S"], "expect": "[[put_down,pick_up,go(shelf)]]"}]},
        {"id": "p_useless", "level": "core", "title": "useless/2 rules",
         "prompt": "Write `useless(A, Actions)` for the robot domain with three rules: going anywhere right after another go is useless (go straight to the final place instead); put_down right after pick_up is useless; pick_up right after put_down is useless.",
         "kb": "", "stub": "useless(put_down, [pick_up|_]).\n",
         "solution": "useless(go(_), [go(_)|_]).\nuseless(put_down, [pick_up|_]).\nuseless(pick_up, [put_down|_]).\n",
         "hints": ["The second argument is the history, newest action first: match its head."],
         "tests": [{"goal": "useless(go(desk), [go(shelf)])", "expect": True},
                   {"goal": "useless(put_down, [pick_up, go(shelf)])", "expect": True},
                   {"goal": "useless(pick_up, [go(shelf)])", "expect": False}],
         "hidden": [{"label": "pick_up after put_down", "goal": "useless(pick_up, [put_down, go(desk)])", "expect": True},
                    {"label": "go after pick_up is fine", "goal": "useless(go(desk), [pick_up, go(shelf)])", "expect": False},
                    {"label": "nothing is useless at the start", "goal": "useless(_, [])", "expect": False}]},
    ],
}

# ====================================================================== topic 8: Bayesian networks

NET_LATE = {
    "vars": {"R": ["t", "f"], "T": ["t", "f"], "A": ["t", "f"], "L": ["t", "f"]},
    "parents": {"R": [], "T": ["R"], "A": [], "L": ["T", "A"]},
    "cpt": {"R": {"": 0.3}, "T": {"t": 0.8, "f": 0.2}, "A": {"": 0.1},
            "L": {"t,t": 0.9, "t,f": 0.6, "f,t": 0.7, "f,f": 0.05}},
}
NET_UMB = {
    "vars": {"W": ["sun", "cloud", "rain"], "U": ["t", "f"]},
    "parents": {"W": [], "U": ["W"]},
    "cpt": {"W": {"": {"sun": 0.5, "cloud": 0.3, "rain": 0.2}}, "U": {"sun": 0.05, "cloud": 0.4, "rain": 0.9}},
}
NET_EXAM = {
    "vars": {"S": ["t", "f"], "G": ["t", "f"], "P": ["t", "f"]},
    "parents": {"S": [], "G": ["S"], "P": ["S"]},
    "cpt": {"S": {"": 0.6}, "G": {"t": 0.9, "f": 0.3}, "P": {"t": 0.7, "f": 0.2}},
}

BAYES = {
    "id": "bayes", "group": "lang", "nav": "Bayesian networks", "weight": 15,
    "title": "Uncertainty and Bayesian networks",
    "blurb": "Chain rule, factorization from the graph, marginalization, conditional probability, counting numbers.",
    "summary": "Every Bayesian network question comes down to one formula: the joint probability is the product of each variable given its parents. From there, sum out what you do not know, and divide for a conditional.",
    "notes": r"""
## Probability basics
- `P(A, B)` is the probability that both happen. `P(A | B) = P(A, B) / P(B)`.
- **Chain rule**: `P(X1, X2, ..., Xn) = P(X1) · P(X2 | X1) · P(X3 | X1, X2) · ... · P(Xn | X1, ..., Xn-1)`. Always true, for any order.
- **Marginalization**: `P(A) = Σ over b of P(A, B = b)`. To get rid of a variable, sum over its values.
- **Bayes' rule**: `P(A | B) = P(B | A) · P(A) / P(B)`.

## What the network says
A Bayesian network is a directed graph without cycles plus one table per node: `P(node | its parents)`. The graph says each variable depends directly only on its parents, so the chain rule shrinks to

`P(X1, ..., Xn) = Π P(Xi | Parents(Xi))`

For the network R → T, T → L, A → L: `P(R, T, A, L) = P(R) · P(T | R) · P(A) · P(L | T, A)`.

## Computing a joint probability
Look up one number per variable and multiply. With P(R=t) = 0.3, P(T=t | R=t) = 0.8, P(A=t) = 0.1 and P(L=t | T=t, A=f) = 0.6:

`P(R=t, T=t, A=f, L=t) = 0.3 × 0.8 × 0.9 × 0.6 = 0.1296`

Note P(A=f) = 1 − 0.1 = 0.9: tables usually list only the "true" column for boolean variables.

## Computing a marginal
Sum the joint over every value of the variables you were not given. You only need the ancestors of what you are asking about (descendants sum to 1):

`P(T=t) = P(R=t) P(T=t | R=t) + P(R=f) P(T=t | R=f) = 0.3 × 0.8 + 0.7 × 0.2 = 0.38`

## Computing a conditional
`P(R=t | T=t) = P(R=t, T=t) / P(T=t) = 0.24 / 0.38 ≈ 0.6316`. Compute the numerator (a joint, maybe with sums), the denominator (a marginal), then divide.

!! A common slip is to read P(T | R) from the table when the question asks P(R | T). The table goes from parent to child; going the other way needs Bayes' rule.

## Counting the numbers you need
A boolean node with k boolean parents needs 2 to the k numbers (one per row; the "false" column is 1 minus). A full joint table over n boolean variables needs 2 to the n, minus 1, numbers. For R → T, T → L, A → L: 1 + 2 + 1 + 4 = 8 numbers instead of 15. For a node with m values, each row needs m − 1 numbers.

TIP: Write the factorization first, with every term, before any arithmetic. Most of the marks are for the formula; arithmetic slips cost less if the setup is right. No calculator is needed on the exam: the numbers are chosen to be easy.
""",
    "quizzes": [
        {"ask": "Network: S → G and S → P (S has no parents). Which formula is P(S, G, P)?",
         "options": ["P(S) · P(G | S) · P(P | S)", "P(S) · P(G) · P(P)", "P(G | S) · P(P | S)", "P(S | G, P) · P(G | S) · P(P | S)"],
         "answer": 0, "why": "Each variable given its parents: S has none, G and P each have S."},
        {"ask": "How many numbers does a boolean node with 3 boolean parents need in its table?",
         "options": ["8", "3", "16", "4"],
         "answer": 0, "why": "One row per combination of parent values, 2 × 2 × 2 = 8, each holding P(node = t | row)."},
        {"ask": "A full joint table over 5 boolean variables needs how many independent numbers?",
         "options": ["31", "32", "10", "25"],
         "answer": 0, "why": "2 to the 5 entries, which must sum to 1, so 31 are independent."},
        {"ask": "P(A=t) = 0.2, P(B=t | A=t) = 0.5, P(B=t | A=f) = 0.25. What is P(B=t)?",
         "options": ["0.3", "0.75", "0.1", "0.375"],
         "answer": 0, "why": "0.2 × 0.5 + 0.8 × 0.25 = 0.1 + 0.2 = 0.3."},
        {"ask": "Same numbers. What is P(A=t | B=t)?",
         "options": ["1/3", "0.5", "0.1", "0.2"],
         "answer": 0, "why": "P(A=t, B=t) / P(B=t) = 0.1 / 0.3 = 1/3."},
        {"ask": "Which statement is the chain rule?",
         "options": ["P(A, B, C) = P(A) · P(B | A) · P(C | A, B)", "P(A, B, C) = P(C) · P(B | C) · P(A | B)", "P(A | B) = P(B | A)", "P(A, B) = P(A) + P(B)"],
         "answer": 0, "why": "The chain rule holds for every distribution. The network then lets you drop non-parents from each condition."},
        {"ask": "To compute P(T=t) in R → T, T → L, A → L, which variables must you sum over?",
         "options": ["Only R", "R, A and L", "A and L", "None"],
         "answer": 0, "why": "Only ancestors of T matter. Summing L and A over all their values contributes a factor of 1."},
        {"ask": "A test is 90% accurate on sick people and gives 10% false positives; 1% of people are sick. Roughly what is P(sick | positive)?",
         "options": ["About 8%", "About 90%", "About 50%", "About 1%"],
         "answer": 0, "why": "0.01 × 0.9 = 0.009 versus 0.99 × 0.1 = 0.099. 0.009 / 0.108 ≈ 0.083. Rare conditions stay unlikely even after a positive test."},
        {"ask": "Select every true statement about Bayesian networks.",
         "options": ["The graph has no directed cycles", "Each node has a table of P(node | parents)", "Arrows must point from effects to causes", "They usually need far fewer numbers than a full joint table"],
         "answer": [0, 1, 3], "why": "Arrows usually go from causes to effects, which is what keeps tables small, but C as stated is false."},
        {"ask": "P(L=t | T=t, A=f) = 0.6. What is P(L=f | T=t, A=f)?",
         "options": ["0.4", "0.6", "0.94", "It cannot be known from the table"],
         "answer": 0, "why": "For a fixed row, the probabilities of L's values sum to 1."},
        {"ask": "A three-valued node W (sun, cloud, rain) with no parents needs how many numbers?",
         "options": ["2", "3", "1", "6"],
         "answer": 0, "why": "Three probabilities that sum to 1: two are free."},
    ],
    "exercises": [
        {"id": "b_late", "type": "bn", "level": "core", "title": "Late for class",
         "prompt": "Rain (R) makes traffic (T) more likely. Being late (L) depends on traffic and on whether the alarm fails (A). All variables are boolean (t or f).",
         "edges": "R → T, T → L, A → L", "net": NET_LATE,
         "parts": [
             {"ask": "P(R=t, T=t, A=f, L=t)", "query": {"R": "t", "T": "t", "A": "f", "L": "t"}, "expect": 0.1296},
             {"ask": "P(T=t)", "query": {"T": "t"}, "expect": 0.38},
             {"ask": "P(R=t | T=t)", "query": {"R": "t"}, "evidence": {"T": "t"}},
             {"ask": "P(L=t)", "query": {"L": "t"}},
             {"ask": "How many numbers do the four tables hold in total?", "count": "bn"},
             {"ask": "How many independent numbers would a full joint table over R, T, A, L need?", "count": "full"},
         ]},
        {"id": "b_umbrella", "type": "bn", "level": "core", "title": "Weather and umbrellas",
         "prompt": "The weather W is sun, cloud or rain. Whether someone carries an umbrella (U, boolean) depends on the weather.",
         "edges": "W → U", "net": NET_UMB,
         "parts": [
             {"ask": "P(W=sun, U=f)", "query": {"W": "sun", "U": "f"}, "expect": 0.475},
             {"ask": "P(U=t)", "query": {"U": "t"}, "expect": 0.325},
             {"ask": "P(W=rain | U=t)", "query": {"W": "rain"}, "evidence": {"U": "t"}},
         ]},
        {"id": "b_study", "type": "bn", "level": "challenge", "title": "Studying, grades and projects",
         "prompt": "Studying (S) affects both a good exam grade (G) and a good project (P). All boolean.",
         "edges": "S → G, S → P", "net": NET_EXAM,
         "parts": [
             {"ask": "P(S=t, G=t, P=f)", "query": {"S": "t", "G": "t", "P": "f"}},
             {"ask": "P(G=t, P=t)", "query": {"G": "t", "P": "t"}},
             {"ask": "P(S=t | G=t, P=t)", "query": {"S": "t"}, "evidence": {"G": "t", "P": "t"}},
             {"ask": "P(G=t | P=t)", "query": {"G": "t"}, "evidence": {"P": "t"}},
         ]},
    ],
}

# ====================================================================== mock exam

KB_SHOP = """% item(Name, Price, Category)
item(lamp, 40, home).
item(mug, 12, home).
item(pen, 3, office).
item(desk, 150, office).
item(rug, 90, home).
% bought(Customer, Item)
bought(ali, lamp).
bought(ali, pen).
bought(bea, mug).
bought(bea, rug).
bought(cal, desk)."""

KB_SHOP2 = """item(lamp, 40, home).
item(mug, 12, home).
item(pen, 3, office).
item(desk, 150, office).
item(rug, 90, home).
item(sofa, 300, home).
bought(ali, sofa).
bought(bea, mug).
bought(cal, pen).
bought(dan, rug)."""

DOOR_POSS = """% initial situation: the door is closed and locked
locked([]).
poss(open_door, S) :- not is_open(S), not locked(S).
poss(close_door, S) :- is_open(S).
poss(lock, S) :- not is_open(S), not locked(S).
poss(unlock, S) :- locked(S)."""

DOOR_SSA = """is_open([open_door|S]).
is_open([A|S]) :- not A = close_door, is_open(S).
locked([lock|S]).
locked([A|S]) :- not A = unlock, locked(S)."""

MOCK = {
    "minutes": 150,
    "intro": "A full-length practice paper in the style of the final: Part A multiple choice (some select-all), Part B short answers and programs. 2 hours 30 minutes. Closed book: no notes, and do not run code until you submit. Programs are marked by tests, numeric and parse answers are checked, and the rest you mark yourself against marking points.",
    "mc": [
        {"ask": "What does `?- person(X, A, _), not (person(_, B, _), B > A).` find in a knowledge base of person(Name, Age, City) facts?",
         "options": ["Every person of the maximum age", "The first person in the file", "Every person except the oldest", "Nothing: the not has unbound variables"], "answer": 0,
         "why": "The superlative pattern: X has age A and nobody has a larger age. Ties give several answers."},
        {"ask": "Which query fails because of goal order?",
         "options": ["`not bought(X, pen), bought(X, _)`", "`bought(X, _), not bought(X, pen)`", "`item(I, P, home), P < 50`", "`bought(C, I), item(I, P, _), P > 100`"], "answer": 0,
         "why": "With X unbound, `bought(X, pen)` is provable, so the not fails before X is ever bound."},
        {"ask": "In a course-style evaluation tree, what labels an edge?",
         "options": ["The values given to the node's variables by the match", "The number of the clause used for the match", "The goal that was removed from the node above", "Nothing"], "answer": 0,
         "why": "Edges carry bindings like `Z = bob`. The tree holds only queries and edges."},
        {"ask": "What does `?- f(X, b, X) = f(a, Y, Z).` answer?",
         "options": ["X = a, Y = b, Z = a", "No", "X = a, Y = b, Z unbound", "X = Z, Y = b"], "answer": 0,
         "why": "X = a, Y = b, then the third arguments: X (a) with Z.",
         "tau": {"program": "", "goal": "f(X, b, X) = f(a, Y, Z)", "vars": ["X", "Y", "Z"], "expect": "[[a,b,a]]"}},
        {"ask": "Which definition of `len/2` raises an error on `len([a], N)`?",
         "options": ["`len([_|T], N) :- N is M + 1, len(T, M).`", "`len([_|T], N) :- len(T, M), N is M + 1.`", "Both", "Neither"], "answer": 0,
         "why": "In A, M is unbound when `is` runs."},
        {"ask": "How many answers does `?- append(X, [c], [a, b, c]).` have?",
         "options": ["1", "0", "3", "4"], "answer": 0,
         "why": "Only X = [a, b] puts [c] at the end.",
         "tau": {"program": "app([], L, L).\napp([H|T], L, [H|R]) :- app(T, L, R).", "goal": "app(X, [c], [a, b, c])", "vars": ["X"], "expect": "[[a,b]]"}},
        {"ask": "Select every true statement about the course's `rev/3`.",
         "options": ["`rev([], L, L).` is its base case", "The second argument is an accumulator", "It needs append", "`reverse(L1, L2) :- rev(L1, [], L2).` starts it with an empty accumulator"], "answer": [0, 1, 3],
         "why": "rev pushes each element onto the accumulator; no append is needed."},
        {"ask": "Pure generate and test over 4 variables with domain {1..5} tries at most how many complete assignments?",
         "options": ["625", "20", "1024", "120"], "answer": 0, "why": "5 to the power 4."},
        {"ask": "In a CSP rule, when may `not A = B` be placed?",
         "options": ["After both A and B have been generated", "Anywhere: order does not matter", "Before A and B are generated, to prune early", "Only at the very end"], "answer": 0,
         "why": "Earlier than that, an unbound variable matches anything and the test fails wrongly."},
        {"ask": "Select every implicit constraint in a cryptarithmetic puzzle.",
         "options": ["Letters stand for different digits", "Leading letters are not zero", "The given sum holds", "Each letter is a digit 0 to 9"], "answer": [0, 1, 3],
         "why": "The sum is the stated constraint; the others are the rules of the puzzle."},
        {"ask": "Which grammar rule produces the empty modifier list?",
         "options": ["9", "10", "8", "2"], "answer": 0, "why": "Rule 9: Mods → (nothing)."},
        {"ask": "`ravi saw the man in the park` has how many parse trees under the course grammar?",
         "options": ["2", "1", "3", "0"], "answer": 0,
         "why": "`in the park` can modify `man` or the verb phrase."},
        {"ask": "In the parser, which predicate introduces a second referent?",
         "options": ["pp", "np2", "mods", "np"], "answer": 0,
         "why": "pp calls preposition(Prep, Who, Who2) and then np for Who2."},
        {"ask": "A correct lexicon entry for the preposition `under`:",
         "options": ["`preposition(under, X, Y) :- under(X, Y).`", "`preposition(under) :- under(X, Y).`", "`preposition(under, X) :- under(X, Y).`", "`preposition(X, under, Y) :- under(X, Y).`"], "answer": 0,
         "why": "Word first, then the two referents it relates."},
        {"ask": "In `[drop(cup), walk, pick(cup)]`, which action happened last?",
         "options": ["drop(cup)", "pick(cup)", "walk", "None of them"], "answer": 0,
         "why": "The newest action is at the front of the situation."},
        {"ask": "Which rule is a persistence rule for `on(S)` (a light) where switch_off turns it off?",
         "options": ["`on([A|S]) :- not A = switch_off, on(S).`", "`on([switch_on|S]).`", "`on([A|S]) :- not A = switch_on, on(S).`", "`not on([switch_off|S]).`"], "answer": 0,
         "why": "It stays on unless the action turns it off."},
        {"ask": "Why bound the planner with max_length?",
         "options": ["Without a bound it runs forever when no plan exists", "It makes the plans that are found shorter", "It removes useless actions from the search tree", "Prolog requires it"], "answer": 0,
         "why": "reachable keeps trying longer plans."},
        {"ask": "Network A → B, A → C, B → D, C → D, all boolean. How many numbers do its tables need?",
         "options": ["9", "15", "8", "16"], "answer": 0, "why": "The root needs 1 number, each of the two middle nodes needs 2, and D with two parents needs 4. Total 9."},
        {"ask": "P(X=t) = 0.5, P(Y=t | X=t) = 0.4, P(Y=t | X=f) = 0.2. What is P(X=t | Y=t)?",
         "options": ["2/3", "0.4", "0.3", "0.2"], "answer": 0,
         "why": "P(Y=t) = 0.2 + 0.1 = 0.3; P(X=t, Y=t) = 0.2; 0.2 / 0.3 = 2/3."},
        {"ask": "Which is the factorization for A → B → C?",
         "options": ["P(A) · P(B | A) · P(C | B)", "P(A) · P(B | A) · P(C | A, B)", "P(A) · P(B) · P(C)", "P(C | B) · P(B | A)"], "answer": 0,
         "why": "Each variable given only its parents. Conditioning C on both of the other variables is the chain rule without using the graph (also true, but not the factorization asked for)."},
    ],
    "written": [
        {"id": "m_query", "type": "prolog", "kind": "query", "marks": 4, "title": "B1. A query with a superlative",
         "prompt": "Shop knowledge base: item(Name, Price, Category) and bought(Customer, Item). Write a query that finds every customer C who bought the most expensive **home** item.",
         "kb": KB_SHOP, "stub": "?- \n",
         "solution": "?- bought(C, I), item(I, P, home), not (item(_, P2, home), P2 > P).",
         "tests": [{"vars": ["C"], "expect": "[bea]"}],
         "hidden": [{"label": "another knowledge base", "kb": KB_SHOP2, "vars": ["C"], "expect": "[ali]"}]},
        {"id": "m_tree", "type": "selfmark", "marks": 5, "title": "B2. Draw an evaluation tree",
         "prompt": "Draw the complete back-chaining tree for the query `?- picky(X).` with the program below. Show every node, the bindings on each edge, failures with ✗, and backtracking.",
         "code": TRACE_DEMOS["mock_tree"]["program"],
         "trace": "mock_tree",
         "modelText": "The model tree is below: step through it or jump to the end. Prolog answers X = sue (with D = coffee).",
         "points": [["Root `picky(X).` and the child `likes(X,D), not drinks(X,D).`", 1],
                    ["Three branches from likes, labelled X = pat, D = tea; X = sue, D = tea; X = sue, D = coffee", 1],
                    ["A side derivation for each not, with drinks(pat,tea) and drinks(sue,tea) succeeding", 1],
                    ["✗ under the first two not nodes and backtracking shown to the likes node", 1],
                    ["drinks(sue,coffee) fails, so the not succeeds: success, answer X = sue", 1]]},
        {"id": "m_rec", "type": "prolog", "marks": 4, "title": "B3. Recursion: drop every second element",
         "prompt": "Define `odds(L, R)`: R holds the 1st, 3rd, 5th ... elements of L. For example `odds([a, b, c, d, e], R)` gives `R = [a, c, e]`. Do not use library predicates.",
         "kb": "", "stub": "odds([], []).\n",
         "solution": "odds([], []).\nodds([X], [X]).\nodds([X, _|T], [X|R]) :- odds(T, R).\n",
         "tests": [{"goal": "odds([a, b, c, d, e], R)", "vars": ["R"], "expect": "[[a,c,e]]"}, {"goal": "odds([], R)", "vars": ["R"], "expect": "[[]]"}],
         "hidden": [{"label": "even length", "goal": "odds([1, 2, 3, 4], R)", "vars": ["R"], "expect": "[[1,3]]"},
                    {"label": "one element, one answer", "goal": "odds([z], R)", "vars": ["R"], "expect": "[[z]]", "ordered": True}]},
        {"id": "m_tree_depth", "type": "prolog", "marks": 3, "title": "B4. Terms: depth of a tree",
         "prompt": "Trees are `nil` or `tree(L, V, R)`. Define `depth(T, D)`: the empty tree has depth 0, and a node is one deeper than its deeper subtree.",
         "kb": "", "stub": "depth(nil, 0).\n",
         "solution": "depth(nil, 0).\ndepth(tree(L, _, R), D) :- depth(L, DL), depth(R, DR), bigger(DL, DR, M), D is M + 1.\nbigger(A, B, A) :- A >= B.\nbigger(A, B, B) :- A < B.\n",
         "tests": [{"goal": "depth(tree(tree(nil, 1, nil), 2, nil), D)", "vars": ["D"], "expect": "[2]"}],
         "hidden": [{"label": "deeper right side", "goal": "depth(tree(nil, 1, tree(nil, 2, tree(nil, 3, nil))), D)", "vars": ["D"], "expect": "[3]", "ordered": True},
                    {"label": "empty tree", "goal": "depth(nil, D)", "vars": ["D"], "expect": "[0]"}]},
        {"id": "m_csp", "type": "prolog", "marks": 4, "title": "B5. A small CSP",
         "prompt": "Three talks (ai, db, os) go in three different slots (1, 2, 3). The ai talk is before the db talk. The os talk is not in slot 2. The db talk is not in slot 3. Write `solve([AI, DB, OS])` with interleaved tests, using slot/1 (given). Write any helper you use.",
         "kb": "slot(1). slot(2). slot(3).", "stub": "solve([AI, DB, OS]) :- \n    fail.\n",
         "solution": "solve([AI, DB, OS]) :-\n    slot(AI), slot(DB), AI < DB, not DB = 3,\n    slot(OS), not OS = 2, not OS = AI, not OS = DB.\n",
         "tests": [{"goal": "solve(X)", "vars": ["X"], "expect": "[[1,2,3]]"}],
         "hidden": [{"label": "exactly one solution", "goal": "findall(X, solve(X), L), length(L, K)", "vars": ["K"], "expect": "[1]"}]},
        {"id": "m_parse", "type": "parse", "marks": 4, "title": "B6. Two parse trees",
         "prompt": "Give two different parse trees for this sentence as rule sequences (top-down, left to right, 9 for every empty Mods).",
         "words": ["the", "dog", "near", "the", "woman", "with", "a", "hat", "sleeps"], "lexicon": LEX_PARK, "need": 2, "count": 2},
        {"id": "m_lexicon", "type": "selfmark", "marks": 3, "title": "B7. Lexicon entries",
         "prompt": "A world has facts `fruit(X)`, `colour(X, C)` and `on(X, Y)` (X is on Y). Write lexicon entries so that the parser understands the noun phrase \"a red fruit on the table\" (the table is `table1`, a proper noun). Then write the conjunction of facts this noun phrase becomes, with referent X.",
         "model": "article(a). article(the).\ncommon_noun(fruit, X) :- fruit(X).\nadjective(red, X) :- colour(X, red).\npreposition(on, X, Y) :- on(X, Y).\nproper_noun(table1).\n% the noun phrase \"a red fruit on table1\" becomes:\n%   colour(X, red), fruit(X), on(X, table1)",
         "points": [["Noun and adjective entries put their constraint on the same referent X", 1],
                    ["Preposition entry relates two referents, `preposition(on, X, Y) :- on(X, Y).`", 1],
                    ["Correct conjunction: colour(X, red), fruit(X), on(X, table1)", 1]]},
        {"id": "m_ssa", "type": "prolog", "marks": 4, "title": "B8. Successor-state axioms",
         "prompt": "A door can be opened, closed, locked and unlocked. The initial situation and precondition axioms are loaded. Write successor-state axioms for `is_open(S)` (open_door makes it true, close_door false) and `locked(S)` (lock makes it true, unlock false). Write both kinds of rules.",
         "kb": DOOR_POSS, "stub": "is_open([open_door|S]).\n",
         "solution": DOOR_SSA + "\n",
         "tests": [{"goal": "is_open([open_door, unlock])", "expect": True}, {"goal": "locked([open_door, unlock])", "expect": False}],
         "hidden": [{"label": "open persists over other actions", "goal": "is_open([unlock, open_door, unlock])", "expect": True},
                    {"label": "close ends open", "goal": "is_open([close_door, open_door, unlock])", "expect": False},
                    {"label": "locked persists from the start", "goal": "locked([close_door, open_door])", "expect": True},
                    {"label": "a full possible sequence", "goal": "poss(lock, [close_door, open_door, unlock])", "expect": True}]},
        {"id": "m_useless", "type": "selfmark", "marks": 2, "title": "B9. useless/2",
         "prompt": "For the door domain, write at least two rules for `useless(A, Actions)` and explain in one sentence what useless rules are for.",
         "model": "useless(close_door, [open_door|_]).\nuseless(open_door, [close_door|_]).\nuseless(unlock, [lock|_]).\nuseless(lock, [unlock|_]).\n% They tell the planner to skip an action that just undoes the previous one,\n% pruning branches of the search without losing any reachable goal.",
         "points": [["At least two correct rules that match the most recent action at the head of the list", 1],
                    ["Explanation: prune redundant branches of the planner's search", 1]]},
        {"id": "m_trace", "type": "sc", "marks": 3, "title": "B10. Tracing preconditions",
         "prompt": "Use the door domain with correct successor-state axioms (shown) to answer each question.",
         "program": DOOR_POSS + "\n" + DOOR_SSA,
         "rows": [
             {"goal": "poss(open_door, [])", "expect": False, "why": "The door is locked initially."},
             {"goal": "poss(open_door, [unlock])", "expect": True, "why": "Unlocked and closed."},
             {"goal": "poss(lock, [open_door, unlock])", "expect": False, "why": "You cannot lock an open door."},
         ]},
        {"id": "m_bn", "type": "bn", "marks": 4, "title": "B11. Bayesian network",
         "prompt": "Use the late-for-class network.", "edges": "R → T, T → L, A → L", "net": NET_LATE,
         "parts": [
             {"ask": "P(R=f, T=f, A=f, L=f)", "query": {"R": "f", "T": "f", "A": "f", "L": "f"}},
             {"ask": "P(T=t | R=f, A=t)", "query": {"T": "t"}, "evidence": {"R": "f", "A": "t"}},
             {"ask": "P(L=t | T=t)", "query": {"L": "t"}, "evidence": {"T": "t"}},
         ]},
    ],
}

TOPICS = [QUERIES, BACKCHAIN, TERMS, RECURSION, CSP, NLU, PLANNING, BAYES]


# ====================================================================== exam-level twins
# Each item below matches one question type from the official sample midterms and sample final
# (same skill, format and difficulty) but uses new knowledge bases, predicates and values.
# Items marked "exam": True are tagged "Exam level" on the page and can be drilled on their own.

BLOCKS = """on(c1, c2).
on(c4, c5).
on(c3, c4).
on(c7, c6).
on(c8, c7).
just_left(c2, c5).
just_left(c5, c6).
above(X, Y) :- on(X, Y).
above(X, Y) :- on(X, Z), above(Z, Y).
left(X, Y) :- just_left(X, Y).
left(X, Y) :- above(X, Z), left(Z, Y).
left(X, Y) :- above(Y, Z), left(X, Z).
left(X, Y) :- just_left(X, Z), left(Z, Y)."""

MOCK_BLOCKS = """on(d2, d1).
on(d3, d2).
on(d6, d5).
just_left(d1, d4).
just_left(d4, d5).
above(X, Y) :- on(X, Y).
above(X, Y) :- on(X, Z), above(Z, Y).
left(X, Y) :- just_left(X, Y).
left(X, Y) :- above(X, Z), left(Z, Y).
left(X, Y) :- just_left(X, Z), left(Z, Y)."""

INTERVALS = """precedes(t2, t3).
precedes(t3, t4).
opens(t1, t2).
inside(t5, t3).
precedes(A, C) :- inside(A, B), precedes(B, C).
precedes(A, C) :- precedes(A, B), precedes(B, C).
inside(A, B) :- opens(A, B).
inside(A, C) :- opens(A, B), inside(B, C)."""

TRACE_DEMOS.update({
    "intervals": {"title": "Exam level: time intervals", "first_only": True, "program": INTERVALS, "query": "precedes(t1, t4)."},
    "mem_rec": {"title": "Exam level: member, recursive version", "program": "mem(X, [X|_]).\nmem(X, [_|T]) :- mem(X, T).", "query": "mem(g, [b, c, g, h])."},
    "mem_app": {"title": "Exam level: member through append", "program": "app([], L, L).\napp([H|T], L, [H|R]) :- app(T, L, R).\nmem2(X, L) :- app(_, [X|_], L).", "query": "mem2(g, [b, c, g, h])."},
    "reach": {"title": "Exam level: a query that fails", "program": """start(oslo).
link(oslo, rome).
link(paris, lyon).
link(lyon, nice).
reach(X) :- start(X).
reach(Z) :- link(Y, Z), reach(Y).""", "query": "reach(nice)."},
    "blocks_above": {"title": "Exam level: above/2 in the blocks world", "program": BLOCKS, "query": "above(c3, c5)."},
    "blocks_left": {"title": "Exam level: left/2 in the blocks world", "program": BLOCKS, "query": "left(c1, c6)."},
    "mock_above": {"title": "Mock exam 5(a): model tree", "program": MOCK_BLOCKS, "query": "above(d3, d1)."},
    "mock_left": {"title": "Mock exam 5(b): model tree", "program": MOCK_BLOCKS, "query": "left(d3, d4)."},
})

TREE_POINTS = [["Every node is the whole remaining query, and clauses are tried in program order, leftmost goal first", 1],
               ["Edges carry the values retrieved for variables (for example `Z = c4`), with renamed variables where names clash", 1],
               ["Failed branches end in ✗ and backtracking is shown with dashed lines", 1],
               ["The final answer (yes or no) matches the model tree", 1]]

# ---------------------------------------------------------------- queries (sample final Q1, midterms Q1)

KB_BUS = """% bus(Company, From, To, Leave, Return, Price): a return trip
bus(redline, toronto, montreal, 1215, 1220, 70).
bus(maple, toronto, montreal, 1215, 1220, 95).
bus(northway, toronto, montreal, 1215, 1220, 85).
bus(maple, toronto, ottawa, 1215, 1220, 40).
bus(northway, toronto, montreal, 1216, 1220, 50)."""
KB_BUS2 = """bus(redline, toronto, montreal, 1215, 1220, 70).
bus(maple, toronto, montreal, 1215, 1220, 75).
bus(northway, toronto, montreal, 1215, 1220, 85)."""
KB_BUS3 = """bus(redline, toronto, montreal, 1215, 1221, 30).
bus(maple, toronto, montreal, 1215, 1220, 79).
bus(maple, toronto, montreal, 1215, 1220, 60).
bus(northway, toronto, montreal, 1215, 1220, 80)."""

KB_TRIP = """% stay(Hotel, City, RoomType, Arrive, Leave, TotalPrice)
stay(royal, montreal, single, 1220, 1224, 400).
stay(maple_inn, montreal, single, 1220, 1224, 320).
stay(maple_inn, montreal, double, 1220, 1224, 280).
stay(harbour, quebec, single, 1220, 1224, 250).
% ticket(City, Date, Event, Price)
ticket(montreal, 1221, jazz, 60).
ticket(montreal, 1221, jazz, 45).
ticket(montreal, 1222, hockey, 120).
ticket(montreal, 1222, hockey, 90).
ticket(montreal, 1223, jazz, 20)."""
KB_TRIP2 = """stay(royal, montreal, single, 1220, 1224, 300).
stay(maple_inn, montreal, single, 1220, 1224, 320).
ticket(montreal, 1221, jazz, 60).
ticket(montreal, 1222, hockey, 100).
ticket(montreal, 1222, hockey, 70)."""

KB_BOOKS = """% sells(Shop, Author, Title, Price)
sells(pages, herbert, dune, 18).
sells(inkwell, herbert, dune, 22).
sells(pages, le_guin, earthsea, 15).
sells(inkwell, herbert, chapterhouse, 25).
sells(nook, herbert, dune, 12).
sells(nook, le_guin, earthsea, 14).
% lives(Person, City)
lives(ann, toronto). lives(raj, ottawa). lives(li, kingston).
% ships(Shop, City, Cost)
ships(pages, toronto, 5). ships(pages, ottawa, 9). ships(pages, kingston, 15).
ships(inkwell, toronto, 3). ships(inkwell, ottawa, 4).
ships(nook, toronto, 20). ships(nook, ottawa, 6). ships(nook, halifax, 2)."""
KB_BOOKS2 = """sells(pages, herbert, dune, 10).
sells(inkwell, herbert, dune, 27).
sells(inkwell, herbert, chapterhouse, 25).
sells(pages, herbert, chapterhouse, 25).
sells(nook, herbert, whipping_star, 9).
lives(ann, toronto). lives(raj, ottawa).
ships(pages, toronto, 5). ships(pages, ottawa, 9). ships(pages, kingston, 1).
ships(inkwell, toronto, 3). ships(inkwell, ottawa, 2)."""

KB_STOCK = """% stock(ItemID, Type, Quantity): items in the store (0 means sold out)
stock(i101, tablet, 4).
stock(i102, tablet, 7).
stock(i103, tablet, 2).
stock(p201, printer, 1).
stock(p202, printer, 0).
stock(p203, printer, 5).
% made(ItemID, Company, Year)
made(i101, lenovo, 2019).
made(i102, lenovo, 2020).
made(i103, apple, 2020).
made(p201, brother, 2016).
made(p202, epson, 2014).
made(p203, hp, 2021)."""
KB_STOCK2 = """stock(i101, tablet, 0).
stock(i102, tablet, 3).
stock(t9, tablet, 1).
stock(p201, printer, 1).
stock(p202, printer, 2).
made(i101, lenovo, 2019).
made(i102, lenovo, 2020).
made(t9, acer, 2010).
made(p201, brother, 2015).
made(p202, epson, 2018)."""

QUERIES["exercises"] += [
    {"id": "qx_only_bus", "kind": "query", "exam": True, "title": "The only company",
     "prompt": "Find the only bus company C that offers a return trip from toronto to montreal leaving on 1215 and returning on 1220 for a price below 80. If two or more companies qualify, the query must fail. Use only the given predicate, equality, arithmetic and comparisons.",
     "kb": KB_BUS, "stub": "?- \n",
     "solution": "?- bus(C, toronto, montreal, 1215, 1220, P), P < 80, not (bus(C2, toronto, montreal, 1215, 1220, P2), P2 < 80, not C2 = C).",
     "hints": ["Find a company C with a cheap enough trip, then say there is no **other** company with one.", "Inside the not: the same trip for C2, P2 < 80, and `not C2 = C`."],
     "tests": [{"vars": ["C"], "expect": "[redline]"}],
     "hidden": [{"label": "two companies qualify, so no answer", "kb": KB_BUS2, "vars": ["C"], "expect": "[]"},
                {"label": "one company with two cheap trips is still the only one; other dates do not count", "kb": KB_BUS3, "vars": ["C"], "expect": "[maple]"}],
     "wrong": ["?- bus(C, toronto, montreal, 1215, 1220, P), P < 80."]},
    {"id": "qx_package", "kind": "query", "exam": True, "title": "The cheapest package",
     "prompt": "Find the total price T of the least expensive package in montreal: a single room arriving 1220 and leaving 1224, a jazz ticket on 1221 and a hockey ticket on 1222. No other combination may be cheaper.",
     "kb": KB_TRIP, "stub": "?- \n",
     "solution": "?- stay(_, montreal, single, 1220, 1224, P1), ticket(montreal, 1221, jazz, P2), ticket(montreal, 1222, hockey, P3), T is P1 + P2 + P3, not (stay(_, montreal, single, 1220, 1224, Q1), ticket(montreal, 1221, jazz, Q2), ticket(montreal, 1222, hockey, Q3), Q1 + Q2 + Q3 < T).",
     "hints": ["Build one package and its total T with `is`.", "Then: there is no other package (stay plus both tickets) whose sum is smaller than T."],
     "tests": [{"vars": ["T"], "expect": "[455]"}],
     "hidden": [{"label": "another knowledge base", "kb": KB_TRIP2, "vars": ["T"], "expect": "[430]"}],
     "wrong": ["?- stay(_, montreal, single, 1220, 1224, P1), ticket(montreal, 1221, jazz, P2), ticket(montreal, 1222, hockey, P3), T is P1 + P2 + P3."]},
    {"id": "qx_two_cities", "kind": "query", "exam": True, "title": "Cheap delivery to two cities",
     "prompt": "Which shop S sells dune for a total price (book price plus shipping) below 30 to customers living in at least two different cities? A city counts only if someone lives there.",
     "kb": KB_BOOKS, "stub": "?- \n",
     "solution": "?- sells(S, _, dune, P), ships(S, C1, K1), lives(_, C1), P + K1 < 30, ships(S, C2, K2), lives(_, C2), not C1 = C2, P + K2 < 30.",
     "hints": ["Two shipping goals for the same shop, to cities C1 and C2, with `not C1 = C2`.", "`P + K1 < 30` works directly: comparisons evaluate both sides."],
     "tests": [{"vars": ["S"], "expect": "[inkwell,pages]"}],
     "hidden": [{"label": "another knowledge base", "kb": KB_BOOKS2, "vars": ["S"], "expect": "[pages]"}],
     "wrong": ["?- sells(S, _, dune, P), ships(S, C1, K1), P + K1 < 30, ships(S, C2, K2), not C1 = C2, P + K2 < 30."]},
    {"id": "qx_one_shop", "kind": "query", "exam": True, "title": "Sold by one shop only",
     "prompt": "Which title T written by herbert is sold by exactly one shop?",
     "kb": KB_BOOKS, "stub": "?- \n",
     "solution": "?- sells(S, herbert, T, _), not (sells(S2, herbert, T, _), not S2 = S).",
     "tests": [{"vars": ["T"], "expect": "[chapterhouse]"}],
     "hidden": [{"label": "another knowledge base", "kb": KB_BOOKS2, "vars": ["T"], "expect": "[whipping_star]"}],
     "wrong": ["?- sells(S, herbert, T, _)."]},
    {"id": "qx_stock_sum", "kind": "query", "exam": True, "title": "Total stock of two years",
     "prompt": "How many lenovo tablets made in 2019 and in 2020 are in the store altogether? All lenovo tablets of one year share one item ID. Give the number as N.",
     "kb": KB_STOCK, "stub": "?- \n",
     "solution": "?- stock(I1, tablet, Q1), made(I1, lenovo, 2019), stock(I2, tablet, Q2), made(I2, lenovo, 2020), N is Q1 + Q2.",
     "tests": [{"vars": ["N"], "expect": "[11]"}],
     "hidden": [{"label": "a sold-out year counts as 0", "kb": KB_STOCK2, "vars": ["N"], "expect": "[3]"}]},
    {"id": "qx_oldest_printer", "kind": "query", "exam": True, "title": "The oldest printer",
     "prompt": "Which printer I in the store has the earliest manufacturing year? Stock levels do not matter.",
     "kb": KB_STOCK, "stub": "?- \n",
     "solution": "?- stock(I, printer, _), made(I, _, Y), not (stock(I2, printer, _), made(I2, _, Y2), Y2 < Y).",
     "tests": [{"vars": ["I"], "expect": "[p202]"}],
     "hidden": [{"label": "an older item that is not a printer does not count", "kb": KB_STOCK2, "vars": ["I"], "expect": "[p201]"}],
     "wrong": ["?- stock(I, printer, _), made(I, _, Y), not (made(_, _, Y2), Y2 < Y)."]},
]
QUERIES["quizzes"] += [
    {"exam": True, "ask": "Sample-final style: \"find the only airline ...; the query must be false if two or more airlines qualify\". Which shape does the answer take?",
     "options": ["`flight(A, ...), P < 2000, not (flight(A2, ...), P2 < 2000, not A2 = A)`", "`flight(A, ...), P < 2000, not (flight(A2, ...), P2 < 2000)`, without comparing A2 to A", "`flight(A, ...), P < 2000, flight(A2, ...), P2 < 2000, not A2 = A`, comparing two airlines", "`not (flight(A2, ...), not A2 = A), flight(A, ...), P < 2000`, doing the check first"],
     "answer": 0, "why": "Find one qualifying airline, then say no different airline qualifies. Without the inequality test the airline rules itself out; without the outer not you find airlines that are not the only one; with the not first, the airline variable is still unbound."},
    {"exam": True, "ask": "Sample-final style: the cheapest hotel-plus-tickets package. Why is it wrong to pick the cheapest hotel first and then any tickets?",
     "options": ["Any tickets can be expensive; only the whole sum must have no cheaper rival", "Prolog cannot add three prices from three different predicates in one query", "The cheapest hotel never appears together with a ticket in the same answer", "A not cannot mention two different predicates inside its parentheses"],
     "answer": 0, "why": "The minimum is over the total. Minimising the hotel alone still lets the ticket goals return expensive tickets, giving several totals instead of the least one."},
]

# ---------------------------------------------------------------- terms (list matching, trees, arithmetic)

KB_COUPLES = """% couple(Partner1, Partner2, ListOfChildren); person(First, Last, date(Day, Month, Year), Job)
couple(person(omar, haddad, date(3, 5, 1980), bank), person(lena, haddad, date(3, 5, 1982), bank), []).
couple(person(raj, singh, date(7, 1, 1975), school), person(mei, singh, date(9, 2, 1975), school), [person(arun, singh, date(1, 4, 2001), unemployed)]).
couple(person(tom, berg, date(12, 12, 1990), city), person(ana, berg, date(12, 12, 1990), city), []).
couple(person(paul, roy, date(5, 6, 1988), hospital), person(ida, roy, date(5, 6, 1991), hospital), [])."""
KB_COUPLES2 = """couple(person(al, ng, date(1, 1, 1970), shop), person(bo, ng, date(1, 1, 1971), shop), []).
couple(person(cy, fox, date(2, 2, 1980), shop), person(di, fox, date(2, 2, 1981), farm), []).
couple(person(ed, poe, date(4, 4, 1960), mill), person(fay, poe, date(4, 4, 1961), mill), [person(gus, poe, date(1, 1, 1990), mill)])."""

KB_FAMILY = """couple(person(ali, khan, date(1, 1, 1950), retired), person(sara, khan, date(2, 2, 1952), retired),
       [person(omar, khan, date(3, 3, 1975), bank), person(noor, khan, date(4, 4, 1978), school)]).
couple(person(omar, khan, date(3, 3, 1975), bank), person(lia, khan, date(5, 5, 1976), city),
       [person(zayd, khan, date(6, 6, 2004), unemployed)]).
couple(person(ben, cole, date(7, 7, 1977), shop), person(noor, khan, date(4, 4, 1978), school),
       [person(maya, cole, date(8, 8, 2006), unemployed)]).
couple(person(ted, ross, date(9, 9, 1980), farm), person(eva, ross, date(1, 2, 1981), farm), [])."""

MATCH_LABEL = "Nothing to load: these are pure matching questions"

TERMS["exercises"] += [
    {"id": "tx_match1", "type": "sc", "exam": True, "title": "Can these lists be made identical? (1)",
     "prompt": "For each pair, decide whether the two lists can be made identical, then give the values asked for. On paper you must justify it by rewriting between `,` and `|` notation, for example `[A | [B | C]]` is `[A, B | C]`.",
     "kbLabel": MATCH_LABEL, "program": "true.",
     "rows": [
         {"ask": "`[A | [B | C]]` and `[[p, q], r, s, t]`", "goal": "[A | [B | C]] = [[p, q], r, s, t]", "expect": True, "why": "`[A | [B | C]]` is `[A, B | C]`: A = [p, q], B = r, C = [s, t]."},
         {"ask": "In that pair, what is C?", "goal": "[A | [B | C]] = [[p, q], r, s, t]", "var": "C", "options": ["[s,t]", "[r,s,t]", "t", "[[s,t]]"], "answer": 0, "why": "After A and B take two elements, C is the list of the rest."},
         {"ask": "`[cps721, cps706 | [W | []]]` and `[H | [K, [mth240] | T]]`", "goal": "[cps721, cps706 | [W | []]] = [H | [K, [mth240] | T]]", "expect": True, "why": "The left side is `[cps721, cps706, W]`, the right `[H, K, [mth240] | T]`: H = cps721, K = cps706, W = [mth240], T = []."},
         {"ask": "In that pair, what is W?", "goal": "[cps721, cps706 | [W | []]] = [H | [K, [mth240] | T]]", "var": "W", "options": ["[mth240]", "mth240", "[]", "[[mth240]]"], "answer": 0, "why": "W sits where the right side has the one-element list [mth240]."},
         {"ask": "`[P, Q, [c, Q]]` and `[c, d, [R | [R]]]`", "goal": "[P, Q, [c, Q]] = [c, d, [R | [R]]]", "expect": False, "why": "P = c, Q = d, then `[c, d]` must match `[R, R]`: R = c and R = d at once, impossible."},
     ]},
    {"id": "tx_match2", "type": "sc", "exam": True, "title": "Can these lists be made identical? (2)",
     "prompt": "Same task, harder pairs. Rewrite each side in plain `,` notation as far as possible, then match element by element.",
     "kbLabel": MATCH_LABEL, "program": "true.",
     "rows": [
         {"ask": "`[U, V, U | Z]` and `[m, n, K]`", "goal": "[U, V, U | Z] = [m, n, K]", "expect": True, "why": "U = m, V = n, then the third element: K = m, and Z = []."},
         {"ask": "In that pair, what is Z?", "goal": "[U, V, U | Z] = [m, n, K]", "var": "Z", "options": ["[]", "[m]", "[n]", "[[]]"], "answer": 0, "why": "The right side has exactly three elements, so nothing is left for Z."},
         {"ask": "`[[A | B] | [C | D]]` and `[[k | C], [p, q | [r]], m | [n]]`", "goal": "[[A | B] | [C | D]] = [[k | C], [p, q | [r]], m | [n]]", "expect": True, "why": "First elements: `[A | B] = [k | C]`, so A = k and B = C. The rest: `[C | D] = [[p, q, r], m, n]`, so C = [p, q, r] (and so B too) and D = [m, n]."},
         {"ask": "In that pair, what is B?", "goal": "[[A | B] | [C | D]] = [[k | C], [p, q | [r]], m | [n]]", "var": "B", "options": ["[p,q,r]", "[k]", "[p,q]", "[m,n]"], "answer": 0, "why": "B = C, and C = [p, q | [r]], which is the list [p, q, r]."},
         {"ask": "`[[M | N], N, M]` and `[[h] | [K | L]]`", "goal": "[[M | N], N, M] = [[h] | [K | L]]", "expect": True, "why": "`[M | N] = [h]` gives M = h, N = []. Then `[N, M] = [K | L]`: K = [], L = [h]."},
         {"ask": "In that pair, what is L?", "goal": "[[M | N], N, M] = [[h] | [K | L]]", "var": "L", "options": ["[h]", "h", "[]", "[[],h]"], "answer": 0, "why": "After K takes N (which is []), L is the list holding the last element, M = h."},
     ]},
    {"id": "tx_sum_sq", "exam": True, "title": "sum_squares/2 without helpers",
     "prompt": "`sum_squares(N, S)` is true if S = 1² + 2² + ... + N² for a positive integer N. For example `sum_squares(3, S)` gives S = 14, and `sum_squares(2, 6)` must answer no. Write it recursively with arithmetic only: no helper predicates. Watch the order of the arithmetic and the recursive call.",
     "kb": "", "stub": "sum_squares(1, 1).\n",
     "solution": "sum_squares(1, 1).\nsum_squares(N, S) :- N > 1, N1 is N - 1, sum_squares(N1, S1), S is S1 + N * N.\n",
     "hints": ["Compute N1 is N - 1 before the recursive call, and S after it.", "Guard the recursive clause with N > 1, or asking for more answers recurses below 1 forever."],
     "tests": [{"goal": "sum_squares(3, S)", "vars": ["S"], "expect": "[14]"}, {"goal": "sum_squares(2, 6)", "expect": False}],
     "hidden": [{"label": "one answer only, then no (does not loop)", "goal": "sum_squares(4, S)", "vars": ["S"], "expect": "[30]", "ordered": True},
                {"label": "verifies a correct value", "goal": "sum_squares(1, 1)", "expect": True},
                {"label": "larger N", "goal": "sum_squares(10, S)", "vars": ["S"], "expect": "[385]"}]},
    {"id": "tx_mod_list", "exam": True, "title": "mod_list/3, element by element",
     "prompt": "`mod_list(L1, L2, L3)`: the n-th element of L3 is the n-th element of L1 mod the n-th element of L2, or the constant `none` when that divisor is 0. Lists of different length make it fail. For example `mod_list([7, 9, 4], [2, 0, 5], L)` gives `L = [1, none, 4]`.",
     "kb": "", "stub": "mod_list([], [], []).\n",
     "solution": "mod_list([], [], []).\nmod_list([_|T1], [0|T2], [none|T3]) :- mod_list(T1, T2, T3).\nmod_list([X|T1], [Y|T2], [Z|T3]) :- not Y = 0, Z is X mod Y, mod_list(T1, T2, T3).\n",
     "hints": ["Two recursive clauses: divisor 0, and divisor not 0. Say so with `not Y = 0`, or backtracking reaches `X mod 0`."],
     "tests": [{"goal": "mod_list([7, 9, 4], [2, 0, 5], L)", "vars": ["L"], "expect": "[[1,none,4]]"}, {"goal": "mod_list([1, 2], [1, 2, 3], _)", "expect": False}],
     "hidden": [{"label": "exactly one answer", "goal": "mod_list([0, 8, 6], [3, 0, 4], L)", "vars": ["L"], "expect": "[[0,none,2]]", "ordered": True},
                {"label": "empty lists", "goal": "mod_list([], [], L)", "vars": ["L"], "expect": "[[]]"}]},
    {"id": "tx_min_tree", "exam": True, "title": "min_tree/3 of two trees",
     "prompt": "Trees are `tree(Element, Left, Right)` or `void`. `min_tree(T1, T2, Tmin)` takes two trees of integers with the same shape and gives the tree whose nodes are the smaller of the two corresponding nodes. Trees of different shape make it fail. No helper or library predicates.",
     "kb": "", "stub": "min_tree(void, void, void).\n",
     "solution": "min_tree(void, void, void).\nmin_tree(tree(X, L1, R1), tree(Y, L2, R2), tree(X, L, R)) :- X =< Y, min_tree(L1, L2, L), min_tree(R1, R2, R).\nmin_tree(tree(X, L1, R1), tree(Y, L2, R2), tree(Y, L, R)) :- X > Y, min_tree(L1, L2, L), min_tree(R1, R2, R).\n",
     "hints": ["Two node clauses, one for X =< Y and one for X > Y: that replaces a min helper.", "Different shapes fail on their own: void never matches tree(...)."],
     "tests": [{"goal": "min_tree(tree(4, tree(9, void, void), void), tree(6, tree(2, void, void), void), T)", "vars": ["T"], "expect": "[tree(4,tree(2,void,void),void)]"},
               {"goal": "min_tree(tree(1, void, tree(3, void, void)), tree(5, tree(7, void, void), void), _)", "expect": False}],
     "hidden": [{"label": "equal values, one answer", "goal": "min_tree(tree(5, void, void), tree(5, void, void), T)", "vars": ["T"], "expect": "[tree(5,void,void)]", "ordered": True},
                {"label": "negative numbers, deeper tree", "goal": "min_tree(tree(-1, tree(0, void, void), tree(8, void, tree(3, void, void))), tree(-4, tree(2, void, void), tree(8, void, tree(-3, void, void))), T)", "vars": ["T"], "expect": "[tree(-4,tree(0,void,void),tree(8,void,tree(-3,void,void)))]"}]},
    {"id": "tx_inner", "exam": True, "title": "inner/2: count the non-leaf nodes",
     "prompt": "With trees `tree(E, L, R)` and `void`, `inner(T, N)` is true if N is the number of nodes of T that have at least one non-empty child. For example `inner(tree(a, tree(b, tree(d, void, void), void), tree(c, void, void)), N)` gives N = 2.",
     "kb": "", "stub": "inner(void, 0).\n",
     "solution": "inner(void, 0).\ninner(tree(_, void, void), 0).\ninner(tree(_, L, R), N) :- not (L = void, R = void), inner(L, NL), inner(R, NR), N is NL + NR + 1.\n",
     "hints": ["Three cases: the empty tree, a leaf (both children void), and a node with some child.", "Make the last case exclude leaves, or a leaf is counted again on backtracking."],
     "tests": [{"goal": "inner(tree(a, tree(b, tree(d, void, void), void), tree(c, void, void)), N)", "vars": ["N"], "expect": "[2]"},
               {"goal": "inner(tree(a, void, tree(b, void, void)), 3)", "expect": False}],
     "hidden": [{"label": "one answer only", "goal": "inner(tree(a, void, tree(b, void, void)), N)", "vars": ["N"], "expect": "[1]", "ordered": True},
                {"label": "a single leaf has none", "goal": "inner(tree(x, void, void), N)", "vars": ["N"], "expect": "[0]", "ordered": True}]},
    {"id": "tx_heap", "exam": True, "title": "heap/1: verify a tree property",
     "prompt": "In a max-heap tree every node is greater than or equal to the elements of its non-empty children, and both subtrees are heaps. Write `heap(T)` for trees `tree(E, L, R)` / `void` of integers. Consider separately the cases where a child is empty.",
     "kb": "", "stub": "heap(void).\n",
     "solution": "heap(void).\nheap(tree(E, L, R)) :- ok_child(E, L), ok_child(E, R), heap(L), heap(R).\nok_child(_, void).\nok_child(E, tree(C, _, _)) :- E >= C.\n",
     "hints": ["A helper that compares E with the root of a child (and accepts void) keeps the rule short. If you use one, write it."],
     "tests": [{"goal": "heap(tree(9, tree(4, tree(1, void, void), void), tree(7, void, void)))", "expect": True},
               {"goal": "heap(tree(3, void, tree(5, void, void)))", "expect": False}],
     "hidden": [{"label": "a violation deeper down", "goal": "heap(tree(9, tree(4, void, tree(6, void, void)), void))", "expect": False},
                {"label": "equal values are allowed", "goal": "heap(tree(5, tree(5, void, void), tree(5, void, void)))", "expect": True},
                {"label": "a valid tree with one-sided nodes", "goal": "heap(tree(8, void, tree(6, tree(2, void, void), void)))", "expect": True}]},
    {"id": "tx_couples", "kind": "query", "exam": True, "title": "Couples: a query on nested terms",
     "prompt": "couple(P1, P2, Children) with people as `person(First, Last, date(Day, Month, Year), Job)`. Find the surnames L (take P1's surname) of couples **without children** where both partners work for the same employer and were born on the same day and month, but in different years.",
     "kb": KB_COUPLES, "stub": "?- \n",
     "solution": "?- couple(person(_, L, date(D, M, Y1), J), person(_, _, date(D, M, Y2), J), []), not Y1 = Y2.",
     "hints": ["Match the structure in the goal itself: shared D, M and J, the empty list for the children.", "Different years: `not Y1 = Y2` after both are bound."],
     "tests": [{"vars": ["L"], "expect": "[haddad,roy]"}],
     "hidden": [{"label": "another knowledge base", "kb": KB_COUPLES2, "vars": ["L"], "expect": "[ng]"}]},
    {"id": "tx_related", "exam": True, "title": "related/2 from family terms",
     "prompt": "Using the couple facts, define `parent(P, C)` (first names: P is either partner of a couple and C is in its children list), `ancestor(A, X)`, and `related(X, Y)`: X and Y are different people with a common ancestor. Write `mem/2` yourself if you need membership.",
     "kb": KB_FAMILY, "kbOpen": False, "stub": "parent(P, C) :- \n    fail.\n",
     "solution": "mem(X, [X|_]).\nmem(X, [_|T]) :- mem(X, T).\nparent(P, C) :- couple(person(P, _, _, _), _, Kids), mem(person(C, _, _, _), Kids).\nparent(P, C) :- couple(_, person(P, _, _, _), Kids), mem(person(C, _, _, _), Kids).\nancestor(A, X) :- parent(A, X).\nancestor(A, X) :- parent(A, Z), ancestor(Z, X).\nrelated(X, Y) :- ancestor(A, X), ancestor(A, Y), not X = Y.\n",
     "hints": ["Two parent rules, one per partner position.", "related: some A is an ancestor of both, and X and Y differ."],
     "tests": [{"goal": "parent(noor, C)", "vars": ["C"], "expect": "[maya]"}, {"goal": "related(zayd, maya)", "expect": True}],
     "hidden": [{"label": "siblings are related", "goal": "related(omar, noor)", "expect": True},
                {"label": "nobody is related to themselves", "goal": "related(zayd, zayd)", "expect": False},
                {"label": "no common ancestor", "goal": "related(ted, maya)", "expect": False},
                {"label": "grandparent is an ancestor", "goal": "ancestor(sara, X)", "vars": ["X"], "expect": "[omar,noor,zayd,maya]"}]},
]
TERMS["quizzes"] += [
    {"exam": True, "ask": "Can `[X, Y | Z]` and `[a]` be made identical?",
     "options": ["No: the left side needs at least two elements and `[a]` has only one", "Yes, with X = a, Y = [] and Z = [], since empty lists fill the gap", "Yes, with X = a and both Y and Z simply left unbound", "Yes, with X = a, Y = a and Z = [] after the variables are renamed"],
     "answer": 0, "why": "`[X, Y | Z]` is `[X | [Y | Z]]`; matching `[a | []]` needs `[Y | Z] = []`, which fails.",
     "tau": {"program": "", "goal": "[X, Y | Z] = [a]", "vars": [], "expect": "[]"}},
    {"exam": True, "ask": "Sample-final style: a factorial-like predicate \"with no auxiliary predicates\". Which recursive clause is right?",
     "options": ["`f(N, R) :- N > 1, N1 is N - 1, f(N1, R1), R is N * R1.`", "`f(N, R) :- N > 1, R is N * R1, N1 is N - 1, f(N1, R1).`", "`f(N, R) :- N > 1, f(N - 1, R1), R is N * R1.`, passing N - 1 directly", "`f(N, R) :- N > 1, N1 is N - 1, R is N * R1, f(N1, R1).`"],
     "answer": 0, "why": "R1 must have a value before `R is N * R1` runs, so the recursive call comes first; and N1 must be computed with `is`, because `N - 1` passed as an argument is just a term that never equals 1.",
     "tau": {"program": "f(1, 1).\nf(N, R) :- N > 1, N1 is N - 1, f(N1, R1), R is N * R1.", "goal": "f(5, R)", "vars": ["R"], "expect": "[120]"}},
]

# ---------------------------------------------------------------- recursion (midterm list programs)

RECURSION["exercises"] += [
    {"id": "rx_teens", "exam": True, "title": "teens/2: filter a range",
     "prompt": "`teens(L1, L2)` is true if L2 holds, in order, the numbers n of L1 with 13 ≤ n ≤ 19. All numbers in L1 are distinct. `teens([40, 13, 20, 17], X)` gives `X = [13, 17]`; `teens([5, 99], X)` gives `X = []`; `teens([14, 25, 2004], [14, 2004])` must answer no. Write any helper you use.",
     "kb": "", "stub": "teens([], []).\n",
     "solution": "teens([], []).\nteens([X|T], [X|R]) :- X >= 13, X =< 19, teens(T, R).\nteens([X|T], R) :- not (X >= 13, X =< 19), teens(T, R).\n",
     "hints": ["Keep X when it is in range; skip it when it is not. Make the two cases exclusive."],
     "tests": [{"goal": "teens([40, 13, 20, 17], X)", "vars": ["X"], "expect": "[[13,17]]"}, {"goal": "teens([14, 25, 2004], [14, 2004])", "expect": False}],
     "hidden": [{"label": "nothing in range", "goal": "teens([5, 99], X)", "vars": ["X"], "expect": "[[]]", "ordered": True},
                {"label": "boundaries included, one answer", "goal": "teens([19, 12, 13], X)", "vars": ["X"], "expect": "[[19,13]]", "ordered": True}]},
    {"id": "rx_merge", "exam": True, "title": "merge_desc/4: merge and count",
     "prompt": "L1 and L2 are lists sorted in **decreasing** order. `merge_desc(L1, L2, R, N)` is true if R is the decreasing list of all their elements (repeats kept) and N is its length. `merge_desc([30, 5], [100, 10], R, N)` gives `R = [100, 30, 10, 5]`, `N = 4`. Write any helper you use.",
     "kb": "", "stub": "merge_desc([], L, L, N) :- \n    fail.\n",
     "solution": "merge_desc(L1, L2, R, N) :- mrg(L1, L2, R), cnt(R, N).\nmrg([], L, L).\nmrg([H|T], [], [H|T]).\nmrg([X|T1], [Y|T2], [X|R]) :- X >= Y, mrg(T1, [Y|T2], R).\nmrg([X|T1], [Y|T2], [Y|R]) :- X < Y, mrg([X|T1], T2, R).\ncnt([], 0).\ncnt([_|T], N) :- cnt(T, N1), N is N1 + 1.\n",
     "hints": ["Compare the two heads and put the larger one first.", "Count the result with a separate helper, or count while merging."],
     "tests": [{"goal": "merge_desc([30, 5], [100, 10], R, N)", "vars": ["R", "N"], "expect": "[[[100,30,10,5],4]]"},
               {"goal": "merge_desc([2, 1], [30, 2], [30, 2, 1], 5)", "expect": False}],
     "hidden": [{"label": "repeats kept, one answer", "goal": "merge_desc([77, 10, 9], [25, 9], R, N)", "vars": ["R", "N"], "expect": "[[[77,25,10,9,9],5]]", "ordered": True},
                {"label": "one list empty", "goal": "merge_desc([], [3, 1], R, N)", "vars": ["R", "N"], "expect": "[[[3,1],2]]", "ordered": True}]},
    {"id": "rx_adjacent", "exam": True, "title": "adjacent/3 two ways",
     "prompt": "`adjacent(X, Y, L)`: X is immediately followed by Y somewhere in L. Write it twice: `adj1/3` recursively without append, and `adj2/3` using append (write `app/3`, the course's append, yourself). Then think: which one does less work on a long list?",
     "kb": "", "stub": "adj1(X, Y, [X, Y|_]).\n",
     "solution": "adj1(X, Y, [X, Y|_]).\nadj1(X, Y, [_|T]) :- adj1(X, Y, T).\napp([], L, L).\napp([H|T], L, [H|R]) :- app(T, L, R).\nadj2(X, Y, L) :- app(_, [X, Y|_], L).\n",
     "explain": "Both scan the list from the left, so both take time proportional to the position of the pair. adj2 adds the work of building each prefix inside app, so adj1 does fewer steps.",
     "tests": [{"goal": "adj1(b, c, [a, b, c, d])", "expect": True}, {"goal": "adj2(b, c, [a, b, c, d])", "expect": True}],
     "hidden": [{"label": "adj1: order matters", "goal": "adj1(c, b, [a, b, c])", "expect": False},
                {"label": "adj2: order matters", "goal": "adj2(c, b, [a, b, c])", "expect": False},
                {"label": "adj2 finds all pairs", "goal": "adj2(X, Y, [p, q, r])", "vars": ["X", "Y"], "expect": "[[p,q],[q,r]]"},
                {"label": "app works", "goal": "app([1], [2], L)", "vars": ["L"], "expect": "[[1,2]]"}]},
]
RECURSION["quizzes"] += [
    {"exam": True, "ask": "member written with append, `mem2(X, L) :- app(_, [X|_], L).`, versus the recursive member. On a list of n elements where X is last, how do their running times compare?",
     "options": ["Both grow in proportion to n, but mem2 does more steps, as app builds each prefix", "mem2 is faster, because append jumps straight to the right position in the list", "The recursive member grows with n squared, while mem2 grows only in proportion to n", "They take exactly the same number of steps, because app and member are really one program"],
     "answer": 0, "why": "Each tries positions from the left. app does extra work for every prefix element, so the append version is slower by a constant factor. Play both trees in the back-chaining topic to compare."},
]

# ---------------------------------------------------------------- CSPs (midterm 1 Q6, midterm 2 Q5, final Q7)

CSP["exercises"] += [
    {"id": "cx_dogs", "exam": True, "title": "Owners and dogs",
     "prompt": "Four owners (Nina, Omar, Pia, Raj) each have one dog (Ace, Bo, Cleo, Duke) aged 1, 2, 3 and 4, all different. Clues: (1) Bo is not the youngest. (2) Omar adopted Ace as a newborn two years ago. (3) Pia's dog will be 4 on its next birthday. (4) Duke is younger than Cleo. (5) Raj's dog is the youngest. (6) Bo is older than Pia's dog. Variables stand for ages: an owner's variable is the age of their dog. Write `solve([Nina, Omar, Pia, Raj, Ace, Bo, Cleo, Duke])` with smart interleaving, using age/1 (given). Write any helper you use.",
     "kb": "age(1). age(2). age(3). age(4).", "stub": "solve([Nina, Omar, Pia, Raj, Ace, Bo, Cleo, Duke]) :- \n    fail.\n",
     "solution": "solve([Nina, Omar, Pia, Raj, Ace, Bo, Cleo, Duke]) :-\n    Ace = 2, Omar = Ace,                  % (2)\n    Pia = 3,                              % (3)\n    Raj = 1,                              % (5)\n    age(Nina), diff([Nina, Omar, Pia, Raj]),\n    age(Bo), not Bo = 1, Bo > Pia,        % (1), (6)\n    age(Cleo), age(Duke), Duke < Cleo,    % (4)\n    diff([Ace, Bo, Cleo, Duke]).\ndiff([]).\ndiff([X|T]) :- not mem(X, T), diff(T).\nmem(X, [X|_]).\nmem(X, [_|T]) :- mem(X, T).\n",
     "hints": ["Clues 2, 3 and 5 fix values outright: set them with `=` instead of generating.", "Owner ages and dog ages are both permutations of 1 to 4: two all-different constraints."],
     "tests": [{"goal": "solve(X)", "vars": ["X"], "expect": "[[4,2,3,1,2,4,3,1]]"}],
     "hidden": [{"label": "exactly one solution", "goal": "findall(X, solve(X), L), length(L, K)", "vars": ["K"], "expect": "[1]"}]},
    {"id": "cx_bee", "exam": True, "title": "BEE + BEE = SEA",
     "prompt": "Solve BEE + BEE = SEA (distinct digits, no leading zeros) with `solve([B, E, S, A])` and the given dig/1. Use carries computed from the columns (the dependency graph: each sum digit is computed from the two digits and the carry to its right), and implement `all_diff/1`. A step limit checks that you interleave.",
     "kb": DIGITS, "stub": "solve([B, E, S, A]) :- \n    fail.\n",
     "solution": "solve([B, E, S, A]) :-\n    dig(E), A is (E + E) mod 10, C1 is (E + E) // 10,      % units\n    E =:= (E + E + C1) mod 10, C2 is (E + E + C1) // 10,  % tens: E + E + C1 ends in E\n    dig(B), B > 0, S is B + B + C2, S < 10,               % hundreds, no carry out\n    all_diff([B, E, S, A]).\nall_diff([]).\nall_diff([X|T]) :- not member(X, T), all_diff(T).\n",
     "hints": ["Units: E + E gives A and carry C1. Tens: E + E + C1 must end in E again. Hundreds: B + B + C2 is S, with no carry out."],
     "tests": [{"goal": "solve(X)", "vars": ["X"], "expect": "[[1,9,3,8],[2,9,5,8],[3,9,7,8]]", "limit": 20000}],
     "hidden": [{"label": "rejects an assignment with a repeated digit", "goal": "solve([4, 9, 9, 8])", "expect": False, "limit": 20000},
                {"label": "exactly three solutions, found with little search", "goal": "findall(X, solve(X), L), length(L, K)", "vars": ["K"], "expect": "[3]", "limit": 20000}]},
]
CSP["quizzes"] += [
    {"exam": True, "ask": "In ONE + ONE = TWO style questions the dependency graph has an edge from var1 to var2 \"if var1 is calculated from var2\". In SEE + SEA = PLAY, where do the edges from Y go?",
     "options": ["From Y to E and to A, since Y is (E + A) mod 10", "From E and A to Y, since they are generated after Y", "From Y to S, because S is the leading digit of both numbers", "Nowhere: Y is generated by dig/1 like every other letter"],
     "answer": 0, "why": "Y is computed from the units column, so it depends on E and A, which must be generated first."},
]

# ---------------------------------------------------------------- back-chaining trees (all three papers)

BACKCHAIN["exercises"] += [
    {"id": "bx_intervals", "type": "selfmark", "exam": True, "trace": "intervals", "code": INTERVALS, "title": "Draw the tree: time intervals",
     "prompt": "precedes(A, B): interval A comes before B; opens(A, B): A starts together with B and ends inside it; inside(A, B): A lies strictly inside B. Draw the evaluation tree for `?- precedes(t1, t4).` until the first answer, with every step, the values retrieved, ✗ for failures and dashed lines for backtracking. Then compare with the model.",
     "modelText": "The model tree is below: step through it or look at the end state.", "points": TREE_POINTS},
    {"id": "bx_reach", "type": "selfmark", "exam": True, "trace": "reach", "code": TRACE_DEMOS["reach"]["program"], "title": "Draw the tree: a failing query",
     "prompt": "Draw the evaluation tree for `?- reach(nice).` Every branch fails here, so show each ✗ and every backtracking step until Prolog answers no.",
     "modelText": "The model tree is below.", "points": TREE_POINTS},
    {"id": "bx_member2", "type": "selfmark", "exam": True, "trace": "mem_app", "code": TRACE_DEMOS["mem_app"]["program"], "title": "Draw the tree: member through append",
     "prompt": "Draw the evaluation tree for `?- mem2(g, [b, c, g, h]).` with mem2 defined through append. Then play the recursive version's tree in the notes and compare: which needs more steps on a long list?",
     "modelText": "The model tree is below. The recursive member reaches g in fewer steps: the append version also builds the prefix.", "points": TREE_POINTS},
    {"id": "bx_blocks", "type": "selfmark", "exam": True, "trace": "blocks_left", "code": BLOCKS, "title": "Draw the tree: left/2 in the blocks world",
     "prompt": "Blocks world: on(X, Y) means X sits directly on Y; above(X, Y) that X is somewhere above Y; just_left(X, Y) that X and Y are on the table and X is immediately left of Y; left(X, Y) that X is somewhere to the left of Y. Draw the tree for `?- left(c1, c6).` Plan it on rough paper first: it is long.",
     "modelText": "The model tree is below.", "points": TREE_POINTS},
]
BACKCHAIN["notes"] += r"""
## Exam-level trees
These are the shapes the sample papers use: time intervals, member written two ways, a backward search that fails, and the blocks world. Here are two of them; the exercises below have the rest.

TRACE: mem_rec

TRACE: blocks_above
"""
BACKCHAIN["quizzes"] += [
    {"exam": True, "ask": "With the interval program, `?- precedes(t1, t5).` fails. Which single rule, added right after the first precedes rule, makes it provable? (t5 is inside t3, and t1 opens t2, which precedes t3.)",
     "options": ["`precedes(A, C) :- precedes(A, B), inside(C, B).`", "`precedes(A, C) :- inside(C, A).`, so an inner interval follows its outer one", "`inside(A, C) :- inside(A, B), inside(B, C).`, so inside is transitive", "`precedes(A, C) :- opens(A, C).`, so opening an interval counts as preceding it"],
     "answer": 0, "why": "t1 precedes t3 (it is inside t2, which precedes t3), and t5 lies inside t3, so t1 precedes t5. The rule says: if X precedes Y and Z is inside Y, then X precedes Z. It must go before the left-recursive rule (where the sample paper leaves a gap), or Prolog loops first.",
     "tau": {"program": INTERVALS.replace("inside(A, B) :- opens(A, B).", "inside(A, B) :- opens(A, B).").replace("precedes(A, C) :- precedes(A, B), precedes(B, C).", "precedes(A, C) :- precedes(A, B), inside(C, B).\nprecedes(A, C) :- precedes(A, B), precedes(B, C)."), "goal": "once(precedes(t1, t5))", "vars": [], "expect": "[true]"}},
    {"exam": True, "ask": "In the `reach(nice)` program the recursive rule is `reach(Z) :- link(Y, Z), reach(Y).` Why does `?- reach(nice).` answer no instead of looping?",
     "options": ["The link goal comes first, so each call moves back along a real link and the chain ends at paris", "Prolog notices that nice is not the start city and stops right away", "The first rule `reach(X) :- start(X).` fails, so the second rule is never tried", "A not inside the rule stops the search once a city has been visited"],
     "answer": 0, "why": "link(Y, nice) gives Y = lyon, link(Y, lyon) gives paris, and nothing links into paris, so every branch fails and Prolog answers no. With reach(Y) first the rule would be left-recursive and loop."},
]

# ---------------------------------------------------------------- NLU (sample final Q6)

NLU["exercises"] += [
    {"id": "nx_parse", "type": "parse", "exam": True, "title": "Two parse trees, transitive verb",
     "prompt": "Give two different parse trees as rule sequences (top-down, left to right, 9 for each empty Mods). Then say in words what each tree means: who has the hat?",
     "words": ["ravi", "likes", "the", "woman", "with", "a", "red", "hat"], "lexicon": LEX_PARK, "need": 2, "count": 2},
]
NLU["quizzes"] += [
    {"exam": True, "ask": "`ravi likes the woman with a red hat` has two parse trees. What do they mean?",
     "options": ["PP in the woman's Mods: she wears the hat; PP in the VP's Mods: it goes with the liking", "Tree one has ravi wearing a hat and tree two has the woman wearing it, as rules 5 and 6 differ", "One tree is grammatical and the other is a failed branch that Prolog has to backtrack from", "They mean the same thing; the grammar merely allows two orders of applying exactly the same rules"],
     "answer": 0, "why": "The two trees attach the same PP in different places: to the noun phrase `the woman` or to the verb phrase. That is the meaning difference the sample final asks you to explain."},
    {"exam": True, "ask": "Why does a sentence like that cause trouble for a language-understanding program, and how common is it?",
     "options": ["The words alone do not fix where the PP attaches, and that kind of ambiguity is common", "Prolog cannot parse a sentence with two prepositions, so those sentences are simply skipped", "The lexicon cannot list `with`, because a preposition would need two referents", "It is rare: only sentences that mention telescopes or hats are ambiguous this way"],
     "answer": 0, "why": "Without context or world knowledge the program gets two readings and may answer queries using the wrong one. Another example: `the man on the hill with the dog`."},
]

# ---------------------------------------------------------------- planning (sample final Q9)

FOLDER_INIT = """% initial situation: folders inbox and work exist
inF(m1, inbox, []). inF(m3, inbox, []). aF(inbox, []).
inF(m2, work, []). inF(m4, work, []). aF(work, [])."""
FOLDER_POSS = """poss(delete(M, F), S) :- aF(F, S), inF(M, F, S).
poss(copy(M, F1, F2), S) :- aF(F1, S), inF(M, F1, S), aF(F2, S), not inF(M, F2, S).
poss(move(M, F1, F2), S) :- aF(F1, S), inF(M, F1, S), aF(F2, S), not inF(M, F2, S).
poss(create(F), S) :- not aF(F, S).
poss(remove(F), S) :- aF(F, S), not inF(_, F, S).
poss(open(F), S) :- aF(F, S)."""
FOLDER_SSA = """inF(M, F, [copy(M, _, F)|S]).
inF(M, F, [move(M, _, F)|S]).
inF(M, F, [A|S]) :- inF(M, F, S), not A = delete(M, F), not A = move(M, F, _).
aF(F, [create(F)|S]).
aF(F, [A|S]) :- aF(F, S), not A = remove(F)."""

PLANNING["exercises"] += [
    {"id": "px_poss", "exam": True, "title": "Mail folders: precondition axioms",
     "prompt": "A mail client has fluents `inF(Msg, Folder, S)` and `aF(Folder, S)` (the folder exists) and six actions: delete(M, F), copy(M, F1, F2), move(M, F1, F2), create(F), remove(F), open(F). delete, copy and move need F (or F1) to exist and contain M; copy and move are impossible if F2 does not exist or already contains M. create(F) needs F not to exist; remove(F) needs F to exist and be empty; open(F) needs F to exist. Write the six precondition axioms.",
     "kb": FOLDER_INIT + "\n" + FOLDER_SSA, "stub": "poss(open(F), S) :- aF(F, S).\n",
     "solution": FOLDER_POSS + "\n",
     "hints": ["\"Empty\" is `not inF(_, F, S)`: no message is in F.", "Every poss rule uses only fluents about S."],
     "tests": [{"goal": "poss(delete(m1, inbox), [])", "expect": True}, {"goal": "poss(copy(m1, inbox, work), [])", "expect": True},
               {"goal": "poss(remove(inbox), [])", "expect": False}],
     "hidden": [{"label": "cannot copy into a folder that does not exist", "goal": "poss(copy(m1, inbox, archive), [])", "expect": False},
                {"label": "cannot move a message into a folder that has it", "goal": "poss(move(m2, inbox, work), [copy(m2, work, inbox)])", "expect": False},
                {"label": "create only new folders", "goal": "poss(create(work), [])", "expect": False},
                {"label": "remove an emptied folder", "goal": "poss(remove(inbox), [delete(m3, inbox), delete(m1, inbox)])", "expect": True},
                {"label": "open a created folder", "goal": "poss(open(archive), [create(archive)])", "expect": True},
                {"label": "delete needs the message", "goal": "poss(delete(m2, inbox), [])", "expect": False}]},
    {"id": "px_ssa", "exam": True, "title": "Mail folders: successor-state axioms",
     "prompt": "Same domain. Write successor-state axioms for both fluents: when `inF(M, F, S)` becomes true and when it stays true, and the same for `aF(F, S)`. copy leaves the original in place; move takes it out; delete removes it; remove deletes the folder.",
     "kb": FOLDER_INIT + "\n" + FOLDER_POSS, "kbOpen": False, "stub": "aF(F, [create(F)|S]).\n",
     "solution": FOLDER_SSA + "\n",
     "hints": ["inF becomes true by copy or move into F; it stays true unless the action deletes M from F or moves it out of F.", "Write the not tests after inF(M, F, S), so M and F are bound."],
     "tests": [{"goal": "inF(m1, work, [copy(m1, inbox, work)])", "expect": True}, {"goal": "inF(m1, inbox, [copy(m1, inbox, work)])", "expect": True},
               {"goal": "inF(m1, inbox, [move(m1, inbox, work)])", "expect": False}],
     "hidden": [{"label": "delete removes it", "goal": "inF(m3, inbox, [delete(m3, inbox)])", "expect": False},
                {"label": "deleting elsewhere does not matter", "goal": "inF(m3, inbox, [delete(m3, work), copy(m3, inbox, work)])", "expect": True},
                {"label": "a created folder persists", "goal": "aF(archive, [open(work), create(archive)])", "expect": True},
                {"label": "remove ends a folder", "goal": "aF(inbox, [remove(inbox)])", "expect": False},
                {"label": "folders in a situation", "goal": "aF(F, [create(archive)])", "vars": ["F"], "expect": "[archive,inbox,work]"}]},
    {"id": "px_useless", "exam": True, "title": "Mail folders: useless actions",
     "prompt": "Write `useless(A, Actions)` rules for the mail domain (Actions is the list of actions done so far, most recent first): open(F) is always useless, since it changes nothing; moving a message straight back where it came from is useless; creating a folder right after removing it is useless.",
     "kb": "", "stub": "useless(open(_), _).\n",
     "solution": "useless(open(_), _).\nuseless(move(M, F2, F1), [move(M, F1, F2)|_]).\nuseless(create(F), [remove(F)|_]).\n",
     "tests": [{"goal": "useless(open(work), [])", "expect": True}, {"goal": "useless(move(m1, work, inbox), [move(m1, inbox, work)])", "expect": True}],
     "hidden": [{"label": "moving on to a third folder is fine", "goal": "useless(move(m1, work, archive), [move(m1, inbox, work)])", "expect": False},
                {"label": "create after remove", "goal": "useless(create(inbox), [remove(inbox), delete(m1, inbox)])", "expect": True},
                {"label": "copy is not useless", "goal": "useless(copy(m1, inbox, work), [])", "expect": False}]},
]
PLANNING["quizzes"] += [
    {"exam": True, "ask": "What do `useless(A, Actions)` rules buy the planner, as the sample final asks you to explain?",
     "options": ["They prune branches where an action undoes or repeats recent ones, shrinking the search", "They mark actions whose preconditions fail, so poss never has to be checked for them", "They delete actions from the finished plan after it is found, so the plan prints shorter", "They switch the planner to breadth-first search, so it finds a shortest plan first"],
     "answer": 0, "why": "A useless rule is a declarative heuristic: `not useless(M, L)` in reachable skips redundant moves during the search, without losing any goal that can be reached."},
]

# ---------------------------------------------------------------- Bayesian networks (sample final Q10)

NET_TIRED = {
    "vars": {"E": ["t", "f"], "K": ["t", "f"], "N": ["t", "f"], "T": ["t", "f"]},
    "parents": {"E": [], "K": ["E"], "N": ["E"], "T": ["K", "N"]},
    "cpt": {"E": {"": 0.4}, "K": {"t": 0.8, "f": 0.3}, "N": {"t": 0.7, "f": 0.2},
            "T": {"t,t": 0.6, "t,f": 0.3, "f,t": 0.9, "f,f": 0.1}},
}
BAYES["exercises"] += [
    {"id": "bx_tired", "type": "bn", "exam": True, "title": "Exam season, coffee and late nights",
     "prompt": "Exam season (E) makes coffee (K) and late nights (N) more likely; being tired (T) depends on both. Like the sample final's network, there is one root, two children, and a node with those two as parents. On paper, first write the joint as P(E) · P(K | E) · P(N | E) · P(T | K, N), showing the chain-rule step and which independences you used.",
     "edges": "E → K, E → N, K → T, N → T", "net": NET_TIRED,
     "parts": [
         {"ask": "How many numbers does the network need?", "count": "bn"},
         {"ask": "How many independent numbers would a full joint table need?", "count": "full"},
         {"ask": "P(E=t, K=f, N=t, T=t)", "query": {"E": "t", "K": "f", "N": "t", "T": "t"}},
         {"ask": "P(E=t | T=t, K=f)", "query": {"E": "t"}, "evidence": {"T": "t", "K": "f"}},
     ]},
]
BAYES["quizzes"] += [
    {"exam": True, "ask": "To compute P(E=t | T=t, K=f) in the network E → K, E → N, K → T, N → T, which joint entries do you add up in the numerator?",
     "options": ["P(E=t, K=f, N=n, T=t) for n = t and for n = f", "P(E=t, K=f, N=t, T=t) only, since N is not in the query", "P(E=e, K=f, N=n, T=t) for every value e of E and n of N", "P(T=t | K=f, N=n) for both values n, without other factors"],
     "answer": 0, "why": "The numerator is P(E=t, T=t, K=f): sum the joint over the unobserved N. The denominator P(T=t, K=f) also sums over E."},
    {"exam": True, "ask": "Sample-final style: for the sprinkler-shaped network C → S, C → R, S → W, R → W, which step turns the chain rule into the network's factorization?",
     "options": ["P(W | C, S, R) = P(W | S, R) and P(R | C, S) = P(R | C), by the graph", "P(W | C, S, R) = P(W) and P(R | C, S) = P(R), as all four variables are independent", "P(C, S, R, W) = P(C) + P(S) + P(R) + P(W), adding the four tables", "P(S | C) = P(C | S), because conditional probabilities are symmetric"],
     "answer": 0, "why": "Chain rule: P(C) P(S | C) P(R | C, S) P(W | C, S, R). Each variable depends only on its parents, so R drops S and W drops C."},
]


# ====================================================================== mock exam: sample-final structure
# The old written items move into the topics as practice; Part A of the mock now mirrors the posted
# sample final question by question (same types, order and marks, 40 in total) with new content.

_MOVE = {"m_query": QUERIES, "m_tree": BACKCHAIN, "m_rec": RECURSION, "m_tree_depth": TERMS, "m_csp": CSP,
         "m_parse": NLU, "m_lexicon": NLU, "m_ssa": PLANNING, "m_useless": PLANNING, "m_trace": PLANNING, "m_bn": BAYES}
for _w in MOCK["written"]:
    _t = _MOVE[_w["id"]]
    _e = {k: v for k, v in _w.items() if k != "marks"}
    _e["id"] = "t" + _w["id"]
    _e["title"] = re.sub(r"^B\d+\.\s*", "", _w["title"])
    _e["level"] = "practice"
    if _e.get("type") == "prolog":
        del _e["type"]
    _t["exercises"].append(_e)

KB_FERRY = """% ferry(Line, From, To, Out, Back, Price): a return crossing
ferry(blue, halifax, stjohns, 705, 712, 310).
ferry(gull, halifax, stjohns, 705, 712, 420).
ferry(tide, halifax, stjohns, 705, 712, 290).
ferry(gull, halifax, sydney, 705, 712, 150).
ferry(tide, halifax, stjohns, 706, 712, 200)."""
KB_FERRY2 = """ferry(blue, halifax, stjohns, 705, 712, 310).
ferry(tide, halifax, stjohns, 705, 712, 290)."""

KB_RENT = """% rent(Company, City, CarType, From, To, TotalPrice)
rent(zip, calgary, compact, 810, 815, 260).
rent(roam, calgary, compact, 810, 815, 240).
rent(roam, calgary, van, 810, 815, 200).
rent(zip, banff, compact, 810, 815, 150).
% pass(City, Date, Attraction, Price)
pass(calgary, 812, zoo, 40).
pass(calgary, 812, zoo, 35).
pass(calgary, 813, tower, 25).
pass(calgary, 813, tower, 30).
pass(calgary, 814, zoo, 10)."""
KB_RENT2 = """rent(zip, calgary, compact, 810, 815, 200).
rent(roam, calgary, compact, 810, 815, 230).
pass(calgary, 812, zoo, 50).
pass(calgary, 813, tower, 20).
pass(calgary, 813, tower, 22)."""

BINS_INIT = """% initial situation: bins red and blue exist
inB(k1, red, []). inB(k3, red, []). aB(red, []).
inB(k2, blue, []). inB(k4, blue, []). aB(blue, [])."""
BINS_POSS = """poss(trash(I, B), S) :- aB(B, S), inB(I, B, S).
poss(dup(I, B1, B2), S) :- aB(B1, S), inB(I, B1, S), aB(B2, S), not inB(I, B2, S).
poss(shift(I, B1, B2), S) :- aB(B1, S), inB(I, B1, S), aB(B2, S), not inB(I, B2, S).
poss(add_bin(B), S) :- not aB(B, S).
poss(drop_bin(B), S) :- aB(B, S), not inB(_, B, S).
poss(peek(B), S) :- aB(B, S)."""
BINS_SSA = """inB(I, B, [dup(I, _, B)|S]).
inB(I, B, [shift(I, _, B)|S]).
inB(I, B, [A|S]) :- inB(I, B, S), not A = trash(I, B), not A = shift(I, B, _).
aB(B, [add_bin(B)|S]).
aB(B, [A|S]) :- aB(B, S), not A = drop_bin(B)."""

NET_GARDEN = {
    "vars": {"H": ["t", "f"], "F": ["t", "f"], "B": ["t", "f"], "G": ["t", "f"]},
    "parents": {"H": [], "F": ["H"], "B": ["H"], "G": ["F", "B"]},
    "cpt": {"H": {"": 0.3}, "F": {"t": 0.2, "f": 0.6}, "B": {"t": 0.9, "f": 0.4},
            "G": {"t,t": 0.95, "t,f": 0.7, "f,t": 0.5, "f,f": 0.05}},
}

MATCH_POINTS = None

MOCK["intro"] = ("A full-length practice paper. Part A follows the posted sample final: the same eleven question types in the same order "
                 "with the same marks (40), on new knowledge bases and values. Part B adds multiple choice, scored separately. "
                 "2 hours 30 minutes. Closed book: no notes, and do not run code until you submit. Programs are marked by tests, "
                 "numeric, matching and parse answers are checked, and the rest you mark yourself against marking points.")
MOCK["written"] = [
    {"id": "mx_1a", "num": "1(a)", "type": "prolog", "kind": "query", "marks": 1, "title": "The only ferry line",
     "prompt": "ferry(Line, From, To, Out, Back, Price) describes return crossings. Write a query (not a rule) for the only line L with a return crossing from halifax to stjohns going out on 705 and back on 712 for less than 300. If two or more lines qualify, the query must fail. Use only the predicate, equality, arithmetic and comparisons.",
     "kb": KB_FERRY, "stub": "?- \n",
     "solution": "?- ferry(L, halifax, stjohns, 705, 712, P), P < 300, not (ferry(L2, halifax, stjohns, 705, 712, P2), P2 < 300, not L2 = L).",
     "tests": [{"vars": ["L"], "expect": "[tide]"}],
     "hidden": [{"label": "no line qualifies when the cheapest costs 300 or more, so no answer", "kb": KB_FERRY2.replace("290", "305"), "vars": ["L"], "expect": "[]"},
                {"label": "two lines qualify, so no answer", "kb": KB_FERRY2.replace("310", "250"), "vars": ["L"], "expect": "[]"}]},
    {"id": "mx_1b", "num": "1(b)", "type": "prolog", "kind": "query", "marks": 2, "title": "The cheapest trip",
     "prompt": "rent(Company, City, CarType, From, To, TotalPrice) and pass(City, Date, Attraction, Price). Find the total price T of the least expensive trip in calgary: a compact car from 810 to 815, a zoo pass on 812 and a tower pass on 813. No other combination may be cheaper.",
     "kb": KB_RENT, "stub": "?- \n",
     "solution": "?- rent(_, calgary, compact, 810, 815, P1), pass(calgary, 812, zoo, P2), pass(calgary, 813, tower, P3), T is P1 + P2 + P3, not (rent(_, calgary, compact, 810, 815, Q1), pass(calgary, 812, zoo, Q2), pass(calgary, 813, tower, Q3), Q1 + Q2 + Q3 < T).",
     "tests": [{"vars": ["T"], "expect": "[300]"}],
     "hidden": [{"label": "another knowledge base", "kb": KB_RENT2, "vars": ["T"], "expect": "[270]"}]},
    {"id": "mx_2", "num": "2", "type": "sc", "marks": 2, "title": "Can these lists be made identical?",
     "prompt": "For each pair decide whether the lists can be made identical and give the values asked for. On paper, justify each answer by rewriting between `,` and `|` notation.",
     "kbLabel": "Nothing to load: these are pure matching questions", "program": "true.",
     "rows": [
         {"ask": "(a) `[[F | G] | [H | J]]` and `[[w | H], [x | [y, z]], u | [v]]`", "goal": "[[F | G] | [H | J]] = [[w | H], [x | [y, z]], u | [v]]", "expect": True, "why": "F = w, G = H; then `[H | J] = [[x, y, z], u, v]`, so H = G = [x, y, z] and J = [u, v]."},
         {"ask": "(a) What is J?", "goal": "[[F | G] | [H | J]] = [[w | H], [x | [y, z]], u | [v]]", "var": "J", "options": ["[u,v]", "[v]", "[[x,y,z],u,v]", "[u|v]"], "answer": 0, "why": "After H takes the second element, J is the list of the remaining two."},
         {"ask": "(b) `[[P | Q], Q, P]` and `[[k, m] | [R | T]]`", "goal": "[[P | Q], Q, P] = [[k, m] | [R | T]]", "expect": True, "why": "`[P | Q] = [k, m]`: P = k, Q = [m]. Then `[Q, P] = [R | T]`: R = [m], T = [k]."},
         {"ask": "(b) What is T?", "goal": "[[P | Q], Q, P] = [[k, m] | [R | T]]", "var": "T", "options": ["[k]", "k", "[m]", "[[m],k]"], "answer": 0, "why": "T is the rest of the list after R, which holds only P = k."},
     ]},
    {"id": "mx_3", "num": "3", "type": "prolog", "marks": 2, "title": "Product of the first odd numbers",
     "prompt": "`odd_prod(N, P)` is true if P = 1 · 3 · 5 · ... · (2N − 1) for a positive integer N. For example `odd_prod(3, P)` gives P = 15, and `odd_prod(2, 4)` must answer no. Write it recursively with arithmetic only: no auxiliary predicates.",
     "kb": "", "stub": "odd_prod(1, 1).\n",
     "solution": "odd_prod(1, 1).\nodd_prod(N, P) :- N > 1, N1 is N - 1, odd_prod(N1, P1), P is P1 * (2 * N - 1).\n",
     "tests": [{"goal": "odd_prod(3, P)", "vars": ["P"], "expect": "[15]"}, {"goal": "odd_prod(2, 4)", "expect": False}],
     "hidden": [{"label": "one answer, then no", "goal": "odd_prod(4, P)", "vars": ["P"], "expect": "[105]", "ordered": True},
                {"label": "verifies a correct value", "goal": "odd_prod(5, 945)", "expect": True}]},
    {"id": "mx_4", "num": "4", "type": "prolog", "marks": 2, "title": "Element-wise differences",
     "prompt": "`diff_list(L1, L2, L3)`: the n-th element of L3 is the n-th element of L1 minus the n-th element of L2 when that is not negative, and the constant `neg` otherwise. Both inputs are lists of integers; lists of different length make it fail. `diff_list([9, 2, 5], [4, 7, 5], L)` gives `L = [5, neg, 0]`.",
     "kb": "", "stub": "diff_list([], [], []).\n",
     "solution": "diff_list([], [], []).\ndiff_list([X|T1], [Y|T2], [D|T3]) :- X >= Y, D is X - Y, diff_list(T1, T2, T3).\ndiff_list([X|T1], [Y|T2], [neg|T3]) :- X < Y, diff_list(T1, T2, T3).\n",
     "tests": [{"goal": "diff_list([9, 2, 5], [4, 7, 5], L)", "vars": ["L"], "expect": "[[5,neg,0]]"}, {"goal": "diff_list([1], [1, 2], _)", "expect": False}],
     "hidden": [{"label": "exactly one answer", "goal": "diff_list([3, 10, 0], [8, 1, 0], L)", "vars": ["L"], "expect": "[[neg,9,0]]", "ordered": True},
                {"label": "empty lists", "goal": "diff_list([], [], L)", "vars": ["L"], "expect": "[[]]"}]},
    {"id": "mx_5a", "num": "5(a)", "type": "selfmark", "marks": 1, "title": "Evaluation tree: above/2",
     "prompt": "Blocks world: on(X, Y) means X is directly on Y, above(X, Y) that X is somewhere above Y, just_left(X, Y) that X and Y are on the table and X is immediately left of Y, left(X, Y) that X is somewhere left of Y. Draw the evaluation tree for `?- above(d3, d1).` with every step, the values retrieved, ✗ for failures and dashed lines for backtracking.",
     "code": MOCK_BLOCKS, "trace": "mock_above", "modelText": "The model tree is below: step through it or look at the end state.",
     "points": [["Correct nodes in order, with the values retrieved on each edge, ending in success", 1]]},
    {"id": "mx_5b", "num": "5(b)", "type": "selfmark", "marks": 2, "title": "Evaluation tree: left/2",
     "prompt": "Same program. Draw the evaluation tree for `?- left(d3, d4).`",
     "code": MOCK_BLOCKS, "trace": "mock_left", "modelText": "The model tree is below.",
     "points": [["Every rule for left tried in order, with renamed variables and the values retrieved on each edge", 1],
                ["Failed branches marked ✗, backtracking shown, and the final answer yes", 1]]},
    {"id": "mx_6a", "num": "6(A)", "type": "parse", "marks": 4, "title": "Two parse trees",
     "prompt": "Using the course grammar (rules 1 to 11), give two different parse trees for this sentence as rule sequences (top-down, left to right, 9 for every empty Mods).",
     "words": ["kim", "saw", "a", "dog", "with", "the", "big", "telescope"], "lexicon": LEX_PARK, "need": 2, "count": 2},
    {"id": "mx_6b", "num": "6(B, C)", "type": "selfmark", "marks": 1, "title": "What the trees mean",
     "prompt": "(B) Explain the difference in meaning between your two trees, referring to them. (C) Why would a language-understanding program that sees only this sentence have trouble answering questions about it? How common is this? Give another example.",
     "model": "(B) If the PP `with the big telescope` hangs under the Mods of `a dog`,\n    the dog has the telescope. If it hangs under the Mods of the VP,\n    Kim used the telescope to see the dog.\n(C) The sentence alone does not say which attachment is meant, so the\n    program gets two readings and may answer from the wrong one. This\n    PP-attachment ambiguity is very common. Example: \"the woman near the\n    car with a red hat\".",
     "points": [["Meaning difference tied to where the PP attaches in each tree", 0.5],
                ["Ambiguity explained as common, with a new example", 0.5]]},
    {"id": "mx_7", "num": "7", "type": "prolog", "marks": 5, "title": "A matching puzzle",
     "prompt": "Four women named Ana, Bea, Cy and Dot have the surnames King, Lee, Moss and Nash, and each does a different sport: golf, judo, rowing or tennis. Clues: (1) Ms. King, Bea, Dot and Ms. Lee are four different people. (2) Neither Cy nor Dot plays tennis. (3) Ms. King neither does judo nor plays tennis. (4) Neither Dot nor Ana plays golf. (5) Ana, who does not do judo, is not Ms. Moss. (6) Ms. Nash does not row. (7) Cy does not play golf. (8) Ms. Moss does not play golf. Use `sport/1` for the domain (write it), introduce 8 variables for the first names and surnames (each holds that person's sport), and write `solve([Ana, Bea, Cy, Dot, King, Lee, Moss, Nash])` with interleaved generate and test and comments naming the clues. Write `all_diff/1` too. Do not solve the puzzle by hand.",
     "kb": "", "stub": "sport(golf). sport(judo). sport(rowing). sport(tennis).\n",
     "solution": "sport(golf). sport(judo). sport(rowing). sport(tennis).\nsolve([Ana, Bea, Cy, Dot, King, Lee, Moss, Nash]) :-\n    sport(Ana), sport(Bea), sport(Cy), sport(Dot), all_diff([Ana, Bea, Cy, Dot]),\n    not Cy = tennis, not Dot = tennis,              % (2)\n    not Dot = golf, not Ana = golf,                 % (4)\n    not Ana = judo,                                 % (5)\n    not Cy = golf,                                  % (7)\n    sport(King), not King = judo, not King = tennis, % (3)\n    not King = Bea, not King = Dot,                 % (1)\n    sport(Lee), not Lee = Bea, not Lee = Dot,       % (1)\n    sport(Moss), not Moss = Ana, not Moss = golf,   % (5), (8)\n    sport(Nash), not Nash = rowing,                 % (6)\n    all_diff([King, Lee, Moss, Nash]).\nall_diff([]).\nall_diff([X|T]) :- not member(X, T), all_diff(T).\n",
     "tests": [{"goal": "solve(X)", "vars": ["X"], "expect": "[[tennis,golf,rowing,judo,rowing,tennis,judo,golf]]"}],
     "hidden": [{"label": "exactly one solution", "goal": "findall(X, solve(X), L), length(L, K)", "vars": ["K"], "expect": "[1]"},
                {"label": "the sport domain has four facts", "goal": "findall(S, sport(S), L), length(L, K)", "vars": ["K"], "expect": "[4]"}]},
    {"id": "mx_8", "num": "8", "type": "prolog", "marks": 3, "title": "Distance tree",
     "prompt": "Trees are `tree(Element, Left, Right)` or `void`. `dist_tree(T1, T2, T)` takes two identically shaped trees of integers and gives the tree whose nodes are the absolute differences of the corresponding nodes. Trees of different shape make it fail. You cannot use abs or any helper or library predicate.",
     "kb": "", "stub": "dist_tree(void, void, void).\n",
     "solution": "dist_tree(void, void, void).\ndist_tree(tree(X, L1, R1), tree(Y, L2, R2), tree(D, L, R)) :- X >= Y, D is X - Y, dist_tree(L1, L2, L), dist_tree(R1, R2, R).\ndist_tree(tree(X, L1, R1), tree(Y, L2, R2), tree(D, L, R)) :- X < Y, D is Y - X, dist_tree(L1, L2, L), dist_tree(R1, R2, R).\n",
     "tests": [{"goal": "dist_tree(tree(3, tree(-2, void, void), void), tree(8, tree(4, void, void), void), T)", "vars": ["T"], "expect": "[tree(5,tree(6,void,void),void)]"},
               {"goal": "dist_tree(tree(1, void, tree(2, void, void)), tree(1, tree(2, void, void), void), _)", "expect": False}],
     "hidden": [{"label": "equal nodes, one answer", "goal": "dist_tree(tree(7, void, void), tree(7, void, void), T)", "vars": ["T"], "expect": "[tree(0,void,void)]", "ordered": True},
                {"label": "deeper tree", "goal": "dist_tree(tree(0, tree(5, void, void), tree(-3, void, tree(9, void, void))), tree(4, tree(1, void, void), tree(3, void, tree(-1, void, void))), T)", "vars": ["T"], "expect": "[tree(4,tree(4,void,void),tree(6,void,tree(10,void,void)))]"}]},
    {"id": "mx_9a", "num": "9(A)", "type": "prolog", "marks": 4, "title": "Storage bins: precondition axioms",
     "prompt": "A storage system has fluents `inB(Item, Bin, S)` and `aB(Bin, S)` (the bin exists) and six actions: trash(I, B), dup(I, B1, B2) (copy), shift(I, B1, B2) (move), add_bin(B), drop_bin(B), peek(B). trash, dup and shift need B (or B1) to exist and hold I; dup and shift are impossible if B2 does not exist or already holds I. add_bin(B) needs B not to exist; drop_bin(B) needs B to exist and be empty; peek(B) needs B to exist. Write the six precondition axioms.",
     "kb": BINS_INIT + "\n" + BINS_SSA, "stub": "poss(peek(B), S) :- aB(B, S).\n",
     "solution": BINS_POSS + "\n",
     "tests": [{"goal": "poss(trash(k1, red), [])", "expect": True}, {"goal": "poss(drop_bin(red), [])", "expect": False}],
     "hidden": [{"label": "dup into a missing bin", "goal": "poss(dup(k1, red, green), [])", "expect": False},
                {"label": "shift into a bin that has the item", "goal": "poss(shift(k2, red, blue), [dup(k2, blue, red)])", "expect": False},
                {"label": "add only new bins", "goal": "poss(add_bin(blue), [])", "expect": False},
                {"label": "drop an emptied bin", "goal": "poss(drop_bin(red), [trash(k3, red), shift(k1, red, blue)])", "expect": True},
                {"label": "dup is possible", "goal": "poss(dup(k1, red, blue), [])", "expect": True}]},
    {"id": "mx_9b", "num": "9(B)", "type": "prolog", "marks": 3, "title": "Storage bins: successor-state axioms",
     "prompt": "Same domain. Write successor-state axioms for `inB(I, B, S)` and `aB(B, S)`: when each becomes true and when it stays true.",
     "kb": BINS_INIT + "\n" + BINS_POSS, "kbOpen": False, "stub": "aB(B, [add_bin(B)|S]).\n",
     "solution": BINS_SSA + "\n",
     "tests": [{"goal": "inB(k1, blue, [dup(k1, red, blue)])", "expect": True}, {"goal": "inB(k1, red, [shift(k1, red, blue)])", "expect": False}],
     "hidden": [{"label": "dup keeps the original", "goal": "inB(k1, red, [dup(k1, red, blue)])", "expect": True},
                {"label": "trash removes it", "goal": "inB(k3, red, [trash(k3, red)])", "expect": False},
                {"label": "a new bin persists", "goal": "aB(green, [peek(red), add_bin(green)])", "expect": True},
                {"label": "drop_bin ends a bin", "goal": "aB(red, [drop_bin(red)])", "expect": False}]},
    {"id": "mx_9c", "num": "9(C)", "type": "selfmark", "marks": 1, "title": "Storage bins: useless actions",
     "prompt": "Write at least one rule for `useless(A, ListOfActions)` in this domain and explain briefly what such rules are for.",
     "model": "useless(peek(_), _).\nuseless(shift(I, B2, B1), [shift(I, B1, B2)|_]).\nuseless(add_bin(B), [drop_bin(B)|_]).\n% They let the planner skip actions that change nothing or undo the last\n% one, pruning the search without losing any reachable goal.",
     "points": [["A correct rule that matches the most recent action at the head of the list (or an action that changes nothing)", 0.5],
                ["Purpose: prune redundant branches of the planner's search", 0.5]]},
    {"id": "mx_10a", "num": "10(1, 2)", "type": "selfmark", "marks": 1, "title": "Network: joint distribution",
     "prompt": "Hot weather (H) makes frost (F) less likely and bees (B) more likely; a good harvest (G) depends on F and B. Edges: H → F, H → B, F → G, B → G. All variables are boolean. Write the joint distribution P(H, F, B, G), showing the chain rule and the independences you use, and say how many numbers define the joint with and without the network.",
     "model": "Chain rule:  P(H,F,B,G) = P(H) · P(F|H) · P(B|H,F) · P(G|H,F,B)\nIndependence from the graph: B depends only on H, and G only on F and B:\n             P(H,F,B,G) = P(H) · P(F|H) · P(B|H) · P(G|F,B)\nNumbers: 1 + 2 + 2 + 4 = 9 with the network, 2^4 - 1 = 15 without it.",
     "points": [["Chain rule written, then simplified with the graph's independences", 0.5],
                ["9 versus 15 numbers, and the saving explained", 0.5]]},
    {"id": "mx_10b", "num": "10(3)", "type": "bn", "marks": 3, "title": "Network: compute from the joint",
     "prompt": "Use the network of 10(1, 2) with the tables shown. Compute the values (as decimals, fractions or percentages).",
     "edges": "H → F, H → B, F → G, B → G", "net": NET_GARDEN,
     "parts": [
         {"ask": "P(H=t, F=f, B=t, G=t)", "query": {"H": "t", "F": "f", "B": "t", "G": "t"}},
         {"ask": "P(G=t)", "query": {"G": "t"}},
         {"ask": "P(H=t | G=t, B=f)", "query": {"H": "t"}, "evidence": {"G": "t", "B": "f"}},
     ]},
    {"id": "mx_11", "num": "11", "type": "prolog", "marks": 3, "title": "A mirrored search tree",
     "prompt": "A mirrored search tree has, at every node, only keys **greater** than the node's key in its left subtree and only keys **smaller** in its right subtree, and both subtrees are mirrored search trees. Trees are `tree(Element, Left, Right)` / `void` of integers. Write `mst(T)` that verifies this. Write any helper you use.",
     "kb": "", "stub": "mst(void).\n",
     "solution": "mst(void).\nmst(tree(E, L, R)) :- all_gt(L, E), all_lt(R, E), mst(L), mst(R).\nall_gt(void, _).\nall_gt(tree(X, L, R), E) :- X > E, all_gt(L, E), all_gt(R, E).\nall_lt(void, _).\nall_lt(tree(X, L, R), E) :- X < E, all_lt(L, E), all_lt(R, E).\n",
     "tests": [{"goal": "mst(tree(40, tree(50, void, tree(45, void, void)), tree(25, void, tree(17, void, void))))", "expect": True},
               {"goal": "mst(tree(10, void, tree(20, void, void)))", "expect": False}],
     "hidden": [{"label": "a violation two levels down", "goal": "mst(tree(40, tree(50, tree(60, void, void), tree(30, void, void)), void))", "expect": False},
                {"label": "empty tree", "goal": "mst(void)", "expect": True},
                {"label": "a single node", "goal": "mst(tree(5, void, void))", "expect": True}]},
]
