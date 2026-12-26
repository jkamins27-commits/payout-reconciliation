"""Write the 40 invented carrier files and the lookup tables in seeds/.

Every carrier, agent, policy and amount here is made up. Amounts are whole cents
until the moment they are written, so nothing is lost to rounding.

    python -m pipeline.make_files
"""
import csv
import datetime as dt
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

from openpyxl import Workbook
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent.parent
FILES, SEEDS = ROOT / "data" / "files", ROOT / "seeds"

MAYA, LUIS, ANN, MARCUS = 1041, 1057, 1063, 1088
AGENTS = {MAYA: ("Maya", "Chen"), LUIS: ("Luis", "Ortega"), ANN: ("Ann", "Park"), MARCUS: ("Marcus", "Chen")}
DAYS = [dt.date(2026, 3, d) for d in (9, 10, 11, 12, 13, 16, 17, 18, 19, 20)]
RENAMED = dt.date(2026, 3, 13)  # Northcove drops COMM_AMT from this day on

# day of March: [(policy, agent, day paid, commission in cents)]
NORTHCOVE = {
    9: [("48102", MAYA, 6, 33000), ("48110", ANN, 9, 27640), ("48115", MARCUS, 9, 19200)],
    10: [("48131", LUIS, 9, 41080), ("48140", MAYA, 10, 22460), ("48144", ANN, 10, 30500)],
    11: [("48152", ANN, 10, 18875), ("48158", LUIS, 11, 26400), ("48163", MARCUS, 11, 35025)],
    12: [("48177", MAYA, 11, 29900), ("48180", LUIS, 12, 31240), ("48191", ANN, 12, 24060)],
    13: [("48213", MAYA, 12, 41250), ("48377", LUIS, 12, 28600), ("49120", ANN, 13, 35200), ("49121", MAYA, 13, 19880)],
    16: [("49133", LUIS, 13, 30720), ("49140", MARCUS, 16, 25800), ("49146", MAYA, 16, 38440)],
    17: [("49158", ANN, 16, 21960), ("49163", MAYA, 17, 34280), ("49170", LUIS, 17, 27300)],
    18: [("49182", LUIS, 17, 36900), ("49185", ANN, 18, 28120), ("49197", MAYA, 18, 23640)],
    19: [("49204", MARCUS, 18, 31400), ("49211", MAYA, 19, 26980), ("49219", ANN, 19, 40160)],
    20: [("49226", ANN, 19, 33360), ("49231", LUIS, 20, 29740), ("49238", MAYA, 20, 37020)],
}
TIDEWELL = {
    9: [("7701", MAYA, 6, 36000), ("7703", LUIS, 9, 42000), ("7706", ANN, 9, 28000)],
    10: [("7709", LUIS, 9, 39000), ("7712", MAYA, 10, 42000), ("7714", MARCUS, 10, 31000)],
    11: [("7716", ANN, 10, 45000), ("7719", MAYA, 11, 33000), ("7720", LUIS, 11, 27000)],
    12: [("7724", LUIS, 11, 38000), ("7726", ANN, 12, 52000), ("7729", MAYA, 12, 29000)],
    13: [("7731", MAYA, 12, 48000), ("7732", LUIS, 13, 30000), ("7790", ANN, 13, 60000)],
    16: [("7793", ANN, 13, 34000), ("7795", LUIS, 16, 46000), ("7798", MAYA, 16, 37000)],
    # An ordinary clawback: policy 7712 lapsed, and it returns exactly what it paid on March 10.
    17: [("7801", MAYA, 16, 54000), ("7803", ANN, 17, 41000), ("7712", MAYA, 17, -42000), ("7806", LUIS, 17, 35000)],
    18: [("7810", LUIS, 17, 40000), ("7811", MAYA, 18, 32000), ("7815", MARCUS, 18, 44000)],
    19: [("7819", ANN, 18, 38000), ("7822", LUIS, 19, 29000), ("7824", MAYA, 19, 47000)],
    20: [("7828", MAYA, 19, 35000), ("7831", ANN, 20, 43000), ("7833", LUIS, 20, 31000)],
}
CODES = {LUIS: "Q7203", ANN: "Q7350", MAYA: "Q7741"}
QUILLBACK = {
    9: [("55061", LUIS, 6, 47200), ("55064", ANN, 9, 38600), ("55067", LUIS, 9, 29400)],
    10: [("55070", ANN, 9, 41500), ("55073", LUIS, 10, 36800), ("55075", ANN, 10, 27900)],
    11: [("55079", LUIS, 10, 50300), ("55082", ANN, 11, 33700), ("55084", ANN, 11, 45100)],
    12: [("55090", ANN, 11, 39200), ("55093", LUIS, 12, 42600), ("55097", LUIS, 12, 31800)],
    13: [("55102", MAYA, 12, 51300), ("55118", LUIS, 13, 59400), ("55120", ANN, 12, 43200)],
    16: [("55124", MAYA, 13, 36500), ("55127", ANN, 16, 48800), ("55131", LUIS, 16, 40700)],
    17: [("55135", LUIS, 16, 35600), ("55138", MAYA, 17, 44900), ("55140", ANN, 17, 30200)],
    18: [("55146", ANN, 17, 52400), ("55149", LUIS, 18, 37300), ("55152", MAYA, 18, 41800)],
    19: [("55157", MAYA, 18, 46200), ("55160", ANN, 19, 34400), ("55163", LUIS, 19, 39900)],
    20: [("55169", LUIS, 19, 43500), ("55171", MAYA, 20, 38100), ("55174", ANN, 20, 49600)],
}
# Quillback gives Ann a second code for policy 55146. Nobody has seen it before.
NEW_CODE = {"55146": "Q7802"}
SALTMARSH = {  # (policy, agent, day paid, cents, description, birth year of the insured)
    9: [("20388", MAYA, 6, 12000, "First-year commission", 1959), ("20391", ANN, 9, 8500, "First-year commission", 1966), ("20394", LUIS, 9, 11000, "First-year commission", 1971)],
    10: [("19880", LUIS, 9, 24000, "First-year commission", 1974), ("20399", MAYA, 10, 6000, "Renewal", 1955), ("20402", ANN, 10, 7500, "Renewal", 1963)],
    11: [("20405", ANN, 10, 9000, "First-year commission", 1968), ("20408", LUIS, 11, 10500, "First-year commission", 1960), ("20410", MAYA, 11, 8000, "Renewal", 1952)],
    12: [("20412", MAYA, 11, 7000, "Renewal", 1957), ("20414", LUIS, 12, 6500, "Renewal", 1970), ("20415", ANN, 12, 8000, "First-year commission", 1964)],
    13: [("20417", MAYA, 12, 36500, "First-year commission", 1961), ("19880", LUIS, 12, -31000, "Policy lapsed", 1974), ("20533", ANN, 13, 12500, "January installment", 1958), ("20533", ANN, 13, 12500, "February installment", 1958)],
    16: [("20540", LUIS, 13, 21500, "First-year commission", 1965), ("20543", MAYA, 16, 14000, "First-year commission", 1972), ("20546", ANN, 16, 9500, "Renewal", 1956)],
    17: [("20551", ANN, 16, 18000, "First-year commission", 1969), ("20554", LUIS, 17, 12000, "Renewal", 1953), ("20557", MAYA, 17, 15500, "First-year commission", 1962)],
    18: [("20560", MAYA, 17, 20500, "First-year commission", 1967), ("20563", ANN, 18, 11000, "Renewal", 1954), ("20566", LUIS, 18, 16500, "First-year commission", 1973)],
    19: [("20570", LUIS, 18, 13500, "Renewal", 1951), ("20572", MAYA, 19, 17500, "First-year commission", 1966), ("20575", ANN, 19, 22000, "First-year commission", 1970)],
    20: [("20579", ANN, 19, 14500, "First-year commission", 1958), ("20581", MAYA, 20, 19000, "First-year commission", 1963), ("20584", LUIS, 20, 10000, "Renewal", 1955)],
}
CARRIERS = {"northcove": ("NC-", NORTHCOVE), "tidewell": ("TW-", TIDEWELL), "quillback": ("QB-", QUILLBACK), "saltmarsh": ("SM-", SALTMARSH)}


