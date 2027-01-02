# Standalone HiGHS (highspy, no scipy) solve of all 144 SNE27 matrices, presolve on/off, 3 s limit.
import json, io, zipfile, sys
import numpy as np, highspy
z = zipfile.ZipFile(sys.argv[1]); out = sys.argv[2]
oracle = {r["id"]: r["oracle"] for r in json.loads(z.read("results.json"))["models"]}
inf = highspy.kHighsInf
res = {"on": {"match": 0, "wrong": 0, "infeasible": 0, "other": 0}, "off": {"match": 0, "wrong": 0, "infeasible": 0, "other": 0}}
rows = []
for i in sorted(oracle):
    a = np.load(io.BytesIO(z.read(f"model_{i:03}.npz")))
    A = a["A"]; n = len(a["c"])
    for pre in ("on", "off"):
        h = highspy.Highs(); h.setOptionValue("output_flag", False); h.setOptionValue("presolve", pre); h.setOptionValue("time_limit", 3.0)
        lp = highspy.HighsLp(); lp.num_col_ = n; lp.num_row_ = A.shape[0]
        lp.col_cost_ = a["c"].astype(float); lp.col_lower_ = np.where(np.isfinite(a["lb"]), a["lb"], -inf); lp.col_upper_ = np.where(np.isfinite(a["ub"]), a["ub"], inf)
        lp.row_lower_ = np.where(np.isfinite(a["lo"]), a["lo"], -inf); lp.row_upper_ = np.where(np.isfinite(a["hi"]), a["hi"], inf)
        cols = A.T.tolist(); start, index, value = [0], [], []
        for col in cols:
            for r_, v in enumerate(col):
                if v != 0: index.append(r_); value.append(v)
            start.append(len(index))
        lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise; lp.a_matrix_.start_ = start; lp.a_matrix_.index_ = index; lp.a_matrix_.value_ = value
        lp.integrality_ = [highspy.HighsVarType.kInteger if t == 1 else highspy.HighsVarType.kContinuous for t in a["integrality"]]
        h.passModel(lp); h.run(); st = h.getModelStatus(); name = h.modelStatusToString(st)
        obj = h.getInfo().objective_function_value
        if st == highspy.HighsModelStatus.kOptimal: k = "match" if abs(obj - oracle[i]) < 1e-7 else "wrong"
        elif st == highspy.HighsModelStatus.kInfeasible: k = "infeasible"
        else: k = "other"
        res[pre][k] += 1; rows.append(dict(id=i, presolve=pre, status=name, objective=obj, oracle=oracle[i], cls=k))
json.dump(dict(highs=highspy.Highs().version(), githash=highspy.Highs().githash(), summary=res, rows=rows), open(out, "w"), indent=1)
print(highspy.Highs().version(), res)
