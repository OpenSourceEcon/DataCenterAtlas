"""
Code for replicating analyses for Colorado (CO) in DataCenterAtlas.org

Calculates average effective property tax rates by county for property tax
year 2025 (taxes levied in 2025 and collected in 2026) from Colorado
Department of Local Affairs, Division of Property Taxation (DPT), "2025
Fifty-Fifth Annual Report to the Governor and the General Assembly," May 11,
2026 (revised June 24, 2026), linked from https://dpt.colorado.gov/annual-reports
(Google Drive file https://drive.google.com/file/d/1o7SdDlCCAR98_LLksjL0tOga84z6QWNJ/view),
accessed Dec. 1, 2026, saved as data/CO/2025 Fifty-Fifth Annual Report To the
Governor and the General Assembly.pdf.

Method: Tier B with the 20/80 rule, case 1.
- tau_i: the average combined (all-jurisdiction) mill levy in county i per
  dollar of assessed value of nonresidential property = (property tax revenue
  of the county, cities and towns, local college districts, and local
  improvement and service (special) districts) / county assessed value
  + school district revenue / school district assessed value. Starting in
  2025, residential property has two assessed values (6.25% of actual value
  for local governments, 7.05% for school districts; SB 24-233 and
  HB 24B-1001), so school revenue is divided by the larger school assessed
  value. Nonresidential property has one assessed value for both.
- AR = 0.27 for real and personal property alike: C.R.S. 39-1-104(1.9)(a),
  added by HB 24B-1001, sets the valuation for assessment of personal
  property and nonresidential real property at 27% of actual value for the
  2025 property tax year. Business personal property is taxable (about a
  $56,000 per-county threshold exemption in 2025-26, C.R.S. 39-3-119.5).

Inputs extracted from the Annual Report PDF (pdftotext -layout plus a regex
parser), checked against the totals printed in the PDF:
- 2025-Annual-Report_cnty_revenue.csv: printed pp. 1040-1041, "Property Tax
  Revenue by County for Schools, Local College Districts, Cities and Towns,
  Counties, and Local Improvement and Service Districts" (assessed value and
  revenue by type of jurisdiction, 2024 and 2025)
- 2025-Annual-Report_cnty_avg_levies.csv: printed pp. 1042-1043, "Assessed
  Valuation, Revenue And Average Levies by County" (published average levies,
  comparison only)
- 2025-Annual-Report_cnty_val_by_class.csv: printed pp. 214-215, "2025
  County Valuation by Classes" (assessed value by class, residential at the
  school district rate; its total is the school district assessed value)

Output: data/CO/cnty_prop_tax_rates_co_2025.csv. See data/CO/README.md.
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
data_dir = os.path.join(proj_dir, "data", "CO")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2025  # property tax year 2025 (taxes collected in 2026)
STATE_FIPS = 8
N_COUNTIES = 64  # 64 counties, including the City and County of Broomfield
# and the City and County of Denver
ASSESS_RATIO = 0.27  # C.R.S. 39-1-104(1.9)(a): nonresidential and personal
OUT_FILE = f"cnty_prop_tax_rates_co_{DATA_YEAR}.csv"
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# %%
# Read the extracted Annual Report tables. Each has exactly 64 county rows;
# the printed "Total" rows were left out of the CSV files and are checked
# below.
rev_df = pd.read_csv(
    os.path.join(data_dir, "2025-Annual-Report_cnty_revenue.csv"),
    dtype={"county_name": str},
)
lev_df = pd.read_csv(
    os.path.join(data_dir, "2025-Annual-Report_cnty_avg_levies.csv"),
    dtype={"county_name": str},
)
cls_df = pd.read_csv(
    os.path.join(data_dir, "2025-Annual-Report_cnty_val_by_class.csv"),
    dtype={"county_name": str},
)
for df in [rev_df, lev_df, cls_df]:
    assert len(df) == N_COUNTIES and df["county_name"].is_unique

# Totals printed in the PDF. The county and special district revenue totals
# on p. 1041 are cut off in the PDF cell ("$3,665,000,79", "$3,508,627,78"),
# so only their leading digits can be checked.
assert rev_df["assess_val_2025"].sum() == 187_094_482_819
assert rev_df["assess_val_2024"].sum() == 181_395_639_961
assert rev_df["rev_school_2025"].sum() == 8_468_721_068
assert rev_df["rev_college_2025"].sum() == 188_462_639
assert rev_df["rev_cities_2025"].sum() == 733_683_039
assert str(rev_df["rev_county_2025"].sum()).startswith("366500079")
assert str(rev_df["rev_spec_dist_2025"].sum()).startswith("350862778")
assert rev_df["rev_total_2025"].sum() == 16_564_495_322
assert rev_df["rev_total_2024"].sum() == 15_319_503_260
rev_cols = ["rev_school_2025", "rev_college_2025", "rev_cities_2025",
            "rev_county_2025", "rev_spec_dist_2025"]
assert (rev_df[rev_cols].sum(axis=1) == rev_df["rev_total_2025"]).all()
assert cls_df["av_total_school"].sum() == 199_131_743_601
assert cls_df["av_commercial"].sum() == 53_410_910_651
cls_cols = [c for c in cls_df.columns if c.startswith("av_")
            and c != "av_total_school"]
assert (cls_df[cls_cols].sum(axis=1) == cls_df["av_total_school"]).all()
assert lev_df["assess_val"].sum() == 187_094_482_819

print("DETAILS FOR rev_df")
print(rev_df.dtypes)
print(rev_df.describe())

# %%
# Merge the three tables on county name. The revenue table says
# "Adams County"; the other two say "Adams".
rev_df["county_name"] = rev_df["county_name"].str.replace(
    " County", "", regex=False
)
cnty_df = rev_df.merge(lev_df, on="county_name", how="inner",
                       validate="1:1")
cnty_df = cnty_df.merge(cls_df, on="county_name", how="inner",
                        validate="1:1")
assert len(cnty_df) == N_COUNTIES, "County merge dropped rows"
assert (cnty_df["assess_val"] == cnty_df["assess_val_2025"]).all()

# The average levies table (p. 1042) has the same revenue as the revenue
# table (p. 1040-1041) in every county but Broomfield, where it counts the
# City and County of Broomfield's single 28.968-mill levy ($70,298,967) twice
# (once as "Counties" and once as an unlabeled municipal line in the
# Broomfield summary, p. 518). Its printed statewide total revenue
# ($17,003,796,349) also exceeds the sum of its county rows by Broomfield's
# whole row. We use the revenue table.
rev_diff = cnty_df["rev_total"] - cnty_df["rev_total_2025"]
is_bf = cnty_df["county_name"] == "Broomfield"
assert (rev_diff[~is_bf].abs() <= 2).all()
assert rev_diff[is_bf].iloc[0] == 70_298_966  # county revenue, $1 rounding
assert abs(lev_df["rev_total"].sum() + 369_002_061 - 17_003_796_349) <= 2
# The published total average levy is revenue / assessed value (p. 1042)
assert np.allclose(cnty_df["rev_total"] / cnty_df["assess_val"] * 1000,
                   cnty_df["tot_avg_cnty_levy"], atol=1e-3)

# %%
# Average combined mill levy faced by nonresidential property.
# School districts levy on the school assessed value (residential at 7.05%);
# every other jurisdiction levies on the local government assessed value
# (residential at 6.25%). Nonresidential assessed value is the same in both.
cnty_df["nonschool_rev"] = cnty_df["rev_total_2025"] - cnty_df[
    "rev_school_2025"]
cnty_df["nonschool_levy_mills"] = (
    cnty_df["nonschool_rev"] / cnty_df["assess_val_2025"] * 1000
)
cnty_df["school_levy_mills"] = (
    cnty_df["rev_school_2025"] / cnty_df["av_total_school"] * 1000
)
cnty_df["comb_levy_mills"] = (
    cnty_df["nonschool_levy_mills"] + cnty_df["school_levy_mills"]
)
cnty_df["comb_levy_rate"] = cnty_df["comb_levy_mills"] / 1000
# Comparison: all revenue / local government assessed value, which is the
# DPT's "Total Average County Levy" (with Broomfield corrected)
cnty_df["all_rev_levy_mills"] = (
    cnty_df["rev_total_2025"] / cnty_df["assess_val_2025"] * 1000
)
# Diagnostic: the school levy we compute vs. the DPT's published "Average
# School Levy". They agree within 0.2 mills in all but a few small counties,
# where the DPT's school district tables are not consistent with the revenue
# table (see README).
school_gap = cnty_df["school_levy_mills"] - cnty_df["avg_school_levy"]
print("Counties where computed school levy differs from the published "
      "average school levy by more than 0.2 mills:")
print(cnty_df.assign(school_gap=school_gap).loc[
    school_gap.abs() > 0.2,
    ["county_name", "school_levy_mills", "avg_school_levy", "school_gap"]
].to_string())
# Check: school assessed value - local assessed value should be about
# residential school AV x (1 - 6.25/7.05) = 11.3% of residential school AV
res_gap_share = (
    (cnty_df["av_total_school"] - cnty_df["assess_val_2025"]) /
    cnty_df["av_residential_school"]
)
print("(School AV - local AV) / residential school AV, expected ~0.113:")
print(res_gap_share.describe())
assert abs(res_gap_share.median() - (1 - 6.25 / 7.05)) < 0.002

# %%
# 20/80 rule, case 1: commercial and industrial real property and business
# personal property are all assessed at 27% and face the same mill levies,
# so the weights do not change the rate.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=ASSESS_RATIO, tax_rate_real="comb_levy_rate",
    assess_ratio_pers=ASSESS_RATIO, tax_rate_pers="comb_levy_rate",
)

# %%
# Populations, Statewide row, standard column order, validation
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df, inputs=[
    "tif_incl", "assess_val_2025", "av_total_school", "av_residential_school",
    "av_commercial", "av_industrial", "rev_school_2025", "rev_college_2025",
    "rev_cities_2025", "rev_county_2025", "rev_spec_dist_2025",
    "rev_total_2025", "nonschool_levy_mills", "school_levy_mills",
    "comb_levy_mills", "all_rev_levy_mills", "avg_school_levy",
    "tot_avg_cnty_levy",
])
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
print(
    "Median county data center rate: "
    f"{cnty_df['avg_eff_prop_tax_rate'].iloc[:-1].median():.4%}"
)

# %%
# Save this DataFrame as a csv file in the data/CO directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/CO/{OUT_FILE}")

# %%
