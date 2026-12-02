"""
Code for replicating analyses for Alabama (AL) in DataCenterAtlas.org

Calculates average effective property tax rates by county for tax year 2024
(October 1, 2023 lien date; taxes due October 1, 2024) from Alabama
Department of Revenue (ALDOR), "2025 Annual Report" (fiscal year ended Sept.
30, 2025),
https://www.revenue.alabama.gov/wp-content/uploads/2025/12/2025-ALDOR-Annual-Report.pdf,
accessed Dec. 1, 2026, saved as data/AL/2025-ALDOR-Annual-Report.pdf. This is
the newest annual report ALDOR has published. The tables used were extracted
to CSV files by code/AL/al_extract_pdfs.py (pdftotext -layout plus a regex
parser; every column checked against the printed Total row):
- 2025-ALDOR-Annual-Report_net_assessed_val.csv: "Net Assessed Values After
  All Exemptions" by county and levying level (State, County, School,
  Municipal)
- 2025-ALDOR-Annual-Report_net_collections.csv: "Net Collections After All
  Exemptions" by county and levying level
- 2025-ALDOR-Annual-Report_abatements.csv: "Assessed Value of Abatements (Ad
  Valorem)" (information column only)
- 2025-ALDOR-Annual-Report_assessed_val_by_class.csv: "State Assessed Values
  by Class (Before exemptions and abatements)" (information column only)
- MILLS26-Final-11.16.26_state_mills.csv: the state levy ("TOTAL STATE",
  6.5 mills in every county) from ALDOR's October 2026 "Millage Rates" file
  (cross-check only)

Method: Tier B (sum of levies / assessed value, by level), 20/80 rule case 1.
For each county i and levying level l (state, county, school, municipal), the
average millage per dollar of net assessed value is collections / net
assessed value at that level (each level has its own exemptions and
abatements, so each has its own base). Municipal levies apply only inside
cities, so the municipal rate is weighted by the share of the county's net
assessed value that is inside a municipality:

    tau_i = C_state/AV_state + C_county/AV_county + C_school/AV_school
            + (C_muni/AV_muni) * (AV_muni/AV_county)

This is the assessed-value-weighted average tax rate across every overlapping
jurisdiction in the county. Under Ala. Const. art. XIV, sec. 217 (amend. 373)
and Code of Ala. sec. 40-8-1, commercial real property and business personal
property are both Class II, assessed at 20% of fair market value, and every
millage applies to both. So eff_rate_real = eff_rate_pers = 0.20 * tau_i and
the 20/80 weights drop out (case 1). See data/AL/README.md.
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
data_dir = os.path.join(proj_dir, "data", "AL")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2024
STATE_FIPS = 1
N_COUNTIES = 67  # Alabama has 67 counties
OUT_FILE = f"cnty_prop_tax_rates_al_{DATA_YEAR}.csv"
CLASS_II_RATIO = 0.20  # Code of Ala. sec. 40-8-1(b), Class II: 20% of FMV
STATE_MILLS = 6.5  # state levy in every county (ALDOR Millage Rates)
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# %%
# Read the extracted ALDOR tables. Each has exactly 67 county rows in the
# same alphabetical order (the printed Total rows were dropped during
# extraction after checking the column sums against them).
LEVELS = ["state", "county", "school", "muni"]
av_df = pd.read_csv(
    os.path.join(data_dir, "2025-ALDOR-Annual-Report_net_assessed_val.csv"),
    header=0,
    dtype={"county_name": str, **{f"{lv}_net_av": np.float64
                                  for lv in LEVELS}},
)
coll_df = pd.read_csv(
    os.path.join(data_dir, "2025-ALDOR-Annual-Report_net_collections.csv"),
    header=0,
    dtype={"county_name": str, "total_coll": np.float64,
           **{f"{lv}_coll": np.float64 for lv in LEVELS}},
)
abate_df = pd.read_csv(
    os.path.join(data_dir, "2025-ALDOR-Annual-Report_abatements.csv"),
    header=0,
    usecols=["county_name", "county_abated_av"],
    dtype={"county_name": str, "county_abated_av": np.float64},
)
class_df = pd.read_csv(
    os.path.join(
        data_dir, "2025-ALDOR-Annual-Report_assessed_val_by_class.csv"
    ),
    header=0,
    dtype={"county_name": str, "class_i_av": np.float64,
           "class_ii_av": np.float64, "class_iii_av": np.float64,
           "class_iv_av": np.float64},
)
mills_df = pd.read_csv(
    os.path.join(data_dir, "MILLS26-Final-11.16.26_state_mills.csv"),
    header=0,
    dtype={"county_name": str, "total_state_mills": np.float64},
)
assert (mills_df["total_state_mills"] == STATE_MILLS).all()

# County names: ALDOR writes "Dekalb" and, in some tables, "St Clair". The
# Census names are "DeKalb" and "St. Clair".
for df in [av_df, coll_df, abate_df, class_df]:
    df["county_name"] = df["county_name"].replace(
        {"Dekalb": "DeKalb", "St Clair": "St. Clair"}
    )
    assert len(df) == N_COUNTIES and df["county_name"].is_unique

print("DETAILS FOR av_df")
print(av_df.dtypes)
print(av_df.describe())
print("DETAILS FOR coll_df")
print(coll_df.dtypes)
print(coll_df.describe())

# %%
# Merge on county name
cnty_df = av_df.merge(coll_df, on="county_name", how="inner", validate="1:1")
cnty_df = cnty_df.merge(
    abate_df, on="county_name", how="inner", validate="1:1"
)
cnty_df = cnty_df.merge(
    class_df, on="county_name", how="inner", validate="1:1"
)
assert len(cnty_df) == N_COUNTIES, "County merge dropped rows"
assert not cnty_df.isna().any().any(), "NaNs after merge"

print("DETAILS FOR merged cnty_df")
print(cnty_df.dtypes)
print(cnty_df.keys())
print(cnty_df.head(10))
print(cnty_df.tail(10))

# %%
# Average millage by levying level: collections / net assessed value, in
# mills (dollars per $1,000 of assessed value).
for lv in LEVELS:
    cnty_df[f"{lv}_mills"] = (
        1000 * cnty_df[f"{lv}_coll"] / cnty_df[f"{lv}_net_av"]
    )
# Share of the county's net assessed value inside a municipality
cnty_df["muni_av_share"] = cnty_df["muni_net_av"] / cnty_df["county_net_av"]
assert (cnty_df["muni_av_share"] > 0).all()
assert (cnty_df["muni_av_share"] < 1).all()
cnty_df["tot_mills"] = (
    cnty_df["state_mills"] + cnty_df["county_mills"]
    + cnty_df["school_mills"]
    + cnty_df["muni_mills"] * cnty_df["muni_av_share"]
)
cnty_df["tax_rate_av"] = cnty_df["tot_mills"] / 1000

# Cross-check: the implied state millage (state collections / state net
# assessed value) should be close to the statutory 6.5 mills. Collections
# differ from levies by delinquencies, prior-year collections, and
# corrections, so allow +/- 1.6 mills county by county and +/- 0.1 statewide.
assert (cnty_df["state_mills"] - STATE_MILLS).abs().max() < 1.6
state_wide = 1000 * cnty_df["state_coll"].sum() / cnty_df["state_net_av"].sum()
print(f"Statewide implied state millage: {state_wide:.3f} (statutory 6.5)")
assert abs(state_wide - STATE_MILLS) < 0.1

# Information columns (not used in the rate):
# - abated_av_share: county-level assessed value under tax abatement as a
#   share of county assessed value before abatements.
# - class_ii_av_share: Class II (commercial, industrial, business personal
#   property, and other) share of gross assessed value.
cnty_df["abated_av_share"] = cnty_df["county_abated_av"] / (
    cnty_df["county_net_av"] + cnty_df["county_abated_av"]
)
cnty_df["class_ii_av_share"] = cnty_df["class_ii_av"] / cnty_df[
    ["class_i_av", "class_ii_av", "class_iii_av", "class_iv_av"]
].sum(axis=1)
# Comparison only: all collections / county net assessed value (mixes the
# level-specific exemption and abatement bases).
cnty_df["tot_coll_per_cnty_av_mills"] = (
    1000 * cnty_df["total_coll"] / cnty_df["county_net_av"]
)

print(cnty_df[["county_name", "state_mills", "county_mills", "school_mills",
               "muni_mills", "muni_av_share", "tot_mills"]].describe())

# %%
# Compute the average effective property tax rate on a representative data
# center with the 20/80 rule (code/all/cnty_tools.py). Real and business
# personal property are both Class II (20%) and every millage applies to
# both, so the class rates are equal (case 1).
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=CLASS_II_RATIO,
    tax_rate_real="tax_rate_av",
    assess_ratio_pers=CLASS_II_RATIO,
    tax_rate_pers="tax_rate_av",
)

# %%
# Attach Census county populations (pop_county), put the columns in the
# standard order, and append the population-weighted "Statewide" row.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=[
        "state_net_av", "county_net_av", "school_net_av", "muni_net_av",
        "state_coll", "county_coll", "school_coll", "muni_coll",
        "total_coll", "state_mills", "county_mills", "school_mills",
        "muni_mills", "muni_av_share", "tot_mills", "tax_rate_av",
        "county_abated_av", "abated_av_share", "class_ii_av_share",
        "tot_coll_per_cnty_av_mills",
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
# Save this DataFrame as a csv file in the data/AL directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/AL/{OUT_FILE}")
