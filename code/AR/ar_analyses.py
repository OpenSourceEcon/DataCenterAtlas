"""
Code for replicating analyses for Arkansas (AR) in DataCenterAtlas.org

Calculates average effective property tax rates by county for tax year 2025
(2025 millage and assessments, taxes collected in 2026) from:

1. Arkansas Department of Finance and Administration (DFA), Assessment
   Coordination Division (AACD), "State of Arkansas 2025 Millage Report (2026
   Collections)," 2025-millage-2026-collections1.pdf,
   https://www.dfa.arkansas.gov/wp-content/uploads/2025-millage-2026-collections1.pdf,
   accessed Dec. 1, 2026. Section I, "Average Millage by County," extracted
   by code/AR/ar_extract_pdfs.py (pdftotext -layout plus a regex parser,
   checked against the printed State Averages row and every county's Section
   II "County Avgs:" line) to
   data/AR/2025-millage-2026-collections1_avg_millage_by_cnty.csv.
2. Arkansas Department of Education (ADE), Division of Elementary and
   Secondary Education (DESE), "Statewide Assessment Report: Calendar Year
   2025 Total Valuations for Taxes Payable in 2026" (Assessment and Pullback
   Report 2025-2026, dated Nov. 17, 2026), StatewideAssessmentReport_111726_FAS.xlsx,
   https://dese-admin.ade.arkansas.gov/Files/StatewideAssessmentReport_111726_FAS.xlsx,
   accessed Dec. 1, 2026. Used only for a comparison column
   (assessed-value-weighted school millage).

Method: Tier D (state-published equal-weighted average of combined rates
across tax areas). tau_i = AACD "Average Overall Total" millage for county i
(school + city + county mills, averaged over every school district x city or
rural-area combination in the county) / 1000. All real and personal property
is assessed at 20% of market value (A.C.A. § 26-26-303) and taxed at the same
millage, so case 1 of the 20/80 rule:
    avg_eff_prop_tax_rate_i = 0.2 * (0.20 * tau_i) + 0.8 * (0.20 * tau_i)
                            = 0.20 * tau_i.
See data/AR/README.md.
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
data_dir = os.path.join(proj_dir, "data", "AR")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, norm_name, order_columns,
    validate_cnty_df
)

DATA_YEAR = 2025
STATE_FIPS = 5
N_COUNTIES = 75  # Arkansas has 75 counties
ASSESS_RATIO = 0.20  # A.C.A. § 26-26-303: real and personal property
OUT_FILE = f"cnty_prop_tax_rates_ar_{DATA_YEAR}.csv"
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# %%
# Read the AACD average millage by county (extracted from Section I of the
# 2025 Millage Report). One row per county, 75 rows; the printed State
# Averages row is not in the CSV.
mill_df = pd.read_csv(
    os.path.join(
        data_dir, "2025-millage-2026-collections1_avg_millage_by_cnty.csv"
    ),
    header=0,
    names=["county_name", "avg_school_mills", "avg_city_mills",
           "avg_cnty_mills", "avg_overall_mills"],
    dtype={"county_name": str, "avg_school_mills": np.float64,
           "avg_city_mills": np.float64, "avg_cnty_mills": np.float64,
           "avg_overall_mills": np.float64},
)
assert len(mill_df) == N_COUNTIES and mill_df["county_name"].is_unique
# The AACD writes "St Francis"; the Census name is "St. Francis".
mill_df["county_name"] = mill_df["county_name"].replace(
    {"St Francis": "St. Francis"}
)

print("DETAILS FOR mill_df")
print(mill_df.dtypes)
print(mill_df.head(10))
print(mill_df.tail(10))
print(mill_df.describe())

# %%
# Read the DESE Statewide Assessment Report. Rows 0-15 are titles and notes,
# row 15 is the header, and the 235 school district rows follow (rows
# 16-250). nrows=235 drops the "STATEWIDE TOTALS:" row, which we read
# separately to check the sums. Each district is listed once, under its home
# county, with its total valuation in every county it covers.
DESE_FILE = os.path.join(data_dir, "StatewideAssessmentReport_111726_FAS.xlsx")
dese_names = ["lea", "county", "school_district", "real_av", "pers_av",
              "util_av", "tot_av", "tot_av_prev", "pct_chg", "mo_mills",
              "debt_mills", "tot_school_mills"]
dese_df = pd.read_excel(
    DESE_FILE, sheet_name="Sheet1", header=None, skiprows=16, nrows=235,
    names=dese_names,
    dtype={"lea": str, "county": str, "school_district": str},
)
dese_tot = pd.read_excel(
    DESE_FILE, sheet_name="Sheet1", header=None, skiprows=251, nrows=1,
    names=dese_names,
)
assert str(dese_tot["lea"].iloc[0]).startswith("STATEWIDE TOTALS")
for c in ["real_av", "pers_av", "util_av", "tot_av", "tot_av_prev"]:
    assert dese_df[c].sum() == dese_tot[c].iloc[0], c
assert np.allclose(dese_df["mo_mills"].sum(), dese_tot["mo_mills"].iloc[0])
assert np.allclose(dese_df["tot_school_mills"].sum(),
                   dese_tot["tot_school_mills"].iloc[0])
assert dese_df["lea"].is_unique
assert np.allclose(dese_df["real_av"] + dese_df["pers_av"]
                   + dese_df["util_av"], dese_df["tot_av"])

print("DETAILS FOR dese_df")
print(dese_df.dtypes)
print(dese_df.head(10))
print(dese_df.describe())

# Assessed-value-weighted total school millage of the districts headquartered
# in each county (comparison only).
dese_df["mills_x_av"] = dese_df["tot_school_mills"] * dese_df["tot_av"]
dese_cnty = dese_df.groupby("county", as_index=False)[
    ["mills_x_av", "tot_av"]
].sum()
dese_cnty["dese_av_wtd_school_mills"] = (
    dese_cnty["mills_x_av"] / dese_cnty["tot_av"]
)
dese_cnty = dese_cnty.rename(columns={"tot_av": "school_dist_tot_av"})
dese_cnty["_key"] = dese_cnty["county"].map(norm_name)
assert len(dese_cnty) == N_COUNTIES

# %%
# Merge on normalized county names
mill_df["_key"] = mill_df["county_name"].map(norm_name)
cnty_df = mill_df.merge(
    dese_cnty[["_key", "school_dist_tot_av", "dese_av_wtd_school_mills"]],
    on="_key", how="inner", validate="1:1",
).drop(columns="_key")
assert len(cnty_df) == N_COUNTIES, "County merge dropped rows"
assert not cnty_df.isna().any().any(), "NaNs after merge"

# %%
# Main rate. tau_i = average overall total millage / 1000 (dollars of tax per
# dollar of assessed value), applied to real and personal property alike at
# the 20% assessment ratio (case 1 of the 20/80 rule).
cnty_df["tax_rate_all"] = cnty_df["avg_overall_mills"] / 1_000
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=ASSESS_RATIO,
    tax_rate_real="tax_rate_all",
    assess_ratio_pers=ASSESS_RATIO,
    tax_rate_pers="tax_rate_all",
)

# Comparison only: replace the AACD's equal-weighted average school millage
# with the DESE assessed-value-weighted school millage of the districts
# headquartered in the county, keeping the AACD city and county pieces.
cnty_df["alt_overall_mills"] = (
    cnty_df["avg_overall_mills"] - cnty_df["avg_school_mills"]
    + cnty_df["dese_av_wtd_school_mills"]
)
cnty_df["alt_av_wtd_school_eff_rate"] = (
    ASSESS_RATIO * cnty_df["alt_overall_mills"] / 1_000
)
rel = (cnty_df["alt_av_wtd_school_eff_rate"]
       / cnty_df["avg_eff_prop_tax_rate"] - 1)
print("Comparison rate / main rate - 1:")
print(rel.describe())
assert rel.abs().max() < 0.2, "Methods differ by >20%; ask the user"

# %%
# Attach Census county populations (pop_county, county_fips), append the
# population-weighted "Statewide" row, and put the columns in standard order.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=["avg_school_mills", "avg_city_mills", "avg_cnty_mills",
            "avg_overall_mills", "school_dist_tot_av",
            "dese_av_wtd_school_mills", "alt_overall_mills",
            "alt_av_wtd_school_eff_rate"],
)

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
cnty = cnty_df.iloc[:-1]
print(
    "Median county data center rate: "
    f"{cnty['avg_eff_prop_tax_rate'].median():.4%}"
)
print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.describe())

# %%
# Save this DataFrame as a csv file in the data/AR directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/AR/{OUT_FILE}")

# %%
