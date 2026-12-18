# opticare-xai-a

Scripts that reproduce the counts reported in Manuscript A (minimum evidence disclosure for certifying pairwise Shapley attribution rankings in constrained workforce-optimization games).

Authors: Chatchai Tritham, Chattabhorn Tritham, Supaphorn Akkapin and Pichitpong Soontornpipit.

## Contents

| File | Purpose |
|---|---|
| `fresh_oracle.py`, `run.py`, `independent.py` | Enumeration oracle, the coupled/independent disclosure counts (90 pairwise comparisons) and the independent re-implementation |
| `oracle_crosscheck.py`, `milp_check.py` | Cross-check against the oracle; matrix-level MILP rerun with presolve on and off |
| `online_baseline.py` | Non-hindsight baselines (greedy worst-case-width and random reveal order) on the same 90 comparisons; run after `run.py`; writes a git-ignored row-level `online_baseline_results.json` |
| `analyze.py` | Verifies the evidence manifest and aggregates the 90 comparisons into 27 per-game rows (`game_summary.csv`) |
| `figures_r35.py` | Figures |
| `environment.txt` | Interpreter and SciPy versions of the reference run |

## Reproducing

Python 3 with NumPy and SciPy (reference run: SciPy 1.17.0). The scripts read the archived input packages `SNE27_original_coalition_audit.zip`, `SNE28_bound_transfer_audit.zip` and the evidence archive from the directory above the scripts. These archives are not included: their redistribution has not been cleared. Request them from the authors, place them as described in each script, then run `python fresh_oracle.py`, `python run.py`, `python independent.py`.

Reference aggregates: 90 comparisons (39 ties, 51 strict), 505 disclosures under independent evidence versus 481 under coupled evidence (24/505 = 4.75%); 18 comparisons improve and none worsen.

Non-hindsight reference totals (`online_baseline.py`, seed 20261218, 200 random orders per comparison): greedy 530 (independent) and 496 (coupled); random order 536.8 and 524.8 on average; offline minima 505 and 481. These are heuristics on the same constructed games, not optimal online policies.

## Independent checks (`verification/`)

| File | Purpose |
|---|---|
| `verification/verify_math.py` | Exact-arithmetic (`fractions`) checks of the pairwise Shapley coefficient identity (n = 2..6: support 2^(n-1), absolute sum 2, positive mass 1) and of the budget dynamic program against exhaustive subset search on 300 random decomposable instances. Needs only the standard library: `python -I verify_math.py` |
| `verification/make_figures.py` | Regenerates the manuscript figures (vector PDF) from `results.json`, `milp_results.json` and `game_summary.csv`: `python -I make_figures.py <results.json> <milp_results.json> <game_summary.csv>` (Matplotlib, NumPy) |
| `game_summary.csv` | Per-game aggregates (27 games) produced by `analyze.py`; summary counts only, no solver inputs |

`verify_math.py` exercises the formulas and the dynamic program, not the archived instances or their structural relations. `results.json` and `milp_results.json` come from the archived evidence package, which is not redistributed here.

## Status

Research prototype. The inputs are constructed or public benchmark instances; nothing here is clinically validated, and no result should be read as evidence of operational performance. Archived evidence packages are not redistributed in this repository.

## Licence

MIT, see `LICENSE`.
