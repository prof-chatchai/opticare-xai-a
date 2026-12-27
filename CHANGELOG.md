# Changelog

## 0.4.0rc1 (not released)

### Fixed
Release v0.3.2 contains three input defects in `online_baseline.py`. Each can produce a wrong certificate on malformed input.

- A disclosed value outside the box was accepted. Example: value 5 in the box [0, 1].
- Components that share a coordinate were counted twice. Example: weights (-3, -3, 3) on a chain a <= b <= c with b = 1 gave [-6, -3]; the exact interval is [-3, 0].
- A reversed interval such as [1, -1] was reported as a certificate.

All three now raise `EvidenceError`. The 90 archived comparisons contain none of these inputs. All 180 archived certificates and minima were recomputed and agree, and the totals stay 505 and 481.

### Corrected documentation
- The lattice total of the second stressor set is 198. v0.3.2 states 202, which counts supported coalitions only.

### Added
- `certificate.py`: exact certificates for relations that share coordinates.
- `scripts/theorem_checks_v2.py`: a second, separately written set of checks for the hardness theorem, the greedy bound and the dynamic program.
- `scripts/lp_bounds.py`: disclosure counts with bounds from linear relaxations.
- `scripts/policy_fairness.py`: coordinates available to the greedy and the random policy.
- `scripts/prospective_study.py`, `scripts/misspecification_rows.py`: study of valid and wrong relations.
- `scripts/solver_audit/`: matrix-level solver checks (inputs not included).
- `scripts/make_result_figures.py`: six figures in PDF, SVG and PNG, drawn from the result files; `figures/FIGURE_MANIFEST.csv`.
- Notebooks `00` to `08`, regression tests, `evidence/claims.csv`, and CI on Linux and Windows.

### Not distributed
- `data/nrp/` and the raw values inside `lp_bounds_*.json`. Steps that need them are skipped and say so.

## 0.3.2 (2026-12-24)

- Author list updated to match the manuscript: Chatchai Tritham, Chattabhorn Tritham, Pichitpong Soontornpipit (corresponding author) in `CITATION.cff` and `README.md`. No code changes.

## 0.3.1 (2026-12-24)

- Added `scripts/make_tab_nrp.py`: builds the per-instance nurse-rostering table (manuscript Table `tab:nrp`) from the disclosure log and stops if the totals differ from the manuscript (66 / 316 / 257). Usage in `docs/WP2_nurse_rostering.md`.

## 0.3.0 (2026-12-22)

- Added the scripts behind the revised manuscript: zero-gap re-solves with stored dual bounds (`scripts/nrp_games_gap0.py`), a cover-weight sensitivity (`scripts/nrp_games_gap0_sens.py`), a second stressor set that is monotone by construction (`scripts/nrp_games_v2.py`), a second counting code based on linear programming with matching and full-lattice coupling and exact ties (`scripts/nrp_disclosure_lp_check.py`), the reduction check of Theorem 1 (`scripts/wp4_vc_reduction.py`), and a DOI checker (`scripts/doi_check.py`). Instructions and expected results: `docs/WP2_v030_extensions.md`.
- Added `tests/test_nrp_lp_check.py`; it is skipped when SciPy is not installed.
- `docs/WP2_nurse_rostering.md` now also cites the benchmark source named by the instance site (Burke and Curtois, 2014).

## 0.2.0 (2026-12-22)

- Added WP2 exploratory nurse-rostering scripts: `scripts/wp2_nrp_games.py`, `scripts/wp2_nrp_disclosure.py`, `scripts/wp2_bootstrap.py`; instructions in `docs/WP2_nurse_rostering.md`. Instance files are not redistributed.

## 0.1.0

- Initial release of the Manuscript A scripts.
- Layout follows the shared repository standard: `src/`, `tests/`, `scripts/`, `docs/`, `pyproject.toml`.
- Added `online_baseline.py`: non-hindsight greedy and random disclosure baselines, packaged as `opticare_xai_a.online_baseline` with a command-line wrapper in `scripts/`.
