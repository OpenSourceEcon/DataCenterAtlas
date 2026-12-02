"""
Extract PDF tables for Illinois (IL) in DataCenterAtlas.org

Extracts Illinois Department of Revenue (IDOR), "PTAX Sales Ratio and
Equalization Table 3, 2024 Final Equalization Factors (Levels adjusted
through 2024 boards of review)" (y2024tbl3.pdf),
https://tax.illinois.gov/content/dam/soi/en/web/taxarchive/research/statistics/local-government/property-tax/property-tax-statistics/2024/y2024tbl3.pdf,
listed on https://tax.illinois.gov/research/taxstats/propertytaxstatistics.html
under "Sales Ratio and Equalization Table", accessed Dec. 2, 2026, saved
unmodified as data/IL/y2024tbl3.pdf.

Writes data/IL/y2024tbl3_final_equalization_factors.csv: one row per county
(102) with the 2021, 2022, and 2023 sales-ratio levels of assessment (%), the
3-year average (%), the final 2024 equalization factor (the "state
multiplier"), the equalized average level of assessment (%), and a flag for
the counties marked "*" (factor set to 1.0000 because the county's level is
within 1% of 33 1/3%, 35 ILCS 200/17-25).

Method: `pdftotext -layout` (poppler) plus a regular expression, one match per
county line. The PDF has no printed totals, so the script asserts 102 unique
counties, that the "*" counties have a factor of exactly 1.0000, and that the
equalized average equals the 3-year average x factor within rounding.

Run from the repo root: uv run python code/IL/il_extract_pdfs.py
"""
# %%
import os
import re
import subprocess
from pathlib import Path
import numpy as np
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "IL")
PDF_FILE = os.path.join(data_dir, "y2024tbl3.pdf")
OUT_FILE = os.path.join(data_dir, "y2024tbl3_final_equalization_factors.csv")
N_COUNTIES = 102

# %%
txt = subprocess.run(
    ["pdftotext", "-layout", PDF_FILE, "-"], check=True, capture_output=True,
    text=True,
).stdout
pct = r"([0-9]+\.[0-9]{2})%"
line_re = re.compile(
    r"^([A-Z][A-Za-z. ]+?)\s+" + r"\s+".join([pct] * 4)
    + r"\s+([0-9]+\.[0-9]{4})\s+" + pct + r"\s*(\*)?\s*$"
)
rows = []
for line in txt.splitlines():
    m = line_re.match(line.strip())
    if m:
        rows.append({
            "county_name": m.group(1).strip(),
            "loa_2021_pct": float(m.group(2)),
            "loa_2022_pct": float(m.group(3)),
            "loa_2023_pct": float(m.group(4)),
            "loa_3yr_avg_pct": float(m.group(5)),
            "equal_factor_2024": float(m.group(6)),
            "equalized_avg_loa_pct": float(m.group(7)),
            "within_1pct_flag": m.group(8) == "*",
        })
df = pd.DataFrame(rows)

# %%
# Checks
assert len(df) == N_COUNTIES, len(df)
assert df["county_name"].is_unique
assert (df.loc[df["within_1pct_flag"], "equal_factor_2024"] == 1.0).all()
# Equalized average = 3-year average x factor (printed values are rounded to
# 0.01 percentage point and 0.0001 of the factor).
implied = df["loa_3yr_avg_pct"] * df["equal_factor_2024"]
assert np.allclose(implied, df["equalized_avg_loa_pct"], atol=0.02), (
    df.loc[(implied - df["equalized_avg_loa_pct"]).abs() > 0.02]
)
# Counties that receive a factor other than 1 are brought to exactly 33.33%.
assert (
    df.loc[~df["within_1pct_flag"], "equalized_avg_loa_pct"] == 33.33
).all()
cook = df.loc[df["county_name"] == "Cook", "equal_factor_2024"].iloc[0]
assert cook == 3.0355, cook
print(df.describe())
print(df[df["equal_factor_2024"] != 1.0])

# %%
df.to_csv(OUT_FILE, index=False)
print(f"Wrote {OUT_FILE}")
