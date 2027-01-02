"""Minimum disclosure under full monotonicity when EVERY interior coalition may be disclosed (the problem as defined),
next to the supported-coordinates-only count. Exhaustive over all 2^14 disclosure sets, integers only.
Ties are confirmed separately by linear programs over all 16 coordinates.
usage: lattice_all_coalitions.py <results_dir> <out.json>"""
import glob, itertools, json, os, re, sys
import numpy as np, scipy
from scipy.optimize import linprog
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nrp_followup import weights

res, out = sys.argv[1:]
q = np.arange(1 << 14); pop = sum((q >> b) & 1 for b in range(14)); PAIRS = list(itertools.combinations(range(4), 2))


def load(f):
    return {g: [round(d[str(S)][0]) for S in range(16)] for g, d in json.load(open(f"{res}/{f}")).items()}


def local1():
    G = {}
    for p in glob.glob(f"{res}/nrp_local1/*.json"):
        d = json.load(open(p)); m = re.search(r"(\d+)\.json$", p)
        d = d.get(m.group(1), d) if m else d
        if all(str(S) in d and d[str(S)][0] is not None for S in range(16)):
            G[m.group(1)] = [round(d[str(S)][0]) for S in range(16)]
    return G


def mono(v):
    return all(v[S] <= v[S | 1 << k] for S in range(16) for k in range(4))


def game(v):
    dn = np.full((16, 1 << 14), v[0]); up = np.full((16, 1 << 14), v[15]); dn[15] = v[15]; up[0] = v[0]
    for C in range(1, 15):
        has = (q >> (C - 1)) & 1 == 1
        for S in range(16):
            if C & S == C: dn[S][has] = np.maximum(dn[S][has], v[C])
            if S & C == S: up[S][has] = np.minimum(up[S][has], v[C])
    al = np.ones(1 << 14, bool); rows = []
    for i, j in PAIRS:
        P, M = weights(4, i, j)
        L = sum(w * dn[S] for S, w in P.items()) - sum(w * up[S] for S, w in M.items())
        U = sum(w * up[S] for S, w in P.items()) - sum(w * dn[S] for S, w in M.items())
        d = sum(w * v[S] for S, w in P.items()) - sum(w * v[S] for S, w in M.items())
        c = L > 0 if d > 0 else U < 0 if d < 0 else (L == 0) & (U == 0); al &= c
        sup = sum(1 << (S - 1) for S in list(P) + list(M)); only = q & ~sup == 0
        f = L if d > 0 else -U if d < 0 else L - U
        cur = n = 0
        while not c[cur]:                                   # greedy over all coalitions, first best
            cur = max((cur | 1 << b for b in range(14) if not cur >> b & 1), key=lambda z: f[z]); n += 1
        a = int(pop[c].min()); w = int(q[c & (pop == a)][0])
        rows.append(dict(pair=[i, j], sign=(d > 0) - (d < 0), all=a, supported=int(pop[c & only].min()), greedy=n, witness=[b + 1 for b in range(14) if w >> b & 1]))
    return rows, int(pop[al].min())


def lp_tie(v, i, j, size):
    """Number of disclosure sets of the given size that certify the tie, by LP over the whole monotone region."""
    P, M = weights(4, i, j); c = np.zeros(16)
    for S, w in P.items(): c[S] = w
    for S, w in M.items(): c[S] = -w
    A = []
    for S in range(16):
        for k in range(4):
            if not S >> k & 1:
                r = np.zeros(16); r[S] = 1; r[S | 1 << k] = -1; A.append(r)
    A = np.array(A); b = np.zeros(len(A)); n = 0
    for Q in itertools.combinations(range(1, 15), size):
        bd = [(v[S], v[S]) if S in Q or S in (0, 15) else (v[0], v[15]) for S in range(16)]
        r = linprog(-c, A_ub=A, b_ub=b, bounds=bd); assert r.status == 0
        if -r.fun < 1e-6:
            r = linprog(c, A_ub=A, b_ub=b, bounds=bd); assert r.status == 0
            n += r.fun > -1e-6
    return n


R = dict(scipy=scipy.__version__)
for tag, G in (("A", load("nrp_gap0_merged.json")), ("B", load("nrp_v2_merged.json")), ("A_weights_div10", load("nrp_sens10_merged.json")), ("intermediate", local1())):
    G = {g: v for g, v in G.items() if mono(v)}; per = {}
    for g, v in G.items():
        rows, joint = game(v); per[g] = dict(all=sum(r["all"] for r in rows), supported=sum(r["supported"] for r in rows), joint=joint, rows=rows)
        for r in rows:
            if r["all"] != r["supported"] and tag != "intermediate":
                r["lp_sets_below"], r["lp_sets_at"] = lp_tie(v, *r["pair"], r["all"] - 1), lp_tie(v, *r["pair"], r["all"])
    a = [r for p in per.values() for r in p["rows"]]
    R[tag] = dict(games=len(G), pairs=len(a), ties=sum(r["sign"] == 0 for r in a), all=sum(r["all"] for r in a), supported=sum(r["supported"] for r in a), joint=sum(p["joint"] for p in per.values()),
                  greedy=sum(r["greedy"] for r in a), greedy_optimal=sum(r["greedy"] == r["all"] for r in a), per_game=per)
    print(tag, {k: x for k, x in R[tag].items() if k != "per_game"}); print([(g, r) for g, p in per.items() for r in p["rows"] if r["all"] != r["supported"]])
json.dump(R, open(out, "w"), indent=1)
