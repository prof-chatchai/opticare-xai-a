"""Hand-checkable cases for scripts/nrp_disclosure_lp_check.py (needs scipy; skipped otherwise)."""
import importlib.util
import pathlib

import pytest

pytest.importorskip("scipy")

_path = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "nrp_disclosure_lp_check.py"
_spec = importlib.util.spec_from_file_location("nrp_lp_check", _path)
lp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lp)


def test_pair_coefficients_sum_and_support():
    a = lp.pair_coeffs(0, 1)
    assert len(a) == 8  # 2^(n-1) for n = 4
    assert abs(sum(abs(w) for w in a.values()) - 2.0) < 1e-12
    assert abs(sum(a.values())) < 1e-12


def test_independent_box_needs_every_coordinate_for_interior_tie():
    # additive game with equal player contributions: every pairwise difference is an interior tie
    v = {m: 10 * bin(m).count("1") for m in range(16)}
    a = lp.pair_coeffs(0, 1)
    size, _ = lp.min_disclosure(a, v, 0.0, 40.0, [], 0)
    assert size == len(a)


def test_nesting_never_needs_more_than_the_box():
    v = {m: (5 if m & 1 else 0) + (1 if m & 2 else 0) + 3 * bin(m >> 2).count("1") for m in range(16)}
    a = lp.pair_coeffs(0, 1)
    sign = 1  # player 0 adds 5, player 1 adds 1
    lattice = [(s, s | 1 << b) for s in a for b in range(4) if not (s >> b) & 1 and (s | 1 << b) in a]
    box, _ = lp.min_disclosure(a, v, 0.0, 14.0, [], sign)
    nested, _ = lp.min_disclosure(a, v, 0.0, 14.0, lattice, sign)
    assert nested <= box
