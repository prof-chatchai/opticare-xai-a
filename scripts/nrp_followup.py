"""Follow-up computations on the stored nurse-rostering coalition values (no solver runs on instances).

modes:  nrp <results_dir> <out.json>     recount, joint minima, online policies, tuning-instance deletion
        scale <out.json>                 exact MILP / greedy on synthetic monotone games, n = 5..8
All sign decisions on the stored integer values use integers: weights are scaled by (n-1)!.
"""
import itertools, json, math, random, sys, time

SUB = lambda a, b: a & b == a


def weights(n, i, j):
    """(coalitions with +w, coalitions with -w), weights scaled by (n-1)!"""
    P, M = {}, {}
    for S in range(1 << n):
        a, b = S >> i & 1, S >> j & 1
        if a != b:
            t = bin(S).count("1") - 1
            (P if a else M)[S] = math.factorial(t) * math.factorial(n - t - 2)
    return P, M


def related(system, k):
    if system == "independent":
        return lambda a, b: a == b
    if system == "matching":           # one nesting edge S < S+k per coordinate
        return lambda a, b: a == b or b == a | 1 << k
    return SUB                          # lattice


def bounds(P, M, v, lo, hi, Q, rel):
    """Closed form: every coordinate at the best bound implied by the box and a related disclosed value."""
    down = lambda S: max([lo] + [v[D] for D in Q if rel(D, S)])
    up = lambda S: min([hi] + [v[D] for D in Q if rel(S, D)])
    L = sum(w * down(S) for S, w in P.items()) - sum(w * up(S) for S, w in M.items())
    U = sum(w * up(S) for S, w in P.items()) - sum(w * down(S) for S, w in M.items())
    return L, U


def ok(L, U, s):
    return L > 0 if s > 0 else U < 0 if s < 0 else L == U == 0


