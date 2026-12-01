"""
Code for replicating analyses for Utah (UT) in DataCenterAtlas.org

Calculates average property tax rates by county for 2025 from Utah State Tax
Commission (USTC), Property Tax Division, "2025 Tax Rates by Tax Area",
https://files.tax.utah.gov/propertytax/tax-rates/area-rates/taxarearates2025.pdf

Method: Tier D. Equal-weighted average of the final adopted combined tax rate
of every tax area in the county, then the 20/80 data center rule (case 1:
commercial real property and business personal property are both assessed at
100% of fair market value and taxed at the same tax-area rates). See
data/UT/README.md.

Outputs:
- data/UT/cnty_prop_tax_rates_ut_2025.csv: the standard DataCenterAtlas file
  (20/80 class columns, pop_county, and a population-weighted Statewide row).
- data/UT/avg_proptax_rate_by_cnty_ut_2025.csv: the original county average
  file (cnty_name, rate_cnty_avg), kept because
  presentations/UT/src/build.py reads it.

The input data/UT/rates_ut_2025.csv is read only; this script never rewrites
it. (Its rate_cnty_avg column was written by an earlier version of this
script and is ignored here.)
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
data_dir = os.path.join(proj_dir, "data", "UT")
rates_path = os.path.join(data_dir, "rates_ut_2025.csv")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2025
STATE_FIPS = 49
N_COUNTIES = 29  # Utah has 29 counties
OUT_FILE = f"cnty_prop_tax_rates_ut_{DATA_YEAR}.csv"
OLD_OUT_FILE = "avg_proptax_rate_by_cnty_ut_2025.csv"

# %%
# I used ChatGPT to read the PDF of the Utah State Tax Commission, Property Tax
# Division, "2025 Tax Rates by Tax Area" document to create the
# rates_ut_2025.csv document.
# "https://files.tax.utah.gov/propertytax/tax-rates/area-rates/" +
# "taxarearates2025.pdf"
# The first 4 rows of rates_ut_2025.csv are a title, source, URL, and a blank
# row. The variable names are in row 5 (skiprows=4). There are 1,359 tax-area
# rows; nrows=1360 reads all of them.
rates_ut_2025_df = pd.read_csv(
    rates_path, skiprows=4, nrows=1360,
    usecols=["cnty_name", "area_num", "rate_final"],
    dtype={"cnty_name": str, "area_num": str, "rate_final": np.float64},
)
print("DETAILS FOR rates_ut_2025_df")
print(rates_ut_2025_df.dtypes)
print(rates_ut_2025_df.describe())

# %%
# Equal-weighted county average of the tax-area final combined rates. The
# weighting here is equal across all tax areas. This would be better if we
# weighted by tax revenue or taxable value in each tax area.
rates_ut_2025_df["rate_cnty_avg"] = (
    rates_ut_2025_df.groupby("cnty_name")["rate_final"].transform("mean")
)
cnty_avg_df = rates_ut_2025_df[
    ["cnty_name", "rate_cnty_avg"]
].drop_duplicates().reset_index(drop=True)
print(cnty_avg_df)

# Original output file, kept for presentations/UT/src/build.py. Recomputing
# the means can differ from the committed file in the last floating-point
# digit (~1e-18) across pandas versions, so only rewrite the file when a value
# actually changes. This keeps the presentation's input byte-stable.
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
    print(f"Updated data/UT/{OLD_OUT_FILE}")
else:
    print(f"data/UT/{OLD_OUT_FILE} unchanged")

# %%
# Standard DataCenterAtlas file with the 20/80 data center rule (case 1):
# assessment ratio = 1 for commercial real property and for business tangible
# personal property, and the same county average tax rate applies to both.
cnty_df = (
    rates_ut_2025_df.groupby("cnty_name", as_index=False)
    .agg(n_tax_areas=("area_num", "count"),
         rate_cnty_avg=("rate_final", "mean"))
    .rename(columns={"cnty_name": "county_name"})
)
assert np.allclose(
    cnty_df.set_index("county_name")["rate_cnty_avg"],
    cnty_avg_df.set_index("cnty_name")["rate_cnty_avg"]
)
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=1.0, tax_rate_real="rate_cnty_avg",
    assess_ratio_pers=1.0, tax_rate_pers="rate_cnty_avg",
)
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df, inputs=["n_tax_areas", "rate_cnty_avg"])

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)

# %%
# Save the standard file in the data/UT directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/UT/{OUT_FILE}")

# %%
