"""All parse trees of a word list under the course grammar (build time only).

Grammar numbering follows the Final Exam Review slide (course_review.pdf, slide 26):
  1. S -> NP VP              7. NP2 -> adjective NP2
  2. VP -> copula_verb Mods  8. NP2 -> common_noun Mods
  3. VP -> transitive_verb NP Mods   9. Mods ->
  4. VP -> intransitive_verb Mods   10. Mods -> PP Mods
  5. NP -> proper_noun      11. PP -> preposition NP
  6. NP -> article NP2
"""
RULES = {
    1: ("S", ["NP", "VP"]),
    2: ("VP", ["copula_verb", "Mods"]),
    3: ("VP", ["transitive_verb", "NP", "Mods"]),
    4: ("VP", ["intransitive_verb", "Mods"]),
    5: ("NP", ["proper_noun"]),
    6: ("NP", ["article", "NP2"]),
    7: ("NP2", ["adjective", "NP2"]),
    8: ("NP2", ["common_noun", "Mods"]),
    9: ("Mods", []),
    10: ("Mods", ["PP", "Mods"]),
    11: ("PP", ["preposition", "NP"]),
}
GRAMMAR_TEXT = "\n".join("%d. %s -> %s" % (n, l, " ".join(r)) for n, (l, r) in RULES.items())


def parses(cat, words, lex):
    """Yield (tree, rest) for every way `cat` can derive a prefix of words."""
    if cat[0].islower():  # terminal (lexical) category
        if words and cat in lex.get(words[0], ()):
            yield {"c": cat, "w": words[0]}, words[1:]
        return
    for n, (lhs, rhs) in RULES.items():
        if lhs != cat:
            continue
        def expand(i, rest):
            if i == len(rhs):
                yield [], rest
                return
            for sub, r2 in parses(rhs[i], rest, lex):
                for more, r3 in expand(i + 1, r2):
                    yield [sub] + more, r3
        for kids, rest in expand(0, words):
            yield {"c": cat, "r": n, "k": kids}, rest


def all_trees(cat, words, lex):
    return [t for t, rest in parses(cat, list(words), lex) if not rest]


def rule_sequence(tree):
    """Rule numbers in the order a parse tree is built (top-down, left to right)."""
    if "w" in tree:
        return []
    out = [tree["r"]]
    for k in tree["k"]:
        out += rule_sequence(k)
    return out
