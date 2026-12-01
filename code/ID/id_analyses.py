"""
Code for replicating analyses for Idaho (ID) in DataCenterAtlas.org

Calculates average effective property tax rates by county for 2025 from Idaho
State Tax Commission, Chart VIII "2025 Average Property Tax Rates Based on
Levied Amounts" (EPB00129_12-04-2025.pdf, extracted to
EPB00129_12-04-2025.csv),
https://tax.idaho.gov/wp-content/uploads/reports/EPB00129/EPB00129_12-04-2025.pdf.
Method: Tier A, the published overall average rate, combined with the 20/80
data center rule (case 1: business personal property above the $250,000
exemption is taxed at market value at the same levy rates as real property).
See data/ID/README.md.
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
data_dir = os.path.join(proj_dir, "data", "ID")
images_dir = os.path.join(proj_dir, "images", "ID")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2025
STATE_FIPS = 16
N_COUNTIES = 44  # Idaho has 44 counties
OUT_FILE = f"cnty_prop_tax_rates_id_{DATA_YEAR}.csv"

# %%
# Extract the average urban, rural, and overall property tax rates (percent)
# by county from the /data/ID/EPB00129_12-04-2025.csv file
county_df = pd.read_csv(
    os.path.join(data_dir, "EPB00129_12-04-2025.csv"),
    header=0, names=[
        "county_name", "avg_urb_prop_tax_pct", "avg_rur_prop_tax_pct",
        "avg_all_prop_tax_pct"
    ],
    dtype={
        "county_name": str, "avg_urb_prop_tax_pct": np.float64,
        "avg_rur_prop_tax_pct": np.float64,
        "avg_all_prop_tax_pct": np.float64
    }
)
county_df["county_name"] = county_df["county_name"].str.strip()

print("DETAILS FOR county_df")
print(county_df.dtypes)
print(county_df.keys())
print(county_df.head(10))
print(county_df.tail(10))
print(county_df.describe())

# %%
# 20/80 data center rule (code/all/cnty_tools.py). Commercial real property
# and business personal property are both taxed at 100% of market value at
# the same levy rates, so the overall average rate applies to both classes
# with an assessment ratio of 1 (case 1).
county_df["avg_all_prop_tax_rate"] = county_df["avg_all_prop_tax_pct"] / 100
county_df = add_20_80_rates(
    county_df,
    assess_ratio_real=1.0, tax_rate_real="avg_all_prop_tax_rate",
    assess_ratio_pers=1.0, tax_rate_pers="avg_all_prop_tax_rate",
)

# %%
# Attach Census county populations (pop_county), put the columns in the
# standard order, and append the population-weighted "Statewide" row.
county_df = add_pop_and_statewide(county_df, STATE_FIPS, DATA_YEAR)
county_df = order_columns(
    county_df, inputs=["avg_urb_prop_tax_pct", "avg_rur_prop_tax_pct",
                       "avg_all_prop_tax_pct"]
)

# %%
# Validation checks, then save the DataFrame as cnty_prop_tax_rates_id_2025.csv
# in the data/ID directory
validate_cnty_df(county_df, N_COUNTIES)
county_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/ID/{OUT_FILE}")

# %%
