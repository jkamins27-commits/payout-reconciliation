"""Pay every agent, one day at a time.

    python run.py                        run all ten days from the start
    python run.py check stg_quillback    test one model against its worked examples

Each day runs twice. The first run uses only the fixes saved before that day, which shows
what broke. The second is the 5 PM run: it adds that day's fixes and releases the money.
"""
import datetime as dt
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
os.environ.setdefault("DBT_PROFILES_DIR", str(ROOT))

import duckdb
from dbt.cli.main import dbtRunner

from pipeline.load import FILES, load_day

DB = Path(os.environ.setdefault("PAYOUTS_DB", str(ROOT / "payouts.duckdb")))
RESULTS = ROOT / "results" / "runs.json"
NAMES = {"northcove": "Northcove Life", "tidewell": "Tidewell Mutual", "quillback": "Quillback Insurance", "saltmarsh": "Saltmarsh Life"}


def dbt(*args, day=None, fixes=None, pay=False):
    if day:
        args += ("--vars", json.dumps({"run_date": str(day), "fixes_through": str(fixes), "pay": pay}))
    if not dbtRunner().invoke(["--quiet", *args]).success:
        sys.exit("\nStopped: a test on our own code failed, so nothing more was paid. The message above says which one.")


def query(sql, *values):
    with duckdb.connect(str(DB)) as db:
        return db.execute(sql, values).fetchall()


def held(day):
    """The first failed check for each carrier's file that day."""
    rows = query("select carrier, arg_min(reason, check_order) from carrier_checks where file_date = ? and not passed group by carrier", day)
    return {NAMES[c]: reason for c, reason in sorted(rows)}


def payouts(before=None):
    return query("select payout_date, agent_id, paid, owed from payouts where payout_date < ? order by all", before or dt.date.max)


def run_day(day):
    with duckdb.connect(str(DB)) as db:
        load_day(db, day)
    dbt("build", "--exclude", "resource_type:seed", "test_type:unit", day=day, fixes=day - dt.timedelta(days=1))
    morning, history = held(day), payouts()
    dbt("build", "--exclude", "resource_type:seed", "test_type:unit", day=day, fixes=day, pay=True)
    if payouts(before=day) != [row for row in history if row[0] < day]:
        sys.exit(f"\nStopped: the {day} run changed a payout that was already sent.")
    lines = query("""select agents.agent_name, lines.carrier, sum(lines.amount) from payout_lines as lines
        join agents using (agent_id) where payout_date = ? group by all order by all""", day)
    paid = query("select agent_name, paid, owed from payouts join agents using (agent_id) where payout_date = ? order by agent_name", day)
    deposits, disputed = query("""select (select coalesce(sum(amount), 0) from bank_deposits join releases using (carrier, file_date) where released_on = $1),
        (select coalesce(-sum(disputed), 0) from payout_lines where payout_date = $1)""", day)[0]
    return {
        "date": str(day), "held_before_fixes": morning, "held_at_5pm": held(day),
        "payouts": [{"agent": a, "paid": str(p), "owed": str(o), "by_carrier": {NAMES[c]: str(x) for n, c, x in lines if n == a}} for a, p, o in paid],
        "deposits": str(deposits), "disputed": str(disputed), "paid": str(sum(p for _, p, _ in paid)),
    }


def show(run):
    day = dt.date.fromisoformat(run["date"])
    print(f"\n{day:%A, %B} {day.day}")
    for carrier, reason in run["held_before_fixes"].items():
        print(f"  {'Still held' if carrier in run['held_at_5pm'] else 'Fixed'}: {carrier}. {reason}")
    for p in run["payouts"]:
        print(f"  {p['agent']:<13}${float(p['paid']):>10,.2f}" + (f"   owes ${float(p['owed']):,.2f}" if float(p["owed"]) else ""))
    extra = f" + disputed ${float(run['disputed']):,.2f}" if float(run["disputed"]) else ""
    print(f"  Deposits ${float(run['deposits']):,.2f}{extra} = paid ${float(run['paid']):,.2f}")


def start():
    for path in (DB, Path(f"{DB}.wal")):
        path.unlink(missing_ok=True)
    dbt("seed")


def main():
    start()
    runs = []
    for folder in sorted(FILES.iterdir()):
        if folder.is_dir():
            runs.append(run_day(dt.date.fromisoformat(folder.name)))
            show(runs[-1])
    RESULTS.parent.mkdir(exist_ok=True)
    RESULTS.write_text(json.dumps(runs, indent=2) + "\n")
    print(f"\nWrote {RESULTS.relative_to(ROOT)}")


def check(model):
    """Unit tests need the tables to exist, so build them empty first."""
    start()
    with duckdb.connect(str(DB)) as db:
        load_day(db, dt.date(2026, 3, 9))
    dbt("run", "--empty")
    result = dbtRunner().invoke(["test", "--select", f"{model},test_type:unit"])
    sys.exit(0 if result.success else 1)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "check":
        check(sys.argv[2])
    elif len(sys.argv) == 1:
        main()
    else:
        sys.exit(__doc__)
