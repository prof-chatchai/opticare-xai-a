"""Non-hindsight disclosure baselines on the archived games (same evidence model as the offline minima).

Policies reveal one coordinate at a time WITHOUT knowing the true values or the target sign, and stop as soon as the
current admissible set certifies a sign (L>0, U<0, or L=U=0). Evidence systems and bounds are exactly those of the
offline experiment (common box [lo,hi] per game; coupled adds the archived nesting/equality edges).

  greedy : choose the coordinate that minimises the worst-case remaining width U-L over feasible candidate values
  random : reveal the coordinates with nonzero coefficient in a uniformly random order, the same permutation for both
           evidence systems (mean and 95th percentile over R permutations, fixed seed)

Usage: python -I online_baseline.py   (run run.py first; archives one directory above, as for run.py)
Common box bounds are hindsight-derived exactly as in the offline experiment; only the choice of what to reveal is online.
"""
import itertools as it, json, math, random, sys, zipfile
from fractions import Fraction as F

import pathlib
here = pathlib.Path(__file__).parent; base = here.parent   # same layout as run.py
z27 = base/'SNE27_original_coalition_audit.zip'; z28 = base/'SNE28_bound_transfer_audit.zip'
offline_path = here/'results.json'   # written by run.py
out_path = here/'online_baseline_results.json'   # row-level output, git-ignored
models = json.loads(zipfile.ZipFile(z27).read('results.json'))['models']
edges = json.loads(zipfile.ZipFile(z28).read('results.json'))['pairs']
offline = {(tuple(r['game']), tuple(r['pair'])): (r['independent'][0], r['coupled'][0]) for r in json.load(open(offline_path))['rows']}
EVENTS = ['RN_ABSENCE', 'AUTHORITY_UNKNOWN', 'DAILY_LIMIT_ONE', 'DEMAND_PLUS_TWO']
R = 200
rng = random.Random(20261218)


def bounds(w, ids, lo, hi, comps, rev, coupled):
    """Exact (L,U) of a^T v over the admissible set given revealed values rev (dict id->value); None if infeasible."""
    l = {k: rev.get(k, lo) for k in ids}; u = {k: rev.get(k, hi) for k in ids}
    L = U = F(0); done = set()
    if coupled:
        for a, b, eq in comps:
            vals = sorted({l[a], u[a], l[b], u[b]})
            sc = [w[a]*x + w[b]*y for x, y in it.product(vals, repeat=2)
                  if l[a] <= x <= u[a] and l[b] <= y <= u[b] and (x == y if eq else x <= y)]
            if not sc: return None
            L += min(sc); U += max(sc); done.update((a, b))
    for k in ids:
        if k not in done:
            L += min(w[k]*l[k], w[k]*u[k]); U += max(w[k]*l[k], w[k]*u[k])
    return L, U


def certified(L, U):
    return L > 0 or U < 0 or (L == 0 and U == 0)


def candidates(k, rev, comps, lo, hi, v):
    """Finite candidate values for coordinate k used in the worst-case evaluation (interval endpoints and kinks)."""
    pts = {lo, hi} | set(rev.values())
    return sorted(pts)


def run_policy(policy, w, ids, lo, hi, comps, v, coupled, order=None):
    rev = {}; steps = 0
    informative = [k for k in ids if w[k] != 0 or any(k in (a, b) and (w[a] != 0 or w[b] != 0) for a, b, _ in comps if coupled)]
    while True:
        b = bounds(w, ids, lo, hi, comps, rev, coupled)
        assert b is not None
        if certified(*b): return steps
        free = [k for k in informative if k not in rev]
        assert free, 'no certificate reachable'
        if policy == 'random': k = next(x for x in order if x not in rev)
        else:
            best = None
            for k in free:
                worst = F(0)
                for z in candidates(k, rev, comps, lo, hi, v):
                    bb = bounds(w, ids, lo, hi, comps, {**rev, k: z}, coupled)
                    if bb is None: continue
                    worst = max(worst, bb[1] - bb[0])
                key = (worst, -abs(w[k]), str(k))
                if best is None or key < best[0]: best = (key, k)
            k = best[1]
        rev[k] = v[k]; steps += 1


rows = []
for t, m, n in it.product((4, 6, 8), ('FT4', 'FT2_PT4', 'PT8'), range(2, 5)):
    sel = [x for x in models if x['tasks'] == t and x['mix'] == m and set(x['coalition']) <= set(EVENTS[:n])]
    v = {x['id']: F(x['oracle']) for x in sel}; ss = {x['id']: set(x['coalition']) for x in sel}; ids = list(v)
    lo, hi = min(v.values()), max(v.values())
    comps = [(e['a'], e['b'], e['changed'] == 0) for e in edges if e['a'] in v and e['b'] in v]
    for i, j in it.combinations(EVENTS[:n], 2):
        w = {k: (F(math.factorial(len(s)-1)*math.factorial(n-len(s)-1), math.factorial(n-1))*(1 if i in s else -1) if (i in s) != (j in s) else F(0)) for k, s in ss.items()}
        row = dict(game=[t, m, n], pair=[i, j], offline=list(offline[((t, m, n), (i, j))]))
        sup = [k for k in ids if w[k] != 0]
        orders = [rng.sample(sup, len(sup)) for _ in range(R)]   # SAME permutation for both evidence systems (zero-weight coordinates excluded)
        for name, coupled in (('independent', False), ('coupled', True)):
            g = run_policy('greedy', w, ids, lo, hi, comps, v, coupled)
            rs = []
            for _ in range(R):
                rs.append(run_policy('random', w, ids, lo, hi, comps, v, coupled, orders[_]))
            rs.sort()
            row[name] = dict(greedy=g, random_mean=float(sum(rs))/R, random_p95=rs[int(0.95*R)-1])
        assert row['independent']['greedy'] >= row['offline'][0] and row['coupled']['greedy'] >= row['offline'][1]
        rows.append(row)

def tot(f): return sum(f(r) for r in rows)
strict = [r for r in rows if True]
summary = dict(pairs=len(rows),
    offline=[tot(lambda r: r['offline'][0]), tot(lambda r: r['offline'][1])],
    greedy=[tot(lambda r: r['independent']['greedy']), tot(lambda r: r['coupled']['greedy'])],
    random_mean=[round(tot(lambda r: r['independent']['random_mean']), 1), round(tot(lambda r: r['coupled']['random_mean']), 1)],
    greedy_pairs_improved=sum(r['coupled']['greedy'] < r['independent']['greedy'] for r in rows),
    greedy_pairs_worse=sum(r['coupled']['greedy'] > r['independent']['greedy'] for r in rows),
    greedy_at_offline_min=[sum(r['independent']['greedy'] == r['offline'][0] for r in rows), sum(r['coupled']['greedy'] == r['offline'][1] for r in rows)],
    random_draws_per_pair=R, seed=20261218)
json.dump(dict(summary=summary, rows=rows), open(out_path, 'w'), indent=1)
print(json.dumps(summary, indent=1))
