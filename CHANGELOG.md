# Changelog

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
