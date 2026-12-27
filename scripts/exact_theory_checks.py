"""Exact checks of the theory with the validated solver (certificate.py). Finite tests; they do not replace the proofs.
usage: exact_theory_checks.py <reductions|dp|box|monotone> <out.json>"""
import itertools as it, json, math, random, sys
from fractions import Fraction as F
from opticare_xai_a.certificate import REFUSED, POSITIVE, NEGATIVE, TIE, EvidenceError, bounds, certify

def smallest(ids, ok):
    return next(h for h in range(len(ids) + 1) if any(ok(s) for s in it.combinations(ids, h)))

def cover(vs, es):
    return smallest(vs, lambda s: all(set(e) & set(s) for e in es))

def reductions():
    r = dict(thm_np=0, cor_order=0, hypergraph=0, rem_embed=0, mismatches=0)
    graphs = [(n, es) for n in (2, 3, 4) for k in range(1, math.comb(n, 2) + 1) for es in it.combinations(it.combinations(range(n), 2), k)]
    rng = random.Random(2)
    hyper = [(5, tuple({tuple(sorted(rng.sample(range(5), rng.randint(1, 3)))) for _ in range(rng.randint(2, 4))})) for _ in range(40)]
    for kind, fam in (("graph", graphs), ("hypergraph", hyper)):
        for n, es in fam:
            M = len(es); ys = [("y", u) for u in range(n)]; zs = [("z", e) for e in es]; tau = cover(range(n), es)
            rel = [(("y", u), ("z", e)) for e in es for u in e]; one = {k: 1 for k in ys + zs}
            w = {**{k: F(0) for k in ys}, **{k: F(M + 1) for k in zs}}
            # Theorem 5 after z = -M + (M+1)z': all rows are y <= z', and the constant -M^2 is a fixed coordinate
            a = lambda q: certify({**w, "c": F(-M * M)}, 0, {**one, "c": 1}, rel, {**{k: 1 for k in q}, "c": 1})[0] == POSITIVE
            # Corollary on order relations: the offset is a free coordinate t with box [0,1]
            b = lambda q: certify({**w, "t": F(-M * M)}, 0, 1, rel, {k: 1 for k in q})[0] == POSITIVE
            got = smallest(ys + zs, a), smallest(ys + zs + ["t"], b)
            r["mismatches"] += got != (tau, tau); r["hypergraph" if kind == "hypergraph" else "thm_np"] += 1; r["cor_order"] += kind == "graph"
    for n, es in graphs[:30]:  # Remark on the Shapley coefficient vector
        M = len(es); p = next(p for p in range(3, 9) if math.comb(p - 2, (p - 2) // 2) >= M and 2 ** (p - 1) - 1 >= n); h = (p - 2) // 2
        z = dict(zip(es, it.combinations(range(2, p), h))); ys = [frozenset(c) for k in range(1, p - 1) for c in it.combinations(range(2, p), k)] + [frozenset((0, 1) + c) for k in range(p - 1) for c in it.combinations(range(2, p), k)]
        wt = F(math.factorial(h) * math.factorial(p - 2 - h), math.factorial(p - 1)); y = ys[:n]; Z = {e: frozenset(c) | {0} for e, c in z.items()}
        coef = {**{k: F(0) for k in y}, **{k: wt * (M + 1) for k in Z.values()}, "c": -wt * M * M}
        rel = [(y[u], Z[e]) for e in es for u in e]
        got = smallest(y + list(Z.values()), lambda q: certify(coef, 0, 1, rel, {**{k: 1 for k in q}, "c": 1})[0] == POSITIVE)
        r["mismatches"] += got != cover(range(n), es); r["rem_embed"] += 1
    return r

def dp():
    """Budget at most k: DP value equals the best over all sets of size <= k, for both signs and ties."""
    rng = random.Random(3); r = dict(instances=0, budgets=0, positive=0, negative=0, tie=0, value_mismatch=0, cardinality_mismatch=0)
    while r["instances"] < 500:
        comps, w, x, rel, k = [], {}, {}, [], 0
        for _ in range(rng.randint(1, 3)):
            g = list(range(k, k + rng.randint(1, 3))); k += len(g); comps.append(g)
            vals = sorted(rng.randint(0, 4) for _ in g)
            for c, z in zip(g, vals): w[c], x[c] = F(rng.randint(-3, 3), rng.randint(1, 2)), F(z)
            rel += [(a, b) for a, b in zip(g, g[1:]) if rng.random() < .8]
        d = sum(w[c] * x[c] for c in w)
        if r["instances"] % 5 == 0 and d and w[0]:   # force interior ties in a fifth of the instances
            q = x[0] - d / w[0]
            if not 0 <= q <= 4 or any(e[0] == 0 and q > x[e[1]] for e in rel): continue
            x[0] = q; d = F(0)
        val = lambda L, U: L if d > 0 else -U if d < 0 else L - U
        best = {j: F(0) for j in range(k + 1)}
        for g in comps:
            loc = [(len(s), val(*bounds({c: w[c] for c in g}, 0, 4, [e for e in rel if e[0] in g], {c: x[c] for c in s}))) for h in range(len(g) + 1) for s in it.combinations(g, h)]
            best = {j: max(best[j - h] + z for h, z in loc if h <= j) for j in best}
        run = None; need = None
        for j in range(k + 1):
            for s in it.combinations(range(k), j):
                z = val(*bounds(w, 0, 4, rel, {c: x[c] for c in s})); run = z if run is None else max(run, z)
            r["budgets"] += 1; r["value_mismatch"] += run != best[j]
            if need is None and (run > 0 if d else run == 0): need = j
        r["cardinality_mismatch"] += need != min(j for j in best if (best[j] > 0 if d else best[j] == 0))
        r["instances"] += 1; r["positive" if d > 0 else "negative" if d < 0 else "tie"] += 1
    return r

def box():
    rng = random.Random(4); r = dict(rem_box=0, rem_cost=0, mismatches=0)
    while r["rem_box"] < 300:
        n = rng.randint(1, 7); w = {k: F(rng.randint(-4, 4)) for k in range(n)}; lo = {k: F(rng.randint(-2, 0)) for k in w}; hi = {k: F(rng.randint(0, 3)) for k in w}
        x = {k: F(rng.randint(int(lo[k]) * 2, int(hi[k]) * 2), 2) for k in w}
        if sum(w[k] * x[k] for k in w) <= 0: continue
        gain = sorted((w[k] * (x[k] - (lo[k] if w[k] > 0 else hi[k])) for k in w), reverse=True); s = sum(w[k] * (lo[k] if w[k] > 0 else hi[k]) for k in w); h = 0
        while s <= 0: s += gain[h]; h += 1
        r["mismatches"] += h != smallest(range(n), lambda q: certify(w, lo, hi, (), {k: x[k] for k in q})[0] == POSITIVE); r["rem_box"] += 1
    for _ in range(200):  # Subset Sum with the coefficient vector of four players and m <= 6 items
        m = rng.randint(1, 6); s = [rng.randint(1, 9) for _ in range(m)]; T = rng.randint(1, sum(s)); a = [F(1, 3), F(1, 6), F(1, 6), F(1, 3)]; a = (a + [-z for z in a])[:m + 1]
        w = dict(enumerate(a)); lo, hi, x = {}, {}, {}
        for k in range(m): q = s[k] / abs(a[k]); lo[k], hi[k], x[k] = F(0), q, q if a[k] > 0 else F(0)
        base = sum(min(w[k] * lo[k], w[k] * hi[k]) for k in range(m)); lo[m] = hi[m] = x[m] = (F(1, 2) - T - base) / a[m]
        yes = any(sum(q) == T for h in range(m + 1) for q in it.combinations(s, h))
        got = any(sum(s[k] for k in q) <= T and certify(w, lo, hi, (), {k: x[k] for k in q})[0] == POSITIVE for h in range(m + 1) for q in it.combinations(range(m), h))
        r["mismatches"] += yes != got; r["rem_cost"] += 1
    return r

def monotone():
    """Closed form, submodularity and greedy factor of the monotone proposition against the general solver."""
    rng = random.Random(5); r = dict(games=0, closed_form=0, submodular=0, greedy=0, mismatches=0)
    for t in range(120):
        n = 3 if t % 3 else 4; al = range(1 << n); x = [0] * (1 << n)
        for s in al:
            if s: x[s] = max(x[s ^ 1 << b] for b in range(n) if s >> b & 1) + rng.choice((0, 0, 1, 2, 5))
        wt = lambda s: F(math.factorial(bin(s).count("1") - 1) * math.factorial(n - 1 - bin(s).count("1")), math.factorial(n - 1))
        w = {s: wt(s) * (1 if s & 1 else -1) if (s & 1) != (s >> 1 & 1) else F(0) for s in al}
        if sum(w[s] * x[s] for s in al) <= 0: continue
        rel = [(s, s | 1 << b) for s in al for b in range(n) if not s >> b & 1]; free = [s for s in al if 0 < s < (1 << n) - 1]
        def f(q):
            K = {0, (1 << n) - 1, *q}
            return sum(w[s] * (max(x[c] for c in K if c & s == c) if w[s] > 0 else min(x[c] for c in K if c & s == s)) for s in al)
        for _ in range(6):
            q = [s for s in free if rng.random() < .3]; r["closed_form"] += 1
            r["mismatches"] += f(q) != bounds(w, 0, x[-1], rel, {s: x[s] for s in (0, (1 << n) - 1, *q)})[0]
            big = set(q) | {s for s in free if rng.random() < .3}; e = rng.choice(free); r["submodular"] += 1
            r["mismatches"] += not f({*q, e}) - f(q) >= f(big | {e}) - f(big) >= 0
        opt = smallest(free, lambda q: f(q) > 0); q = []
        while f(q) <= 0: q.append(max((s for s in free if s not in q), key=lambda s: f(q + [s])))
        lam = math.lcm(*(w[s].denominator for s in al)); r["greedy"] += 1
        r["mismatches"] += opt > 0 and len(q) > opt * (1 + math.log(1 - lam * f([]))); r["games"] += 1
    return r

if __name__ == "__main__":
    res = globals()[sys.argv[1]](); print(sys.argv[1], res); json.dump(res, open(sys.argv[2], "w"), indent=1)
