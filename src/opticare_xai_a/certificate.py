"""Validated exact certificates for the sign of a weighted sum of partly disclosed values.

Admissible set: a box lo[k] <= x[k] <= hi[k], order relations x[a] <= x[b] on any graph
(components may share coordinates), and disclosed values. All arithmetic is rational.

``certify`` returns POSITIVE, NEGATIVE, TIE or REFUSED (the evidence does not fix the sign).
Malformed or contradictory evidence raises ``EvidenceError``; it never yields a sign.

Exactness: with x written as a sum of threshold indicators [x >= t] over the distinct bounds t,
a linear objective under order relations splits into one minimum-closure problem per threshold.
Minimal closures are nested in t, so the separate optima form one admissible point.
"""
from collections import deque
from fractions import Fraction
from numbers import Rational

POSITIVE, NEGATIVE, TIE, REFUSED = "POSITIVE", "NEGATIVE", "TIE", "REFUSED"


class EvidenceError(ValueError):
    """The evidence is malformed or its admissible set is empty."""


def exact(x, what="value"):
    """Accept integers, Fractions and rational strings; reject floats, NaN and booleans."""
    if isinstance(x, bool) or not isinstance(x, (Rational, str)):
        raise EvidenceError(f"{what}: exact rational required, got {x!r}")
    try:
        return Fraction(x)
    except (ValueError, ZeroDivisionError) as err:
        raise EvidenceError(f"{what}: {x!r} is not a rational number") from err


def sign_of_interval(low, high):
    """Sign fixed by [low, high]; a reversed interval is an error, not a certificate."""
    low, high = exact(low, "low"), exact(high, "high")
    if low > high:
        raise EvidenceError(f"reversed interval [{low}, {high}]")
    if low > 0:
        return POSITIVE
    if high < 0:
        return NEGATIVE
    return TIE if low == high == 0 else REFUSED


def _tighten(lower, upper, relations):
    """Propagate bounds along x[a] <= x[b] to a fixed point (longest path has < n edges)."""
    for _ in range(len(lower) + 1):
        changed = False
        for a, b in relations:
            if lower[a] > lower[b]:
                lower[b], changed = lower[a], True
            if upper[b] < upper[a]:
                upper[a], changed = upper[b], True
        if not changed:
            break
    for k in lower:
        if lower[k] > upper[k]:
            raise EvidenceError(f"empty admissible set at coordinate {k!r}")


def region(ids, lo, hi, relations=(), disclosed=None):
    """Validate the evidence and return tightened (lower, upper) bounds."""
    ids = list(ids)
    if len(set(ids)) != len(ids):
        raise EvidenceError("duplicate coordinate id")
    known, disclosed = set(ids), dict(disclosed or {})
    lower, upper = {}, {}
    for k in ids:
        try:
            a = exact(lo[k] if isinstance(lo, dict) else lo, f"lower bound of {k!r}")
            b = exact(hi[k] if isinstance(hi, dict) else hi, f"upper bound of {k!r}")
        except KeyError as err:
            raise EvidenceError(f"missing bound for {k!r}") from err
        if a > b:
            raise EvidenceError(f"reversed box for {k!r}: [{a}, {b}]")
        lower[k], upper[k] = a, b
    for k, x in disclosed.items():
        if k not in known:
            raise EvidenceError(f"disclosure of unknown coordinate {k!r}")
        x = exact(x, f"disclosed value of {k!r}")
        if not lower[k] <= x <= upper[k]:
            raise EvidenceError(f"disclosed {k!r} = {x} outside [{lower[k]}, {upper[k]}]")
        lower[k] = upper[k] = x
    for a, b in relations:
        if a not in known or b not in known:
            raise EvidenceError(f"relation on unknown coordinate: {(a, b)!r}")
    _tighten(lower, upper, relations)
    return lower, upper


def _closure_min(cost, forced, banned, relations):
    """Least cost of a set S with forced <= S, S disjoint from banned, a in S => b in S."""
    s, t = object(), object()
    cap = {s: {}, t: {}, **{k: {} for k in cost}}
    big = sum(abs(c) for c in cost.values()) + 1

    def add(u, v, c):
        cap[u][v] = cap[u].get(v, 0) + c
        cap[v].setdefault(u, 0)

    for k, c in cost.items():  # source side = S
        c = c - big if k in forced else c + big if k in banned else c
        add(s, k, -c) if c < 0 else add(k, t, c)
    inf = big * (2 * len(cost) + 2)
    for a, b in relations:
        add(a, b, inf)
    while True:
        back, queue = {s: None}, deque([s])
        while queue and t not in back:
            u = queue.popleft()
            for v, c in cap[u].items():
                if c > 0 and v not in back:
                    back[v] = u
                    queue.append(v)
        if t not in back:
            break
        path, v = [], t
        while back[v] is not None:
            path.append((back[v], v))
            v = back[v]
        push = min(cap[u][v] for u, v in path)
        for u, v in path:
            cap[u][v] -= push
            cap[v][u] += push
    chosen = {k for k in cost if k in back}
    if not forced <= chosen or chosen & banned:
        raise EvidenceError("inconsistent threshold problem")
    return sum((cost[k] for k in chosen), Fraction(0))


def _minimum(weights, lower, upper, relations):
    levels = sorted(set(lower.values()) | set(upper.values()))
    total = sum((w * levels[0] for w in weights.values()), Fraction(0))
    for prev, cur in zip(levels, levels[1:]):
        forced = {k for k in lower if lower[k] >= cur}
        banned = {k for k in upper if upper[k] < cur}
        total += (cur - prev) * _closure_min(weights, forced, banned, relations)
    return total


def bounds(weights, lo, hi, relations=(), disclosed=None):
    """Exact (minimum, maximum) of sum weights[k] x[k] over the admissible set."""
    weights = {k: exact(w, f"weight of {k!r}") for k, w in weights.items()}
    relations = [tuple(r) for r in relations]
    lower, upper = region(weights, lo, hi, relations, disclosed)
    low = _minimum(weights, lower, upper, relations)
    high = -_minimum({k: -w for k, w in weights.items()}, lower, upper, relations)
    return low, high


def certify(weights, lo, hi, relations=(), disclosed=None):
    """Return (verdict, low, high)."""
    low, high = bounds(weights, lo, hi, relations, disclosed)
    return sign_of_interval(low, high), low, high
