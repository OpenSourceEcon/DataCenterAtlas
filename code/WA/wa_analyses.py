"""
Code for replicating analyses for Washington (WA) in DataCenterAtlas.org

Calculates average effective property tax rates by county for 2025 (taxes due
in 2025) from Washington Department of Revenue, "Property Tax Statistics
2025", Table 27 (Table_27_2025.xlsx, sheet "Effective Rates", column P),
https://dor.wa.gov/sites/default/files/2025-10/Table_27_2025.xlsx.
Method: Tier A, the published effective rate (levy / value), combined with the
20/80 data center rule (case 1: personal property is taxed at the same levy
rates as real property). See data/WA/README.md.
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
data_dir = os.path.join(proj_dir, "data", "WA")
images_dir = os.path.join(proj_dir, "images", "WA")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2025
STATE_FIPS = 53
N_COUNTIES = 39  # Washington has 39 counties
OUT_FILE = f"cnty_prop_tax_rates_wa_{DATA_YEAR}.csv"

# %%
# Read the effective rate (percent, column P) from Table 27
cnty_tax_df = pd.read_excel(
    os.path.join(data_dir, "Table_27_2025.xlsx"),
    names=["county_name", "eff_rate_tab27_pct"],
    sheet_name="Effective Rates",
    header=1,
    usecols="A,P",
    nrows=N_COUNTIES,  # Remove statewide average row from the end
    dtype={"county_name": str, "eff_rate_tab27_pct": np.float64}
)
cnty_tax_df["county_name"] = cnty_tax_df["county_name"].str.strip()

print("DETAILS FOR cnty_tax_df")
print(cnty_tax_df.dtypes)
print(cnty_tax_df.keys())
print(cnty_tax_df.head(10))
print(cnty_tax_df.tail(10))
print(cnty_tax_df.describe())

# %%
# 20/80 data center rule (code/all/cnty_tools.py). Washington taxes real and
# personal property at the same levy rates on the same (true and fair value)
# basis, so the published effective rate applies to both classes with an
# assessment ratio of 1 (case 1).
cnty_tax_df["eff_rate_tab27"] = cnty_tax_df["eff_rate_tab27_pct"] / 100
cnty_tax_df = add_20_80_rates(
    cnty_tax_df,
    assess_ratio_real=1.0, tax_rate_real="eff_rate_tab27",
    assess_ratio_pers=1.0, tax_rate_pers="eff_rate_tab27",
)

# %%
# Attach Census county populations (pop_county), put the columns in the
# standard order, and append the population-weighted "Statewide" row.
cnty_tax_df = add_pop_and_statewide(cnty_tax_df, STATE_FIPS, DATA_YEAR)
cnty_tax_df = order_columns(cnty_tax_df, inputs=["eff_rate_tab27_pct"])

# %%
# Validation checks, then save the DataFrame as cnty_prop_tax_rates_wa_2025.csv
# in the data/WA directory
validate_cnty_df(cnty_tax_df, N_COUNTIES)
cnty_tax_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/WA/{OUT_FILE}")

# %%
