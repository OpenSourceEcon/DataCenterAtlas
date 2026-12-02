"""
Code for replicating analyses for the District of Columbia (DC) in
DataCenterAtlas.org

Calculates the average effective property tax rate on a representative data
center in the District of Columbia's single county-equivalent (FIPS 11001)
for tax year 2027 (real property tax year Oct. 1, 2026 - Sept. 30, 2027;
personal property tax year July 1, 2026 - June 30, 2027). The District is
one taxing jurisdiction: there are no separate county, municipal, school, or
special district levies, so the statutory District rates are the whole rate.

Method: Tier C (statutory rates; assessment at 100% of market value), 20/80
rule, case 2 (real and personal property taxed at different rates):

    avg_eff_prop_tax_rate = 0.2 * AR_real * tau_real + 0.8 * AR_pers * tau_pers
    AR_real = AR_pers = 1
    tau_real = $1.89 per $100: Class 2 (commercial and industrial) rate for
               a property assessed above $10 million. The Class 2 tiers apply
               to the WHOLE assessed value, not marginally (D.C. Code
               47-812(b-9)(2)(C)), so for a data center's land and buildings
               (well above $10 million) $1.89 is both the marginal and the
               average rate.
    tau_pers = $3.40 per $100 of business tangible personal property value
               above a $225,000 exclusion (D.C. Code 47-1522(a)). The
               exclusion is negligible for a data center, so we use $3.40.

Sources (all accessed Dec. 2, 2026):
- D.C. Code 47-812 (real property tax rates), https://code.dccouncil.gov/us/dc/council/code/sections/47-812
- D.C. Code 47-1522 (personal property tax rate and exclusion), https://code.dccouncil.gov/us/dc/council/code/sections/47-1522
- D.C. Code 47-1523 (personal property valuation), https://code.dccouncil.gov/us/dc/council/code/sections/47-1523
- OTR, "Real Property Tax Rates," https://otr.cfo.dc.gov/page/real-property-tax-rates
  (saved as data/DC/real-property-tax-rates.html)
- OCFO, FY 2025 ACFR, Revenue Capacity, Exhibit S-2C "Major Tax Rates"
  (data/DC/FY 2025 ACFR 021826_ADA Compliant_Revenue Capacity.pdf, extracted
  by code/DC/dc_extract_pdfs.py), used to check the hard-coded rates.
- OCFO, Fiscal Impact Statement, "Fiscal Year 2027 Budget Support Act of
  2026," July 7, 2026 (data/DC/FIS Fiscal Year 2027 Budget Support Act of
  2026.pdf), p. 75: "$3.40 per $100 of assessed value over $225,000."
See data/DC/README.md.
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
data_dir = os.path.join(proj_dir, "data", "DC")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    REAL_SHARE, PERS_SHARE, add_20_80_rates, add_pop_and_statewide,
    order_columns, validate_cnty_df
)

DATA_YEAR = 2027
STATE_FIPS = 11
N_COUNTIES = 1  # one county-equivalent: District of Columbia (11001)
OUT_FILE = f"cnty_prop_tax_rates_dc_{DATA_YEAR}.csv"
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py. They are imported above only for
# the representative-value comparison columns below.

# %%
# Statutory rates, hard-coded because the sources are web pages (statute and
# OTR rate page), accessed Dec. 2, 2026.
# D.C. Code 47-812(b-9)(2)(C), https://code.dccouncil.gov/us/dc/council/code/sections/47-812
# and OTR, https://otr.cfo.dc.gov/page/real-property-tax-rates: "the sum of
# the real property tax rates and special real property tax rates for taxable
# Class 2 Properties ... beginning October 1, 2018, and each tax year
# thereafter shall be: (i) $1.65 for each $100 of assessed value if the real
# property's assessed value is not greater than $5 million; (ii) $1.77 ...
# greater than $5,000,000 but not greater than $10 million; or (iii) $1.89
# ... greater than $10 million." The last amendment of 47-812 is D.C. Law
# 26-41 (Oct. 1, 2025); the FY 2027 Budget Support Act (D.C. Law 26-189,
# Oct. 2, 2026) did not change it, so these rates apply in TY 2027.
CLASS2_RATE_LE_5M = 1.65  # $ per $100, assessed value <= $5 million
CLASS2_RATE_5M_10M = 1.77  # $ per $100, $5 million < value <= $10 million
CLASS2_RATE_GT_10M = 1.89  # $ per $100, value > $10 million
CLASS2_TIER_1 = 5_000_000
CLASS2_TIER_2 = 10_000_000
# D.C. Code 47-1522(a), https://code.dccouncil.gov/us/dc/council/code/sections/47-1522:
# "The rate of tax shall be $3.40 for each $100 of value of the taxable
# personal property, in excess of $225,000 in value."
PP_RATE = 3.40  # $ per $100 of current value
PP_EXCLUSION = 225_000
# Assessment: real property at 100% of estimated market value (D.C. Code
# 47-820(a)(3); ACFR Exhibit S-2A note "Assessed value is 100% of estimated
# market value"). Personal property at "current value" = original cost less
# straight-line depreciation (47-1523(a); computers 30% a year to a 10%
# floor, 47-1523(b)), which we treat as market value, as in VA and TX.
AR_REAL = 1.0
AR_PERS = 1.0

# Representative total data center market values for comparison columns.
REP_VALUE_LARGE = 100_000_000  # $20M real, $80M personal
REP_VALUE_SMALL = 25_000_000  # $5M real (lowest Class 2 tier), $20M pers


def class2_rate(real_value):
    """Class 2 rate ($ per $100) on the whole assessed value (not marginal)."""
    if real_value <= CLASS2_TIER_1:
        return CLASS2_RATE_LE_5M
    if real_value <= CLASS2_TIER_2:
        return CLASS2_RATE_5M_10M
    return CLASS2_RATE_GT_10M


def dc_avg_eff_rate(total_value):
    """Tax / market value on a data center of total_value, 20/80 split,
    with the whole-value Class 2 tier and the $225,000 PP exclusion."""
    real_val = REAL_SHARE * total_value
    pers_val = PERS_SHARE * total_value
    tax = (class2_rate(AR_REAL * real_val) / 100 * AR_REAL * real_val
           + PP_RATE / 100 * max(AR_PERS * pers_val - PP_EXCLUSION, 0.0))
    return tax / total_value


# %%
# Official check: the hard-coded rates must equal the FY 2025 ACFR Exhibit
# S-2C rates (extracted by code/DC/dc_extract_pdfs.py). The FY 2025 row is
# the newest; the statute shows no change since.
acfr_df = pd.read_csv(
    os.path.join(data_dir,
                 "FY 2025 ACFR 021826_ADA Compliant_Revenue Capacity_S-2C.csv"),
    header=0, dtype=str,
)
print("DETAILS FOR acfr_df (ACFR Exhibit S-2C, $ per $100)")
print(acfr_df.to_string())
acfr_2025 = acfr_df[acfr_df["fiscal_year"] == "2025"].iloc[0]
comm_tiers = [float(x) for x in acfr_2025["comm_improved"].split("/")[:3]]
assert comm_tiers == [CLASS2_RATE_LE_5M, CLASS2_RATE_5M_10M,
                      CLASS2_RATE_GT_10M], comm_tiers
assert float(acfr_2025["personal"]) == PP_RATE
# The Class 2 tier structure has been the same since FY 2019
assert (acfr_df.loc[acfr_df["fiscal_year"] >= "2019", "comm_improved"]
        == acfr_2025["comm_improved"]).all()

# %%
# Build the one-row county DataFrame. Pass county_fips explicitly so
# add_pop_and_statewide() merges on FIPS, not on the name.
cnty_df = pd.DataFrame({
    "county_name": ["District of Columbia"],
    "county_fips": ["11001"],
    "class2_rate_le_5m": [CLASS2_RATE_LE_5M],
    "class2_rate_5m_10m": [CLASS2_RATE_5M_10M],
    "class2_rate_gt_10m": [CLASS2_RATE_GT_10M],
    "pers_prop_rate": [PP_RATE],
    "pers_prop_exclusion": [float(PP_EXCLUSION)],
})
# Rates per dollar of assessed value
cnty_df["tax_rate_real_in"] = cnty_df["class2_rate_gt_10m"] / 100
cnty_df["tax_rate_pers_in"] = cnty_df["pers_prop_rate"] / 100
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=AR_REAL,
    tax_rate_real="tax_rate_real_in",
    assess_ratio_pers=AR_PERS,
    tax_rate_pers="tax_rate_pers_in",
)

# Comparison columns (not used by the web tool):
# - avg_eff_rate_rep_100m: exact tax / value on a $100 million data center
#   ($20M real at $1.89, $80M personal less the $225,000 exclusion)
# - avg_eff_rate_rep_25m: a $25 million data center whose $5M real property
#   falls in the lowest Class 2 tier ($1.65)
# - avg_eff_rate_class2_low: statutory rates with the $1.65 tier
cnty_df["avg_eff_rate_rep_100m"] = dc_avg_eff_rate(REP_VALUE_LARGE)
cnty_df["avg_eff_rate_rep_25m"] = dc_avg_eff_rate(REP_VALUE_SMALL)
cnty_df["avg_eff_rate_class2_low"] = (
    REAL_SHARE * AR_REAL * cnty_df["class2_rate_le_5m"] / 100
    + PERS_SHARE * AR_PERS * cnty_df["pers_prop_rate"] / 100
)
# As the value grows, the exact rate approaches the statutory rate
assert np.isclose(dc_avg_eff_rate(1e12), cnty_df["avg_eff_prop_tax_rate"][0])
cnty_df = cnty_df.drop(columns=["tax_rate_real_in", "tax_rate_pers_in"])

print("DETAILS FOR cnty_df")
print(cnty_df.T.to_string())

# %%
# Attach the Census population (pop_county), append the population-weighted
# "Statewide" row (FIPS 11000; identical to the one county row), and put the
# columns in the standard order.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=["class2_rate_le_5m", "class2_rate_5m_10m", "class2_rate_gt_10m",
            "pers_prop_rate", "pers_prop_exclusion", "avg_eff_rate_rep_100m",
            "avg_eff_rate_rep_25m", "avg_eff_rate_class2_low"],
)

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert cnty_df["county_fips"].tolist() == ["11001", "11000"]
assert np.isclose(cnty_df["avg_eff_prop_tax_rate"].iloc[0],
                  0.2 * 0.0189 + 0.8 * 0.0340)
num_cols = cnty_df.columns.drop(["county_name", "county_fips", "pop_county"])
assert np.allclose(cnty_df[num_cols].iloc[0].astype(float),
                   cnty_df[num_cols].iloc[1].astype(float))
print(cnty_df.T.to_string())

# %%
# Save this DataFrame as a csv file in the data/DC directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/DC/{OUT_FILE}")
# Then run the cross-state check from the repo root and explain any flags:
#   uv run python code/all/cross_state_stats.py --state DC

# %%
