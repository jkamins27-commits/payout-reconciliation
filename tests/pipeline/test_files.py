"""The files and loaders. These pass without any of the dbt models."""
import datetime as dt
import json

import duckdb

from pipeline import load, make_files


def raw(files, monkeypatch):
    monkeypatch.setattr(load, "FILES", files)
    db = duckdb.connect()
    for day in make_files.DAYS:
        load.load_day(db, day)
        load.load_day(db, day)  # loading twice must leave one copy
    return {c: db.execute(f"select * from raw_{c} order by all").fetchall() for c in load.READERS}


def test_forty_files_with_every_line_read(monkeypatch):
    rows = raw(load.FILES, monkeypatch)
    assert sum(1 for p in load.FILES.rglob("*.*") if p.is_file()) == 40
    for carrier, (_, days) in make_files.CARRIERS.items():
        extra = 2 * len(days) if carrier == "saltmarsh" else 0  # a balance and a subtotal line on each statement
        assert len(rows[carrier]) == sum(map(len, days.values())) + extra


def test_generator_makes_the_same_data_every_time(tmp_path, monkeypatch):
    saved = raw(load.FILES, monkeypatch), {p.name: p.read_text() for p in make_files.SEEDS.glob("*.csv")}
    monkeypatch.setattr(make_files, "FILES", tmp_path / "files")
    monkeypatch.setattr(make_files, "SEEDS", tmp_path / "seeds")
    make_files.main()
    assert saved == (raw(tmp_path / "files", monkeypatch), {p.name: p.read_text() for p in (tmp_path / "seeds").glob("*.csv")})


def test_balance_forward_equals_the_days_before_it(monkeypatch):
    lines = [json.loads(r[3]) for r in raw(load.FILES, monkeypatch)["saltmarsh"] if r[0] == dt.date(2026, 3, 13)]
    assert lines[0]["description"] == "Balance forward" and lines[0]["amount"] == "1,180.00"


def test_sql_inside_a_file_is_only_text(tmp_path, monkeypatch):
    day = tmp_path / "2026-03-09"
    day.mkdir()
    nasty = "1'); drop table raw_northcove; --"
    (day / "northcove_0309.csv").write_text(f'POL_NO,WRITING_AGT,PAID_DT,COMM_AMT\n"{nasty}",1041,03/09/2026,1.00\n')
    monkeypatch.setattr(load, "FILES", tmp_path)
    db = duckdb.connect()
    load.load_day(db, dt.date(2026, 3, 9))
    assert json.loads(db.execute("select line from raw_northcove").fetchone()[0])["POL_NO"] == nasty
