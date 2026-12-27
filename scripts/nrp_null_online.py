"""Null baseline for the lattice coupling and online disclosure policies on the NRP-derived games (v5).

Reuses load / pair_coeffs / extrema / min_disclosure from nrp_disclosure_lp_check.py.

1. Null lattice: for each comparison, replace the nesting edges by the same number of random
   order constraints v_s <= v_t drawn among all coordinate pairs that the true values satisfy
   (so the true point stays admissible). If the ~37% saving came from the number of true
   inequalities alone, the null would match the lattice; if it comes from the nesting structure,
   the null should save less. NULL_SEEDS draws per comparison; the offline minimum is reported.
2. Online policies, which do not know the values or the target sign. They reveal one coordinate
   at a time and stop at the first certified relation (strict sign or exact tie):
   greedy: the coordinate whose worst case of U - L over its two possible extreme values
   (lo, hi) is smallest, ties by coordinate order; random: RAND_PERMS uniform orders (seeded).

Usage: python -I nrp_null_online.py <dir with inst*.json> <out.json> [game ids...]
"""
import itertools, json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nrp_disclosure_lp_check import N_PL, TOL, load, pair_coeffs, extrema, min_disclosure

NULL_SEEDS = int(os.environ.get('NULL_SEEDS', 5))
RAND_PERMS = int(os.environ.get('RAND_PERMS', 50))
SEED = 20261223


def certified(L, U):
    return L > TOL or U < -TOL or (abs(L) <= TOL and abs(U) <= TOL)


def online(a, v, lo, hi, edges, order=None):
    keys, fixed = sorted(a), {}
    while True:
        L, U = extrema(a, keys, lo, hi, edges, fixed)
        if certified(L, U):
            return len(fixed)
        rest = [k for k in keys if k not in fixed]
        if order is not None:
            k = next(x for x in order if x not in fixed)
        else:
            def worst(k):
                w = 0.0
                for val in (lo, hi):
                    try:
                        l, u = extrema(a, keys, lo, hi, edges, {**fixed, k: val})
                        w = max(w, u - l)
                    except AssertionError:  # value inconsistent with the region
                        pass
                return w
            k = min(rest, key=worst)
        fixed[k] = float(v[k])


def main(folder, out, *only):
    rng = random.Random(SEED)
    rows = []
    for g, (v, ok) in load(folder).items():
        if (only and g not in only) or not ok:
            continue
        lo, hi = float(min(v.values())), float(max(v.values()))
        for i, j in itertools.combinations(range(N_PL), 2):
            a = pair_coeffs(i, j)
            keys = sorted(a)
            truth = sum(w * v[s] for s, w in a.items())
            sign = (truth > TOL) - (truth < -TOL)
            lattice = [(s, s | 1 << b) for s in a for b in range(N_PL) if not (s >> b) & 1 and (s | 1 << b) in a]
            valid = [(s, t) for s in keys for t in keys if s != t and v[s] <= v[t]]
            null = [min_disclosure(a, v, lo, hi, rng.sample(valid, len(lattice)), sign)[0] for _ in range(NULL_SEEDS)]
            r = dict(game=g, pair=[i, j], sign=sign, n_edges=len(lattice),
                     lattice=min_disclosure(a, v, lo, hi, lattice, sign)[0],
                     null_mean=sum(null) / len(null), null_min=min(null), null_max=max(null))
            for name, e in (('independent', []), ('lattice', lattice)):
                r['greedy_' + name] = online(a, v, lo, hi, e)
                rs = [online(a, v, lo, hi, e, rng.sample(keys, len(keys))) for _ in range(RAND_PERMS)]
                r['random_' + name] = sum(rs) / len(rs)
            r['independent'] = min_disclosure(a, v, lo, hi, [], sign)[0]
            rows.append(r)
            print(g, i, j, {k: r[k] for k in r if k not in ('game', 'pair')}, flush=True)
    json.dump(dict(null_seeds=NULL_SEEDS, rand_perms=RAND_PERMS, seed=SEED, rows=rows), open(out, 'w'), indent=1)


if __name__ == '__main__':
    main(*sys.argv[1:])
