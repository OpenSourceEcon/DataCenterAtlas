"""
Code for replicating analyses for New York (NY) in DataCenterAtlas.org

20/80 data center rule, case 3: New York does not tax personal property
(RPTL Sec. 300), so eff_rate_pers = 0 and
    avg_eff_prop_tax_rate = 0.2 * full value tax rate on real property.
See data/NY/README.md, including the known limitation that the OSC "County"
tab full value tax rate covers only the county government's levy outside New
York City.
"""
# %%
# Import packages
import numpy as np
import pandas as pd
import os
import sys
from pathlib import Path
import geopandas as gpd
import matplotlib.pyplot as plt

# %%
# Set up some directory paths
proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "NY")
images_dir = os.path.join(proj_dir, "images", "NY")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2025
STATE_FIPS = 36
N_COUNTIES = 62  # New York has 62 counties, including the 5 NYC boroughs
OUT_FILE = f"cnty_prop_tax_rates_ny_{DATA_YEAR}.csv"

# %%
# Import NY OSC tax tables spreadsheet as Pandas DataFrame
county_df = pd.read_excel(
    os.path.join(data_dir, "2025-local-governments.xlsx"), header=3,
    sheet_name="County", nrows=57, usecols="A:H",
    names=[
        "muni_code", "county_name", "cnty_levy", "cnty_dist_levy",
        "adj_cnty_levy", "tot_cnty_levy", "cnty_txbl_full_val",
        "full_val_tax_rate_mills"
    ],
    dtype={
        "muni_code": str, "county_name": str, "cnty_levy": np.float64,
        "cnty_dist_levy": np.float64, "adj_cnty_levy": np.float64,
        "tot_cnty_levy": np.float64, "cnty_txbl_full_val": np.float64,
        "full_val_tax_rate_mills": np.float64
    }
)

# For each element of the "county_name" column, remove the leading
# "County of " string
county_df["county_name"] = county_df["county_name"].str.replace(
    "County of ", "", regex=True
)

# Add in the five borough counties of New York City (Bronx, Kings, New York,
# Queens, and Richmond) as the full value tax rate from the New York City row
# of the "City" tab of the spreadsheet.

county_df = pd.concat(
    [
        county_df, pd.DataFrame({
            "muni_code": [
                "360050000000", "360470000000", "360610000000", "360810000000",
                "360850000000"
            ],
            "county_name": [
                "Bronx", "Kings", "New York", "Queens", "Richmond"
            ],
            "cnty_levy": [np.nan] * 5,
            "cnty_dist_levy": [np.nan] * 5,
            "adj_cnty_levy": [np.nan] * 5,
            "tot_cnty_levy": [35_311_506_311] * 5,
            "cnty_txbl_full_val": [1_372_240_521_541] * 5,
            "full_val_tax_rate_mills": [25.7327383623287] * 5
        })
    ], ignore_index=True
)

# Full value tax rate per dollar of full (market) value. This was
# avg_eff_prop_tax_rate before the 20/80 rule.
county_df["full_val_tax_rate"] = county_df["full_val_tax_rate_mills"] / 1_000

# 20/80 rule, case 3: real property is taxed at the full value tax rate per
# dollar of full value (assessment ratio 1 on a full-value basis); personal
# property is not taxed in New York, so its assessment ratio is 0.
county_df = add_20_80_rates(
    county_df,
    assess_ratio_real=1.0, tax_rate_real="full_val_tax_rate",
    assess_ratio_pers=0.0, tax_rate_pers="full_val_tax_rate",
)

# Attach Census county populations (pop_county), order the columns, and add
# the population-weighted "Statewide" row.
county_df = add_pop_and_statewide(county_df, STATE_FIPS, DATA_YEAR)
county_df = order_columns(
    county_df,
    inputs=[
        "muni_code", "cnty_levy", "cnty_dist_levy", "adj_cnty_levy",
        "tot_cnty_levy", "cnty_txbl_full_val", "full_val_tax_rate_mills",
        "full_val_tax_rate",
    ],
)

print("DETAILS FOR county_df")
print(county_df.dtypes)
print(county_df.keys())
print(county_df.head(20))
print(county_df.tail(20))
print(county_df.describe())

# Validation checks
validate_cnty_df(county_df, N_COUNTIES)

# Save this DataFrame as a csv file cnty_prop_tax_rates_ny_2025.csv in the
# data/NY directory
county_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/NY/{OUT_FILE}")
