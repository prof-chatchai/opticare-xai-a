"""Adversarial tests of the validated certificate module."""
import itertools
import pathlib
import random
import sys
from fractions import Fraction as F

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))
from opticare_xai_a.certificate import (NEGATIVE, POSITIVE, REFUSED, TIE, EvidenceError, bounds, certify,
                         sign_of_interval)

W = {"a": F(1), "b": F(-1)}


@pytest.mark.parametrize("value", [F(5), F(-1), F(101, 100)])
def test_disclosure_outside_box_is_rejected(value):  # CG-A01
    with pytest.raises(EvidenceError):
        certify(W, 0, 1, disclosed={"a": value})


def test_disclosure_of_unknown_coordinate_is_rejected():  # CG-A01
    with pytest.raises(EvidenceError):
        certify(W, 0, 1, disclosed={"z": F(1)})


def test_shared_coordinate_is_counted_once():  # CG-A02
    w = {"a": F(1), "b": F(1), "c": F(1)}
    assert bounds(w, 0, 1, [("a", "b"), ("b", "c")]) == (0, 3)
    assert bounds({"a": F(1), "b": F(-2), "c": F(1)}, 0, 1, [("a", "b"), ("b", "c")]) == (-1, 1)


@pytest.mark.parametrize("low,high", [(1, -1), (F(1, 10**30), 0), (0, F(-1, 10**30))])
def test_reversed_interval_is_rejected(low, high):  # CG-A03
    with pytest.raises(EvidenceError):
        sign_of_interval(low, high)


def test_reversed_box_is_rejected():  # CG-A03
    with pytest.raises(EvidenceError):
        certify(W, 1, 0)


def test_strict_endpoints_ties_and_refusal():
    eps = F(1, 10**40)
    assert sign_of_interval(eps, 1) == POSITIVE
    assert sign_of_interval(-1, -eps) == NEGATIVE
    assert sign_of_interval(0, 0) == TIE
    for interval in ((0, 1), (-1, 0), (-1, 1), (0, eps), (-eps, 0)):
        assert sign_of_interval(*interval) == REFUSED


@pytest.mark.parametrize("bad", [0.5, float("nan"), float("inf"), None, True, "x", "1/0"])
def test_inexact_or_malformed_numbers_are_rejected(bad):
    with pytest.raises(EvidenceError):
        certify(W, 0, 1, disclosed={"a": bad})


def test_contradictory_evidence_is_rejected():
    with pytest.raises(EvidenceError):
        certify(W, 0, 1, [("a", "b")], {"a": 1, "b": 0})
    with pytest.raises(EvidenceError):  # contradiction only through a chain
        certify({**W, "c": F(0)}, 0, 1, [("a", "c"), ("c", "b")], {"a": 1, "b": 0})
    with pytest.raises(EvidenceError):
        certify(W, 0, 1, [("a", "z")])
    with pytest.raises(EvidenceError):
        certify(W, {"a": 0}, 1)


def test_equality_as_two_relations_certifies_a_tie():
    assert certify(W, 0, 1, [("a", "b"), ("b", "a")])[0] == TIE


def test_empty_target_is_a_tie():
    assert certify({}, 0, 1)[0] == TIE


def test_exact_solver_against_enumeration():
    """Vertices take values among the box bounds, so enumeration over them is exact."""
    rng, empty = random.Random(1), 0
    for _ in range(400):
        n = rng.randint(1, 5)
        lo = {k: F(rng.randint(-2, 2)) for k in range(n)}
        hi = {k: lo[k] + rng.randint(0, 3) for k in range(n)}
        w = {k: F(rng.randint(-3, 3), rng.randint(1, 3)) for k in range(n)}
        rel = [(a, b) for a in range(n) for b in range(n) if a != b and rng.random() < 0.3]
        shown = {k: F(rng.randint(int(lo[k]), int(hi[k]))) for k in range(n) if rng.random() < 0.3}
        levels = sorted(set(lo.values()) | set(hi.values()) | set(shown.values()))
        points = [x for x in itertools.product(levels, repeat=n)
                  if all(lo[k] <= x[k] <= hi[k] for k in range(n))
                  and all(x[a] <= x[b] for a, b in rel)
                  and all(x[k] == v for k, v in shown.items())]
        if not points:
            empty += 1
            with pytest.raises(EvidenceError):
                bounds(w, lo, hi, rel, shown)
            continue
        sums = [sum((w[k] * x[k] for k in range(n)), F(0)) for x in points]
        assert bounds(w, lo, hi, rel, shown) == (min(sums), max(sums))
    assert empty > 20
