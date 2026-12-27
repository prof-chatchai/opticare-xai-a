"""Non-hindsight disclosure baselines on the archived games.

The evidence model is the one used for the offline minima. A policy reveals one coordinate at a
time without knowing the true values or the sign of the target, and stops as soon as the current
admissible set certifies a sign (L > 0, U < 0, or L = U = 0).

Policies:
    greedy: reveal the coordinate that minimises the worst-case remaining width U - L over the
        feasible candidate values.
    random: reveal the coordinates with nonzero coefficient in a uniformly random order. The same
        permutation is used for both evidence systems (mean and 95th percentile over R
        permutations, fixed seed).

Evidence systems and bounds are those of the offline experiment: a common box [lo, hi] per game;
the coupled system adds the archived nesting and equality edges. The box bounds are derived with
hindsight exactly as in the offline experiment; only the choice of what to reveal is online.
"""

import argparse
import itertools
import json
import math
import random
import zipfile
from fractions import Fraction

from opticare_xai_a.certificate import EvidenceError

EVENTS = ["RN_ABSENCE", "AUTHORITY_UNKNOWN", "DAILY_LIMIT_ONE", "DEMAND_PLUS_TWO"]
PERMUTATIONS_PER_PAIR = 200
SEED = 20261218


def bounds(weights, ids, lo, hi, components, revealed, coupled):
    """Exact (L, U) of the weighted sum over the admissible set; None if it is empty.

    ``revealed`` maps coordinate id to its revealed value. In the coupled system each
    component ``(a, b, equal)`` is a pair constrained by a <= b (or a == b when ``equal``).
    """
    if lo > hi:
        raise EvidenceError(f"reversed box [{lo}, {hi}]")
    for k, value in revealed.items():
        if k not in weights or not lo <= value <= hi:
            raise EvidenceError(f"disclosed {k!r} = {value} is unknown or outside [{lo}, {hi}]")
    if coupled:
        used = [k for a, b, _ in components for k in (a, b)]
        if len(used) != len(set(used)):
            raise EvidenceError("components share a coordinate; use certificate.bounds instead")
    lower = {k: revealed.get(k, lo) for k in ids}
    upper = {k: revealed.get(k, hi) for k in ids}
    low = high = Fraction(0)
    covered = set()
    if coupled:
        for a, b, equal in components:
            values = sorted({lower[a], upper[a], lower[b], upper[b]})
            sums = [
                weights[a] * x + weights[b] * y
                for x, y in itertools.product(values, repeat=2)
                if lower[a] <= x <= upper[a]
                and lower[b] <= y <= upper[b]
                and (x == y if equal else x <= y)
            ]
            if not sums:
                return None
            low += min(sums)
            high += max(sums)
            covered.update((a, b))
    for k in ids:
        if k not in covered:
            low += min(weights[k] * lower[k], weights[k] * upper[k])
            high += max(weights[k] * lower[k], weights[k] * upper[k])
    return low, high


def certified(low, high):
    """True when the interval [low, high] fixes the sign of the target."""
    if low > high:
        raise EvidenceError(f"reversed interval [{low}, {high}]")
    return low > 0 or high < 0 or (low == 0 and high == 0)


def candidates(revealed, lo, hi):
    """Finite candidate values for a coordinate in the worst-case evaluation."""
    return sorted({lo, hi} | set(revealed.values()))


def run_policy(policy, weights, ids, lo, hi, components, values, coupled, order=None):
    """Number of coordinates revealed until the sign is certified."""
    revealed = {}
    steps = 0
    informative = [
        k
        for k in ids
        if weights[k] != 0
        or any(
            k in (a, b) and (weights[a] != 0 or weights[b] != 0)
            for a, b, _ in components
            if coupled
        )
    ]
    while True:
        current = bounds(weights, ids, lo, hi, components, revealed, coupled)
        assert current is not None
        if certified(*current):
            return steps
        free = [k for k in informative if k not in revealed]
        assert free, "no certificate reachable"
        if policy == "random":
            chosen = next(x for x in order if x not in revealed)
        else:
            best = None
            for k in free:
                worst = Fraction(0)
                for candidate in candidates(revealed, lo, hi):
                    trial = bounds(
                        weights, ids, lo, hi, components, {**revealed, k: candidate}, coupled
                    )
                    if trial is None:
                        continue
                    worst = max(worst, trial[1] - trial[0])
                key = (worst, -abs(weights[k]), str(k))
                if best is None or key < best[0]:
                    best = (key, k)
            chosen = best[1]
        revealed[chosen] = values[chosen]
        steps += 1


