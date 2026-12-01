"""
Code for replicating analyses for North Carolina (NC) in DataCenterAtlas.org

Calculates average property tax rates by county for tax year 2025 (fiscal
year 2025-2026) from North Carolina Department of Revenue, "2025-2026 Tax
Rates and Effective Tax Rates",
https://www.ncdor.gov/2025-2026taxrateseffectivetaxratesxlsx/open

Method: Tier D. Equal-weighted average of the statutory combined (county +
municipal) rate across the municipalities and the "county only" row in each
county, then the 20/80 data center rule (case 1: real and business personal
property are both assessed at 100% of true value and taxed at the same
rates). See data/NC/README.md.

Outputs:
- data/NC/cnty_prop_tax_rates_nc_2025.csv: the standard DataCenterAtlas file
  (20/80 class columns, pop_county, and a population-weighted Statewide row).
- data/NC/avg_proptax_rate_by_cnty_nc_2025_2026.csv: the original county
  average file (cnty_name, rate_cnty_avg), kept unchanged.
"""
# %%
# Import packages
from pathlib import Path
import os
import sys
import json
import pickle
import time
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from bokeh.io import output_file
from bokeh.plotting import figure, show
from bokeh.palettes import Reds9
from bokeh.models import (
    GeoJSONDataSource, HoverTool, ColumnDataSource, Legend, LegendItem, Title
)

# %%
# Set up some directory paths
proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "NC")
rates_path = os.path.join(
    data_dir, "2025-2026_Tax_Rates_&_Effective_Tax_Rates.xlsx"
)
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

# NC rates for fiscal year 2025-2026 are levied on property listed and
# valued as of January 1, 2025 (G.S. 105-285), so the tax year is 2025.
DATA_YEAR = 2025
STATE_FIPS = 37
N_COUNTIES = 100  # North Carolina has 100 counties
OUT_FILE = f"cnty_prop_tax_rates_nc_{DATA_YEAR}.csv"
OLD_OUT_FILE = "avg_proptax_rate_by_cnty_nc_2025_2026.csv"

# %%
# [THE CODE ON THE NEXT 33 LINES AUGMENTS THE
# 2025-2026_Tax_Rates_&_Effective_Tax_Rates.xlsx FILE AND CREATES THE
# avg_proptax_rate_by_cnty_nc_2025_2026.csv file.]
# Load data/NC/2025-2026_Tax_Rates_&_Effective_Tax_Rates.xlsx as pandas
# DataFrame rates_nc_2025_2026_df and create a new variable (rate_cnty_avg)
# that is the average property tax rate by county (cnty_name) using groupby.
# The data start on row 2 (python index 1) and the variable names are in that
# row. The data end in row 812 (python index 811).
rates_nc_2025_2026_df = pd.read_excel(rates_path, skiprows=1, nrows=810)
# Rename the 11 columns
rates_nc_2025_2026_df.columns = [
    "cnty_name",
    "mncpl_name",
    "ratio_appr_cnty",
    "sales_asses_ratio_2025",
    "last_appr_year",
    "prop_tax_rate_cnty",
    "prop_tax_rate_mncpl",
    "prop_tax_rate_comb",
    "prop_tax_rate_eff_cnty",
    "prop_tax_rate_eff_mncpl",
    "prop_tax_rate_eff_comb",
]

# Make sure that columns prop_tax_rate_mncpl, prop_tax_rate_comb,
# prop_tax_rate_eff_mncpl, and prop_tax_rate_eff_comb are floats in which any
# value "none" is "np.nan"
for col in [
    "prop_tax_rate_mncpl",
    "prop_tax_rate_comb",
    "prop_tax_rate_eff_mncpl",
    "prop_tax_rate_eff_comb",
]:
    rates_nc_2025_2026_df[col] = pd.to_numeric(
        rates_nc_2025_2026_df[col], errors="coerce"
    )

# For municipalities (rows) for which the prop_tax_rate_mncpl variable is
# np.nan, set the prop_tax_rate_comb variable to be the same as the
# prop_tax_rate_cnty variable.
rates_nc_2025_2026_df.loc[
    rates_nc_2025_2026_df["prop_tax_rate_mncpl"].isna(), "prop_tax_rate_comb"
] = rates_nc_2025_2026_df.loc[
    rates_nc_2025_2026_df["prop_tax_rate_mncpl"].isna(), "prop_tax_rate_cnty"
]
# For municipalities (rows) for which the prop_tax_rate_eff_mncpl variable is
# np.nan, set the prop_tax_rate_eff_comb variable to be the same as the
# prop_tax_rate_eff_cnty variable.
rates_nc_2025_2026_df.loc[
    rates_nc_2025_2026_df["prop_tax_rate_eff_mncpl"].isna(),
    "prop_tax_rate_eff_comb"
] = rates_nc_2025_2026_df.loc[
    rates_nc_2025_2026_df["prop_tax_rate_eff_mncpl"].isna(),
    "prop_tax_rate_eff_cnty"
]

rates_nc_2025_2026_df["rate_cnty_avg"] = (
    rates_nc_2025_2026_df.groupby(
        "cnty_name"
    )["prop_tax_rate_comb"].transform("mean")
) / 100

# %%
# Create a DataFrame that is just the county varible (cnty_name) and the
# average property tax rate by county (rate_cnty_avg) that is just the one
# value for each county. Reset the index and print the DataFrame. Save the
# DataFrame as a csv file avg_proptax_rate_by_cnty_nc_2025_2026.csv in the
# data/NC directory
cnty_avg_df = rates_nc_2025_2026_df[
    ["cnty_name", "rate_cnty_avg"]
].drop_duplicates().reset_index(drop=True)
print(cnty_avg_df)
# Only rewrite the original file when a value actually changes, so that
# floating-point noise in the last digit (~1e-18) doesn't alter the file.
old_out_path = os.path.join(data_dir, OLD_OUT_FILE)
if os.path.exists(old_out_path):
    prev = pd.read_csv(old_out_path)
    same = (
        prev["cnty_name"].tolist() == cnty_avg_df["cnty_name"].tolist() and
        np.allclose(prev["rate_cnty_avg"], cnty_avg_df["rate_cnty_avg"],
                    rtol=0, atol=1e-12)
    )
else:
    same = False
if not same:
    cnty_avg_df.to_csv(old_out_path, index=False)
    print(f"Updated data/NC/{OLD_OUT_FILE}")
else:
    print(f"data/NC/{OLD_OUT_FILE} unchanged")

# %%
# Standard DataCenterAtlas file with the 20/80 data center rule (case 1):
# assessment ratio = 1 for real property and for business tangible personal
# property (G.S. 105-284 assesses all property at true value), and the same
# county average statutory combined rate applies to both.
cnty_df = (
    rates_nc_2025_2026_df.groupby("cnty_name", as_index=False)
    .agg(n_munis_averaged=("mncpl_name", "count"),
         rate_cnty_avg=("rate_cnty_avg", "first"))
    .rename(columns={"cnty_name": "county_name"})
)
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=1.0, tax_rate_real="rate_cnty_avg",
    assess_ratio_pers=1.0, tax_rate_pers="rate_cnty_avg",
)
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df,
                        inputs=["n_munis_averaged", "rate_cnty_avg"])

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)

# %%
# Save the standard file in the data/NC directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/NC/{OUT_FILE}")

# %%
