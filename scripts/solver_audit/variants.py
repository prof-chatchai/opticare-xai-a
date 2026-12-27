# Check reduced reproducers and exact-integer variants under the running highspy; also read MPS files.
import json, sys, glob, os, hashlib, platform
import numpy as np, highspy
W = sys.argv[1]; inf = highspy.kHighsInf
def run(m=None, mps=None, pre="on"):
    h = highspy.Highs(); h.setOptionValue("output_flag", False); h.setOptionValue("presolve", pre); h.setOptionValue("threads", 1)
    if mps: h.readModel(mps)
    else:
        c, lb, ub, A, lo, hi, it = m
        lp = highspy.HighsLp(); lp.num_col_ = len(c); lp.num_row_ = A.shape[0]; lp.col_cost_ = c
        lp.col_lower_ = lb; lp.col_upper_ = np.where(np.isfinite(ub), ub, inf)
        lp.row_lower_ = np.where(np.isfinite(lo), lo, -inf); lp.row_upper_ = np.where(np.isfinite(hi), hi, inf)
        st, ix, va = [0], [], []
        for col in A.T:
            nz = np.nonzero(col)[0]; ix += nz.tolist(); va += col[nz].tolist(); st.append(len(ix))
        lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise; lp.a_matrix_.start_ = st; lp.a_matrix_.index_ = ix; lp.a_matrix_.value_ = va
        lp.integrality_ = [highspy.HighsVarType.kInteger if t == 1 else highspy.HighsVarType.kContinuous for t in it]
        h.passModel(lp)
    h.run(); return h.modelStatusToString(h.getModelStatus()), h.getInfo().objective_function_value
out = {"highs": highspy.Highs().version(), "githash": highspy.Highs().githash(), "platform": platform.platform(), "rows": []}
for f in sorted(glob.glob(os.path.join(W, "repro_*.npz"))):
    a = np.load(f); m = [a[k].astype(float) for k in ("c", "lb", "ub", "A", "lo", "hi")] + [a["integrality"].astype(int)]
    base = os.path.basename(f)[:-4]
    # variant: drop columns that are fixed and appear in no row and have zero cost contribution handled by moving const
    used = (np.abs(m[3]).sum(0) > 0) | (m[1] != m[2])
    const = float(np.sum(m[0][~used] * m[1][~used]))
    mc = [m[0][used], m[1][used], m[2][used], m[3][:, used], m[4], m[5], m[6][used]]
    # variant: scale each row by 3 (all data multiples of 1/3) and round -> exact integers
    ms = [mc[0], mc[1], mc[2], np.round(3 * mc[3]), np.round(3 * mc[4]) if True else mc[4], np.where(np.isfinite(mc[5]), np.round(3 * np.where(np.isfinite(mc[5]), mc[5], 0)), np.inf), mc[6]]
    ms[4] = np.where(np.isfinite(mc[4]), np.round(3 * np.where(np.isfinite(mc[4]), mc[4], 0)), -np.inf)
    exact_scaled = bool(np.allclose(ms[3], 3 * mc[3], atol=1e-9) and np.allclose(ms[4][np.isfinite(ms[4])], 3 * mc[4][np.isfinite(mc[4])], atol=1e-6))
    for name, mm in (("reduced", m), ("compact", mc), ("compact_x3_integer", ms)):
        out["rows"].append(dict(model=base, variant=name, size=[len(mm[0]), mm[3].shape[0]], on=run(mm), off=run(mm, pre="off"),
                                const_offset=const if name != "reduced" else 0.0, exact_scaled=exact_scaled if "x3" in name else None))
    mps = os.path.join(W, base + ".mps")
    out["rows"].append(dict(model=base, variant="mps_file", mps_sha=hashlib.sha256(open(mps, "rb").read()).hexdigest()[:16], on=run(mps=mps), off=run(mps=mps, pre="off")))
    if "false" in base:  # write compact integer MPS as the shareable reproducer
        h = highspy.Highs(); h.setOptionValue("output_flag", False)
        c, lb, ub, A, lo, hi, it = ms
        lp = highspy.HighsLp(); lp.num_col_ = len(c); lp.num_row_ = A.shape[0]; lp.col_cost_ = c; lp.col_lower_ = lb; lp.col_upper_ = np.where(np.isfinite(ub), ub, inf)
        lp.row_lower_ = lo; lp.row_upper_ = np.where(np.isfinite(hi), hi, inf)
        st, ix, va = [0], [], []
        for col in A.T:
            nz = np.nonzero(col)[0]; ix += nz.tolist(); va += col[nz].tolist(); st.append(len(ix))
        lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise; lp.a_matrix_.start_ = st; lp.a_matrix_.index_ = ix; lp.a_matrix_.value_ = va
        lp.integrality_ = [highspy.HighsVarType.kInteger if t == 1 else highspy.HighsVarType.kContinuous for t in it]
        h.passModel(lp); p = os.path.join(W, base + "_int.mps")
        if not os.path.exists(p): h.writeModel(p)
        out["rows"].append(dict(model=base, variant="int_mps_file", mps_sha=hashlib.sha256(open(p, "rb").read()).hexdigest()[:16], on=run(mps=p), off=run(mps=p, pre="off")))
tag = highspy.Highs().version() + "_" + platform.system()
json.dump(out, open(os.path.join(W, f"variants_{tag}.json"), "w"), indent=1)
for r in out["rows"]: print(r["model"], r["variant"], r.get("size"), r["on"], r["off"])
