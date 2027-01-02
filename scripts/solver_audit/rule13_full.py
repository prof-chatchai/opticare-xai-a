# Full 144-model campaign with presolve on and presolve_rule_off = 1<<13 (single rule disabled).
import json, io, zipfile, sys
import numpy as np, highspy
z = zipfile.ZipFile(sys.argv[1]); out = sys.argv[2]
oracle = {r["id"]: r["oracle"] for r in json.loads(z.read("results.json"))["models"]}
inf = highspy.kHighsInf; res = {"match": 0, "wrong": 0, "infeasible": 0, "other": 0}; rows = []
for i in sorted(oracle):
    a = np.load(io.BytesIO(z.read(f"model_{i:03}.npz"))); A = a["A"]; n = len(a["c"])
    h = highspy.Highs(); h.setOptionValue("output_flag", False); h.setOptionValue("presolve_rule_off", 1 << 13); h.setOptionValue("time_limit", 3.0)
    lp = highspy.HighsLp(); lp.num_col_ = n; lp.num_row_ = A.shape[0]; lp.col_cost_ = a["c"].astype(float)
    lp.col_lower_ = np.where(np.isfinite(a["lb"]), a["lb"], -inf); lp.col_upper_ = np.where(np.isfinite(a["ub"]), a["ub"], inf)
    lp.row_lower_ = np.where(np.isfinite(a["lo"]), a["lo"], -inf); lp.row_upper_ = np.where(np.isfinite(a["hi"]), a["hi"], inf)
    st, ix, va = [0], [], []
    for col in A.T:
        nz = np.nonzero(col)[0]; ix += nz.tolist(); va += col[nz].tolist(); st.append(len(ix))
    lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise; lp.a_matrix_.start_ = st; lp.a_matrix_.index_ = ix; lp.a_matrix_.value_ = va
    lp.integrality_ = [highspy.HighsVarType.kInteger if t == 1 else highspy.HighsVarType.kContinuous for t in a["integrality"]]
    h.passModel(lp); h.run(); s = h.getModelStatus(); obj = h.getInfo().objective_function_value
    k = ("match" if abs(obj - oracle[i]) < 1e-7 else "wrong") if s == highspy.HighsModelStatus.kOptimal else ("infeasible" if s == highspy.HighsModelStatus.kInfeasible else "other")
    res[k] += 1; rows.append(dict(id=i, cls=k, objective=obj, oracle=oracle[i]))
json.dump(dict(highs=highspy.Highs().version(), rule_off=13, summary=res, rows=rows), open(out, "w"), indent=1)
print(highspy.Highs().version(), res)
