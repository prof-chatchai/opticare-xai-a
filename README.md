# Minimum disclosure for certified pairwise Shapley rankings

Code and derived data for the manuscript "Certifying pairwise Shapley rankings in coupled optimization systems: structural evidence and minimum disclosure".

**Status: release candidate (0.4.0rc1), not released.** The last release is v0.3.2. Open licence points are in `LICENSE_STATUS.md`.

The question: how few coalition values must be known exactly to certify which of two players has the larger Shapley value, when order relations between coalition values are known?

## Quick start

Python 3.11 is required.

```bash
pip install -r requirements.lock
python -m pytest                  # unit and adversarial tests
python scripts/reproduce.py       # recompute the checks and the synthetic studies (a few minutes)
python scripts/verify.py          # compare with results/expected; add the path of main.tex to check the text
python scripts/make_result_figures.py   # draw the figures
```

`python scripts/reproduce.py --full` also runs the exhaustive test of the incomplete-games theorem (about two more minutes).

## Certify one comparison

```python
from opticare_xai_a.certificate import certify

# sign of x_a - x_b with both values in [0, 1] and the relation x_b <= x_a
print(certify({"a": 1, "b": -1}, 0, 1, relations=[("b", "a")]))                       # REFUSED: a tie is possible
print(certify({"a": 1, "b": -1}, 0, 1, relations=[("b", "a")], disclosed={"a": 1, "b": 0}))  # POSITIVE
```

`certify` uses rational arithmetic only. It raises `EvidenceError` for floats, values outside the box, reversed bounds, unknown coordinates and contradictory relations. Relations may share coordinates. **It cannot detect every false relation:** in the prospective study, 75 of 293 certificates issued under a wrong relation were wrong.

## Contents

| Path | Purpose |
|---|---|
| `src/opticare_xai_a/certificate.py` | validated exact certificates |
| `src/opticare_xai_a/online_baseline.py` | online baselines for the archived games, now with input checks |
| `scripts/` | experiments, theorem checks, tables and figure |
| `notebooks/` | nine notebooks, `00` to `08`, stored without outputs; `python scripts/make_notebooks.py` executes them |
| `results/expected/` | reference results |
| `figures/` | figures in PDF, SVG and PNG, with `FIGURE_MANIFEST.csv` (source and script of each) |
| `evidence/claims.csv` | each number quoted in the manuscript, its result file and script |
| `docs/` | inputs, provenance |

## What cannot be reproduced from here

- The totals 505 and 481 of the 27 archived games need two archives whose redistribution is not cleared (`docs/INPUTS.md`). With them, run `scripts/audit_archived_inputs.py`.
- The nurse-rostering counts need the coalition values in `data/nrp/`, which are not distributed because the rights are not settled. Steps that need them print `SKIPPED`; the stored counts are in `results/expected/`. Rebuilding the values needs the original instance files and hours of solver time (`scripts/nrp_recheck.py`).

`REPRODUCIBILITY.md` lists what is recomputed and what is not.

## Bounds from linear relaxations

`scripts/lp_bounds.py` needs the original instance files. On these reduced models the relaxation bounds save more disclosures than nesting: 132 and 166 against 200 and 198.

## Known differences from release v0.3.2

See also `CHANGELOG.md`.

- The lattice total of the second stressor set is 198. The release documentation gives 202, which counts supported coalitions only.
- `online_baseline.py` in the release accepts values outside the box, components that share a coordinate, and reversed intervals. The archived results are not affected.

## Limits

The games are constructed or derived from reduced models. Nothing here is validated for operational or clinical use.

## Authors and citation

Chatchai Tritham, Chattabhorn Tritham and Pichitpong Soontornpipit (corresponding author). See `CITATION.cff`. Parts of the code were written with a large language model; the manuscript declares the details.
