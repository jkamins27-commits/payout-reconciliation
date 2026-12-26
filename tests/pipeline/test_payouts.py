"""The whole pipeline. These need all three of the matching models to be written."""
import csv
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKIP = shutil.ignore_patterns(".git", ".venv", "target", "logs", "results", "*.duckdb*", "__pycache__", ".pytest_cache")


def project(tmp_path, last_day="2026-03-20"):
    """A copy to experiment on, so no test touches the real files."""
    copy = tmp_path / "project"
    shutil.copytree(ROOT, copy, ignore=SKIP)
    for folder in (copy / "data" / "files").iterdir():
        if folder.name > last_day:
            shutil.rmtree(folder)
    return copy


def pay(copy):
    env = {k: v for k, v in os.environ.items() if k not in ("PAYOUTS_DB", "DBT_PROFILES_DIR")}
    done = subprocess.run([sys.executable, "run.py"], cwd=copy, env=env, capture_output=True, text=True)
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-3000:]
    return {run["date"]: run for run in json.loads((copy / "results" / "runs.json").read_text())}


def paid(run):
    return {p["agent"]: p["paid"] for p in run["payouts"]}


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    return pay(project(tmp_path_factory.mktemp("all_days")))


def test_march_13_matches_the_answer_key(runs):
    run = runs["2026-03-13"]
    assert paid(run) == {"Maya Chen": "1969.30", "Luis Ortega": "940.00", "Ann Park": "1634.00"}
    assert (run["deposits"], run["disputed"], run["paid"]) == ("4473.30", "70.00", "4543.30")


def test_only_the_broken_carriers_are_held(runs):
    held = {day: sorted(run["held_before_fixes"]) for day, run in runs.items() if run["held_before_fixes"]}
    assert held == {"2026-03-13": ["Northcove Life", "Quillback Insurance", "Tidewell Mutual"], "2026-03-18": ["Quillback Insurance"]}
    assert not any(run["held_at_5pm"] for run in runs.values())


def test_a_late_fix_pays_once_on_the_later_day(tmp_path, runs):
    copy = project(tmp_path, last_day="2026-03-17")
    seed = copy / "seeds" / "agent_codes.csv"
    seed.write_text(seed.read_text().replace("Q7741,1041,2026-03-13", "Q7741,1041,2026-03-17"))
    late = pay(copy)
    assert paid(late["2026-03-13"])["Maya Chen"] == "1456.30"  # everything except Quillback's $513
    assert list(late["2026-03-16"]["held_at_5pm"]) == ["Quillback Insurance"]
    total = lambda some: round(sum(float(some[d]["paid"]) for d in late), 2)
    assert total(late) == total(runs)


def test_a_missing_file_holds_only_that_carrier_and_a_shortfall_is_owed(tmp_path):
    copy = project(tmp_path, last_day="2026-03-13")
    for path in (copy / "data" / "files" / "2026-03-13").iterdir():
        if path.suffix != ".pdf":
            path.unlink()
    run = pay(copy)["2026-03-13"]
    assert sorted(run["held_at_5pm"]) == ["Northcove Life", "Quillback Insurance", "Tidewell Mutual"]
    luis = next(p for p in run["payouts"] if p["agent"] == "Luis Ortega")
    assert (luis["paid"], luis["owed"]) == ("0.00", "240.00")


def test_a_wrong_bank_deposit_holds_that_carrier(tmp_path):
    copy = project(tmp_path, last_day="2026-03-09")
    seed = copy / "seeds" / "bank_deposits.csv"
    rows = list(csv.reader(seed.open()))
    rows[1][2] = "1.00"
    csv.writer(seed.open("w", newline="")).writerows(rows)
    assert list(pay(copy)["2026-03-09"]["held_at_5pm"]) == ["Northcove Life"]
