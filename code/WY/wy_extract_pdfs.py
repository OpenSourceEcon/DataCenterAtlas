"""
Extract the tables that code/WY/wy_analyses.py uses from the Wyoming
Department of Revenue annual report saved unmodified in data/WY/, and write
them as CSV files in data/WY/.

You only need to run this if you want to reproduce the extracted CSV files.
It requires the `pdftotext` command line tool (Poppler), which is not a Python
package; it is not needed to run wy_analyses.py.

    uv run python code/WY/wy_extract_pdfs.py

Source:
Wyoming Department of Revenue, "2026 DoR Annual Report" (fiscal year July 1,
2025 - June 30, 2026; file "2026 DOR Annual Report 9_29_2026.pdf", 110
pages), linked from https://revenue.wyo.gov/annual-reports to
https://drive.google.com/file/d/16k2mqwVfabA8AleQYQkHvgGmM2HAivaY/view,
accessed Dec. 2, 2026, saved as
data/WY/2026 DOR Annual Report 9_29_2026.pdf. Property Tax Division tables
for tax year 2026 (January 1, 2026 assessment date; mill levies set in August
2026):
- printed page 10, "Locally Assessed Valuations for the Year 2026"
  (commercial and residential land, improvements, and personal property)
  -> 2026_DOR_Annual_Report_local_comm_res_val.csv
- printed page 19, "Comparison of State and Local Assessed Valuation for the
  Years 2026 and 2025" (state assessed, locally assessed, and total assessed
  value, 2026 and 2025)
  -> 2026_DOR_Annual_Report_assessed_val.csv
- printed page 28, "Grand Total All Taxes Levied" (county levy mills and
  amount, municipal levies, special district taxes, education (K-12 plus
  community college) taxes, grand total taxes levied, and the DOR's
  "Average Mill Levy")
  -> 2026_DOR_Annual_Report_taxes_levied.csv

Checks (asserted below): exactly 23 counties in every table, in the same
alphabetical order; every money column sums exactly to the printed Totals row;
on page 19, state + local = total in every county and year; on page 28, county
+ municipal + special district + education = grand total in every county.
"""
import os
import re
import subprocess
from pathlib import Path
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "WY")
REPORT = os.path.join(data_dir, "2026 DOR Annual Report 9_29_2026.pdf")
OUT_PREFIX = "2026_DOR_Annual_Report"
N_COUNTIES = 23
COUNTIES = [
    "Albany", "Big Horn", "Campbell", "Carbon", "Converse", "Crook",
    "Fremont", "Goshen", "Hot Springs", "Johnson", "Laramie", "Lincoln",
    "Natrona", "Niobrara", "Park", "Platte", "Sheridan", "Sublette",
    "Sweetwater", "Teton", "Uinta", "Washakie", "Weston",
]
NAME = r"^\s*([A-Z][a-z]+(?: [A-Z][a-z]+)?)"
INT = r"(-?[\d,]+)"
DEC = r"(\d+\.\d{3})"


def pdf_pages(path):
    txt = subprocess.run(
        ["pdftotext", "-layout", path, "-"], capture_output=True, text=True,
        check=True,
    ).stdout
    return txt.split("\f")


def to_int(s):
    return int(s.replace(",", ""))


def find_page(pages, header):
    """Return the one page whose text has `header` at the start of a line
    (the table of contents lists headers with page numbers, not at the start
    of a line with the same capitalization)."""
    hits = [p for p in pages
            if any(ln.strip().startswith(header) for ln in p.splitlines())]
    assert len(hits) == 1, f"{header}: expected 1 page, found {len(hits)}"
    return hits[0]


def parse_rows(page, row_re, n_vals, convert):
    """Parse county rows and the Totals row of one table page."""
    rows, total = [], None
    for line in page.splitlines():
        m = row_re.match(line)
        if not m:
            continue
        name = m.group(1).strip()
        vals = [convert[i](g) for i, g in enumerate(m.groups()[1:])]
        assert len(vals) == n_vals
        if name == "Totals":
            total = vals
        else:
            rows.append([name] + vals)
    assert total is not None, "No Totals row"
    assert [r[0] for r in rows] == COUNTIES, [r[0] for r in rows]
    return rows, total


def check_sums(df, cols, total, label):
    for c, t in zip(cols, total):
        if t is None:
            continue
        s = df[c].sum()
        assert s == t, f"{label} {c}: sum {s} != printed total {t}"


# %%
pages = pdf_pages(REPORT)

