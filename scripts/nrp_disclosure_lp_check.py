"""Second, separately coded minimum-disclosure counter for the NRP-derived games (v5).

Differs from wp2_nrp_disclosure.py in method, not only in code:
  * extrema of a^T v are computed by linear programming over the whole admissible region
    (scipy.optimize.linprog, HiGHS), not by enumerating vertices of two-coordinate components;
  * optimality of each coalition value is checked from the stored dual bound (zero-gap run);
  * besides the 'matching' coupling of the pilot (one nesting edge per coordinate, disjoint pairs),
    it evaluates a 'lattice' coupling with EVERY valid nesting v(S) <= v(S+k) among supported
    coordinates and the two box-only coordinates v(empty), v(N) left out (they carry zero weight).
    The lattice region is not decomposable, so the dynamic program of the paper does not apply;
    minima are found by exhaustive search over coordinate subsets.
Certification uses a margin: L > tol (positive), U < -tol (negative), |L|,|U| <= tol (exact tie; values are integers).

Usage: python -I nrp_disclosure_lp_check.py <dir with inst*.json> <out.json> [game ids...]
(game ids restrict the run, so disjoint subsets can run in parallel and be merged.)
"""
import itertools, json, math, pathlib, sys
import numpy as np
from scipy.optimize import linprog

N_PL, TOL = 4, 1e-7


def load(folder):
    games = {}
    for f in sorted(pathlib.Path(folder).glob('inst*.json'), key=lambda p: int(p.stem[4:])):
        for g, vals in json.load(open(f)).items():
            ok = all(x[1] == 0 and x[0] is not None and x[2] is not None and x[0] - x[2] < 0.5 for x in vals.values())
            games[g] = ({int(m): round(x[0]) for m, x in vals.items()}, ok)
    return games


def pair_coeffs(i, j):
    rest = [k for k in range(N_PL) if k not in (i, j)]
    a = {}
    for r in range(len(rest) + 1):
        w = math.factorial(r) * math.factorial(N_PL - r - 2) / math.factorial(N_PL - 1)
        for T in itertools.combinations(rest, r):
            m = sum(1 << k for k in T)
            a[m | 1 << i] = w
            a[m | 1 << j] = -w
    return a


def extrema(a, keys, lo, hi, edges, fixed):
    """min and max of sum a_k v_k s.t. lo<=v<=hi, v_s<=v_t for (s,t) in edges, v_k fixed for k in fixed."""
    idx = {k: n for n, k in enumerate(keys)}
    c = np.array([a[k] for k in keys])
    A = np.zeros((len(edges), len(keys)))
    for r, (s, t) in enumerate(edges):
        A[r, idx[s]] = 1.0
        A[r, idx[t]] = -1.0
    bnds = [(fixed[k], fixed[k]) if k in fixed else (lo, hi) for k in keys]
    kw = dict(A_ub=A if edges else None, b_ub=np.zeros(len(edges)) if edges else None, bounds=bnds, method='highs')
    lmin = linprog(c, **kw)
    lmax = linprog(-c, **kw)
    assert lmin.status == 0 and lmax.status == 0, 'evidence region empty or LP failure'
    return lmin.fun, -lmax.fun


def min_disclosure(a, v, lo, hi, edges, sign):
    keys = sorted(a)
    for size in range(len(keys) + 1):
        for K in itertools.combinations(keys, size):
            L, U = extrema(a, keys, lo, hi, edges, {k: float(v[k]) for k in K})
            if (sign > 0 and L > TOL) or (sign < 0 and U < -TOL) or (sign == 0 and abs(L) <= TOL and abs(U) <= TOL):
                return size, list(K)
    raise AssertionError('full disclosure must certify the true relation')


def main(folder, out, *only):
    rows, skipped = [], []
    for g, (v, ok) in load(folder).items():
        if only and g not in only:
            continue
        if not ok:
            skipped.append(g)
            continue
        assert all(v[m] <= v[m | 1 << k] for m in v for k in range(N_PL)), 'nesting violated in ' + g
        lo, hi = float(min(v.values())), float(max(v.values()))
        for i, j in itertools.combinations(range(N_PL), 2):
            a = pair_coeffs(i, j)
            truth = sum(w * v[s] for s, w in a.items())
            sign = (truth > TOL) - (truth < -TOL)
            k = next(x for x in range(N_PL) if x not in (i, j))
            matching = [(s ^ (1 << k), s) for s in a if (s >> k) & 1 and (s ^ (1 << k)) in a]
            lattice = [(s, s | 1 << b) for s in a for b in range(N_PL) if not (s >> b) & 1 and (s | 1 << b) in a]
            res = {name: min_disclosure(a, v, lo, hi, e, sign)[0]
                   for name, e in (('independent', []), ('matching', matching), ('lattice', lattice))}
            rows.append(dict(game=g, pair=[i, j], sign=sign, delta=truth, **res))
    tot = {n: sum(r[n] for r in rows) for n in ('independent', 'matching', 'lattice')}
    per_game = {}
    for r in rows:
        p = per_game.setdefault(r['game'], {'independent': 0, 'matching': 0, 'lattice': 0})
        for n in p:
            p[n] += r[n]
    summary = dict(games=len(per_game), comparisons=len(rows), skipped=skipped, totals=tot,
                   improved_matching=sum(r['matching'] < r['independent'] for r in rows),
                   improved_lattice=sum(r['lattice'] < r['independent'] for r in rows),
                   lattice_below_matching=sum(r['lattice'] < r['matching'] for r in rows),
                   ties=sum(r['sign'] == 0 for r in rows),
                   worse=sum(r['matching'] > r['independent'] or r['lattice'] > r['matching'] for r in rows))
    json.dump(dict(summary=summary, per_game=per_game, rows=rows), open(out, 'w'), indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == '__main__':
    main(*sys.argv[1:])
