"""Bayesian-network arithmetic for the numeric exercises (build time only).

A network: {"vars": {name: [values]}, "parents": {name: [parents]}, "cpt": {name: table}}.
For a boolean variable (values t, f) a table maps the parents' values ("t,f" or "" for no
parents) to P(var = t). Otherwise it maps them to {value: probability}.
Answers are found by enumeration, summing only over ancestors of the query and evidence
(other variables sum to 1), and come with the worked steps shown after the student answers.
"""
import itertools


def fmt(x):
    s = ("%.6f" % x).rstrip("0").rstrip(".")
    return s if s else "0"


def prob(net, var, val, assign):
    parents = net["parents"].get(var, [])
    key = ",".join(assign[p] for p in parents)
    entry = net["cpt"][var][key]
    if isinstance(entry, dict):
        return entry[val]
    return entry if val == "t" else 1 - entry


def ancestors(net, names):
    out, todo = set(), list(names)
    while todo:
        v = todo.pop()
        if v in out:
            continue
        out.add(v)
        todo.extend(net["parents"].get(v, []))
    return out


def order(net, subset):
    """Topological order (parents first) restricted to subset."""
    done, out = set(), []
    names = list(net["vars"])
    while len(out) < len(subset):
        for v in names:
            if v in subset and v not in done and all(p in done or p not in subset for p in net["parents"].get(v, [])):
                done.add(v)
                out.append(v)
    return out


def factor_text(net, var, assign):
    ps = net["parents"].get(var, [])
    given = (" | " + ", ".join("%s=%s" % (p, assign[p]) for p in ps)) if ps else ""
    return "P(%s=%s%s)" % (var, assign[var], given)


def joint(net, fixed):
    """Probability of a partial assignment, with steps. fixed: {var: value}."""
    rel = order(net, ancestors(net, fixed))
    hidden = [v for v in rel if v not in fixed]
    terms = []
    total = 0.0
    for combo in itertools.product(*[net["vars"][h] for h in hidden]):
        a = dict(fixed)
        a.update(zip(hidden, combo))
        fs = [prob(net, v, a[v], a) for v in rel]
        p = 1.0
        for f in fs:
            p *= f
        total += p
        terms.append((a, fs, p))
    return total, rel, hidden, terms


def describe_joint(net, fixed, label=None):
    total, rel, hidden, terms = joint(net, fixed)
    lhs = label or "P(%s)" % ", ".join("%s=%s" % kv for kv in fixed.items())
    lines = []
    if not hidden:
        a, fs, p = terms[0]
        lines.append("%s = %s" % (lhs, " · ".join(factor_text(net, v, a) for v in rel)))
        lines.append("= %s = %s" % (" × ".join(fmt(f) for f in fs), fmt(p)))
    else:
        lines.append("%s = sum over %s of %s" % (lhs, ", ".join(hidden), " · ".join(
            "P(%s%s)" % (v, (" | " + ",".join(net["parents"][v])) if net["parents"].get(v) else "") for v in rel)))
        for a, fs, p in terms:
            lines.append("  %s: %s = %s" % (", ".join("%s=%s" % (h, a[h]) for h in hidden), " × ".join(fmt(f) for f in fs), fmt(p)))
        lines.append("= %s = %s" % (" + ".join(fmt(t[2]) for t in terms), fmt(total)))
    return total, lines


def answer(net, query, evidence=None):
    """P(query | evidence) with steps. query/evidence: {var: value}."""
    evidence = evidence or {}
    if not evidence:
        return describe_joint(net, query)
    both = dict(evidence)
    both.update(query)
    num, l1 = describe_joint(net, both, "P(%s)" % ", ".join("%s=%s" % kv for kv in both.items()))
    den, l2 = describe_joint(net, evidence, "P(%s)" % ", ".join("%s=%s" % kv for kv in evidence.items()))
    val = num / den
    q = ", ".join("%s=%s" % kv for kv in query.items())
    e = ", ".join("%s=%s" % kv for kv in evidence.items())
    lines = ["P(%s | %s) = P(%s, %s) / P(%s)" % (q, e, q, e, e), "Numerator:"] + l1 + ["Denominator (marginalize the query variable out too):"] + l2 + [
        "P(%s | %s) = %s / %s = %s" % (q, e, fmt(num), fmt(den), fmt(val))]
    return val, lines


def count_params(net):
    """Independent numbers the network needs vs a full joint table."""
    bn = 0
    full = 1
    for v, vals in net["vars"].items():
        rows = 1
        for p in net["parents"].get(v, []):
            rows *= len(net["vars"][p])
        bn += rows * (len(vals) - 1)
        full *= len(vals)
    return bn, full - 1
