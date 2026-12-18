# Reproducibility

## What can be reproduced from this repository alone

- `pytest tests -v` (small hand-checkable cases for the online baselines).
- `python examples/two_coordinate_example.py`.

## What needs the archived input packages

The experiments read input packages that are not redistributed (see `docs/INPUTS.md`): `SNE27_original_coalition_audit.zip`, `SNE28_bound_transfer_audit.zip`, `OptiCare_R35_verified_evidence.zip` and the recovered R37 package. With them in place:

| Command | Reference result |
|---|---|
| `python scripts/online_baseline.py <SNE27.zip> <SNE28.zip> <results.json> <out.json>` | 90 pairs; offline minima 505 / 481 (independent / coupled); online greedy 530 / 496; random order 536.8 / 524.8 on average (200 permutations per pair, seed 20261218); about one minute |
| `python scripts/analyze.py` | verifies the evidence manifest, writes `docs/game_summary.csv` (27 games; totals 505 and 481; 9 games with a positive saving) |

## Environment

Reference run: Python 3.13 and SciPy 1.17.0 (`docs/environment.txt`). The online baselines use the standard library only and exact rational arithmetic, so their output does not depend on floating-point behaviour. The online baseline was re-implemented as a package module on 18 December 2026; on the archived inputs its output file is byte-identical to that of the original script.

## Limits

The inputs are constructed instances. The counts describe a bounded computational setting; they are not evidence of operational performance, and an independent external replication has not been done.
