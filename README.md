# opticare-xai-a

## Overview

Scripts that reproduce the counts reported in Manuscript A: the amount of evidence that must be disclosed to certify pairwise Shapley attribution rankings in constrained workforce-optimization games, when coalition problems share structural constraints.

Authors: Chatchai Tritham, Chattabhorn Tritham, Supaphorn Akkapin, Somprattana Chandharakool and Pichitpong Soontornpipit (corresponding author).

Status: research prototype. The inputs are constructed instances; nothing here is clinically validated, and no result should be read as evidence of operational performance. The archived input packages are not redistributed (see `docs/INPUTS.md`).

## Installation

```bash
pip install -e .          # package with the online baselines (standard library only)
pip install -e ".[solver]"  # adds NumPy and SciPy for the matrix-level MILP rerun
pip install -e ".[dev]"     # pytest and formatters
```

Reference environment: Python 3.13 and SciPy 1.17.0 (`docs/environment.txt`).

## Quickstart

With the three input files described in `docs/INPUTS.md` in place:

```bash
python scripts/online_baseline.py SNE27_original_coalition_audit.zip \
    SNE28_bound_transfer_audit.zip results.json online_baseline_results.json
```

Reference output (90 pairwise comparisons): the offline minima total 505 disclosures under independent evidence and 481 under coupled evidence. The online greedy policy, which does not know the true values or the target sign, needs 530 and 496; a uniformly random order needs 536.8 and 524.8 on average over 200 permutations per pair (seed 20261218). The coupled system is better than the independent one on 18 pairs and worse on none under the greedy policy. The run takes about one minute.

## Repository Structure

- `src/opticare_xai_a/`: package; `online_baseline.py` holds the greedy and random disclosure baselines
- `scripts/`: command-line scripts for the experiments (`run.py`, `independent.py`, `fresh_oracle.py`, `oracle_crosscheck.py`, `milp_check.py`, `analyze.py`, `figures_r35.py`, `make_figures.py`, `verify_math.py`, `online_baseline.py`)
- `tests/`: unit tests for the online baselines
- `docs/`: input description, the reference environment, and `WP2_v030_extensions.md` (v0.3.0 nurse-rostering scripts: zero-gap re-solves, LP counter, Set B, sensitivity, reduction check)

## Examples

None yet. `tests/test_online_baseline.py` contains two-coordinate cases that can be checked by hand.

## Notebooks

None.

## Testing

```bash
pytest tests -v
```

The tests cover the bound computation, the sign-certification rule and both policies on small cases. They do not re-run the archived experiments.

## Citation

No citation is available yet. Please cite the manuscript once it is published.

## License

MIT, see `LICENSE`.
