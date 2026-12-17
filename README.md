# opticare-xai-a

Scripts that reproduce the counts reported in Manuscript A (minimum evidence disclosure for certifying pairwise Shapley attribution rankings in constrained workforce-optimization games).

Authors: Chatchai Tritham, Chattabhorn Tritham, Supaphorn Akkapin and Pichitpong Soontornpipit.

## Contents

| File | Purpose |
|---|---|
| `fresh_oracle.py`, `run.py`, `independent.py` | Enumeration oracle, the coupled/independent disclosure counts (90 pairwise comparisons) and the independent re-implementation |
| `oracle_crosscheck.py`, `milp_check.py` | Cross-check against the oracle; matrix-level MILP rerun with presolve on and off |
| `analyze.py` | Verifies the evidence manifest and aggregates the 90 comparisons into 27 per-game rows (`game_summary.csv`) |
| `figures_r35.py` | Figures |
| `environment.txt` | Interpreter and SciPy versions of the reference run |

## Reproducing

Python 3 with NumPy and SciPy (reference run: SciPy 1.17.0). The scripts read the archived input packages `SNE27_original_coalition_audit.zip`, `SNE28_bound_transfer_audit.zip` and the evidence archive from the directory above the scripts. These archives are not included: their redistribution has not been cleared. Request them from the authors, place them as described in each script, then run `python fresh_oracle.py`, `python run.py`, `python independent.py`.

Reference aggregates: 90 comparisons (39 ties, 51 strict), 505 disclosures under independent evidence versus 481 under coupled evidence (24/505 = 4.75%); 18 comparisons improve and none worsen.

## Status

Research prototype. The inputs are constructed or public benchmark instances; nothing here is clinically validated, and no result should be read as evidence of operational performance. Archived evidence packages are not redistributed in this repository.

## Licence

MIT, see `LICENSE`.
