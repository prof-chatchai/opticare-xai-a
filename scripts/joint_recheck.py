"""Second route for the joint lattice minimum: pure-Python closed form (nrp_followup.bounds) over all sets of size m-1 (none may
certify) and size m (one must), and linear programs on that witness. usage: joint_recheck.py <results_dir> <lattice_all.json> <A|B>"""
import itertools, json, os, sys
import numpy as np
from scipy.optimize import linprog
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nrp_followup import bounds, ok, weights, SUB
res, f, tag = sys.argv[1:]
R = json.load(open(f))[tag]["per_game"]; G = json.load(open(f"{res}/{dict(A='nrp_gap0_merged.json', B='nrp_v2_merged.json')[tag]}"))
A = np.zeros((32, 16)); r = 0
for S in range(16):
    for k in range(4):
        if not S >> k & 1: A[r, S], A[r, S | 1 << k] = 1, -1; r += 1
tot = 0
for g, d in G.items():
    v = [round(d[str(S)][0]) for S in range(16)]; pr = []
    for i, j in itertools.combinations(range(4), 2):
        P, M = weights(4, i, j); x = sum(w * v[S] for S, w in P.items()) - sum(w * v[S] for S, w in M.items()); pr.append((P, M, (x > 0) - (x < 0)))
    cert = lambda Q: all(ok(*bounds(P, M, v, v[0], v[15], Q, SUB), s) for P, M, s in pr)
    m = R[g]["joint"]; assert not any(cert(Q) for Q in itertools.combinations(range(1, 15), m - 1)), g
    W = next(Q for Q in itertools.combinations(range(1, 15), m) if cert(Q)); tot += m
    bd = [(v[S], v[S]) if S in W or S in (0, 15) else (v[0], v[15]) for S in range(16)]
    for P, M, s in pr:
        c = np.zeros(16)
        for S, w in P.items(): c[S] = w
        for S, w in M.items(): c[S] = -w
        lo = linprog(c, A_ub=A[:r], b_ub=np.zeros(r), bounds=bd).fun; hi = -linprog(-c, A_ub=A[:r], b_ub=np.zeros(r), bounds=bd).fun
        assert (lo > 1e-6 if s > 0 else hi < -1e-6 if s < 0 else abs(lo) + abs(hi) < 1e-6), g
print(tag, "joint", tot, "PASS")
