"""
Code for replicating analyses for Maine (ME) in DataCenterAtlas.org

Calculates average effective property tax rates by county for 2024 from
Maine Revenue Services, "2024 FULL VALUE TAX RATES HISTORY with percentage
increases.xls" (full value tax rates by county, 2013-2024),
https://www.maine.gov/revenue/sites/maine.gov.revenue/files/inline-files/2024%20FULL%20VALUE%20TAX%20RATES%20HISTORY%20with%20percentage%20increases.xls

The project has no .xls reader (xlrd is not a dependency), so this script
reads data/ME/ME_FullValuePropTaxRates_cnty_2024.csv, which holds the 2024
county full value mill rates transcribed from that .xls file.

Method: Tier A. The full value tax rate (municipal commitment / state
valuation, an equalized rate on 100% market value) in mills / 1,000. Under the
20/80 data center rule this is case 1: LD 713 (P.L. 2025, ch. 768) removes data
centers that begin operations on or after Aug. 1, 2026 from the Business
Equipment Tax Exemption (BETE), so a new data center's equipment is taxed at
the same full value rate as its real property. See data/ME/README.md.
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
data_dir = os.path.join(proj_dir, "data", "ME")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2024
STATE_FIPS = 23
N_COUNTIES = 16  # Maine has 16 counties
OUT_FILE = f"cnty_prop_tax_rates_me_{DATA_YEAR}.csv"
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# %%
# Read the extracted CSV. Row 1 is a title, row 2 is blank, row 3 holds the
# column names, and rows 4-19 are the 16 counties. The rows after that are
# blank or a source note, so nrows=16 stops after York County.
src_df = pd.read_csv(
    os.path.join(data_dir, "ME_FullValuePropTaxRates_cnty_2024.csv"),
    encoding="utf-8-sig",
    skiprows=2,
    header=0,
    nrows=N_COUNTIES,
    usecols=["county", "mill_rate_2024"],
    dtype={"county": str, "mill_rate_2024": np.float64},
).rename(columns={"county": "county_name",
                  "mill_rate_2024": "full_val_mill_rate"})
src_df["county_name"] = src_df["county_name"].str.strip()

print("DETAILS FOR src_df")
print(src_df.dtypes)
print(src_df.keys())
print(src_df.head(10))
print(src_df.tail(10))
print(src_df.describe())

# %%
# 20/80 rule, case 1: the full value rate is tax per dollar of equalized
# (100%) market value, so the assessment ratio is 1 for both classes, and a
# new data center's business equipment is not exempt under BETE after LD 713.
cnty_df = src_df.copy()
cnty_df["full_val_tax_rate"] = cnty_df["full_val_mill_rate"] / 1_000
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=1.0, tax_rate_real="full_val_tax_rate",
    assess_ratio_pers=1.0, tax_rate_pers="full_val_tax_rate",
)

# %%
# Attach Census county populations (pop_county), put the columns in the
# standard order, and append the population-weighted "Statewide" row.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df, inputs=["full_val_mill_rate"])

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
print(
    "Median county data center rate: "
    f"{cnty_df['avg_eff_prop_tax_rate'].iloc[:-1].median():.4%}"
)

# %%
# Save this DataFrame as a csv file in the data/ME directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/ME/{OUT_FILE}")

# %%
