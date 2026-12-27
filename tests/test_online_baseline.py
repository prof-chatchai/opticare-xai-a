import itertools
from fractions import Fraction

import pytest

from opticare_xai_a.certificate import EvidenceError, REFUSED, certify
from opticare_xai_a.online_baseline import bounds, candidates, certified, run_policy

IDS = ["a", "b"]
WEIGHTS = {"a": Fraction(1), "b": Fraction(-1)}
LO, HI = Fraction(0), Fraction(1)


def test_certified_cases():
    assert certified(Fraction(1), Fraction(2))
    assert certified(Fraction(-2), Fraction(-1))
    assert certified(Fraction(0), Fraction(0))
    assert not certified(Fraction(-1), Fraction(1))
    assert not certified(Fraction(0), Fraction(1))


def test_independent_bounds():
    assert bounds(WEIGHTS, IDS, LO, HI, [], {}, coupled=False) == (-1, 1)
    assert bounds(WEIGHTS, IDS, LO, HI, [], {"a": Fraction(1)}, coupled=False) == (0, 1)
    both = {"a": Fraction(1), "b": Fraction(0)}
    assert bounds(WEIGHTS, IDS, LO, HI, [], both, coupled=False) == (1, 1)


def test_coupled_bounds_use_the_edge():
    nested = [("a", "b", False)]
    equal = [("a", "b", True)]
    assert bounds(WEIGHTS, IDS, LO, HI, nested, {}, coupled=True) == (-1, 0)
    assert bounds(WEIGHTS, IDS, LO, HI, equal, {}, coupled=True) == (0, 0)


def test_candidates_include_box_and_revealed_values():
    assert candidates({"a": Fraction(1, 2)}, LO, HI) == [0, Fraction(1, 2), 1]


def test_policies_stop_when_sign_is_certified():
    values = {"a": Fraction(1), "b": Fraction(0)}
    greedy = run_policy("greedy", WEIGHTS, IDS, LO, HI, [], values, False)
    shuffled = run_policy("random", WEIGHTS, IDS, LO, HI, [], values, False, ["b", "a"])
    assert greedy == 2
    assert shuffled == 2
    assert run_policy("greedy", WEIGHTS, IDS, LO, HI, [("a", "b", True)], values, True) == 0


# Regression tests for the three input defects of release v0.3.2.
@pytest.mark.parametrize("value", [Fraction(5), Fraction(-1)])
def test_value_outside_box_is_rejected(value):
    with pytest.raises(EvidenceError):
        bounds(WEIGHTS, IDS, LO, HI, [], {"a": value}, coupled=False)


def test_unknown_coordinate_is_rejected():
    with pytest.raises(EvidenceError):
        bounds(WEIGHTS, IDS, LO, HI, [], {"zz": Fraction(0)}, coupled=False)


def test_shared_coordinate_is_rejected():
    # v0.3.2 returned [-6, -3], a certificate; the exact interval is [-3, 0].
    weights = {"a": Fraction(-3), "b": Fraction(-3), "c": Fraction(3)}
    chain = [("a", "b", False), ("b", "c", False)]
    with pytest.raises(EvidenceError):
        bounds(weights, list("abc"), LO, HI, chain, {"b": Fraction(1)}, coupled=True)
    exact = certify(weights, 0, 1, [("a", "b"), ("b", "c")], {"b": Fraction(1)})
    assert exact == (REFUSED, -3, 0)


def test_reversed_interval_is_rejected():
    with pytest.raises(EvidenceError):
        certified(Fraction(1), Fraction(-1))
    with pytest.raises(EvidenceError):
        bounds(WEIGHTS, IDS, HI, LO, [], {}, coupled=False)


def test_agrees_with_the_general_solver_on_disjoint_pairs():
    ids = list("abcd")
    pairs = [("a", "b", False), ("c", "d", True)]
    relations = [("a", "b"), ("c", "d"), ("d", "c")]
    for w in itertools.product((-2, 0, 1), repeat=4):
        weights = dict(zip(ids, map(Fraction, w)))
        for shown in ({}, {"a": Fraction(1)}, {"b": Fraction(0)}, {"c": Fraction(1)}):
            low, high = bounds(weights, ids, LO, HI, pairs, shown, coupled=True)
            assert (low, high) == certify(weights, 0, 1, relations, shown)[1:]