def pair_weights(subsets, n_events, event_i, event_j):
    """Pairwise Shapley coefficients of the game for the event pair (i, j)."""
    weights = {}
    for k, subset in subsets.items():
        if (event_i in subset) != (event_j in subset):
            size = len(subset)
            share = Fraction(
                math.factorial(size - 1) * math.factorial(n_events - size - 1),
                math.factorial(n_events - 1),
            )
            weights[k] = share * (1 if event_i in subset else -1)
        else:
            weights[k] = Fraction(0)
    return weights


def evaluate(models, edges, offline, permutations=PERMUTATIONS_PER_PAIR, seed=SEED):
    """Run both policies on every game and event pair; return the per-pair rows."""
    rng = random.Random(seed)
    rows = []
    for tasks, mix, n_events in itertools.product(
        (4, 6, 8), ("FT4", "FT2_PT4", "PT8"), range(2, 5)
    ):
        selected = [
            x
            for x in models
            if x["tasks"] == tasks
            and x["mix"] == mix
            and set(x["coalition"]) <= set(EVENTS[:n_events])
        ]
        values = {x["id"]: Fraction(x["oracle"]) for x in selected}
        subsets = {x["id"]: set(x["coalition"]) for x in selected}
        ids = list(values)
        lo, hi = min(values.values()), max(values.values())
        components = [
            (e["a"], e["b"], e["changed"] == 0)
            for e in edges
            if e["a"] in values and e["b"] in values
        ]
        for event_i, event_j in itertools.combinations(EVENTS[:n_events], 2):
            weights = pair_weights(subsets, n_events, event_i, event_j)
            row = {
                "game": [tasks, mix, n_events],
                "pair": [event_i, event_j],
                "offline": list(offline[((tasks, mix, n_events), (event_i, event_j))]),
            }
            support = [k for k in ids if weights[k] != 0]
            # One permutation serves both evidence systems; zero-weight coordinates are left out.
            orders = [rng.sample(support, len(support)) for _ in range(permutations)]
            for name, coupled in (("independent", False), ("coupled", True)):
                greedy = run_policy("greedy", weights, ids, lo, hi, components, values, coupled)
                random_steps = sorted(
                    run_policy(
                        "random", weights, ids, lo, hi, components, values, coupled, order
                    )
                    for order in orders
                )
                row[name] = {
                    "greedy": greedy,
                    "random_mean": float(sum(random_steps)) / permutations,
                    "random_p95": random_steps[int(0.95 * permutations) - 1],
                }
            assert row["independent"]["greedy"] >= row["offline"][0]
            assert row["coupled"]["greedy"] >= row["offline"][1]
            rows.append(row)
    return rows


def summarise(rows, permutations=PERMUTATIONS_PER_PAIR, seed=SEED):
    """Aggregate counts over all pairs."""

    def total(getter):
        return sum(getter(r) for r in rows)

    return {
        "pairs": len(rows),
        "offline": [total(lambda r: r["offline"][0]), total(lambda r: r["offline"][1])],
        "greedy": [
            total(lambda r: r["independent"]["greedy"]),
            total(lambda r: r["coupled"]["greedy"]),
        ],
        "random_mean": [
            round(total(lambda r: r["independent"]["random_mean"]), 1),
            round(total(lambda r: r["coupled"]["random_mean"]), 1),
        ],
        "greedy_pairs_improved": sum(
            r["coupled"]["greedy"] < r["independent"]["greedy"] for r in rows
        ),
        "greedy_pairs_worse": sum(
            r["coupled"]["greedy"] > r["independent"]["greedy"] for r in rows
        ),
        "greedy_at_offline_min": [
            sum(r["independent"]["greedy"] == r["offline"][0] for r in rows),
            sum(r["coupled"]["greedy"] == r["offline"][1] for r in rows),
        ],
        "random_draws_per_pair": permutations,
        "seed": seed,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("sne27_zip", help="archive with the game values (results.json)")
    parser.add_argument("sne28_zip", help="archive with the nesting and equality edges")
    parser.add_argument("offline_results", help="results.json holding the offline minima")
    parser.add_argument("output", help="path of the JSON file to write")
    args = parser.parse_args(argv)
    models = json.loads(zipfile.ZipFile(args.sne27_zip).read("results.json"))["models"]
    edges = json.loads(zipfile.ZipFile(args.sne28_zip).read("results.json"))["pairs"]
    with open(args.offline_results, encoding="utf-8") as handle:
        offline = {
            (tuple(r["game"]), tuple(r["pair"])): (r["independent"][0], r["coupled"][0])
            for r in json.load(handle)["rows"]
        }
    rows = evaluate(models, edges, offline)
    summary = summarise(rows)
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump({"summary": summary, "rows": rows}, handle, indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
