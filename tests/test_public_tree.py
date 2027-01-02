"""The repository must not contain the values whose publication is not cleared, nor machine-specific paths."""
import json
import pathlib
import re
import subprocess

import pytest

B = pathlib.Path(__file__).resolve().parents[1]


def tracked():
    r = subprocess.run(["git", "ls-files"], cwd=B, capture_output=True, text=True)
    if r.returncode or not r.stdout:
        pytest.skip("not a git checkout")
    return r.stdout.splitlines()


def test_uncleared_values_are_absent():
    assert not [f for f in tracked() if f.startswith("data/") or f.endswith(".zip")]
    for t in "AB":
        games = json.loads((B / f"results/expected/lp_bounds_{t}.json").read_text(encoding="utf8"))["games"]
        assert games and not any({"exact", "lp"} & set(g) for g in games.values())


def test_no_machine_specific_path():
    bad = re.compile(r"[A-Za-z]:[\\/]+(?:Users|AVS|PhD|xampp)\b|/home/[a-z]+/")
    assert bad.search("D:" + "/AVS/x") and bad.search("C:" + "\\Users\\x") and not bad.search("https://example.org")
    text = [f for f in tracked() if f.endswith((".py", ".md", ".json", ".toml", ".yml", ".ipynb", ".csv")) and f != "tests/test_public_tree.py"]
    assert not [f for f in text if bad.search((B / f).read_text(encoding="utf8"))]
