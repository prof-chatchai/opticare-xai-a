"""Run three malformed inputs on the module of release v0.3.2, then re-evaluate archived inputs with the validated module.
usage: python audit_archived_inputs.py <released_repo> <archives_dir> <offline_results.json> <out.json>"""
import importlib.util, itertools as it, json, sys, zipfile, pathlib
from fractions import Fraction as F
repo, arch, offline, out = sys.argv[1:5]
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
sp = importlib.util.spec_from_file_location("released", repo + "/src/opticare_xai_a/online_baseline.py")
old = importlib.util.module_from_spec(sp); sp.loader.exec_module(old)
from opticare_xai_a import certificate as new
W = {"a": F(1), "b": F(-1)}; rep = {}
def refused(f):
    try: return "accepted: " + str(f())
    except new.EvidenceError as e: return "rejected: " + str(e)
b = old.bounds(W, ["a", "b"], F(0), F(1), [], {"a": F(5)}, False)
rep["CG-A01"] = dict(input="box [0,1], disclosed a=5", released=[str(x) for x in b], released_certifies=old.certified(*b),
    validated=refused(lambda: new.certify(W, 0, 1, disclosed={"a": F(5)})))
w3 = {"a": F(1), "b": F(-2), "c": F(1)}
b = old.bounds(w3, ["a", "b", "c"], F(0), F(1), [("a", "b", False), ("b", "c", False)], {}, True)
w1 = {"a": F(-1), "b": F(1), "c": F(-1)}
worst = None
for w in it.product(range(-3, 4), repeat=3):
    w = dict(zip("abc", map(F, w)))
    for d in ({}, {"a": F(1)}, {"b": F(1)}, {"b": F(0)}, {"c": F(0)}, {"c": F(1)}, {"a": F(0)}):
        e = [("a", "b", False), ("b", "c", False)]
        o = old.bounds(w, list("abc"), F(0), F(1), e, d, True)
        if o is None: continue
        n = new.certify(w, 0, 1, [x[:2] for x in e], d)
        if old.certified(*o) and n[0] == new.REFUSED: worst = worst or dict(weights={k: str(x) for k, x in w.items()}, disclosed={k: str(x) for k, x in d.items()}, released=[str(x) for x in o], exact=[str(x) for x in n[1:]])
rep["CG-A02"] = dict(input="chain a<=b<=c, weights (1,-2,1)", released=[str(x) for x in b], exact=[str(x) for x in new.bounds(w3, 0, 1, [("a","b"),("b","c")])], false_certificate_example=worst)
rep["CG-A03"] = dict(input="interval [1,-1]", released_certifies=old.certified(F(1), F(-1)), released_reversed_box=str(old.certified(*old.bounds({"a": F(1)}, ["a"], F(2), F(1), [], {}, False))), validated=refused(lambda: new.sign_of_interval(1, -1)))
models = json.loads(zipfile.ZipFile(arch + "/SNE27_original_coalition_audit.zip").read("results.json"))["models"]
edges = json.loads(zipfile.ZipFile(arch + "/SNE28_bound_transfer_audit.zip").read("results.json"))["pairs"]
rows = json.load(open(offline))["rows"]; st = dict(comparisons=0, out_of_box=0, overlapping_edges=0, reversed_box=0, interval_mismatch=0, stored_certificate_rejected=0, minimum_mismatch=0, incorrect_sign=0, local_options=0, total=[0, 0])
for r in rows:
    t, m, n = r["game"]; i, j = r["pair"]; ev = set(old.EVENTS[:n])
    sel = [x for x in models if x["tasks"] == t and x["mix"] == m and set(x["coalition"]) <= ev]
    v = {x["id"]: F(x["oracle"]) for x in sel}; ids = list(v); lo, hi = min(v.values()), max(v.values())
    w = old.pair_weights({x["id"]: set(x["coalition"]) for x in sel}, n, i, j)
    comp = [(e["a"], e["b"], e["changed"] == 0) for e in edges if e["a"] in v and e["b"] in v]
    st["comparisons"] += 1; st["reversed_box"] += lo > hi; st["out_of_box"] += sum(not lo <= x <= hi for x in v.values())
    used = [x for c in comp for x in c[:2]]; st["overlapping_edges"] += len(used) != len(set(used))
    truth = sum(w[k] * v[k] for k in ids); want = new.POSITIVE if truth > 0 else new.NEGATIVE if truth < 0 else new.TIE
    for c, name in enumerate(("independent", "coupled")):
        rel = [(a, b) for a, b, _ in comp] + [(b, a) for a, b, q in comp if q] if c else []
        size, q = r[name][0], r[name][1]; st["total"][c] += size; shown = {k: v[k] for k in q}
        ver, L, U = new.certify(w, lo, hi, rel, shown)
        st["stored_certificate_rejected"] += ver == new.REFUSED; st["incorrect_sign"] += ver not in (want, new.REFUSED)
        st["interval_mismatch"] += (L, U) != old.bounds(w, ids, lo, hi, comp, shown, bool(c))
        # minimality: independent component DP that uses the validated solver for local extrema
        par = {k: k for k in ids}
        def root(k):
            while par[k] != k: k = par[k]
            return k
        for a, b in rel: par[root(a)] = root(b)
        groups = {}
        for k in ids: groups.setdefault(root(k), []).append(k)
        best = {0: F(0)}
        for g in groups.values():
            wg = {k: w[k] for k in g}; rg = [e for e in rel if e[0] in wg]
            if not any(wg.values()): continue
            opt = {}
            for h in range(len(g) + 1):
                for s in it.combinations(g, h):
                    a, b = new.bounds(wg, lo, hi, rg, {k: v[k] for k in s}); st["local_options"] += 1
                    z = a if truth > 0 else -b if truth < 0 else a - b
                    opt[h] = max(opt.get(h, z), z)
            nxt = {}
            for h, z in best.items():
                for e, y in opt.items(): nxt[h + e] = max(nxt.get(h + e, z + y), z + y)
            best = nxt
        need = min(h for h, z in best.items() if (z > 0 if truth else z == 0))
        st["minimum_mismatch"] += need != size
rep["archived_inputs"] = st
json.dump(rep, open(out, "w"), indent=1); print(json.dumps(rep, indent=1))