def dollars(cents):
    return f"{'-' if cents < 0 else ''}{abs(cents) // 100}.{abs(cents) % 100:02d}"


def march(day):
    return dt.date(2026, 3, day)


def northcove(folder, day):
    changed = day >= RENAMED
    with open(folder / f"northcove_{day:%m%d}.csv", "w", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["POL_NO", "WRITING_AGT", "PAID_DT"] + (["PREM_AMT", "AGT_COMP_AMT"] if changed else ["COMM_AMT"]))
        for policy, agent, paid, cents in NORTHCOVE[day.day]:
            # The premium is what the customer paid. The commission is 40% of it.
            premium = {"49121": 49700}.get(policy, cents * 5 // 2)
            out.writerow(["00" + policy, agent, f"{march(paid):%m/%d/%Y}"] + ([dollars(premium)] if changed else []) + [dollars(cents)])


def tidewell(folder, day):
    book = Workbook()
    book.properties.creator = "Tidewell Mutual (invented)"
    sheet = book.active
    sheet.title = "Daily"
    sheet.append(["Tidewell Mutual daily producer report"])
    sheet.append([])
    sheet.append(["Policy", "Producer", "Paid", "Commission"])
    for policy, agent, paid, cents in TIDEWELL[day.day]:
        first, last = AGENTS[agent]
        # Excel counts days from December 30, 1899.
        serial = (march(paid) - dt.date(1899, 12, 30)).days
        amount = "360? chk w/ Deb" if policy == "7732" else cents / 100
        sheet.append([f"TW-{policy}", f"{last}, {first}".upper(), serial, amount])
    name = f"Tidewell {day.month}-{day.day} FINAL (2).xlsx" if day == RENAMED else f"Tidewell {day.month}-{day.day}.xlsx"
    book.save(folder / name)


def quillback(folder, day):
    lines = ["<statement>"]
    for policy, agent, paid, cents in QUILLBACK[day.day]:
        first, last = AGENTS[agent]
        lines += [f"  <policy num={quoteattr(policy)}>",
                  f"    <agent code={quoteattr(NEW_CODE.get(policy, CODES[agent]))} name={quoteattr(f'{last} {first[0]}'.upper())}/>",
                  f"    <date>{march(paid).isoformat()}</date>", f"    <comm>{escape(dollars(cents))}</comm>", "  </policy>"]
    (folder / f"QBK_COMM_{day:%Y%m%d}.xml").write_text("\n".join(lines + ["</statement>", ""]))


def saltmarsh(folder, day):
    """A printed statement, with a balance, a subtotal and birth years mixed in with the payments."""
    page = canvas.Canvas(str(folder / "saltmarsh_daily.pdf"), pagesize=(612, 396), invariant=1)
    page.setTitle("Saltmarsh Life daily commission statement (invented)")
    shown = lambda c: f"({abs(c) / 100:,.2f})" if c < 0 else f"{c / 100:,.2f}"

    def line(y, cells, font="Times-Roman"):
        page.setFont(font, 10)
        for x, text in zip((40, 110, 200, 250, 390), cells):
            page.drawString(x, y, str(text))
        page.drawRightString(560, y, cells[5])

    page.setFont("Times-Bold", 15)
    page.drawString(40, 350, "Saltmarsh Life")
    page.setFont("Times-Roman", 10)
    page.drawString(40, 334, f"Daily commission statement, {day:%B} {day.day}, {day.year}")
    line(304, ["Policy", "Agent", "Date", "Description", "Insured born", "Amount"], "Times-Bold")
    page.line(40, 298, 560, 298)
    before = sum(row[3] for d in SALTMARSH if d < day.day for row in SALTMARSH[d])
    y = 282
    line(y, ["", "", "", "Balance forward", "", shown(before)], "Times-Italic")
    for policy, agent, paid, cents, what, born in SALTMARSH[day.day]:
        y -= 18
        line(y, [f"SM-{policy}", " ".join(AGENTS[agent]), f"{march(paid):%b} {paid}", what, born, shown(cents)])
    line(y - 18, ["", "", "", "Subtotal", "", shown(sum(r[3] for r in SALTMARSH[day.day]))], "Times-Italic")
    page.save()


def seed(name, header, rows):
    with open(SEEDS / f"{name}.csv", "w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows([header, *rows])


def main():
    SEEDS.mkdir(exist_ok=True)
    for day in DAYS:
        folder = FILES / day.isoformat()
        folder.mkdir(parents=True, exist_ok=True)
        for write in (northcove, tidewell, quillback, saltmarsh):
            write(folder, day)
    seed("agents", ["agent_id", "agent_name", "producer_name"], [(i, f"{a} {b}", f"{b}, {a}".upper()) for i, (a, b) in AGENTS.items()])
    sold = {prefix + row[0]: (prefix + row[0], carrier, row[1]) for carrier, (prefix, days) in CARRIERS.items() for rows in days.values() for row in rows}
    seed("policies", ["policy_id", "carrier", "agent_id"], sorted(sold.values()))
    seed("bank_deposits", ["carrier", "file_date", "amount"], [(c, march(d), dollars(sum(r[3] for r in rows))) for c, (_, days) in CARRIERS.items() for d, rows in days.items()])
    # Fixes are data. saved_on is the day someone made the fix, so an earlier run can't use it.
    start = "2026-03-01"
    seed("agent_codes", ["carrier", "agent_code", "agent_id", "saved_on"],
         [("quillback", "Q7203", LUIS, start), ("quillback", "Q7350", ANN, start), ("quillback", "Q7741", MAYA, "2026-03-13"), ("quillback", "Q7802", ANN, "2026-03-18")])
    seed("confirmed_amounts", ["carrier", "file_date", "row_number", "amount", "confirmed_by", "saved_on"],
         [("tidewell", "2026-03-13", 5, "300.00", "Tidewell commissions desk", "2026-03-13")])
    seed("commission_columns", ["carrier", "column_name", "first_file_date", "saved_on"],
         [("northcove", "COMM_AMT", start, start), ("northcove", "AGT_COMP_AMT", "2026-03-13", "2026-03-13")])


if __name__ == "__main__":
    main()
    print(f"Wrote {sum(1 for p in FILES.rglob('*') if p.is_file())} files to {FILES.relative_to(ROOT)} and the lookup tables to seeds/")
