"""Read one day's carrier files into the raw_ tables.

Each raw row is one line of a file with its values exactly as sent, all as text.
Nothing is cleaned here. That happens in dbt, where every rule can be read and tested.
"""
import csv
import json
from pathlib import Path

import pdfplumber
from defusedxml import ElementTree
from openpyxl import load_workbook

FILES = Path(__file__).resolve().parent.parent / "data" / "files"


def northcove(path):
    with open(path, newline="") as f:
        return [(n, row) for n, row in enumerate(csv.DictReader(f), start=2)]


def tidewell(path):
    rows = list(load_workbook(path, read_only=True, data_only=True).active.iter_rows(values_only=True))
    top = next(i for i, r in enumerate(rows) if r and r[0] == "Policy")
    return [(n, dict(zip(rows[top], r))) for n, r in enumerate(rows[top + 1:], start=top + 2) if any(v is not None for v in r)]


def quillback(path):
    out = []
    for n, policy in enumerate(ElementTree.parse(path).getroot().findall("policy"), start=1):
        agent = policy.find("agent")
        out.append((n, {"num": policy.get("num"), "code": agent.get("code"), "name": agent.get("name"), "date": policy.findtext("date"), "comm": policy.findtext("comm")}))
    return out


# Where each column of the Saltmarsh statement ends, in points from the left edge.
SALTMARSH_COLUMNS = [("policy", 105), ("agent", 195), ("date", 245), ("description", 385), ("born", 470), ("amount", 999)]


def saltmarsh(path):
    with pdfplumber.open(path) as pdf:
        words = [w for page in pdf.pages for w in page.extract_words()]
    lines = {}
    for w in words:
        lines.setdefault(round(w["bottom"]), []).append(w)
    lines = [sorted(ws, key=lambda w: w["x0"]) for _, ws in sorted(lines.items())]
    top = next(i for i, ws in enumerate(lines) if [ws[0]["text"], ws[-1]["text"]] == ["Policy", "Amount"])
    out = []
    for n, ws in enumerate(lines[top + 1:], start=1):
        row = {name: [] for name, _ in SALTMARSH_COLUMNS}
        for w in ws:
            row[next(name for name, end in SALTMARSH_COLUMNS if w["x0"] < end)].append(w["text"])
        out.append((n, {k: " ".join(v) or None for k, v in row.items()}))
    return out


READERS = {"northcove": ("northcove_*.csv", northcove), "tidewell": ("Tidewell *.xlsx", tidewell), "quillback": ("QBK_COMM_*.xml", quillback), "saltmarsh": ("saltmarsh_daily.pdf", saltmarsh)}


def load_day(db, day):
    """Load every carrier's file for one day. Loading the same day twice leaves one copy."""
    for carrier, (pattern, read) in READERS.items():
        # Table names come from the fixed list above. Everything read from a file is passed as a value.
        db.execute(f"create table if not exists raw_{carrier} (file_date date, file_name text, row_number integer, line json)")
        db.execute(f"delete from raw_{carrier} where file_date = ?", [day])
        for path in sorted((FILES / day.isoformat()).glob(pattern)):
            for number, line in read(path):
                text = {str(k): None if v is None else str(v) for k, v in line.items()}
                db.execute(f"insert into raw_{carrier} values (?, ?, ?, ?)", [day, path.name, number, json.dumps(text)])
