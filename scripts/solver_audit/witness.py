# Independent witness + optimality evidence for the 60 presolve-on failures (scipy 1.17.0 / HiGHS 1.8.0).
# Witness: presolve-off solve on the running scipy; validated by exact residual, bound and integrality checks in numpy.
import json, io, zipfile, sys, hashlib
import numpy as np, scipy
from scipy.optimize import milp, Bounds, LinearConstraint
W, R3 = sys.argv[1], sys.argv[2]
z = zipfile.ZipFile(R3 + "/SNE27_original_coalition_audit.zip")
oracle = {r["id"]: r["oracle"] for r in json.loads(z.read("results.json"))["models"]}
fac = json.load(open(R3 + "/milp_factor_1.17.0.json"))
base = {r["id"]: r for r in json.load(open(R3 + "/milp_1170_rep1.json"))["rows"] if r["presolve"]}
ids = sorted(i for i, r in base.items() if not r["agree"])
rows = []
for i in ids:
    a = np.load(io.BytesIO(z.read(f"model_{i:03}.npz")))
    s = milp(a["c"], integrality=a["integrality"], bounds=Bounds(a["lb"], a["ub"]),
             constraints=LinearConstraint(a["A"], a["lo"], a["hi"]), options={"presolve": False})
    x = s.x; Ax = a["A"] @ x
    res = float(max(np.max(np.maximum(a["lo"] - Ax, 0)), np.max(np.maximum(Ax - a["hi"], 0))))
    bnd = float(max(np.max(np.maximum(a["lb"] - x, 0)), np.max(np.maximum(x - a["ub"], 0))))
    integ = float(np.max(np.abs(x[a["integrality"] == 1] - np.round(x[a["integrality"] == 1])))) if (a["integrality"] == 1).any() else 0.0
    xr = np.round(x); xr[a["integrality"] == 0] = x[a["integrality"] == 0]; Axr = a["A"] @ xr
    res_r = float(max(np.max(np.maximum(a["lo"] - Axr, 0)), np.max(np.maximum(Axr - a["hi"], 0))))
    bad = base[i]
    rows.append(dict(id=i, failure="false_infeasible" if bad["status"] == 2 else "suboptimal",
                     failed_status=bad["status"], failed_objective=bad["objective"], oracle=oracle[i],
                     witness_status=int(s.status), witness_objective=float(s.fun), witness_equals_oracle=abs(s.fun - oracle[i]) < 1e-7,
                     max_row_residual=res, max_bound_violation=bnd, max_integrality_gap=integ, rounded_witness_row_residual=res_r,
                     dual_bound=float(getattr(s, "mip_dual_bound", np.nan)), mip_gap=float(getattr(s, "mip_gap", np.nan)),
                     witness_sha256=hashlib.sha256(np.round(x, 9).tobytes()).hexdigest()[:16],
                     minimization=True, n_vars=int(len(a["c"])), n_rows=int(a["A"].shape[0])))
json.dump(dict(scipy=scipy.__version__, rows=rows), open(W + f"/witness_{scipy.__version__}.json", "w"), indent=1)
ok = [r for r in rows if r["witness_equals_oracle"] and r["rounded_witness_row_residual"] <= 1e-9 and r["max_bound_violation"] <= 1e-9]
print(scipy.__version__, "rows", len(rows), "validated", len(ok), "max residual", max(r["max_row_residual"] for r in rows),
      "gap", max(r["mip_gap"] for r in rows))
