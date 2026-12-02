"""
Code for replicating analyses for West Virginia (WV) in DataCenterAtlas.org

Calculates average effective property tax rates by county for the 2025 tax
year (fiscal year 2025-26, labeled 2026 under the fiscal-year-end rule) from
West Virginia Department of Revenue, Tax Division, "Classified Assessed
Valuations, Taxes Levied, 2025 Tax Year, Fiscal Year Ending June 30, 2026"
(ClassifiedAssessedValuations.TaxesLevied.2025.pdf),
https://tax.wv.gov/Documents/PropertyTax/2025/ClassifiedAssessedValuations.TaxesLevied.2025.pdf,
accessed Dec. 2, 2026. The two tables used were extracted from the PDF to
CSV by code/WV/wv_extract_pdfs.py (checked against every printed total).

Method: Tier B. For each county, the Class III levy rate (all property
outside municipalities: state + county + board of education regular, excess,
and bond levies) is Class III taxes levied / Class III assessed value. Every
Class III levy is countywide, so this is the statutory Class III rate.
Assessed value is 60% of appraised (market) value for all property (W. Va.
Code 11-3-1). The rate a representative data center pays is

    avg_eff_prop_tax_rate_i = 0.2 * 0.60 * tau_III_i
                              + 0.8 * 0.60 * 0.05 * tau_III_i

because servers and other tangible personal property directly used in a
high-technology business are valued at salvage value, 5% of original cost
(High-Technology Business Property Valuation Act, W. Va. Code 11-6J-2 and
11-6J-3). That provision applies by statute, with no application or local
approval, and the WV Treasury's Sept. 2026 data center analysis
(data/WV/DataCenterAnalysis.pdf) applies it to hyperscale data center
equipment. It is built into the rate as Montana's class 17 is; the rate
without it is kept as std_class_eff_rate. Class IV (inside municipalities,
adds municipal levies) versions are kept as comparison columns. See
data/WV/README.md.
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
data_dir = os.path.join(proj_dir, "data", "WV")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    REAL_SHARE, PERS_SHARE,
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2026  # tax year 2025, fiscal year ending June 30, 2026
STATE_FIPS = 54
N_COUNTIES = 55  # West Virginia has 55 counties and no county-equivalents
OUT_FILE = f"cnty_prop_tax_rates_wv_{DATA_YEAR}.csv"
SRC = "ClassifiedAssessedValuations.TaxesLevied.2025"
# Assessed value = 60% of appraised value for every class (W. Va. Code
# 11-3-1(a)).
ASSESS_RATIO = 0.60
# Salvage value = 5% of original cost (W. Va. Code 11-6J-2(2)) for servers
# and tangible personal property directly used in a high-technology business
# (11-6J-3). For new equipment, original cost = market value.
SALVAGE_SHARE = 0.05
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# %%
# Read the two extracted tables (55 county rows each; the printed TOTALS
# rows were dropped by the extract script after checking the column sums).
av_df = pd.read_csv(
    os.path.join(data_dir, SRC + "_av_all_property.csv"),
    header=0,
    usecols=["county_name", "c2_tot_av", "c3_dist_av", "c4_muni_av",
             "tot_taxable_av"],
    dtype={"county_name": str, "c2_tot_av": np.int64,
           "c3_dist_av": np.int64, "c4_muni_av": np.int64,
           "tot_taxable_av": np.int64},
)
tax_df = pd.read_csv(
    os.path.join(data_dir, SRC + "_taxes_all_property.csv"),
    header=0,
    usecols=["county_name", "c2_tax", "c3_tax", "c4_tax", "tot_tax"],
    dtype={"county_name": str, "c2_tax": np.int64, "c3_tax": np.int64,
           "c4_tax": np.int64, "tot_tax": np.int64},
)
assert len(av_df) == N_COUNTIES and len(tax_df) == N_COUNTIES
cnty_df = av_df.merge(tax_df, on="county_name", how="inner", validate="1:1")
assert len(cnty_df) == N_COUNTIES, "County merge dropped rows"
assert not cnty_df.isna().any().any(), "NaNs after merge"

# The Tax Division prints county names in upper case ("MCDOWELL").
cnty_df["county_name"] = cnty_df["county_name"].str.title()
cnty_df["county_name"] = cnty_df["county_name"].replace(
    {"Mcdowell": "McDowell"}
)

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.head(10))
print(cnty_df.tail(10))
print(cnty_df.describe())

# %%
# Levy rates per dollar of assessed value. Class III = outside
# municipalities (state, county, schools); Class IV = inside municipalities
# (the same levies plus municipal levies), averaged over the county's
# municipalities by Class IV assessed value.
cnty_df["class3_tax_rate"] = cnty_df["c3_tax"] / cnty_df["c3_dist_av"]
cnty_df["class4_tax_rate"] = cnty_df["c4_tax"] / cnty_df["c4_muni_av"]
cnty_df["all_prop_tax_rate"] = cnty_df["tot_tax"] / cnty_df["tot_taxable_av"]
# In dollars per $100 of assessed value, the unit WV uses.
cnty_df["class3_rate_per_100"] = 100 * cnty_df["class3_tax_rate"]
cnty_df["class4_rate_per_100"] = 100 * cnty_df["class4_tax_rate"]

# Check: value-weighted statewide averages equal the Tax Division's printed
# "Average Rate of Levy on Each $100 Assessed Valuation" for 2025 (p. 39):
# Class III 2.19, Class IV 2.95, all property 1.89.
sw3 = 100 * cnty_df["c3_tax"].sum() / cnty_df["c3_dist_av"].sum()
sw4 = 100 * cnty_df["c4_tax"].sum() / cnty_df["c4_muni_av"].sum()
swall = 100 * cnty_df["tot_tax"].sum() / cnty_df["tot_taxable_av"].sum()
print(f"Statewide avg levy per $100: III {sw3:.4f}, IV {sw4:.4f}, "
      f"all {swall:.4f}")
assert round(sw3, 2) == 2.19 and round(sw4, 2) == 2.95
assert round(swall, 2) == 1.89
# Class IV rates exceed Class III rates by the municipal levies.
assert (cnty_df["class4_tax_rate"] > cnty_df["class3_tax_rate"]).all()

# Cross-check with the State Auditor's 2025 levy rates (extracted from
# wvsao_LevyRates_2025_AllCounties.html by wv_extract_pdfs.py): the Class III
# rate is the sum of the county-wide levies (state, county, and board of
# education regular, excess, bond, and permanent improvement levies), in
# cents per $100. Comparison only.
sao_df = pd.read_csv(
    os.path.join(data_dir, "wvsao_LevyRates_2025_AllCounties.csv"),
    header=0,
    dtype={"county_name": str, "levying_body": str, "is_county_body": bool,
           "levy": str, "class1_cents": np.float64,
           "class34_cents": np.float64},
)
sao3 = (
    sao_df[sao_df["is_county_body"]]
    .groupby("county_name", as_index=False)["class34_cents"].sum()
    .rename(columns={"class34_cents": "sao_class3_rate_per_100"})
)
sao3["sao_class3_rate_per_100"] = sao3["sao_class3_rate_per_100"] / 100
sao3["county_name"] = sao3["county_name"].str.title().replace(
    {"Mcdowell": "McDowell"}
)
cnty_df = cnty_df.merge(sao3, on="county_name", how="left", validate="1:1")
assert cnty_df["sao_class3_rate_per_100"].notna().all()
sao_gap = (cnty_df["class3_rate_per_100"]
           / cnty_df["sao_class3_rate_per_100"] - 1)
print("Implied Class III rate vs. Auditor levy rates (relative gap):")
print(sao_gap.describe())
print(cnty_df.loc[sao_gap.abs() > 0.001,
                  ["county_name", "class3_rate_per_100",
                   "sao_class3_rate_per_100"]])
# 51 counties agree within 0.1%; Boone, Fayette, Hampshire, and Marion
# differ by 0.9%-2.1% (see data/WV/README.md).
assert (sao_gap.abs() <= 0.001).sum() == 51
assert (sao_gap.abs() <= 0.025).all()

# %%
# Data center rate with the 20/80 rule (code/all/cnty_tools.py), Class III,
# with 11-6J salvage valuation of the personal property:
#   avg_eff_prop_tax_rate_i = REAL_SHARE * 0.60 * tau_III_i
#                             + PERS_SHARE * 0.60 * 0.05 * tau_III_i
cnty_df["assess_ratio_pers_salvage"] = ASSESS_RATIO * SALVAGE_SHARE
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=ASSESS_RATIO,
    tax_rate_real="class3_tax_rate",
    assess_ratio_pers="assess_ratio_pers_salvage",
    tax_rate_pers="class3_tax_rate",
)
cnty_df = cnty_df.drop(columns="assess_ratio_pers_salvage")

# Comparison columns (not used by the web tool):
# std_class_eff_rate: Class III without salvage valuation (equipment at 60%
#   of market value like all other property; case 1).
# class4_eff_rate: Class IV (inside a municipality) with salvage valuation.
# class4_std_eff_rate: Class IV without salvage valuation.
# all_prop_eff_rate: all taxes levied / all taxable assessed value x 0.60
#   (all classes, incl. Class II residential and farm property).
cnty_df["std_class_eff_rate"] = ASSESS_RATIO * cnty_df["class3_tax_rate"]
cnty_df["class4_eff_rate"] = (
    REAL_SHARE * ASSESS_RATIO * cnty_df["class4_tax_rate"]
    + PERS_SHARE * ASSESS_RATIO * SALVAGE_SHARE * cnty_df["class4_tax_rate"]
)
cnty_df["class4_std_eff_rate"] = ASSESS_RATIO * cnty_df["class4_tax_rate"]
cnty_df["all_prop_eff_rate"] = ASSESS_RATIO * cnty_df["all_prop_tax_rate"]

# %%
# Attach Census county populations (pop_county) and county_fips, append the
# population-weighted "Statewide" row, and put the columns in order.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=["c3_dist_av", "c3_tax", "c4_muni_av", "c4_tax",
            "tot_taxable_av", "tot_tax", "class3_rate_per_100",
            "class4_rate_per_100", "sao_class3_rate_per_100",
            "class4_tax_rate", "all_prop_tax_rate",
            "std_class_eff_rate", "class4_eff_rate", "class4_std_eff_rate",
            "all_prop_eff_rate"],
)

# %%
# Validation checks (county rows only, plus the Statewide row)
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
cnty = cnty_df.iloc[:-1]
print("Median county data center rate: "
      f"{cnty['avg_eff_prop_tax_rate'].median():.4%}")
print("Median county std_class_eff_rate: "
      f"{cnty['std_class_eff_rate'].median():.4%}")
print("Median county class 4 rate: "
      f"{cnty['class4_eff_rate'].median():.4%}")
print(cnty[["county_name", "class3_rate_per_100", "class4_rate_per_100"]]
      .describe())

# %%
# Save this DataFrame as a csv file in the data/WV directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/WV/{OUT_FILE}")
# Then run the cross-state check from the repo root and explain any flags:
#   uv run python code/all/cross_state_stats.py --state WV

# %%
