from fractions import Fraction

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
