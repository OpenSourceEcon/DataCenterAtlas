"""
Code for replicating analyses for <State name> (XX) in DataCenterAtlas.org

Calculates average effective property tax rates by county for <YYYY> from
<agency>, "<report/table title>" (<official URL>), accessed <Mon. DD, YYYY>.
Method: <Tier A/B/C/D/E: one-line description>. See data/XX/README.md.

TEMPLATE NOTES (delete before committing):
- Replace XX/xx/YYYY placeholders. Keep only the cells your method needs.
- Read raw files only from data/XX/. Never overwrite a raw input file.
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
data_dir = os.path.join(proj_dir, "data", "XX")
images_dir = os.path.join(proj_dir, "images", "XX")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = YYYY
STATE_FIPS = 0  # two-digit Census state FIPS code for XX, e.g. 40 for OK
N_COUNTIES = 0  # Census county/county-equivalent count for XX
OUT_FILE = f"cnty_prop_tax_rates_xx_{DATA_YEAR}.csv"
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py. Don't redefine them here.

# %%
# Read the source data. Use explicit header/usecols/nrows/names/dtype so the
# extraction is auditable. Comment why nrows stops where it does (e.g., drop
# the statewide total row at the bottom).
src_df = pd.read_excel(
    os.path.join(data_dir, "<source file>.xlsx"),
    sheet_name="<sheet>",
    header=0,
    usecols="A,B",
    nrows=N_COUNTIES,
    names=["county_name", "<source_var>"],
    dtype={"county_name": str, "<source_var>": np.float64},
)
src_df["county_name"] = src_df["county_name"].str.strip()
# Fix known county-name problems one at a time, e.g.:
# src_df["county_name"] = src_df["county_name"].replace(
#     {"Dekalb": "DeKalb", "Mcduffie": "McDuffie"}
# )
# src_df["county_name"] = src_df["county_name"].str.replace(
#     " County", "", regex=False
# )

print("DETAILS FOR src_df")
print(src_df.dtypes)
print(src_df.keys())
print(src_df.head(10))
print(src_df.tail(10))
print(src_df.describe())

# %%
# Compute the effective tax rate per dollar of market value on each property
# class (real and personal), then combine them 20/80. First use the pattern
# that matches your tier to get a class rate, and delete the others. The tier
# patterns below compute a single "avg_eff_prop_tax_rate"; rename that result
# to eff_rate_real / eff_rate_pers (or compute each class separately).
cnty_df = src_df.copy()

# Tier A: published rate in percent
# cnty_df["avg_eff_prop_tax_rate"] = cnty_df["<rate_pct>"] / 100
# Tier A/C: published rate in mills ($ per $1,000)
# cnty_df["avg_eff_prop_tax_rate"] = cnty_df["<mill_rate>"] / 1_000
# Tier B: levies / fair market value, where FMV is backed out of assessed
# value using the assessment ratio (and exemption mix, if needed)
# ASSESS_RATIO = 1.0
# cnty_df["fmv_prop_val"] = cnty_df["tot_assess_val"] / ASSESS_RATIO
# cnty_df["avg_eff_prop_tax_rate"] = (
#     cnty_df["tot_levies"] / cnty_df["fmv_prop_val"]
# )
# Tier D: equal-weighted mean of combined rates across tax areas
# cnty_df = (
#     area_df.groupby("county_name", as_index=False)["comb_rate"].mean()
#     .rename(columns={"comb_rate": "avg_eff_prop_tax_rate"})
# )

# 20/80 real/personal combination (required for all states). Class effective
# rate = assessment ratio x tax rate per dollar of assessed value, combined as
# REAL_SHARE * eff_rate_real + PERS_SHARE * eff_rate_pers.
# Case 1: both classes taxed alike -> same ratio and rate for both.
# Case 2: ratios or rates differ -> pass each class's own column.
# Case 3: business TPP exempt statewide -> assess_ratio_pers=0.
# Each argument is a column name in cnty_df or a scalar. For a published
# effective rate per dollar of market value, use assess_ratio=1 and
# tax_rate=<that rate column>.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real="<real_ratio>",
    tax_rate_real="<rate_per_assessed_dollar>",
    assess_ratio_pers="<pers_ratio>",
    tax_rate_pers="<rate_per_assessed_dollar>",
)

# %%
# Attach Census county populations (pop_county, plus county_fips if missing),
# append the population-weighted "Statewide" row, and put the columns in the
# standard order. Pass name_fixes={"<source name>": "<Census name>"} for any
# county whose name doesn't match the Census name after normalization.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df, inputs=["<source_var>"])

# %%
# Validation checks: county count, Statewide row last, no NaNs, positive
# rates, the 20/80 identity, the 0.2%-3.5% range, and top/bottom 5 counties.
validate_cnty_df(cnty_df, N_COUNTIES)
print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.describe())

# %%
# Save this DataFrame as a csv file in the data/XX directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/XX/{OUT_FILE}")
# Then run the cross-state check from the repo root and explain any flags:
#   uv run python code/all/cross_state_stats.py --state XX

# %%
