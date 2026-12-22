"""WP2: per-instance reductions and instance-level bootstrap from wp2_nrp_disclosure.py output.
Usage: python wp2_nrp_disclosure.py games.json > disclosure.log; python wp2_bootstrap.py disclosure.log"""
import ast, collections, random, sys
rows = [ast.literal_eval(l) for l in open(sys.argv[1]) if l.startswith("('")]
by = collections.defaultdict(lambda: [0, 0])
for g, i, j, sign, ind, cp in rows:
    by[g][0] += ind; by[g][1] += cp
I = sorted(by, key=int)
red = lambda s: 100 * (1 - sum(by[i][1] for i in s) / sum(by[i][0] for i in s))
print('instances', I, 'comparisons', len(rows), 'reduction %.1f%%' % red(I))
print('per-instance %.1f-%.1f%%' % (min(red([i]) for i in I), max(red([i]) for i in I)))
random.seed(1)
bs = sorted(red([random.choice(I) for _ in I]) for _ in range(10000))
print('bootstrap 95%% CI %.1f-%.1f%%' % (bs[249], bs[9749]))
