"""
Code for replicating analyses for Wyoming (WY) in DataCenterAtlas.org

Calculates average effective property tax rates by county for tax year 2026
(January 1, 2026 assessment date; mill levies set in August 2026; taxes due
November 2026 and May 2027) from Wyoming Department of Revenue (DOR), "2026
DoR Annual Report" (fiscal year ended June 30, 2026; file "2026 DOR Annual
Report 9_29_2026.pdf"), linked from https://revenue.wyo.gov/annual-reports to
https://drive.google.com/file/d/16k2mqwVfabA8AleQYQkHvgGmM2HAivaY/view,
accessed Dec. 2, 2026, saved as data/WY/2026 DOR Annual Report 9_29_2026.pdf.
This is the newest DOR annual report. The tables used were extracted to CSV
files by code/WY/wy_extract_pdfs.py (pdftotext -layout plus a regex parser;
every column checked against the printed Totals row):
- 2026_DOR_Annual_Report_taxes_levied.csv: "Grand Total All Taxes Levied"
  (county, municipal, special district, and education taxes levied, and the
  DOR's "Average Mill Levy")
- 2026_DOR_Annual_Report_assessed_val.csv: "Comparison of State and Local
  Assessed Valuation for the Years 2026 and 2025" (state assessed, locally
  assessed, and total assessed value)
- 2026_DOR_Annual_Report_local_comm_res_val.csv: "Locally Assessed
  Valuations for the Year 2026" (commercial and residential classes;
  information columns only)

Method: Tier B (sum of levies / assessed value), 20/80 rule case 1. Every
Wyoming levy (county, municipal, school district, the 12-mill state school
foundation program levy, community college, and special districts) is a mill
levy on assessed (taxable) value. The county's average tax rate per dollar of
assessed value is all taxes levied in the county divided by the county's total
assessed value (state assessed plus locally assessed):

    tau_i = (county + municipal + special district + education taxes)_i
            / total assessed value_i

This is the assessed-value-weighted average of the combined mill levy over
every overlapping jurisdiction. Municipal and special district taxes cover
only part of the county, so dividing them by the whole county's value weights
them by the share of value they cover. Under W.S. 39-11-101(a)(xvii) and
39-13-103(b)(iii), "property used for industrial purposes" is assessed at
11.5% of fair market value and "all other property, real and personal" at
9.5%. Data centers are classified as commercial (DOR, 2026; a 2026 interim
committee draft bill, 27LSO-0111, would move them to industrial but has not
been enacted), so a data center's land, buildings, and business personal
property are all assessed at 9.5% and taxed at the same mills:
eff_rate_real = eff_rate_pers = 0.095 * tau_i and the 20/80 weights drop out.
See data/WY/README.md.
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
data_dir = os.path.join(proj_dir, "data", "WY")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2026
STATE_FIPS = 56
N_COUNTIES = 23  # Wyoming has 23 counties
OUT_FILE = f"cnty_prop_tax_rates_wy_{DATA_YEAR}.csv"
PREFIX = "2026_DOR_Annual_Report"
# W.S. 39-13-103(b)(iii)(C): "All other property, real and personal" (which
# includes commercial property and data centers) is assessed at 9.5% of fair
# market value. Industrial property is 11.5% (kept as a comparison column).
COMM_RATIO = 0.095
IND_RATIO = 0.115
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# %%
# Read the extracted DOR tables. Each has exactly 23 county rows in the same
# alphabetical order (the printed Totals rows were dropped during extraction
# after checking the column sums against them).
tax_df = pd.read_csv(
    os.path.join(data_dir, f"{PREFIX}_taxes_levied.csv"),
    header=0,
    dtype={"county_name": str, "county_levy_mills": np.float64,
           "county_levy": np.float64, "muni_levy": np.float64,
           "spec_dist_levy": np.float64, "educ_levy": np.float64,
           "tot_levy": np.float64, "dor_avg_mill_levy": np.float64},
)
av_df = pd.read_csv(
    os.path.join(data_dir, f"{PREFIX}_assessed_val.csv"),
    header=0,
    usecols=["county_name", "state_av_2026", "local_av_2026",
             "total_av_2026"],
    dtype={"county_name": str, "state_av_2026": np.float64,
           "local_av_2026": np.float64, "total_av_2026": np.float64},
).rename(columns={"state_av_2026": "state_assess_val",
                  "local_av_2026": "local_assess_val",
                  "total_av_2026": "tot_assess_val"})
loc_df = pd.read_csv(
    os.path.join(data_dir, f"{PREFIX}_local_comm_res_val.csv"),
    header=0,
    usecols=["county_name", "comm_total_av", "comm_pers_av", "res_total_av"],
    dtype={"county_name": str, "comm_total_av": np.float64,
           "comm_pers_av": np.float64, "res_total_av": np.float64},
)
for df in [tax_df, av_df, loc_df]:
    assert len(df) == N_COUNTIES and df["county_name"].is_unique

print("DETAILS FOR tax_df")
print(tax_df.dtypes)
print(tax_df.describe())
print("DETAILS FOR av_df")
print(av_df.dtypes)
print(av_df.describe())

# %%
# Merge on county name (the DOR uses Census names without "County")
cnty_df = tax_df.merge(av_df, on="county_name", how="inner", validate="1:1")
cnty_df = cnty_df.merge(loc_df, on="county_name", how="inner",
                        validate="1:1")
assert len(cnty_df) == N_COUNTIES, "County merge dropped rows"
assert not cnty_df.isna().any().any(), "NaNs after merge"

print("DETAILS FOR merged cnty_df")
print(cnty_df.dtypes)
print(cnty_df.keys())
print(cnty_df.head(10))
print(cnty_df.tail(10))

# %%
# Average tax rate per dollar of assessed value, by component and in total
# (mills = dollars per $1,000 of assessed value).
for lv in ["county", "muni", "spec_dist", "educ", "tot"]:
    cnty_df[f"{lv}_mills"] = (
        1000 * cnty_df[f"{lv}_levy"] / cnty_df["tot_assess_val"]
    )
cnty_df["tax_rate_av"] = cnty_df["tot_mills"] / 1000

# Cross-checks:
# 1. County levies apply to all assessed value in the county, so county
#    taxes / total assessed value must equal the printed county mill levy.
assert np.allclose(cnty_df["county_mills"], cnty_df["county_levy_mills"],
                   atol=1e-3), "County levy / AV != printed county mills"
# 2. Education taxes include the countywide 12-mill state foundation, 6-mill
#    county school, and 25-mill school district levies (43 mills) plus
#    recreation, BOCES, bonds, and community college levies.
assert (cnty_df["educ_mills"] >= 43 - 1e-3).all()
# 3. The DOR's "Average Mill Levy" is a different average (its statewide
#    69.026 is the simple mean of the 23 county figures, not total taxes /
#    total value, which is 65.15 mills). Ours is within 8% in every county.
ratio = cnty_df["tot_mills"] / cnty_df["dor_avg_mill_levy"]
print(ratio.describe())
assert ratio.between(0.92, 1.05).all()
assert abs(cnty_df["dor_avg_mill_levy"].mean() - 69.026) < 1e-3
print("Statewide total taxes / total AV (mills): "
      f"{1000 * cnty_df['tot_levy'].sum() / cnty_df['tot_assess_val'].sum():.3f}")

# Information columns (not used in the rate):
# - state_av_share: share of county assessed value assessed by the DOR
#   (mostly mineral production plus utilities and pipelines).
# - comm_pers_av_share: commercial personal property share of locally
#   assessed commercial value (Laramie's is high because the Cheyenne data
#   centers' servers are commercial personal property).
cnty_df["state_av_share"] = (
    cnty_df["state_assess_val"] / cnty_df["tot_assess_val"]
)
cnty_df["comm_pers_av_share"] = (
    cnty_df["comm_pers_av"] / cnty_df["comm_total_av"]
)
# Comparison columns (not used by the web tool):
# - dor_avg_mill_eff_rate: the DOR's published county "Average Mill Levy"
#   times 9.5%.
# - industrial_eff_rate: the rate if data centers were reclassified as
#   industrial property (11.5%), as draft bill 27LSO-0111 proposes.
cnty_df["dor_avg_mill_eff_rate"] = (
    COMM_RATIO * cnty_df["dor_avg_mill_levy"] / 1000
)
cnty_df["industrial_eff_rate"] = IND_RATIO * cnty_df["tax_rate_av"]

print(cnty_df[["county_name", "county_mills", "muni_mills",
               "spec_dist_mills", "educ_mills", "tot_mills",
               "dor_avg_mill_levy"]].to_string())

# %%
# Compute the average effective property tax rate on a representative data
# center with the 20/80 rule (code/all/cnty_tools.py). Commercial real
# property and business personal property are both assessed at 9.5% and
# every mill levy applies to both, so the class rates are equal (case 1).
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=COMM_RATIO,
    tax_rate_real="tax_rate_av",
    assess_ratio_pers=COMM_RATIO,
    tax_rate_pers="tax_rate_av",
)

# %%
# Attach Census county populations (pop_county), put the columns in the
# standard order, and append the population-weighted "Statewide" row.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=[
        "state_assess_val", "local_assess_val", "tot_assess_val",
        "state_av_share", "comm_total_av", "comm_pers_av",
        "comm_pers_av_share", "res_total_av",
        "county_levy", "muni_levy", "spec_dist_levy", "educ_levy",
        "tot_levy", "county_levy_mills", "county_mills", "muni_mills",
        "spec_dist_mills", "educ_mills", "tot_mills", "tax_rate_av",
        "dor_avg_mill_levy", "dor_avg_mill_eff_rate", "industrial_eff_rate",
    ],
)

# %%
# Validation checks (county rows only, plus the Statewide row)
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
print(
    "Median county data center rate: "
    f"{cnty_df['avg_eff_prop_tax_rate'].iloc[:-1].median():.4%}"
)

# %%
# Save this DataFrame as a csv file in the data/WY directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/WY/{OUT_FILE}")

# %%
