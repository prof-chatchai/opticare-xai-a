"""how much do LP-relaxation lower bounds save when they are added to the box and to the nesting relations?
usage: lp_bounds.py <instances dir> <values.json> <A|B> <out.json>   No integer program is solved."""
import sys, json, os, math, time, itertools as it, pathlib, importlib
os.environ.update(DEMAND_DAYS="1", MIN_CUT="480", MIN_STAFF="2"); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import scipy, scipy.optimize as so
folder, vals, t, out = sys.argv[1:5]; assert scipy.__version__ != "1.17.0"
M = importlib.import_module("nrp_games_gap0" if t == "A" else "nrp_games_v2"); full = so.milp
M.milp = lambda c, constraints, integrality, bounds, options: full(c, constraints=constraints, bounds=bounds, options=options)
G = json.load(open(vals)); f = math.factorial; rep = dict(set=t, scipy=scipy.__version__, games={}, totals={}, invalid_bounds=0); pc = lambda s: bin(s).count("1")
keys = ("box", "lattice", "box+LP", "lattice+LP"); tot = dict.fromkeys(keys, 0); T0 = time.time()
for g in sorted(G, key=int):
    x = [round(G[g][str(S)][0]) for S in range(16)]; d = M.parse(pathlib.Path(folder) / f"Instance{g}.txt"); t0 = time.time(); lp = []
    for S in range(16):
        r = M.solve(d, {b for b in range(4) if S >> b & 1}); assert r[1] == 0; lp.append(math.ceil(r[0] - 1e-6)); rep["invalid_bounds"] += lp[-1] > x[S]
    row = dict(lp=lp, exact=x, tight=sum(a == b for a, b in zip(lp, x)), lp_seconds=round(time.time() - t0, 2), minimum=dict.fromkeys(keys, 0))
    for i, j in it.combinations(range(4), 2):
        W = {S: f(pc(S) - 1) * f(3 - pc(S)) * (1 if S >> i & 1 else -1) for S in range(16) if (S >> i & 1) != (S >> j & 1)}; truth = sum(c * x[S] for S, c in W.items())
        for k in keys:
            nest = "lattice" in k; low = [max(x[0], lp[S]) if "LP" in k else x[0] for S in range(16)]
            if nest: low = [max(low[C] for C in range(16) if C & S == C) for S in range(16)]
            pool = list(range(1, 15)) if nest else list(W)
            def ext(Q):
                lo = {S: max([low[S]] + [x[C] for C in Q if (C & S == C if nest else C == S)]) for S in W}; hi = {S: min([x[15]] + [x[C] for C in Q if (C & S == S if nest else C == S)]) for S in W}
                return sum(c * (lo[S] if c > 0 else hi[S]) for S, c in W.items()), sum(c * (hi[S] if c > 0 else lo[S]) for S, c in W.items())
            ok = lambda b: b[0] > 0 or b[1] < 0 or b == (0, 0)
            h = next(h for h in range(15) if any(ok(ext(Q)) for Q in it.combinations(pool, h))); row["minimum"][k] += h; tot[k] += h
    rep["games"][g] = row; print(t, g, row["minimum"], "tight", row["tight"], row["lp_seconds"], "s", flush=True)
rep["totals"] = tot; rep["seconds"] = round(time.time() - T0, 1); json.dump(rep, open(out, "w"), indent=1); print(t, tot, "invalid", rep["invalid_bounds"])
