"""
Extract the county tables that code/NE/ne_analyses.py uses from Nebraska
Department of Revenue (DOR), Property Assessment Division, "2025 Annual
Report" table PDFs saved unmodified in data/NE/, and write them as CSV files
in data/NE/.

You only need to run this if you want to reproduce the extracted CSV files.
It requires the `pdftotext` command line tool (Poppler), which is not a Python
package; it is not needed to run ne_analyses.py.

    uv run python code/NE/ne_extract_pdfs.py

The DOR also posts these tables as legacy .xls workbooks, but the project has
no .xls reader (xlrd is not installed), so we parse the PDF versions. Table 19
(the main source) is an .xlsx workbook that ne_analyses.py reads directly.

Sources (2025 Annual Report, tax year 2025; landing page
https://revenue.nebraska.gov/PAD/2025-annual-report-property-assessment-division,
accessed Dec. 2, 2026), base URL
https://revenue.nebraska.gov/sites/default/files/doc/pad/research/annual-reports/2025/
- "annrpt2025 table 7.pdf": Table 7, "2025 Taxable Value, Property Taxes
  Levied, and Average Property Tax Rate by County"
  -> annrpt2025_table7.csv
- "annrpt2025 table 27A.pdf": Table 27A, "2025 Property Tax Credit" (Real
  Property Tax Credit, locally and centrally assessed, and unused credit)
  -> annrpt2025_table27A.csv
- "annrpt2025 table 27B.pdf": Table 27B, "School District Property Tax Relief
  Credit" (tax year 2025; credit and unused credit)
  -> annrpt2025_table27B.csv

Each table prints the 93 counties in two side-by-side columns (counties 1-47
on the left, 48-93 on the right) and a STATE TOTALS row. Checks (asserted
below): exactly 93 counties numbered 1-93, and every money column sums to
the printed STATE TOTALS (to the cent for Table 7; within $5 of rounding for
Tables 27A and 27B, which print whole dollars), and in Table 7 taxes / value reproduces the printed average
rate to 4 decimals.
"""
import os
import re
import subprocess
from pathlib import Path
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "NE")
N_COUNTIES = 93

NAME = r"(\d{1,2}) ([A-Z][A-Z ]*?[A-Z])"
MONEY = r"\$?\s*([\d,]+(?:\.\d{2})?)"


def pdf_text(fname):
    return subprocess.run(
        ["pdftotext", "-layout", os.path.join(data_dir, fname), "-"],
        capture_output=True, text=True, check=True,
    ).stdout


def num(s):
    return float(s.replace(",", ""))


def parse_two_col(text, row_pat, n_vals):
    """Return county rows [co_num, name, v1, ...] and the STATE TOTALS
    values from a two-column county table."""
    row_re = re.compile(row_pat)
    tot_re = re.compile(
        r"STATE TOTALS\s+" + r"\s+".join([MONEY] * n_vals)
    )
    rows, total = [], None
    for line in text.splitlines():
        for m in row_re.finditer(line):
            g = m.groups()
            rows.append([int(g[0]), g[1].strip()] + [num(v) for v in g[2:]])
        t = tot_re.search(line)
        if t:
            total = [num(v) for v in t.groups()]
    assert total is not None, "No STATE TOTALS row"
    rows.sort(key=lambda r: r[0])
    assert [r[0] for r in rows] == list(range(1, N_COUNTIES + 1)), (
        [r[0] for r in rows]
    )
    return rows, total


# %%
# Table 7: taxable value, property taxes levied, average tax rate (percent)
txt = pdf_text("annrpt2025 table 7.pdf")
pat = (NAME + r"\s+([\d,]+)\s+\$?\s*([\d,]+\.\d{2})\s+(\d\.\d{4})%")
rows = []
for line in txt.splitlines():
    for m in re.finditer(pat, line):
        g = m.groups()
        rows.append([int(g[0]), g[1].strip(), num(g[2]), num(g[3]),
                     float(g[4])])
rows.sort(key=lambda r: r[0])
assert [r[0] for r in rows] == list(range(1, N_COUNTIES + 1))
tot = re.search(
    r"STATE TOTALS\s+([\d,]+)\s+\$\s*([\d,]+\.\d{2})\s+(\d\.\d{4})%", txt
)
assert tot is not None
t7 = pd.DataFrame(rows, columns=["co_num", "county_name_dor", "total_value",
                                 "taxes_levied", "avg_tax_rate_pct"])
assert t7["total_value"].sum() == num(tot.group(1))
assert round(t7["taxes_levied"].sum(), 2) == num(tot.group(2))
assert (
    (100 * t7["taxes_levied"] / t7["total_value"]).round(4)
    - t7["avg_tax_rate_pct"]
).abs().max() < 1.5e-4
out = os.path.join(data_dir, "annrpt2025_table7.csv")
t7.to_csv(out, index=False)
print(f"Wrote {out}: {len(t7)} rows; sums match printed STATE TOTALS")

# %%
# Tables 27A and 27B: real property tax credit and unused credit (dollars)
for tab, fname, cols in [
    ("27A", "annrpt2025 table 27A.pdf", ["ptc_credit", "ptc_unused"]),
    ("27B", "annrpt2025 table 27B.pdf", ["sdptrc_credit", "sdptrc_unused"]),
]:
    txt = pdf_text(fname)
    pat = NAME + r"\s+\$?\s*([\d,]+)\s+\$?\s*([\d,]+)(?=\s|$)"
    rows, total = parse_two_col(txt, pat, 2)
    df = pd.DataFrame(rows, columns=["co_num", "county_name_dor"] + cols)
    for c, t in zip(cols, total):
        # The PDF prints whole dollars, so rounding can leave the sum a
        # few dollars off the printed total.
        assert abs(df[c].sum() - t) <= 5, f"Table {tab} {c}: {df[c].sum()} != {t}"
    out = os.path.join(data_dir, f"annrpt2025_table{tab}.csv")
    df.to_csv(out, index=False)
    print(f"Wrote {out}: {len(df)} rows; sums match printed STATE TOTALS")

# %%
