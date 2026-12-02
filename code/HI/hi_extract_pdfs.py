"""
Extract the Hawaii FY 2026-27 "Statewide Reports" PDFs saved unmodified in
data/HI/ (Real Property Assessment Division, City & County of Honolulu,
https://realproperty.honolulu.gov/statewide-reports/2026-27/, accessed Dec. 1,
2026) to the CSV files of the same names in data/HI/, which
code/HI/hi_analyses.py reads.

You only need to run this to reproduce the extracted CSV files. It requires
the `pdftotext` command line tool (Poppler), which is not needed to run
hi_analyses.py.

    uv run python code/HI/hi_extract_pdfs.py

The checks of the extracted tables against the printed totals are in
hi_analyses.py.
"""
import csv
import re
import subprocess
import tempfile
from pathlib import Path

proj_dir = Path(__file__).resolve().parent.parent.parent
out_dir = proj_dir / "data" / "HI"
txt_dir = Path(tempfile.mkdtemp())
for pdf in sorted(out_dir.glob("state-report-fy27*.pdf")):
    subprocess.run(["pdftotext", "-layout", str(pdf),
                    str(txt_dir / (pdf.stem + ".txt"))], check=True)

def num(tok):
    tok = tok.replace("$", "").replace(",", "").strip()
    return 0.0 if tok in ("-", "") else float(tok)

# 1. Tax rates
rows, county = [], None
for line in (txt_dir / "state-report-fy27-final_tax-rates.txt").read_text().splitlines():
    m = re.match(r"^ ?(HONOLULU|MAUI|KAUAI|HAWAII)?\s+(\S.*?)\s{2,}(?:\$\s+)?([\d.]+|-)\s*$", line)
    if not m or "Tax Rate" in line or "Net Taxable" in line:
        continue
    if m.group(1):
        county = m.group(1).title()
    rows.append([county, m.group(2).strip(), "" if m.group(3) == "-" else m.group(3)])
with open(out_dir / "state-report-fy27-final_tax-rates.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["county", "land_use_class", "tax_rate_per_1000_net_taxable"])
    w.writerows(rows)
print(len(rows), "rate rows")

# 2. Valuation reports (thousands of dollars)
cols = ["gross_val", "exemptions", "net_val", "half_appeal_val", "n_appeals",
        "val_for_tax_rate", "tax_rate_per_1000", "amount_raised"]
def parse_val(name, county):
    out, cls, tier = [], None, 0
    for line in (txt_dir / name).read_text().splitlines():
        if not line.strip() or "$" not in line or "Land Use Class" in line:
            continue
        label = line.split("$")[0].strip()
        toks = [t for t in re.split(r"\s{2,}", line.split("$", 1)[1].replace("$", " ").strip()) if t]
        if len(toks) in (7, 8):  # class row or TOTAL
            cls, tier = label, 0
            vals = [num(t) for t in toks]
            if len(vals) == 7:
                vals.insert(6, "")
            out.append([county, label, ""] + vals)
        elif len(toks) == 3:  # tier row: valuation for rate, rate, amount
            tier += 1
            out.append([county, cls, f"Tier {tier}", "", "", "", "", "",
                        num(toks[0]), num(toks[1]), num(toks[2])])
        else:
            raise ValueError(f"{name}: unparsed line {line!r}")
    return out

for name, county in [("state-report-fy27-state.txt", "Statewide"),
                     ("state-report-fy27-final_honolulu.txt", "Honolulu"),
                     ("state-report-fy27_final_maui.txt", "Maui"),
                     ("state-report-fy27-final_hawaii.txt", "Hawaii"),
                     ("state-report-fy27-final_kauai.txt", "Kauai")]:
    rows = parse_val(name, county)
    with open(out_dir / name.replace(".txt", ".csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["county", "land_use_class", "tier"] + cols)
        for r in rows:
            w.writerow([x if isinstance(x, str) else (int(x) if float(x).is_integer() and not (r[2] and False) else x) for x in r])
    print(name, len(rows), "rows")
