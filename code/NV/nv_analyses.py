"""
Code for replicating analyses for Nevada (NV) in DataCenterAtlas.org, using
only official State of Nevada documents.

Calculates average effective property tax rates by county for FY 2026-27
from Nevada Department of Taxation, Division of Local Government Services,
"Property Tax Rates for Nevada Local Governments, Fiscal Year 2026-2027"
(the "Redbook"), certified by the Nevada Tax Commission June 25, 2026,
https://tax.nv.gov/wp-content/uploads/2026/06/FY-2026-2027-Tax-Levied-Revised-page-iii.pdf,
accessed Dec. 1, 2026, saved as
data/NV/FY-2026-2027-Tax-Levied-Revised-page-iii.pdf.

Method: Tier B with the 20/80 rule, case 1.
- tau_i: the average combined (all-jurisdiction) tax rate per dollar of
  assessed value in county i = total projected property tax revenue (schools,
  county, cities, towns, special districts including redevelopment agencies,
  and the State) / (total assessed value + redevelopment agency incremental
  assessed value). This reproduces the Redbook's "Average Co. Wide Tax Rate"
  to four decimals in 16 of 17 counties; Clark County's published figure
  (2.9656) is below its components (3.0081) and is kept only for comparison.
- AR = 0.35 for real and personal property alike: Nevada assesses all
  property at 35% of taxable value (NRS 361.225). For a new data center,
  taxable value is close to cost (land at full cash value, improvements at
  replacement cost new, equipment at acquisition cost), so AR * tau is the
  tax per dollar of market value.

Inputs extracted from the Redbook PDF (pdftotext -layout plus a regex
parser), checked against the PDF's printed totals:
- FY-2026-2027-Tax-Levied_cnty_summary.csv: page II, "Property Tax
  Distribution for FY 2026-2027" (assessed value, projected revenue by type,
  and the published average county-wide tax rates)
- FY-2026-2027-Tax-Levied_rda_incremental.csv: Section E, redevelopment
  agency incremental assessed values and the county each is excluded from

Output: data/NV/cnty_prop_tax_rates_nv_2027.csv. See data/NV/README.md.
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
data_dir = os.path.join(proj_dir, "data", "NV")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns,
    validate_cnty_df
)

DATA_YEAR = 2027  # FY 2026-27, labeled by the year it ends
STATE_FIPS = 32
N_COUNTIES = 17  # 16 counties plus Carson City
ASSESS_RATIO = 0.35  # NRS 361.225: 35% of taxable value, all property
OUT_FILE = f"cnty_prop_tax_rates_nv_{DATA_YEAR}.csv"

# %%
# Read the extracted Redbook tables
sum_df = pd.read_csv(
    os.path.join(data_dir, "FY-2026-2027-Tax-Levied_cnty_summary.csv"),
    dtype={"county_name": str},
)
rda_df = pd.read_csv(
    os.path.join(data_dir, "FY-2026-2027-Tax-Levied_rda_incremental.csv"),
    dtype={"agency": str, "county_name": str},
)
assert len(sum_df) == N_COUNTIES
# Printed totals on Redbook page II and in its footnote
assert sum_df["tot_assess_val"].sum() == 222_121_132_050
assert abs(sum_df["rev_total"].sum() - 7_199_930_417) <= 5  # rounding
assert rda_df["incremental_assess_val"].sum() == 9_490_141_418
rev_cols = ["rev_schools", "rev_counties", "rev_cities", "rev_towns",
            "rev_spec_dist", "rev_state"]
assert np.allclose(sum_df[rev_cols].sum(axis=1), sum_df["rev_total"],
                   atol=5)

print("DETAILS FOR sum_df")
print(sum_df.dtypes)
print(sum_df.describe())

# %%
# Add each county's redevelopment agency incremental assessed value. The
# Redbook excludes it from the county's assessed value but includes the
# agencies' tax revenue in the special districts column.
rda_cnty = (
    rda_df.groupby("county_name", as_index=False)["incremental_assess_val"]
    .sum().rename(columns={"incremental_assess_val": "rda_incr_assess_val"})
)
cnty_df = sum_df.merge(rda_cnty, on="county_name", how="left",
                       validate="1:1")
assert rda_cnty["county_name"].isin(sum_df["county_name"]).all()
cnty_df["rda_incr_assess_val"] = cnty_df["rda_incr_assess_val"].fillna(0)

cnty_df["avg_cnty_wide_tax_rate"] = (
    cnty_df["rev_total"] /
    (cnty_df["tot_assess_val"] + cnty_df["rda_incr_assess_val"])
)
# Check against the published Redbook averages (percent per $ of AV)
diff = (cnty_df["avg_cnty_wide_tax_rate"] * 100 -
        cnty_df["avg_cnty_wide_tax_rate_2627"]).abs()
print("Computed vs. published average county-wide rate (pct points):")
print(cnty_df.assign(diff=diff)[
    ["county_name", "avg_cnty_wide_tax_rate_2627", "diff"]
].to_string())
assert (diff[cnty_df["county_name"] != "Clark"] < 1e-4).all()

# %%
# 20/80 rule, case 1: the same 35% assessment ratio and combined rates apply
# to real and personal property, so the weights do not change the rate.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=ASSESS_RATIO, tax_rate_real="avg_cnty_wide_tax_rate",
    assess_ratio_pers=ASSESS_RATIO, tax_rate_pers="avg_cnty_wide_tax_rate",
)

# %%
# Populations, Statewide row, standard column order, validation
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df, inputs=[
    "tot_assess_val", "rda_incr_assess_val"] + rev_cols + [
    "rev_total", "avg_cnty_wide_tax_rate_2627", "avg_cnty_wide_tax_rate_2526",
    "avg_cnty_wide_tax_rate",
])
validate_cnty_df(cnty_df, N_COUNTIES)

# %%
# Save this DataFrame as a csv file in the data/NV directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/NV/{OUT_FILE}")

# %%
