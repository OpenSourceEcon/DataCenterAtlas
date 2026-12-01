"""
Code for replicating analyses for North Carolina (NC) in DataCenterAtlas.org

Calculates average property tax rates by county for tax year 2025 (fiscal
year 2025-2026) from North Carolina Department of Revenue, "2025-2026 Tax
Rates and Effective Tax Rates",
https://www.ncdor.gov/2025-2026taxrateseffectivetaxratesxlsx/open

Method: Tier D. Equal-weighted average of the statutory combined rate across
the "county only" row and each municipality's row in each county, where the
combined rate is county + municipal + special district rates (fire, rescue/
EMS, and supplemental school districts) from the DOR's FY 2025-2026 "Special
District Rates" sheet (2025-2026_tax_rates.xlsx,
https://www.ncdor.gov/2025-2026taxratesxlsx/open). Then the 20/80 data center
rule (case 1: real and business personal property are both assessed at 100%
of true value and taxed at the same rates). See data/NC/README.md.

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
import re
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
# Standard DataCenterAtlas file. Same Tier D method (equal-weighted average
# of combined rates across the "county only" row and each municipality row),
# with two corrections:
# 1. Each county keeps only its own rows. Municipalities that straddle county
#    lines are listed in every county they touch, with the other county's
#    rate (column "Ratio / Appraisal County"); the old average counted those
#    rows twice, once in the wrong county.
# 2. Special district rates are added. The DOR rates exclude them (workbook
#    note 1). From the "Special District Rates" sheet of 2025-2026_tax_rates.xlsx:
#    - fire districts (and fire service, fire protection service, and
#      fire/rescue/sanitary districts, plus districts named "FD" or "Fire"):
#      the county's average fire district rate is added to the unincorporated
#      ("county only") row, because fire districts serve unincorporated areas;
#    - rescue and EMS districts: the county's average rescue/EMS rate is
#      added to the "county only" row the same way;
#    - supplemental school tax districts: added to the rows of the
#      municipalities they serve (SCHOOL_DIST_ROWS below);
#    - all other districts (downtown and business improvement districts,
#      municipal service districts, beach nourishment, hospital, watershed,
#      sanitary, and similar small-area districts) are left out.
SPEC_PATH = os.path.join(data_dir, "2025-2026_tax_rates.xlsx")
spec_df = pd.read_excel(
    SPEC_PATH, sheet_name="Special District Rates", header=1, usecols="A:E",
    names=["cnty_name", "dist_name", "dist_rate", "dist_type", "dist_level"],
)
spec_df["dist_rate"] = pd.to_numeric(spec_df["dist_rate"], errors="coerce")
spec_df = spec_df[spec_df["dist_rate"].notna()].copy()  # drops footer rows
spec_df["cnty_name"] = spec_df["cnty_name"].str.strip()
spec_df["dist_name"] = spec_df["dist_name"].astype(str).str.strip()

FIRE_TYPES = {"Fire District", "Fire Protection Service Dist.",
              "Fire Service District", "Fire/Rescue/San Dist."}
RESCUE_TYPES = {"Rescue Service District", "Rescue EMS", "EMS"}


def classify(row):
    """Group each special district: fire, rescue, school, or other."""
    if row["dist_type"] == "School District":
        return "school"
    if row["dist_type"] in FIRE_TYPES or re.search(
            r"\bV?FD\b|Fire", row["dist_name"], re.I):
        return "fire"
    if row["dist_type"] in RESCUE_TYPES or re.search(
            r"Rescue|\bEMS\b", row["dist_name"], re.I):
        return "rescue"
    return "other"


spec_df["dist_class"] = spec_df.apply(classify, axis=1)
print("Special districts by class:")
print(spec_df["dist_class"].value_counts())

# Supplemental school tax districts -> the rows (municipalities, or the
# "county only" row) they serve, by (county, district name).
SCHOOL_DIST_ROWS = {
    ("Buncombe", "Asheville City Sch Dist"): ["Asheville"],
    ("Davidson", "Lexington Sch Dist"): ["Lexington"],
    ("Davidson", "Thomasville Sch Dist"): ["Thomasville"],
    ("Halifax", "Halifax SD County School Tax)"): [
        "county only", "Enfield", "Halifax", "Hobgood", "Littleton",
        "Scotland Neck"],
    ("Halifax", "Roanoke Rapids SD"): ["Roanoke Rapids"],
    ("Harnett", "Averasboro Sch Dist"): ["Dunn"],
    ("Iredell", "Mooresville Sch Dist"): ["Mooresville"],
    ("Orange", "Chapel Hill Sd"): ["Chapel Hill", "Carrboro"],
    ("Polk", "Saluda Sch Dist"): ["Saluda"],
    ("Randolph", "Asheboro Sch Dist"): ["Asheboro"],
    ("Randolph", "Trinity Sch Dist"): ["Trinity"],
    ("Sampson", "Clinton Sch Dist"): ["Clinton"],
    ("Surry", "Elkin Sch Dist"): ["Elkin"],
    ("Surry", "Mount Airy Sch Dist"): ["Mount Airy"],
}
school_df = spec_df[spec_df["dist_class"] == "school"]
assert set(zip(school_df["cnty_name"], school_df["dist_name"])) == set(
    SCHOOL_DIST_ROWS), "School district list changed; update SCHOOL_DIST_ROWS"

# Rows: each county's own rows only (fix 1)
rows_df = rates_nc_2025_2026_df.copy()
rows_df["cnty_name"] = rows_df["cnty_name"].str.strip()
rows_df["ratio_appr_cnty"] = rows_df["ratio_appr_cnty"].astype(str).str.strip()
rows_df["mncpl_name"] = rows_df["mncpl_name"].astype(str).str.strip()
n_dup = (rows_df["ratio_appr_cnty"] != rows_df["cnty_name"]).sum()
rows_df = rows_df[rows_df["ratio_appr_cnty"] == rows_df["cnty_name"]].copy()
print(f"Dropped {n_dup} cross-county duplicate rows")
assert not rows_df.duplicated(["cnty_name", "mncpl_name"]).any()
assert (rows_df["mncpl_name"] == "county only").groupby(
    rows_df["cnty_name"]).sum().eq(1).all()

# Special district add-ons in $ per $100 of value (fix 2)
avg_by = spec_df.groupby(["cnty_name", "dist_class"])["dist_rate"].mean(
    ).unstack()
uninc = rows_df["mncpl_name"] == "county only"
rows_df["fire_rate"] = np.where(
    uninc, rows_df["cnty_name"].map(avg_by.get("fire")).fillna(0), 0.0)
rows_df["rescue_rate"] = np.where(
    uninc, rows_df["cnty_name"].map(avg_by.get("rescue")).fillna(0), 0.0)
rows_df["school_dist_rate"] = 0.0
for (cnty, dist), munis in SCHOOL_DIST_ROWS.items():
    rate = school_df.loc[(school_df["cnty_name"] == cnty) &
                         (school_df["dist_name"] == dist), "dist_rate"].iloc[0]
    hit = (rows_df["cnty_name"] == cnty) & rows_df["mncpl_name"].isin(munis)
    assert hit.sum() == len(munis), (cnty, dist, munis)
    rows_df.loc[hit, "school_dist_rate"] += rate
rows_df["spec_dist_rate"] = rows_df[
    ["fire_rate", "rescue_rate", "school_dist_rate"]].sum(axis=1)
rows_df["comb_rate_with_spec"] = (
    rows_df["prop_tax_rate_comb"] + rows_df["spec_dist_rate"])

# County averages (equal-weighted across rows), in $ per $1 of value
cnty_df = (
    rows_df.groupby("cnty_name", as_index=False)
    .agg(n_rows_averaged=("mncpl_name", "count"),
         cnty_rate=("prop_tax_rate_cnty", "first"),
         avg_fire_dist_rate=("fire_rate", "max"),
         avg_rescue_dist_rate=("rescue_rate", "max"),
         avg_comb_rate_no_spec=("prop_tax_rate_comb", "mean"),
         avg_spec_dist_addon=("spec_dist_rate", "mean"),
         avg_comb_rate_with_spec=("comb_rate_with_spec", "mean"))
    .rename(columns={"cnty_name": "county_name"})
)
# Combined rate in the unincorporated part of the county (county rate +
# average fire + average rescue/EMS district rate, + any school district),
# where a large data center is often sited. For reference only.
uninc_rate = rows_df.loc[uninc].set_index("cnty_name")["comb_rate_with_spec"]
cnty_df["uninc_comb_rate_with_spec"] = cnty_df["county_name"].map(uninc_rate)
for c in ["cnty_rate", "avg_fire_dist_rate", "avg_rescue_dist_rate",
          "uninc_comb_rate_with_spec", "avg_comb_rate_no_spec",
          "avg_spec_dist_addon", "avg_comb_rate_with_spec"]:
    cnty_df[c] = cnty_df[c] / 100  # $ per $100 -> $ per $1
# The rate used before the special district fix, for comparison
cnty_df["rate_cnty_avg_old"] = cnty_df["county_name"].map(
    cnty_avg_df.assign(cnty_name=cnty_avg_df["cnty_name"].str.strip())
    .set_index("cnty_name")["rate_cnty_avg"])
assert cnty_df["rate_cnty_avg_old"].notna().all()

# 20/80 data center rule (case 1): assessment ratio = 1 for real property and
# for business tangible personal property (G.S. 105-284 assesses all property
# at true value), and the same county average rate applies to both.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=1.0, tax_rate_real="avg_comb_rate_with_spec",
    assess_ratio_pers=1.0, tax_rate_pers="avg_comb_rate_with_spec",
)
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df, inputs=[
    "n_rows_averaged", "cnty_rate", "avg_fire_dist_rate",
    "avg_rescue_dist_rate", "uninc_comb_rate_with_spec",
    "avg_comb_rate_no_spec", "avg_spec_dist_addon",
    "avg_comb_rate_with_spec", "rate_cnty_avg_old"])

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)

# %%
# Save the standard file in the data/NC directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/NC/{OUT_FILE}")

# %%
