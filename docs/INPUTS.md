# Inputs that are not in this repository

The scripts read archived input packages whose redistribution has not been cleared. They are available from the authors on request.

| File | Used by | Expected location |
|---|---|---|
| `SNE27_original_coalition_audit.zip` | `run.py`, `independent.py`, `fresh_oracle.py`, `milp_check.py`, `online_baseline.py` | the directory above the script (for the scripts in `scripts/`, the repository root), or the path given on the command line |
| `SNE28_bound_transfer_audit.zip` | `run.py`, `independent.py`, `online_baseline.py` | same as above |
| `results.json` (offline minima, 90 rows) | `online_baseline.py` | path given on the command line |
| recovered R37 package (`workforce_engine`, `benchmarks`) | `oracle_crosscheck.py` | root directory given as its first argument; the output path is the second |
| `OptiCare_R35_verified_evidence.zip` | `analyze.py` | the same directory as `analyze.py` (`scripts/`) |

`analyze.py` also checks every file of the evidence archive against the archive's own SHA-256 list before it writes `game_summary.csv`.

Raw tables of Statistics Norway are not included; export them from the official Statbank pages and keep the query metadata with the export.

Third-party licences have not been reviewed for the input packages. Do not commit them to this repository (`*.zip` is ignored).
