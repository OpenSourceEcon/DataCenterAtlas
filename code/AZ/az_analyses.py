"""
Code for replicating analyses for Arizona (AZ) in DataCenterAtlas.org

Calculates average effective property tax rates by county for tax year 2025
from Arizona Department of Revenue (ADOR), "2026 State and County Abstract of
the Assessment Roll" (PROPERTY_AbstractAssessmentRoll.pdf),
https://azdor.gov/sites/default/files/document/PROPERTY_AbstractAssessmentRoll.pdf,
accessed Dec. 1, 2026, saved unmodified as
data/AZ/PROPERTY_AbstractAssessmentRoll.pdf.

Method: Tier B with the 20/80 rule, case 2. See data/AZ/README.md.
- tau_i: ADOR's 2025 average total (primary + secondary) tax rate in county
  i, per $100 of net assessed value (page VII of the Abstract), / 100. It
  covers every overlapping jurisdiction: county, cities and towns, school
  districts, community college districts, and special districts (fire,
  flood control, library, CAWCD, and others). Arizona has had no state
  property tax levy since the 2022 repeal of the state equalization tax.
- Every Arizona property tax is levied on limited property value (LPV)
  times the legal class assessment ratio (Prop 117, since tax year 2015).
  A data center is class 1 (A.R.S. 42-12001): real property is subclass
  01.12 and its equipment is subclass 01.13, both assessed at 16% in tax
  year 2025 (A.R.S. 42-15001), the year of the rates.
- Real property: new construction enters the roll at a LPV set "at a level
  or percentage of full cash value comparable to" similar property
  (A.R.S. 42-13302(A)). We use the county's tax year 2026 ratio of LPV to
  full cash value (FCV) for class 01.12 real property, so
  AR_real = 0.16 * LPV/FCV, per dollar of FCV (market value).
- Personal property: LPV equals FCV for personal property (ADOR Abstract,
  page I), so AR_pers = 0.16.
- avg_eff_prop_tax_rate = 0.2 * AR_real * tau + 0.8 * AR_pers * tau.

Inputs, extracted from the PDFs by code/AZ/az_extract_pdfs.py (pdftotext
-layout plus regular expressions, checked against printed totals):
- PROPERTY_AbstractAssessmentRoll_2025_avg_tax_rates.csv (page VII)
- PROPERTY_AbstractAssessmentRoll_2026_cnty_summary.csv (pages VIII and X)
- PROPERTY_AbstractAssessmentRoll_2026_class_01.12_01.13.csv (county
  "Abstract by Legal Class" pages)
- maricopa_levies_2025.csv: every 2025 levy line of Maricopa County's
  adopted levies and rates (cross-check of the ADOR Maricopa rate only)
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
data_dir = os.path.join(proj_dir, "data", "AZ")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2025  # tax year of the ADOR average tax rates
STATE_FIPS = 4
N_COUNTIES = 15
# A.R.S. 42-15001: class 1 assessment ratio, 16% in tax year 2025 (15.5% in
# 2026 and 15% from 2027 on). We use the ratio of the rates' tax year.
CLASS1_ASSESS_RATIO = 0.16
OUT_FILE = f"cnty_prop_tax_rates_az_{DATA_YEAR}.csv"

# %%
# Read the extracted Abstract tables. The rates table has 15 county rows and
# a final "STATEWIDE AVERAGE" row, which we keep only for a check (nrows=15
# drops it here).
rate_df = pd.read_csv(
    os.path.join(data_dir,
                 "PROPERTY_AbstractAssessmentRoll_2025_avg_tax_rates.csv"),
    header=0, nrows=N_COUNTIES,
    names=["county_name", "primary_rate_per100", "secondary_rate_per100",
           "total_rate_per100"],
    dtype={"county_name": str, "primary_rate_per100": np.float64,
           "secondary_rate_per100": np.float64,
           "total_rate_per100": np.float64},
)
sw_rate = pd.read_csv(
    os.path.join(data_dir,
                 "PROPERTY_AbstractAssessmentRoll_2025_avg_tax_rates.csv"),
    header=0, skiprows=range(1, N_COUNTIES + 1),
)
assert sw_rate["county_name"].iloc[0] == "STATEWIDE AVERAGE"
summ_df = pd.read_csv(
    os.path.join(data_dir,
                 "PROPERTY_AbstractAssessmentRoll_2026_cnty_summary.csv"),
    header=0, usecols=["county_name", "lpv_net_assess_val",
                       "fcv_net_assess_val"],
    dtype={"county_name": str, "lpv_net_assess_val": np.int64,
           "fcv_net_assess_val": np.int64},
)
cls_df = pd.read_csv(
    os.path.join(
        data_dir, "PROPERTY_AbstractAssessmentRoll_2026_class_01.12_01.13.csv"
    ),
    header=0,
    usecols=["county_name", "lpv_0112_total_val", "fcv_0112_total_val",
             "lpv_0113_total_val", "fcv_0113_total_val"],
    dtype={"county_name": str, "lpv_0112_total_val": np.int64,
           "fcv_0112_total_val": np.int64, "lpv_0113_total_val": np.int64,
           "fcv_0113_total_val": np.int64},
)
for df in [rate_df, summ_df, cls_df]:
    assert len(df) == N_COUNTIES and df["county_name"].is_unique

print("DETAILS FOR rate_df")
print(rate_df.dtypes)
print(rate_df.to_string())
print("DETAILS FOR cls_df")
print(cls_df.describe())

# %%
# Merge on the ADOR county names (all caps), then convert to Census names.
cnty_df = rate_df.merge(summ_df, on="county_name", how="inner",
                        validate="1:1")
cnty_df = cnty_df.merge(cls_df, on="county_name", how="inner",
                        validate="1:1")
assert len(cnty_df) == N_COUNTIES, "County merge dropped rows"
assert not cnty_df.isna().any().any(), "NaNs after merge"
cnty_df["county_name"] = cnty_df["county_name"].str.title()

# Yavapai's printed components (5.79 + 2.60 = 8.39) do not add to its printed
# total (8.58); every other county adds up within 1 cent of rounding. We use
# the printed total rate for every county and keep the component sum for
# comparison. See data/AZ/README.md.
cnty_df["prim_plus_sec_per100"] = (
    cnty_df["primary_rate_per100"] + cnty_df["secondary_rate_per100"]
)
gap = (cnty_df["prim_plus_sec_per100"] - cnty_df["total_rate_per100"]).abs()
assert (gap[cnty_df["county_name"] != "Yavapai"] <= 0.0101).all()

# Check: the published statewide average is close to the county averages
# weighted by net assessed value. Tax year 2025 values by county are not in
# the 2026 Abstract, so the tax year 2026 values serve as proxy weights.
wtd = np.average(cnty_df["total_rate_per100"],
                 weights=cnty_df["lpv_net_assess_val"])
print(f"NAV-weighted county average total rate: {wtd:.3f} vs. published "
      f"statewide {sw_rate['total_rate_per100'].iloc[0]:.2f}")
assert abs(wtd - sw_rate["total_rate_per100"].iloc[0]) < 0.02

# %%
# Cross-check the ADOR Maricopa County average rate against Maricopa
# County's adopted 2025 levies: the sum of every 2025 levy line divided by
# the 2025 countywide net assessed value (implied by the county primary levy
# and rate on the first line, levy / (rate / 100)).
mc_df = pd.read_csv(
    os.path.join(data_dir, "maricopa_levies_2025.csv"), header=0,
    dtype={"page": int, "line_text": str, "levy_2025": np.int64,
           "rate_2025": np.float64},
)
assert mc_df["line_text"].iloc[0] == "Primary Levy"
mc_nav = mc_df["levy_2025"].iloc[0] / (mc_df["rate_2025"].iloc[0] / 100)
mc_rate = mc_df["levy_2025"].sum() / mc_nav * 100
ador_mc = cnty_df.loc[cnty_df["county_name"] == "Maricopa",
                      "total_rate_per100"].iloc[0]
print(f"Maricopa: total 2025 levies ${mc_df['levy_2025'].sum():,.0f} / NAV "
      f"${mc_nav:,.0f} = {mc_rate:.3f} per $100 vs. ADOR {ador_mc:.2f}")
assert abs(mc_rate / ador_mc - 1) < 0.015

# %%
# Effective assessment ratios per dollar of full cash (market) value.
# Real property: class 1 ratio x the county's LPV/FCV ratio for class 01.12
# (commercial real property), which is how new construction's LPV is set.
# Personal property: LPV = FCV, so the class 1 ratio applies directly. The
# 01.13 LPV/FCV ratio is kept for comparison only.
cnty_df["lpv_fcv_ratio_real"] = (
    cnty_df["lpv_0112_total_val"] / cnty_df["fcv_0112_total_val"]
)
cnty_df["lpv_fcv_ratio_0113"] = (
    cnty_df["lpv_0113_total_val"] / cnty_df["fcv_0113_total_val"]
)
assert cnty_df["lpv_fcv_ratio_real"].between(0.3, 1.0).all()
cnty_df["class1_assess_ratio"] = CLASS1_ASSESS_RATIO
cnty_df["class1_assess_ratio_real_fcv"] = (
    CLASS1_ASSESS_RATIO * cnty_df["lpv_fcv_ratio_real"]
)
cnty_df["avg_tax_rate"] = cnty_df["total_rate_per100"] / 100

# 20/80 rule, case 2: the same tax rate applies to both classes, but real
# property's effective assessment ratio is lower because its LPV is below
# full cash value.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real="class1_assess_ratio_real_fcv",
    tax_rate_real="avg_tax_rate",
    assess_ratio_pers="class1_assess_ratio",
    tax_rate_pers="avg_tax_rate",
)
# Comparison only: the class 1 rate if real property's LPV equaled FCV
cnty_df["rate_no_lpv_adj"] = CLASS1_ASSESS_RATIO * cnty_df["avg_tax_rate"]

# %%
# Attach Census county populations (pop_county, county_fips), append the
# population-weighted "Statewide" row, and put the columns in order.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df, inputs=[
    "primary_rate_per100", "secondary_rate_per100", "total_rate_per100",
    "prim_plus_sec_per100", "avg_tax_rate", "lpv_net_assess_val",
    "fcv_net_assess_val", "lpv_0112_total_val", "fcv_0112_total_val",
    "lpv_fcv_ratio_real", "lpv_0113_total_val", "fcv_0113_total_val",
    "lpv_fcv_ratio_0113", "class1_assess_ratio",
    "class1_assess_ratio_real_fcv", "rate_no_lpv_adj",
])

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
print(
    "Median county data center rate: "
    f"{cnty_df['avg_eff_prop_tax_rate'].iloc[:-1].median():.4%}"
)
print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df[["county_name", "pop_county", "total_rate_per100",
               "lpv_fcv_ratio_real", "rate_no_lpv_adj",
               "avg_eff_prop_tax_pct"]].to_string())

# %%
# Save this DataFrame as a csv file in the data/AZ directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/AZ/{OUT_FILE}")
# Then run the cross-state check from the repo root:
#   uv run python code/all/cross_state_stats.py --state AZ

# %%
