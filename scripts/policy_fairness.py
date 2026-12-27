"""do the random and the greedy policy of the archived study draw from the same coordinates, and what does the hindsight box contribute?
usage: policy_fairness.py <archives> <offline_results.json> <out.json> <draws>"""
import sys, json, zipfile, random, itertools as it, pathlib
from fractions import Fraction as F
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from opticare_xai_a import online_baseline as o
arch, off, out, draws = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
models = json.loads(zipfile.ZipFile(arch + "/SNE27_original_coalition_audit.zip").read("results.json"))["models"]; edges = json.loads(zipfile.ZipFile(arch + "/SNE28_bound_transfer_audit.zip").read("results.json"))["pairs"]
rows = json.load(open(off))["rows"]; R = random.Random(4701); T = {k: [0, 0] for k in ("greedy_released", "greedy_support_only", "random_support", "random_same_pool_as_greedy")}
z = dict(greedy_used_zero_weight=[0, 0], pools_differ=[0, 0], box_is_boundary=0, box_lower_is_empty=0, box_upper_is_grand=0, games=0); seen = set()
for r in rows:
    t, m, n = r["game"]; i, j = r["pair"]; ev = set(o.EVENTS[:n]); sel = [x for x in models if x["tasks"] == t and x["mix"] == m and set(x["coalition"]) <= ev]
    v = {x["id"]: F(x["oracle"]) for x in sel}; ids = list(v); lo, hi = min(v.values()), max(v.values()); sub = {x["id"]: set(x["coalition"]) for x in sel}; w = o.pair_weights(sub, n, i, j)
    comp = [(e["a"], e["b"], e["changed"] == 0) for e in edges if e["a"] in v and e["b"] in v]
    if (t, m, n) not in seen:
        seen.add((t, m, n)); z["games"] += 1; e0 = v[next(k for k in ids if not sub[k])]; e1 = v[next(k for k in ids if len(sub[k]) == n)]
        a, b = {e0, e1} >= {lo}, {e0, e1} >= {hi}; z["box_lower_is_empty"] += e0 in (lo, hi); z["box_upper_is_grand"] += e1 in (lo, hi); z["box_is_boundary"] += a and b
    for c in (0, 1):
        sup = [k for k in ids if w[k]]; inf = [k for k in ids if w[k] or c and any(k in e[:2] and (w[e[0]] or w[e[1]]) for e in comp)]
        z["pools_differ"][c] += set(sup) != set(inf)
        T["greedy_released"][c] += o.run_policy("greedy", w, ids, lo, hi, comp, v, bool(c))
        # greedy restricted to supported coordinates
        shown = {}
        while not o.certified(*(cur := o.bounds(w, ids, lo, hi, comp, shown, bool(c)))):
            def key(k):
                q = [o.bounds(w, ids, lo, hi, comp, {**shown, k: y}, bool(c)) for y in o.candidates(shown, lo, hi)]; return (max(b - a for a, b in (y for y in q if y)), -abs(w[k]), str(k))
            k = min((k for k in sup if k not in shown), key=key); shown[k] = v[k]
        T["greedy_support_only"][c] += len(shown)
        for name, pool in (("random_support", sup), ("random_same_pool_as_greedy", inf)):
            T[name][c] += sum(o.run_policy("random", w, ids, lo, hi, comp, v, bool(c), R.sample(pool, len(pool))) for _ in range(draws)) / draws
json.dump(dict(totals_independent_coupled={k: [round(float(x), 1) for x in y] for k, y in T.items()}, draws=draws, **z), open(out, "w"), indent=1); print(open(out).read())
