# Toggle single presolve rules (presolve_rule_off bitmask) and tolerances on the integer reproducer.
import json, sys, os
import highspy
W = sys.argv[1]; mps = os.path.join(W, "repro_false_infeasible_022_int.mps")
def run(opts):
    h = highspy.Highs(); h.setOptionValue("output_flag", False); h.setOptionValue("threads", 1)
    for k, v in opts.items(): h.setOptionValue(k, v)
    h.readModel(mps); h.run(); return h.modelStatusToString(h.getModelStatus())
out = {"highs": highspy.Highs().version(), "default": run({}), "rules": {}, "tol": {}}
for b in range(0, 20):
    try: out["rules"][b] = run({"presolve_rule_off": 1 << b})
    except Exception as e: out["rules"][b] = f"ERR {e}"
for t in (1e-9, 1e-7, 1e-5):
    out["tol"][f"mip_feasibility_tolerance={t}"] = run({"mip_feasibility_tolerance": t})
for k in ("mip_detect_symmetry", "mip_allow_restart"):
    out["tol"][k + "=False"] = run({k: False})
json.dump(out, open(os.path.join(W, f"rule_isolate_{out['highs']}.json"), "w"), indent=1)
print(out)
