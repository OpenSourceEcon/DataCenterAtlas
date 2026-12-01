"""
Code for replicating analyses for Florida (FL) in DataCenterAtlas.org

Calculates average effective property tax rates by county for 2025 from
Florida Department of Revenue, "Millage and Taxes Levied Report"
(millage_taxes_levied.xlsx, "Millage Rates" sheet, data extract November
2025), https://floridarevenue.com/property/Documents/millage_taxes_levied.xlsx.

Method: Tier C. Total millage rate by county (county-wide levies plus
less-than-county-wide levies, the latter converted to a county-wide rate by
dividing taxes levied by county taxable value) / 1,000. Florida assesses real
and tangible personal property at 100% of just (market) value and applies
the same millage to both, so under the 20/80 data center rule (case 1) the
real and personal effective rates are equal. See data/FL/README.md.
"""
# %%
# Import packages
import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd

# %%
# Set up some directory paths
proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "FL")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2025
STATE_FIPS = 12
N_COUNTIES = 67  # Florida has 67 counties
OUT_FILE = f"cnty_prop_tax_rates_fl_{DATA_YEAR}.csv"
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# %%
# Read the "Millage Rates" sheet. Row 2 holds the year (2025), row 4 the
# column names, and rows 5-71 the 67 counties. Rows 73-75 are footnotes,
# so nrows=67 stops after Washington County. Blank cells are zero millage.
src_df = pd.read_excel(
    os.path.join(data_dir, "millage_taxes_levied.xlsx"),
    sheet_name="Millage Rates",
    header=None,
    skiprows=4,
    nrows=N_COUNTIES,
    usecols="A,H,N,O",
    names=["county_name", "cnty_wide_millage", "less_cnty_wide_millage",
           "tot_millage"],
)
year_cell = pd.read_excel(
    os.path.join(data_dir, "millage_taxes_levied.xlsx"),
    sheet_name="Millage Rates", header=None, nrows=2, usecols="A",
).iloc[1, 0]
assert int(year_cell) == DATA_YEAR, f"Sheet year {year_cell} != {DATA_YEAR}"
for c in ["cnty_wide_millage", "less_cnty_wide_millage", "tot_millage"]:
    src_df[c] = src_df[c].fillna(0.0).astype(np.float64)
src_df["county_name"] = src_df["county_name"].str.strip()
# DOR appends footnote digits to two names ("Orange1", "Osceola1"; the
# footnotes are not printed in the workbook), so strip trailing digits.
src_df["county_name"] = src_df["county_name"].str.replace(
    r"\d+$", "", regex=True
)
# DOR uses "Dade" and spells out "Saint"; the Census names are "Miami-Dade",
# "St. Johns", and "St. Lucie".
src_df["county_name"] = src_df["county_name"].replace(
    {"Dade": "Miami-Dade", "Saint Johns": "St. Johns",
     "Saint Lucie": "St. Lucie"}
)
# The total is the county-wide subtotal plus the aggregate subtotal
assert np.allclose(
    src_df["cnty_wide_millage"] + src_df["less_cnty_wide_millage"],
    src_df["tot_millage"], atol=1e-3
)

print("DETAILS FOR src_df")
print(src_df.dtypes)
print(src_df.keys())
print(src_df.head(10))
print(src_df.tail(10))
print(src_df.describe())

# %%
# 20/80 rule, case 1: Florida assesses real and tangible personal property at
# 100% of just value (Fla. Const. art. VII, s. 4) and levies the same millage
# on both, so the assessment ratio is 1 and the tax rate is total millage /
# 1,000 for both classes. The $25,000 TPP exemption per return
# (s. 196.183, F.S.) is negligible for a data center and is ignored.
cnty_df = src_df.copy()
cnty_df["tot_tax_rate"] = cnty_df["tot_millage"] / 1_000
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=1.0, tax_rate_real="tot_tax_rate",
    assess_ratio_pers=1.0, tax_rate_pers="tot_tax_rate",
)

# %%
# Attach Census county populations (pop_county), put the columns in the
# standard order, and append the population-weighted "Statewide" row.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=["cnty_wide_millage", "less_cnty_wide_millage", "tot_millage"],
)

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
print(
    "Median county data center rate: "
    f"{cnty_df['avg_eff_prop_tax_rate'].iloc[:-1].median():.4%}"
)

# %%
# Save this DataFrame as a csv file in the data/FL directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/FL/{OUT_FILE}")

# %%
