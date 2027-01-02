# Reproducibility

Reference environment: Python 3.11 and `requirements.lock`. SciPy 1.17.0 is excluded because its bundled solver has a presolve defect.

## One command per step

| Step | Command | What it does |
|---|---|---|
| 1 | `pip install -r requirements.lock` | installs the pinned environment |
| 2 | `python -m pytest` | unit and adversarial tests |
| 3 | `python scripts/reproduce.py` | recomputes results into `results/` (`--full` adds the exhaustive theorem check) |
| 4 | `python scripts/verify.py` | compares them with `results/expected/` and rebuilds `evidence/claims.csv` |
| 5 | `python scripts/build_artifacts.py` | manuscript tables and Figure 2 |
| 6 | `python scripts/make_result_figures.py` | further figures in PDF, SVG and PNG |
| 7 | `python scripts/make_notebooks.py` | executes all notebooks |

CI runs steps 1 to 7 on Linux and Windows.

## What this repository reproduces

| Result | From this repository | Needs |
|---|---|---|
| Theorem checks, dynamic program, box, reductions | recomputed | nothing else |
| Synthetic games, valid and wrong relations | recomputed from fixed seeds | nothing else |
| Tables and figures | rebuilt from `results/expected/` | nothing else |
| Nurse-rostering disclosure counts | checked against stored counts only; `reproduce.py` prints `SKIPPED` | `data/nrp/`, held by the authors (`LICENSE_STATUS.md`) |
| Nurse-rostering coalition values | not recomputed | public instance files and hours of solver time (`scripts/nrp_recheck.py`) |
| Totals 505 and 481 of the 27 archived games | not recomputed | two archives, rights under review (`docs/INPUTS.md`) |

To rebuild `data/nrp/`, download the instances as described in `docs/WP2_nurse_rostering.md` and run the scripts listed in `docs/WP2_v030_extensions.md`.

## Limits

The games are constructed or come from reduced models. No independent external replication has been done, and no outside expert has reviewed the proofs. Nothing here is evidence of operational or clinical performance.
