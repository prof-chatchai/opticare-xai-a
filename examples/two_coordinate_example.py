"""Smallest worked example of the online disclosure baseline.

Target: the sign of a - b, with both coordinates in [0, 1] and true values a = 1, b = 0.
Run: python examples/two_coordinate_example.py
"""

from fractions import Fraction

from opticare_xai_a.online_baseline import bounds, run_policy

ids = ["a", "b"]
weights = {"a": Fraction(1), "b": Fraction(-1)}
lo, hi = Fraction(0), Fraction(1)
values = {"a": Fraction(1), "b": Fraction(0)}

print("bounds before any disclosure:", bounds(weights, ids, lo, hi, [], {}, coupled=False))
print("greedy disclosures, independent evidence:",
      run_policy("greedy", weights, ids, lo, hi, [], values, False))
print("greedy disclosures, a == b enforced:",
      run_policy("greedy", weights, ids, lo, hi, [("a", "b", True)], values, True))