# Page 10: Locally Assessed Valuations (commercial and residential classes).
# The same header is on several pages; pick the one with the commercial
# columns.
hits = [p for p in pages
        if "Locally Assessed Valuations for the Year 2026" in p
        and "Residential Land" in p and "Total Agricultural" not in p]
assert len(hits) == 1, len(hits)
cols = ["comm_land_av", "comm_impr_av", "comm_pers_av", "comm_total_av",
        "res_land_av", "res_impr_av", "res_pers_av", "res_total_av"]
row_re = re.compile(NAME + r"\s+" + r"\s+".join([INT] * 8) + r"\s*$")
rows, total = parse_rows(hits[0], row_re, 8, [to_int] * 8)
loc_df = pd.DataFrame(rows, columns=["county_name"] + cols)
check_sums(loc_df, cols, total, "Locally assessed")
assert (loc_df[cols[:3]].sum(axis=1) == loc_df["comm_total_av"]).all()
assert (loc_df[cols[4:7]].sum(axis=1) == loc_df["res_total_av"]).all()
out = os.path.join(data_dir, f"{OUT_PREFIX}_local_comm_res_val.csv")
loc_df.to_csv(out, index=False)
print(f"Wrote {out}: {len(loc_df)} rows; sums match printed Totals")

# %%
# Page 19: Comparison of State and Local Assessed Valuation, 2026 and 2025
page = find_page(
    pages, "Comparison of State and Local Assessed Valuation for the Years"
)
cols = ["state_av_2026", "state_av_2025", "state_av_chg",
        "local_av_2026", "local_av_2025", "local_av_chg",
        "total_av_2026", "total_av_2025", "total_av_chg"]
row_re = re.compile(NAME + r"\s+" + r"\s+".join([INT] * 9) + r"\s*$")
rows, total = parse_rows(page, row_re, 9, [to_int] * 9)
av_df = pd.DataFrame(rows, columns=["county_name"] + cols)
check_sums(av_df, cols, total, "Assessed valuation")
for yr in ["2026", "2025"]:
    assert (av_df[f"state_av_{yr}"] + av_df[f"local_av_{yr}"]
            == av_df[f"total_av_{yr}"]).all(), yr
for lv in ["state", "local", "total"]:
    assert (av_df[f"{lv}_av_2026"] - av_df[f"{lv}_av_2025"]
            == av_df[f"{lv}_av_chg"]).all(), lv
out = os.path.join(data_dir, f"{OUT_PREFIX}_assessed_val.csv")
av_df.to_csv(out, index=False)
print(f"Wrote {out}: {len(av_df)} rows; sums match printed Totals")

# %%
# Page 28: Grand Total All Taxes Levied. Columns: county levy mills, county
# levy amount, municipal levies, special district taxes, education, state
# general fund ("None" in every county: Wyoming has had no state general
# fund property tax levy since 1970), grand total taxes levied, and the DOR's
# average mill levy. The Totals row has no county mills.
page = find_page(pages, "Grand Total All Taxes Levied")
cols = ["county_levy_mills", "county_levy", "muni_levy", "spec_dist_levy",
        "educ_levy", "tot_levy", "dor_avg_mill_levy"]
row_re = re.compile(
    NAME + r"\s+" + DEC + r"\s+" + r"\s+".join([INT] * 4) + r"\s+None\s+"
    + INT + r"\s+" + DEC + r"\s*$"
)
tot_re = re.compile(
    r"^\s*(Totals)\s+" + r"\s+".join([INT] * 5) + r"\s+" + DEC + r"\s*$"
)
rows, total = [], None
for line in page.splitlines():
    m = row_re.match(line)
    if m:
        g = m.groups()
        rows.append([g[0].strip(), float(g[1])] + [to_int(x) for x in g[2:7]]
                    + [float(g[7])])
        continue
    m = tot_re.match(line)
    if m:
        g = m.groups()
        total = [None] + [to_int(x) for x in g[1:6]] + [None]
        printed_statewide_avg = float(g[6])
assert total is not None, "No Totals row"
assert [r[0] for r in rows] == COUNTIES, [r[0] for r in rows]
tax_df = pd.DataFrame(rows, columns=["county_name"] + cols)
check_sums(tax_df, cols, total, "Taxes levied")
parts = ["county_levy", "muni_levy", "spec_dist_levy", "educ_levy"]
assert (tax_df[parts].sum(axis=1) == tax_df["tot_levy"]).all()
assert printed_statewide_avg == 69.026, printed_statewide_avg
out = os.path.join(data_dir, f"{OUT_PREFIX}_taxes_levied.csv")
tax_df.to_csv(out, index=False)
print(f"Wrote {out}: {len(tax_df)} rows; sums match printed Totals")
