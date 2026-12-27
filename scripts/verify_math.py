"""Exact (Fraction) sanity checks of the paper's formulas. Run: python -I verify_math.py"""
import itertools, random, math, json, pathlib
from fractions import Fraction as F
random.seed(7)

def shapley(n, v):
    phi = [F(0)]*n
    for i in range(n):
        for S in range(1 << n):
            if S >> i & 1: continue
            s = bin(S).count("1")
            phi[i] += F(math.factorial(s)*math.factorial(n-s-1), math.factorial(n))*(v[S | 1 << i]-v[S])
    return phi

def coeffs(n, i, j):
    a = {}
    rest = [k for k in range(n) if k not in (i, j)]
    for r in range(len(rest)+1):
        for T in itertools.combinations(rest, r):
            m = sum(1 << k for k in T); w = F(math.factorial(r)*math.factorial(n-r-2), math.factorial(n-1))
            a[m | 1 << i] = w; a[m | 1 << j] = -w
    return a

log = []
for n in range(2, 7):
    v = [F(random.randint(-9, 9), random.randint(1, 5)) for _ in range(1 << n)]
    phi = shapley(n, v)
    for i, j in itertools.combinations(range(n), 2):
        a = coeffs(n, i, j)
        assert phi[i]-phi[j] == sum(c*v[m] for m, c in a.items()), (n, i, j)
        assert len(a) == 2**(n-1) and sum(abs(c) for c in a.values()) == 2
        assert sum(c for c in a.values() if c > 0) == 1
    log.append(f"n={n}: pairwise coefficient identity, support 2^(n-1), |a|_1=2, positive mass 1 -> OK")

# Proposition 3: DP over budget equals brute force (unit costs), components of size<=2 with box (+optional order/equality)
def local_ext(coefs, box, rel, fixed):
    """min/max of sum coefs*v over component; fixed: dict idx->value; rel in (None,'eq','le')"""
    pts = []
    k = len(coefs)
    lo = [box[t][0] if t not in fixed else fixed[t] for t in range(k)]
    hi = [box[t][1] if t not in fixed else fixed[t] for t in range(k)]
    cand = [(lo[0], lo[1]), (lo[0], hi[1]), (hi[0], lo[1]), (hi[0], hi[1])] if k == 2 else [(lo[0],), (hi[0],)]
    if k == 2 and rel:
        extra = []
        for x in {lo[0], hi[0], lo[1], hi[1]}:
            if lo[0] <= x <= hi[0] and lo[1] <= x <= hi[1]: extra.append((x, x))
        cand += extra
        cand = [p for p in cand if (p[0] == p[1] if rel == 'eq' else p[0] <= p[1])]
    if not cand: return None
    vals = [sum(c*x for c, x in zip(coefs, p)) for p in cand]
    return min(vals), max(vals)

def inst():
    comps = []
    for _ in range(random.randint(2, 4)):
        k = random.choice([1, 2, 2]); coefs = [F(random.choice([-3, -2, -1, 1, 2, 3]), random.choice([1, 2, 3])) for _ in range(k)]
        box = [(F(0), F(random.randint(1, 6))) for _ in range(k)]
        rel = random.choice([None, 'le', 'eq']) if k == 2 else None
        # truth inside region
        while True:
            x = [F(random.randint(0, int(box[t][1]*4)), 4) for t in range(k)]
            if all(box[t][0] <= x[t] <= box[t][1] for t in range(k)) and (rel is None or (rel == 'le' and x[0] <= x[1]) or (rel == 'eq' and x[0] == x[1])):
                break
        comps.append((coefs, box, rel, x))
    return comps

def best_bruteforce(comps):
    sizes = [len(c[0]) for c in comps]
    allidx = [(g, t) for g, c in enumerate(comps) for t in range(len(c[0]))]
    best = None
    for r in range(len(allidx)+1):
        for Q in itertools.combinations(allidx, r):
            tot_lo = tot_hi = F(0); ok = True
            for g, (coefs, box, rel, x) in enumerate(comps):
                fixed = {t: x[t] for (gg, t) in Q if gg == g}
                e = local_ext(coefs, box, rel, fixed)
                if e is None: ok = False; break
                tot_lo += e[0]; tot_hi += e[1]
            if ok and (tot_lo > 0 or tot_hi < 0 or tot_lo == tot_hi == 0):
                return r
    return None

def best_dp(comps):
    INF = None; D = {0: (F(0), F(0))}   # budget -> (lo, hi) ; objective picks by sign of truth below
    truth = sum(sum(c*xx for c, xx in zip(co, x)) for co, _, _, x in comps)
    sign = (truth > 0) - (truth < 0)
    D = {0: F(0)}
    for coefs, box, rel, x in comps:
        opts = []
        for r in range(len(coefs)+1):
            for S in itertools.combinations(range(len(coefs)), r):
                e = local_ext(coefs, box, rel, {t: x[t] for t in S})
                if e is None: continue
                # sign>0: maximise lower; sign<0: minimise upper; tie: minimise width
                val = e[0] if sign > 0 else (-e[1] if sign < 0 else -(e[1]-e[0]))
                opts.append((r, val))
        N = {}
        for b, v in D.items():
            for r, w in opts:
                if b+r not in N or v+w > N[b+r]: N[b+r] = v+w
        D = N
    for b in sorted(D):
        if (sign != 0 and D[b] > 0) or (sign == 0 and D[b] == 0): return b
    return None

n_ok = 0
for _ in range(300):
    c = inst(); b1, b2 = best_bruteforce(c), best_dp(c)
    # brute force certifies any sign; DP targets the true sign -> must agree because only the true sign can be certified
    assert b1 == b2, (b1, b2)
    n_ok += 1
log.append(f"Proposition 3 DP == exhaustive subset search on {n_ok} random decomposable instances (unit costs) -> OK")
pathlib.Path(__file__).parent.parent.joinpath("reports", "verify_math.log").write_text("\n".join(log), encoding="utf-8")
print("\n".join(log))
