"""
Code for replicating analyses for Oregon (OR) in DataCenterAtlas.org

Calculates average effective property tax rates by county for 2025 (FY
2024-25) from Oregon Department of Revenue, "FY 2024-25 Property Tax
Statistics Detail Tables" (Table 1.6),
https://www.oregon.gov/dor/programs/gov-research/Documents/FY%202024-25%20Property%20Tax%20Statistics%20Detail%20Tables.xlsx.
Method: Tier A, the published "Average Tax Rate ($ per 1000) M5V Base",
combined with the 20/80 data center rule (case 1: business personal property
is taxed at 100% of real market value at the same rates as real property).
See data/OR/README.md.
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
data_dir = os.path.join(proj_dir, "data", "OR")
images_dir = os.path.join(proj_dir, "images", "OR")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2025
STATE_FIPS = 41
N_COUNTIES = 36  # Oregon has 36 counties
OUT_FILE = f"cnty_prop_tax_rates_or_{DATA_YEAR}.csv"

# %%
# Read the Average Tax Rate ($ per 1000) M5V Base (column L) of Table 1.6
cnty_tax_df = pd.read_excel(
    os.path.join(
        data_dir, "FY 2024-25 Property Tax Statistics Detail Tables.xlsx"
    ),
    names=["county_name", "avg_m5v_prop_tax_millrate"],
    sheet_name="1.6",
    header=1,
    usecols="A,L",
    nrows=N_COUNTIES,  # Remove statewide average row from the end
    dtype={"county_name": str, "avg_m5v_prop_tax_millrate": np.float64}
)
cnty_tax_df["county_name"] = cnty_tax_df["county_name"].str.strip()

print("DETAILS FOR cnty_tax_df")
print(cnty_tax_df.dtypes)
print(cnty_tax_df.keys())
print(cnty_tax_df.head(10))
print(cnty_tax_df.tail(10))
print(cnty_tax_df.describe())

# %%
# 20/80 data center rule (code/all/cnty_tools.py). The M5V-base rate is tax
# per dollar of Measure 5 value, which is close to real market value. Real
# and personal property are both assessed against real market value and taxed
# by the same levies, so the rate applies to both classes with an assessment
# ratio of 1 (case 1).
cnty_tax_df["avg_m5v_prop_tax_rate"] = (
    cnty_tax_df["avg_m5v_prop_tax_millrate"] / 1000
)
cnty_tax_df = add_20_80_rates(
    cnty_tax_df,
    assess_ratio_real=1.0, tax_rate_real="avg_m5v_prop_tax_rate",
    assess_ratio_pers=1.0, tax_rate_pers="avg_m5v_prop_tax_rate",
)

# %%
# Attach Census county populations (pop_county), put the columns in the
# standard order, and append the population-weighted "Statewide" row.
cnty_tax_df = add_pop_and_statewide(cnty_tax_df, STATE_FIPS, DATA_YEAR)
cnty_tax_df = order_columns(
    cnty_tax_df, inputs=["avg_m5v_prop_tax_millrate"]
)

# %%
# Validation checks, then save the DataFrame as cnty_prop_tax_rates_or_2025.csv
# in the data/OR directory
validate_cnty_df(cnty_tax_df, N_COUNTIES)
cnty_tax_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/OR/{OUT_FILE}")

# %%