def nrp(folder, out):
    res = {}
    for tag, f, ref in (("A", "nrp_gap0_merged.json", "nrp_disclosure_lp.json"), ("B", "nrp_v2_merged.json", "nrp_v2_lp.json")):
        G = {g: {int(m): round(x[0]) for m, x in d.items()} for g, d in json.load(open(f"{folder}/{f}")).items()}
        stored = json.load(open(f"{folder}/{ref}"))
        assert all(abs(x[0] - round(x[0])) < 1e-4 for d in json.load(open(f"{folder}/{f}")).values() for x in d.values())
        n, R = 4, random.Random(20261226)
        tot = {s: dict(minimum=0, dp=0, greedy=0, online=0, rnd=0.0, joint=0, stored_mismatch=0) for s in ("independent", "matching", "lattice")}
        per, box_ok = {}, True
        for g, v in G.items():
            assert all(v[S] <= v[S | 1 << k] for S in v for k in range(n))
            lo, hi = min(v.values()), max(v.values()); box_ok &= lo == v[0] and hi == v[15]
            per[g] = {}
            for s in tot:
                certs, cnt = [], 0
                for i, j in itertools.combinations(range(n), 2):
                    P, M = weights(n, i, j); k = next(x for x in range(n) if x not in (i, j)); rel = related(s, k)
                    d = sum(w * v[S] for S, w in P.items()) - sum(w * v[S] for S, w in M.items()); sg = (d > 0) - (d < 0)
                    K = sorted(P) + sorted(M)
                    good = [frozenset(Q) for r in range(9) for Q in itertools.combinations(K, r) if ok(*bounds(P, M, v, lo, hi, Q, rel), sg)]
                    m = min(map(len, good)); tot[s]["minimum"] += m; cnt += m
                    # Algorithm 1 with components = i-side and j-side (valid for every system: no relation crosses)
                    F = [None] * 9; F[0:9] = [0] * 9
                    better = (max if sg > 0 else min)
                    for side, other in ((P, {}), ({}, M)):
                        loc = {}
                        for r in range(5):
                            for Q in itertools.combinations(sorted(side or other), r):
                                L, U = bounds(side, other, v, lo, hi, Q, rel)
                                x = L if sg > 0 else U if sg < 0 else U - L
                                loc[r] = better(loc.get(r, x), x)
                        F = [better(F[b - r] + x for r, x in loc.items() if r <= b) for b in range(9)]
                    dp = next(b for b in range(9) if (F[b] > 0 if sg > 0 else F[b] < 0 if sg < 0 else F[b] == 0))
                    tot[s]["dp"] += dp
                    # greedy cover (offline, knows values and sign)
                    Q = []
                    while not ok(*bounds(P, M, v, lo, hi, Q, rel), sg):
                        def gain(c):
                            L, U = bounds(P, M, v, lo, hi, Q + [c], rel)
                            return L if sg > 0 else -U if sg < 0 else L - U
                        Q.append(max((c for c in K if c not in Q), key=gain))
                    tot[s]["greedy"] += len(Q)
                    # online: reveal the coordinate whose own weighted interval is widest; stop at first certificate
                    any_cert = lambda Q: any(ok(*bounds(P, M, v, lo, hi, Q, rel), t) for t in (1, -1, 0))
                    Q = []
                    while not any_cert(Q):
                        def width(c):
                            dn = max([lo] + [v[D] for D in Q if rel(D, c)]); up = min([hi] + [v[D] for D in Q if rel(c, D)])
                            return (P.get(c) or M.get(c)) * (up - dn)
                        Q.append(max((c for c in K if c not in Q), key=width))
                    tot[s]["online"] += len(Q)
                    for _ in range(50):
                        o = K[:]; R.shuffle(o); tot[s]["rnd"] += next(r for r in range(9) if any_cert(o[:r])) / 50
                    certs.append(good)
                    row = next(r for r in stored["rows"] if r["game"] == g and r["pair"] == [i, j]) if "rows" in stored else None
                    if row:
                        tot[s]["stored_mismatch"] += row[s] != m
                per[g][s] = cnt
                # joint minimum: one set of coalition values certifying all six relations
                coal = [S for S in range(1, 15)]; mask = {S: 1 << p for p, S in enumerate(coal)}
                fam = [{sum(mask[x] for x in q) for q in c} for c in certs]
                # certificates are upward closed in the supported coordinates of each pair
                supp = [sum(mask[x] for x in range(1, 15) if (x >> i & 1) != (x >> j & 1)) for i, j in itertools.combinations(range(n), 2)]
                best = min(bin(q).count("1") for q in range(1 << 14) if all(q & supp[p] in fam[p] for p in range(6)))
                tot[s]["joint"] += best; per[g][s + "_joint"] = best
        for s in tot:
            tot[s]["rnd"] = round(tot[s]["rnd"], 1)
        noinst1 = {s: sum(per[g][s] for g in per if g != "1") for s in tot}
        res[tag] = dict(games=len(G), pairs=6 * len(G), full_per_pair=48 * len(G), full_joint=14 * len(G), box_equals_v0_vN=box_ok,
                        totals=tot, without_instance_1=noinst1, per_game=per, stored_totals=stored["summary"]["totals"])
    json.dump(res, open(out, "w"), indent=1)
    for t in res:
        print(t, {k: x for k, x in res[t].items() if k != "per_game"})


