"""Recompute every nurse-rostering count, the scaling study and the theorem checks from the stored coalition values.
No instance is solved again. Without data/nrp (not distributed) the steps that need it are reported as SKIPPED.
Steps that do not depend on each other run in parallel (at most 2). usage: python scripts/reproduce.py [--full]
--full adds the exhaustive theorem check (about two minutes)."""
import concurrent.futures as cf, os, pathlib, subprocess, sys, time
B = pathlib.Path(__file__).resolve().parents[1]; O = B / "results"; O.mkdir(exist_ok=True); D = B / "data" / "nrp"; S = B / "scripts"
env = dict(os.environ, OMP_NUM_THREADS="1", PYTHONPATH=str(B / "src"))
def run(name, *a):
    t = time.time(); r = subprocess.run([sys.executable, *map(str, a)], capture_output=True, text=True, env=env, cwd=B)
    (O / f"{name}.log").write_text(r.stdout + r.stderr, encoding="utf8"); return name, r.returncode, round(time.time() - t, 1)
first = [("followup", S / "nrp_followup.py", "nrp", D, O / "nrp_followup.json"), ("lattice", S / "lattice_all_coalitions.py", D, O / "lattice_all.json"),
         ("scale", S / "nrp_followup.py", "scale", O / "scale_monotone.json"), ("vc_reduction", B / "scripts" / "wp4_vc_reduction.py")]
first += [("exact_" + m, S / "exact_theory_checks.py", m, O / f"exact_{m}.json") for m in ("reductions", "dp", "box", "monotone")]
first += [(f"prospective_{n}", S / "prospective_study.py", n, g, O / f"prospective_{n}.json") for n, g in ((4, 40), (5, 40), (6, 24), (7, 16))]
first += [("theorem_" + m, S / "theorem_checks_v2.py", m, O / f"theorem_{m}.json") for m in ("embedding", "region", "instance")]
if "--full" in sys.argv: first.append(("theorem", S / "monotone_hardness_check.py", O / "mono_R35.json"))
HAVE = (D / "nrp_v2_merged.json").exists(); bad = 0
if not HAVE:
    for j in first[:2]: print("SKIPPED", j[0], "(needs data/nrp)")
    first = first[2:]
with cf.ThreadPoolExecutor(2) as ex:
    for r in ex.map(lambda j: run(*j), first): print(*r, flush=True); bad |= r[1]
    if HAVE and not bad:
        for r in ex.map(lambda t: run("joint_" + t, S / "joint_recheck.py", D, O / "lattice_all.json", t), "AB"): print(*r, flush=True); bad |= r[1]
sys.exit(bad)
