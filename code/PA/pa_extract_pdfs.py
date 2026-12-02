"""
Extract the 2025 common level ratios (CLR) by county from the Pennsylvania
State Tax Equalization Board (STEB) PDF for DataCenterAtlas.org

Source: STEB, "2025 Common Level Ratios - Certified" (ratios to be used from
July 1, 2026, to June 30, 2027), certified May 20, 2026, file
RATIO-2025-with-COD_PRD-5.20.2026.pdf from
https://dced.pa.gov/download/common-level-ratio-2025/, downloaded Dec. 2,
2026 and saved unmodified in data/PA/.

Page 2 of the PDF lists the 67 county CLRs in two columns. We run
`pdftotext -layout` on page 2, parse each "County  CLR" pair with a regex,
and write data/PA/RATIO-2025-with-COD_PRD-5.20.2026_clr.csv with columns
county_name, clr_pct, and the PDF's flags: pdr_lt_100 (the "*" mark,
counties with a predetermined ratio below 100) and use_100_2026 (the "^"
mark, counties that completed a reassessment effective Jan. 1, 2026 and use
100 for 2026). The PDF has no totals row, so the script asserts 67 unique
counties, every CLR between 1 and 100, and several values checked by hand
against the PDF.

Run from the repo root (requires the poppler `pdftotext` command):
    uv run python code/PA/pa_extract_pdfs.py
"""
# %%
import os
import re
import subprocess
from pathlib import Path
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "PA")
PDF = "RATIO-2025-with-COD_PRD-5.20.2026.pdf"
OUT = "RATIO-2025-with-COD_PRD-5.20.2026_clr.csv"
N_COUNTIES = 67

# %%
txt = subprocess.run(
    ["pdftotext", "-layout", "-f", "2", "-l", "2",
     os.path.join(data_dir, PDF), "-"],
    capture_output=True, text=True, check=True,
).stdout
# Keep the table lines between the column header and the footnotes
lines = txt.splitlines()
start = next(i for i, ln in enumerate(lines) if re.search(r"County\s+CLR", ln))
pat = re.compile(r"([*^]?)([A-Z][A-Za-z]+)\s+(\d{1,3}\.\d)\b")
rows = []
for ln in lines[start + 1:]:
    # Stop at the footer. (The "CLRs are to be used in Appeals ONLY" note
    # shares a line with Lawrence County, so it can't be the stop marker.)
    if "CLR FACTORS" in ln:
        break
    for flag, name, clr in pat.findall(ln):
        rows.append((name, float(clr), flag))
clr = pd.DataFrame(rows, columns=["county_name", "clr_pct", "flag"])
# Footnote block lists "^Clarion  Use 100 - Jan. 1, 2026" etc.; those lines
# don't match the pattern (no decimal CLR), so they're not in `rows`.
use100 = set(re.findall(r"\^([A-Z][a-z]+)\s+Use 100", txt))
clr["pdr_lt_100"] = clr["flag"] == "*"
clr["use_100_2026"] = clr["county_name"].isin(use100)
clr = clr.drop(columns="flag")
clr = clr.sort_values("county_name").reset_index(drop=True)

assert len(clr) == N_COUNTIES and clr["county_name"].is_unique, len(clr)
assert clr["clr_pct"].between(1, 100).all()
assert use100 == {"Clarion", "Lackawanna", "Perry", "Schuylkill", "Warren"}
checks = {"Adams": 67.5, "Allegheny": 49.3, "Bucks": 5.6, "Lackawanna": 5.1,
          "McKean": 48.1, "Philadelphia": 94.3, "York": 48.7,
          "Wyoming": 11.1, "Luzerne": 87.4}
for k, v in checks.items():
    assert clr.loc[clr["county_name"] == k, "clr_pct"].item() == v, k
print(clr.to_string())
clr.to_csv(os.path.join(data_dir, OUT), index=False)
print(f"Wrote data/PA/{OUT}")

# %%