def scale(out):
    import numpy as np, scipy
    from scipy.optimize import milp, LinearConstraint, Bounds
    from scipy.sparse import coo_matrix
    R = random.Random(20261226); rows = []; t00 = time.time()
    for n, reps in ((5, 10), (6, 10), (7, 10), (8, 6)):
        for rep in range(reps):
            items = [(R.randint(1, 100), sum(1 << p for p in range(n) if R.random() < .3)) for _ in range(3 * n)]
            v = [sum(c for c, m in items if m & S) for S in range(1 << n)]      # weighted coverage: monotone, integer
            P, M = weights(n, 0, 1); N = (1 << n) - 1
            d = sum(w * v[S] for S, w in P.items()) - sum(w * v[S] for S, w in M.items())
            if d < 0:
                P, M = M, P
            if d == 0:
                continue
            base = sum(w * v[0] for w in P.values()) - sum(w * v[N] for w in M.values())
            C = list(range(1, N)); ix = {S: p for p, S in enumerate(C)}
            opt = [[(c, w * (v[c] - v[0])) for c in C if SUB(c, S) and v[c] > v[0]] for S, w in P.items()]
            opt += [[(c, w * (v[N] - v[c])) for c in C if SUB(S, c) and v[c] < v[N]] for S, w in M.items()]
            need = 1 - base                                                    # integer data: strict > 0 means >= 1
            # greedy
            cur, Q, t0 = [0] * len(opt), [], time.time()
            by = {c: [] for c in C}
            for r, o in enumerate(opt):
                for c, gn in o:
                    by[c].append((r, gn))
            while sum(cur) < need:
                c = max(C, key=lambda c: sum(max(0, gn - cur[r]) for r, gn in by[c]))
                Q.append(c)
                for r, gn in by[c]:
                    cur[r] = max(cur[r], gn)
            tg = time.time() - t0
            # exact MILP (facility-location cover), presolve off because of the audited presolve defect
            nx = len(C); ri, ci, va, lb, ub, m, q = [], [], [], [], [], 0, nx; gains = {}
            for o in opt:
                for c, gn in o:
                    ri += [m, m]; ci += [q, ix[c]]; va += [1, -1]; lb.append(-np.inf); ub.append(0); m += 1
                    gains[q] = gn; q += 1
                for z in range(q - len(o), q):
                    ri.append(m); ci.append(z); va.append(1)
                lb.append(-np.inf); ub.append(1); m += 1
            sc = need
            for z, gn in gains.items():
                ri.append(m); ci.append(z); va.append(gn / sc)
            lb.append(1 - 1e-9); ub.append(np.inf); m += 1
            t0 = time.time()
            r = milp(np.r_[np.ones(nx), np.zeros(q - nx)], constraints=LinearConstraint(coo_matrix((va, (ri, ci)), shape=(m, q)).tocsr(), lb, ub),
                     integrality=np.r_[np.ones(nx), np.zeros(q - nx)], bounds=Bounds(0, 1), options=dict(time_limit=8, presolve=False))
            tm = time.time() - t0; ex = lbd = None
            if r.x is not None:
                sel = [c for c in C if r.x[ix[c]] > .5]
                val = base + sum(max([0] + [gn for c, gn in o if c in sel]) for o in opt)
                ex = len(sel) if val > 0 else None                              # incumbent rechecked in integers
            if r.mip_dual_bound is not None:
                lbd = math.ceil(r.mip_dual_bound - 1e-6)
            rows.append(dict(n=n, supported=1 << n - 1, milp=ex, lower=lbd, optimal=ex is not None and ex == lbd, greedy=len(Q), t_milp=round(tm, 2), t_greedy=round(tg, 3)))
        if time.time() - t00 > 150:
            break
    json.dump(dict(scipy=scipy.__version__, rows=rows), open(out, "w"), indent=1)
    for n in sorted({r["n"] for r in rows}):
        q = [r for r in rows if r["n"] == n]; o = [r for r in q if r["optimal"]]
        print(n, "games", len(q), "proved", len(o), "mean exact", round(sum(r["milp"] for r in o) / max(1, len(o)), 2), "supported", 1 << n - 1,
              "greedy=opt", sum(r["greedy"] == r["milp"] for r in o), "max ratio", round(max([r["greedy"] / r["milp"] for r in o] or [0]), 2),
              "max t", max(r["t_milp"] for r in q))
    print("scipy", scipy.__version__)


if __name__ == "__main__":
    nrp(*sys.argv[2:]) if sys.argv[1] == "nrp" else scale(*sys.argv[2:])
