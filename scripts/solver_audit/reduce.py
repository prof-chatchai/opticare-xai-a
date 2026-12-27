# Reduced reproducer search under highspy (run in the hs180 venv).
# Selection rule (fixed before reduction): for each failure class (false_infeasible, suboptimal) take the
# model with the smallest n_vars*n_rows from R4 witness_1.17.0.json; ties -> smallest id.
# Signature kept at every step: presolve=on -> class signature; presolve=off -> Optimal at oracle value of the
# CURRENT model; R4 witness still satisfies the current model exactly (rows removed / bounds tightened to witness).
import json, io, zipfile, sys, hashlib
import numpy as np, highspy
R3, R4, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
z = zipfile.ZipFile(R3 + "/SNE27_original_coalition_audit.zip")
wit = json.load(open(R4 + "/witness_1.17.0.json"))["rows"]
inf = highspy.kHighsInf

def solve(c, lb, ub, A, lo, hi, it, pre, mps=None):
    h = highspy.Highs(); h.setOptionValue("output_flag", False); h.setOptionValue("presolve", pre)
    h.setOptionValue("time_limit", 5.0); h.setOptionValue("threads", 1); h.setOptionValue("random_seed", 0)
    lp = highspy.HighsLp(); lp.num_col_ = len(c); lp.num_row_ = A.shape[0]
    lp.col_cost_ = c.astype(float); lp.col_lower_ = np.where(np.isfinite(lb), lb, -inf); lp.col_upper_ = np.where(np.isfinite(ub), ub, inf)
    lp.row_lower_ = np.where(np.isfinite(lo), lo, -inf); lp.row_upper_ = np.where(np.isfinite(hi), hi, inf)
    st, ix, va = [0], [], []
    for col in A.T:
        nz = np.nonzero(col)[0]; ix += nz.tolist(); va += col[nz].tolist(); st.append(len(ix))
    lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise; lp.a_matrix_.start_ = st; lp.a_matrix_.index_ = ix; lp.a_matrix_.value_ = va
    lp.integrality_ = [highspy.HighsVarType.kInteger if t == 1 else highspy.HighsVarType.kContinuous for t in it]
    h.passModel(lp)
    if mps: h.writeModel(mps)
    h.run(); s = h.getModelStatus()
    return h.modelStatusToString(s), h.getInfo().objective_function_value, (np.array(h.getSolution().col_value) if s == highspy.HighsModelStatus.kOptimal else None)

def sig(m, cls):
    on = solve(*m, "on"); off = solve(*m, "off")
    if off[0] != "Optimal": return False, on, off
    if cls == "false_infeasible": return on[0] == "Infeasible", on, off
    return on[0] == "Optimal" and on[1] > off[1] + 0.5, on, off

def feas(m, x):
    c, lb, ub, A, lo, hi, it = m; Ax = A @ x
    return bool(np.all(Ax >= lo - 1e-9) and np.all(Ax <= hi + 1e-9) and np.all(x >= lb - 1e-9) and np.all(x <= ub + 1e-9))

def mhash(m):
    h = hashlib.sha256()
    for a in m: h.update(np.ascontiguousarray(a, dtype=float).tobytes())
    return h.hexdigest()[:16]

report = {"highs": highspy.Highs().version(), "githash": highspy.Highs().githash(), "cases": []}
for cls in ("false_infeasible", "suboptimal"):
    cand = sorted((r for r in wit if r["failure"] == cls), key=lambda r: (r["n_vars"] * r["n_rows"], r["id"]))
    r = cand[0]; i = r["id"]
    a = np.load(io.BytesIO(z.read(f"model_{i:03}.npz")))
    m = [a["c"].astype(float), a["lb"].astype(float), a["ub"].astype(float), a["A"].astype(float), a["lo"].astype(float), a["hi"].astype(float), a["integrality"].astype(int)]
    ok0, on0, off0 = sig(m, cls)
    x = off0[2]  # exact-check witness for this model
    xr = x.copy(); xr[m[6] == 1] = np.round(xr[m[6] == 1])
    case = dict(id=i, cls=cls, orig_hash=mhash(m), orig_size=[len(m[0]), m[3].shape[0]], orig_on=on0[:2], orig_off=off0[:2],
                signature_original=ok0, witness_feasible=feas(m, xr), steps=[])
    if ok0:
        # 1) row deletion, one at a time (witness stays feasible: relaxation)
        k = 0
        while k < m[3].shape[0]:
            keep = np.ones(m[3].shape[0], bool); keep[k] = False
            t = [m[0], m[1], m[2], m[3][keep], m[4][keep], m[5][keep], m[6]]
            if sig(t, cls)[0]: m = t; case["steps"].append(f"drop row {k}")
            else: k += 1
        # 2) fix variables to the witness value (witness stays feasible)
        for v in range(len(m[0])):
            if m[1][v] == m[2][v]: continue
            lb, ub = m[1].copy(), m[2].copy(); lb[v] = ub[v] = xr[v]
            t = [m[0], lb, ub, m[3], m[4], m[5], m[6]]
            if sig(t, cls)[0]: m = t; case["steps"].append(f"fix x{v}={xr[v]:g}")
        okF, onF, offF = sig(m, cls)
        mps = f"{OUT}/repro_{cls}_{i:03}.mps"
        solve(*m, "on", mps=mps)
        np.savez(f"{OUT}/repro_{cls}_{i:03}.npz", c=m[0], lb=m[1], ub=m[2], A=m[3], lo=m[4], hi=m[5], integrality=m[6])
        # MPS round trip
        h = highspy.Highs(); h.setOptionValue("output_flag", False); h.setOptionValue("threads", 1); h.readModel(mps); h.run()
        free = int(np.sum(m[1] != m[2]))
        case.update(red_hash=mhash(m), red_size=[len(m[0]), m[3].shape[0]], free_vars=free, nnz=int(np.count_nonzero(m[3])),
                    red_on=onF[:2], red_off=offF[:2], signature_reduced=okF, witness_feasible_reduced=feas(m, xr),
                    mps_roundtrip_status=h.modelStatusToString(h.getModelStatus()), mps_sha=hashlib.sha256(open(mps, "rb").read()).hexdigest()[:16],
                    n_steps=len(case["steps"]))
        case["steps"] = case["steps"][:40] + (["..."] if len(case["steps"]) > 40 else [])
    report["cases"].append(case)
    print(cls, i, case.get("red_size"), case.get("free_vars"), case.get("signature_reduced"), case.get("mps_roundtrip_status"))
json.dump(report, open(f"{OUT}/reduce_{highspy.Highs().version()}.json", "w"), indent=1, default=str)
