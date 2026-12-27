"""R35 checks on stored coalition values (integers only, no solver).
1 full monotonicity: minimum disclosure with ALL 14 interior coalitions disclosable, against supported-only
2 matching rule: both possible stressors per pair
3 re-solved values (SciPy version logged) against the stored values
4 submodularity of the closed-form minimum on random monotone tables
usage: r35_checks.py <results_dir> <recheck_dir> <out.json>
"""
import itertools, json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nrp_followup import bounds, ok, related, weights, SUB

res, rec, out = sys.argv[1:]
R = {}
for tag, f in (("A", "nrp_gap0_merged.json"), ("B", "nrp_v2_merged.json")):
    G = {g: {int(m): round(x[0]) for m, x in d.items()} for g, d in json.load(open(f"{res}/{f}")).items()}
    full = supp = ties = 0; diff = []; mt = {"first": 0, "second": 0, "best": 0, "worst": 0}; per = {"box_gt": 0, "match_gt_lat": 0}
    for g, v in G.items():
        lo, hi = v[0], v[15]
        for i, j in itertools.combinations(range(4), 2):
            P, M = weights(4, i, j); K = sorted(P) + sorted(M)
            d = sum(w * v[S] for S, w in P.items()) - sum(w * v[S] for S, w in M.items()); sg = (d > 0) - (d < 0); ties += d == 0
            mini = lambda pool, rel: next(r for r in range(len(pool) + 1) if any(ok(*bounds(P, M, v, lo, hi, Q, rel), sg) for Q in itertools.combinations(pool, r)))
            a = mini(range(1, 15), SUB); s = mini(K, SUB); full += a; supp += s
            if a != s: diff.append([tag, g, i, j, sg, s, a])
            m = [mini(K, related("matching", k)) for k in range(4) if k not in (i, j)]
            mt["first"] += m[0]; mt["second"] += m[1]; mt["best"] += min(m); mt["worst"] += max(m); per["match_gt_lat"] += m[0] > s
    cmp = {}
    for g in G:
        p = f"{rec}/{tag}/inst{g}.json"
        if os.path.exists(p) and os.path.getsize(p):
            new = json.load(open(p)); new = new.get(g, new)
            cmp[g] = [sum(round(new[str(S)][0]) == G[g][S] for S in range(16)), len(new), max(abs(x[0] - x[2]) for x in new.values())]
    R[tag] = dict(ties=ties, supported_only=supp, all_coalitions=full, differing=diff, matching=mt, **per, resolved=cmp)

rng = random.Random(1); bad = n_t = 0
for _ in range(300):
    n = rng.choice((3, 4, 5)); it = [(rng.randint(1, 9), rng.randrange(1 << n)) for _ in range(6)]
    v = [sum(c for c, m in it if (m & S if rng is None else m & S == m)) for S in range(1 << n)]
    P, M = weights(n, 0, 1); f = lambda Q: bounds(P, M, v, v[0], v[-1], Q, SUB)[0]; C = range(1, (1 << n) - 1)
    A = rng.sample(C, rng.randint(0, len(C) - 2)); B = A + [c for c in C if c not in A and rng.random() < .4]
    for c in C:
        if c not in B:
            n_t += 1; bad += (f(A + [c]) - f(A) < f(B + [c]) - f(B)) or f(A + [c]) < f(A)
R["submodular_tests"] = n_t; R["submodular_violations"] = bad
json.dump(R, open(out, "w"), indent=1); print(json.dumps(R))
