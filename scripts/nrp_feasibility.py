"""Which excluded instances are infeasible under the stressors? Hard rules act on each employee separately and demand is soft,
so a coalition problem is feasible iff every employee has a feasible roster: one small MILP per employee, presolve on and off.
usage: nrp_feasibility.py <scripts_dir> <instances_dir> <out.json> <instances comma separated>"""
import importlib.util, json, pathlib, sys, time
import numpy as np, scipy
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import coo_matrix
sd, inp, out, ids = sys.argv[1:]
sp = importlib.util.spec_from_file_location("g", sd + "/nrp_games_gap0.py"); g = importlib.util.module_from_spec(sp); sp.loader.exec_module(g)


def one(d, st, first, S, cut, presolve):
    H, sh = d["H"], list(d["shifts"]); n = len(sh); R = []; ub = np.ones(H * n); ix = lambda t, s: t * n + s
    off = set(d["off"].get(st["id"], ())) | ({0, 1, 2} if 0 in S and first else set())
    for t in off:
        for s in range(n): ub[ix(t, s)] = 0
    for t in range(H): R.append(([(ix(t, s), 1) for s in range(n)], 0, 1))
    for s, k in enumerate(sh): R.append(([(ix(t, s), 1) for t in range(H)], 0, st["maxshifts"].get(k, H)))
    R.append(([(ix(t, s), d["shifts"][k][0]) for t in range(H) for s, k in enumerate(sh)], st["minmin"], st["maxmin"] - (480 if 3 in S and cut else 0)))
    if R[-1][1] > R[-1][2]: return "infeasible"
    for a, k in enumerate(sh):
        for z in d["shifts"][k][1]:
            for t in range(H - 1): R.append(([(ix(t, a), 1), (ix(t + 1, sh.index(z)), 1)], 0, 1))
    mc = st["maxcons"] - (2 in S)
    for t in range(H - mc): R.append(([(ix(t + k, s), 1) for k in range(mc + 1) for s in range(n)], 0, mc))
    ri = [r for r, x in enumerate(R) for _ in x[0]]; ci = [c for x in R for c, _ in x[0]]; va = [v for x in R for _, v in x[0]]
    A = coo_matrix((va, (ri, ci)), shape=(len(R), H * n)).tocsr(); lo = [x[1] for x in R]; hi = [x[2] for x in R]
    r = milp(np.zeros(H * n), constraints=LinearConstraint(A, lo, hi), integrality=np.ones(H * n), bounds=Bounds(0, ub), options=dict(time_limit=20, presolve=presolve))
    if r.x is not None:                                   # recheck the roster in integers
        x = np.rint(r.x).astype(int); y = A.astype(int) @ x
        return "feasible" if (y >= lo).all() and (y <= hi).all() and (x <= ub).all() else "bad"
    return "infeasible" if r.status == 2 else "unknown"


res = dict(scipy=scipy.__version__)
for q in ids.split(","):
    t0 = time.time(); d = g.parse(pathlib.Path(inp) / f"Instance{q}.txt")
    row = dict(days=d["H"], staff=len(d["staff"]), shifts=len(d["shifts"]))
    for tag in "AB":
        bad = {}
        for m in range(8):
            S = {k for b, k in enumerate((0, 2, 3)) if m >> b & 1}; w = []
            for e, st in enumerate(d["staff"]):
                cut = tag == "A" or e < 2
                if any(e in bad.get(z, ()) for z in range(m) if z & m == z): w.append(e); continue     # already infeasible with fewer stressors
                if e and not (S & {2}) and not (3 in S and cut) and m: continue                         # same problem as the empty coalition
                a = one(d, st, e == 0, S, cut, True)
                if a != "feasible": a2 = one(d, st, e == 0, S, cut, False); assert a == a2 or "unknown" in (a, a2), (q, e, S, a, a2)
                if a == "infeasible": w.append(e)
                elif a != "feasible": row.setdefault("unknown", []).append([tag, e, sorted(S), a])
                if time.time() - t0 > 90: break
            bad[m] = w
        row[tag] = {str(sorted(k for b, k in enumerate((0, 2, 3)) if m >> b & 1)): len(w) for m, w in bad.items() if w}
    row["seconds"] = round(time.time() - t0, 1); res[q] = row; print(q, row, flush=True)
    json.dump(res, open(out, "w"), indent=1)
