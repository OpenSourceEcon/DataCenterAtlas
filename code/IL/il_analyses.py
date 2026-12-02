"""
Code for replicating analyses for Illinois (IL) in DataCenterAtlas.org

Calculates average effective property tax rates by county for tax year 2024
(taxes extended in 2024 on 2024 assessments, payable in 2025) from Illinois
Department of Revenue (IDOR), "Property Tax Statistics" 2024 tables,
https://tax.illinois.gov/research/taxstats/propertytaxstatistics.html,
accessed Dec. 2, 2026, all saved unmodified in data/IL/:
- y2024tbl11.xlsx: Table 11, "Comparison of Current Taxes Extended by Class
  of Property" (commercial and industrial extensions by county, all taxing
  districts, including TIF extensions and before enterprise zone abatements)
- y2024tbl15.xlsx: Table 15, "Comparison of Equalized Assessed Valuations by
  Class of Property" (commercial and industrial EAV by county, thousands of
  dollars, including TIF increment EAV)
- y2024tbl08.xlsx: Table 8, "Average Tax Rates, 2020 -- 2024" (published
  average rates by class, used only to check Table 11 / Table 15)
- y2024tbl3.pdf: IDOR "PTAX Sales Ratio and Equalization Table 3, 2024 Final
  Equalization Factors", extracted by code/IL/il_extract_pdfs.py into
  y2024tbl3_final_equalization_factors.csv
- classcode.pdf: Cook County Assessor's Office, "Definitions for the
  Classifications of Real Property" (Class 5A commercial and 5B industrial at
  a 25% level of assessment)

Method: Tier B. The tax rate per dollar of EAV on commercial property is
    tau_comm_i = commercial taxes extended_i / commercial EAV_i,
the commercial-EAV-weighted average of the composite rates of every
overlapping district (county, township, road district, municipality, school,
community college, park, library, fire, sanitary, forest preserve, and other
special districts). EAV per dollar of market value (AR_real) is
    - outside Cook County: IDOR's 2024 "equalized average" level of assessment
      (3-year sales-ratio level x final equalization factor), which the state
      multiplier sets at or within 1% of the statutory 33 1/3%;
    - Cook County: 0.25 (Class 5A commercial level of assessment, Cook County
      classification ordinance) x the 2024 Cook equalization factor 3.0355.

20/80 data center rule, case 3: Illinois abolished ad valorem taxes on
personal property by Jan. 1, 1979 (Ill. Const. 1970, art. IX, sec. 5(c)) and
replaced the revenue with the Personal Property Replacement Income Tax
(35 ILCS 5/201(c)-(d)), so
    avg_eff_prop_tax_rate_i = 0.2 * AR_real_i * tau_comm_i.
See data/IL/README.md.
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
data_dir = os.path.join(proj_dir, "data", "IL")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2024
STATE_FIPS = 17
N_COUNTIES = 102
OUT_FILE = f"cnty_prop_tax_rates_il_{DATA_YEAR}.csv"
# Cook County Class 5A (commercial) and 5B (industrial) level of assessment:
# 25% of market value. Cook County Assessor's Office, "Definitions for the
# Classifications of Real Property," section III, "Commercial and Industrial
# Assessment Classes (25% level of assessment),"
# https://prodassets.cookcountyassessoril.gov/s3fs-public/form_documents/classcode.pdf
# (saved as data/IL/classcode.pdf), accessed Dec. 2, 2026.
COOK_COMM_LOA = 0.25

# %%
# Read the IDOR Property Tax Statistics tables. In Tables 8, 11, and 15 the
# rows above the counties are the title, column headers, and the Statewide,
# Cook County, Collar Counties, and Rest of State summary rows, then a blank
# row; the 102 counties follow in alphabetical order (Excel rows 10-111, so
# skiprows=9). nrows=N_COUNTIES drops the footnotes. The column after
# Commercial holds the footnote flags "(1" (includes TIF) and "(1*"
# (includes TIF and enterprise zone abatements).
cls_names = [
    "county_name", "tot", "res", "res_pct", "farm_a", "farm_a_pct", "farm_b",
    "farm_b_pct", "comm", "comm_pct", "flag", "ind", "ind_pct", "rr",
    "rr_pct", "min", "min_pct",
]
read_kw = dict(header=None, skiprows=9, nrows=N_COUNTIES, names=cls_names,
               usecols="A:Q", dtype={"county_name": str, "flag": str})
ext_df = pd.read_excel(os.path.join(data_dir, "y2024tbl11.xlsx"), **read_kw)
eav_df = pd.read_excel(os.path.join(data_dir, "y2024tbl15.xlsx"), **read_kw)
# Statewide rows (Excel row 5) for checking the county sums.
sw_kw = dict(header=None, skiprows=4, nrows=1, names=cls_names,
             usecols="A:Q", dtype={"county_name": str, "flag": str})
ext_sw = pd.read_excel(os.path.join(data_dir, "y2024tbl11.xlsx"), **sw_kw)
eav_sw = pd.read_excel(os.path.join(data_dir, "y2024tbl15.xlsx"), **sw_kw)
assert ext_sw["county_name"].iloc[0] == "Statewide"
assert eav_sw["county_name"].iloc[0] == "Statewide"

# Table 8: published average tax rates (percent of EAV) by class, 2024.
rate_df = pd.read_excel(
    os.path.join(data_dir, "y2024tbl08.xlsx"), header=None, skiprows=9,
    nrows=N_COUNTIES, usecols="A:J",
    names=["county_name", "tot_rate_pct_t8", "res_rate_pct_t8", "farm_a_t8",
           "farm_b_t8", "comm_rate_pct_t8", "flag", "ind_rate_pct_t8",
           "rr_t8", "min_t8"],
    dtype={"county_name": str, "flag": str},
)
# IDOR 2024 levels of assessment and equalization factors (extracted).
eq_df = pd.read_csv(
    os.path.join(data_dir, "y2024tbl3_final_equalization_factors.csv"),
    usecols=["county_name", "loa_3yr_avg_pct", "equal_factor_2024",
             "equalized_avg_loa_pct"],
    dtype={"county_name": str, "loa_3yr_avg_pct": np.float64,
           "equal_factor_2024": np.float64,
           "equalized_avg_loa_pct": np.float64},
)

for df in [ext_df, eav_df, rate_df, eq_df]:
    df["county_name"] = df["county_name"].str.strip()
    assert len(df) == N_COUNTIES and df["county_name"].is_unique
# The IDOR tables use the same county names, except that the sales ratio
# table spells "La Salle" (Census: LaSalle). Table 15 sorts "Mc" names after
# "Marshall" while Tables 8 and 11 sort them before "Macon", so the tables
# are merged on county_name, never by position.
eq_df["county_name"] = eq_df["county_name"].replace({"La Salle": "LaSalle"})
for df in [eav_df, rate_df, eq_df]:
    assert set(df["county_name"]) == set(ext_df["county_name"]), (
        set(df["county_name"]) ^ set(ext_df["county_name"])
    )

print("DETAILS FOR ext_df (Table 11)")
print(ext_df.dtypes)
print(ext_df.head(10))
print(ext_df.tail(10))
print(ext_df.describe())
print("DETAILS FOR eav_df (Table 15, thousands of dollars)")
print(eav_df.head(10))
print(eav_df.describe())

# %%
# Check the extraction against the printed Statewide rows. Table 15 is in
# thousands of dollars, so its county sums can differ from the printed total
# by rounding.
for c in ["tot", "comm", "ind"]:
    assert abs(ext_df[c].sum() - ext_sw[c].iloc[0]) < 5, c
    assert abs(eav_df[c].sum() - eav_sw[c].iloc[0]) <= 60, (
        c, eav_df[c].sum(), eav_sw[c].iloc[0]
    )

# %%
# Build the county DataFrame by merging the tables on county_name.
cnty_df = pd.DataFrame({
    "county_name": ext_df["county_name"],
    "tot_ext": ext_df["tot"].astype(np.float64),
    "comm_ext": ext_df["comm"].astype(np.float64),
    "ind_ext": ext_df["ind"].astype(np.float64),
})
eav_cols = pd.DataFrame({
    "county_name": eav_df["county_name"],
    "tot_eav": eav_df["tot"].astype(np.float64) * 1000,
    "comm_eav": eav_df["comm"].astype(np.float64) * 1000,
    "ind_eav": eav_df["ind"].astype(np.float64) * 1000,
})
for df in [
    eav_cols,
    rate_df[["county_name", "tot_rate_pct_t8", "comm_rate_pct_t8",
             "ind_rate_pct_t8"]],
    eq_df,
]:
    cnty_df = cnty_df.merge(df, on="county_name", how="inner",
                            validate="1:1")
assert len(cnty_df) == N_COUNTIES
assert not cnty_df.isna().any().any(), "NaNs after merge"
for c in ["tot_rate_pct_t8", "comm_rate_pct_t8", "ind_rate_pct_t8"]:
    cnty_df[c] = cnty_df[c].astype(np.float64)
assert (cnty_df["comm_eav"] > 0).all() and (cnty_df["comm_ext"] > 0).all()

# Tax rate per dollar of EAV: commercial (used), industrial and all property
# (comparison only).
cnty_df["comm_tax_rate_eav"] = cnty_df["comm_ext"] / cnty_df["comm_eav"]
cnty_df["ind_tax_rate_eav"] = np.where(
    cnty_df["ind_eav"] > 0, cnty_df["ind_ext"] / cnty_df["ind_eav"], np.nan
)
cnty_df["tot_tax_rate_eav"] = cnty_df["tot_ext"] / cnty_df["tot_eav"]
# Check against IDOR's published Table 8 average rates (percent, rounded to
# 0.01): Table 11 extensions / Table 15 EAV reproduce them for the total,
# commercial, and industrial classes, which also confirms that the tables
# line up county by county after the merge. Table 15 EAV is rounded to
# thousands of dollars, so the industrial check skips the counties with less
# than $10 million of industrial EAV (e.g., Calhoun's $1,000), where rounding
# alone moves the rate by more than 0.03 points.
big_ind = cnty_df["ind_eav"] >= 10e6
for mine, t8, rows in [
    ("tot_tax_rate_eav", "tot_rate_pct_t8", cnty_df.index),
    ("comm_tax_rate_eav", "comm_rate_pct_t8", cnty_df.index),
    ("ind_tax_rate_eav", "ind_rate_pct_t8", cnty_df.index[big_ind]),
]:
    diff = (cnty_df.loc[rows, mine] * 100 - cnty_df.loc[rows, t8]).dropna()
    print(f"Max |Table 11/15 - Table 8| {mine}: {diff.abs().max():.4f}"
          " percentage points")
    assert diff.abs().max() < 0.03, cnty_df.loc[diff.abs().idxmax()]
cnty_df = cnty_df.drop(columns=["tot_rate_pct_t8", "ind_rate_pct_t8"])

# EAV per dollar of market value for commercial property (AR_real).
is_cook = cnty_df["county_name"] == "Cook"
assert is_cook.sum() == 1
cnty_df["assess_ratio_comm"] = cnty_df["equalized_avg_loa_pct"] / 100
cnty_df.loc[is_cook, "assess_ratio_comm"] = (
    COOK_COMM_LOA * cnty_df.loc[is_cook, "equal_factor_2024"]
)
print("Cook commercial EAV / market value:",
      cnty_df.loc[is_cook, "assess_ratio_comm"].iloc[0])

# %%
# 20/80 rule, case 3 (no tax on personal property in Illinois):
#   avg_eff_prop_tax_rate_i = REAL_SHARE * AR_real_i * tau_comm_i
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real="assess_ratio_comm",
    tax_rate_real="comm_tax_rate_eav",
    assess_ratio_pers=0.0,
    tax_rate_pers="comm_tax_rate_eav",
)

# Comparison columns (not used by the web tool):
# - cook_at_eq_avg_avg_eff_rate: the data center rate if Cook commercial
#   property were at the county's all-property equalized level (33.33%)
#   instead of 25% x 3.0355; identical to the main rate outside Cook.
# - ind_avg_eff_rate: the rate using the industrial class's average tax rate
#   (a data center classed as industrial). Counties with no industrial EAV
#   get the commercial rate.
# - all_prop_avg_eff_rate: the rate using total extensions / total EAV, which
#   mixes in residential property net of homestead exemptions.
cnty_df["cook_at_eq_avg_avg_eff_rate"] = (
    0.2 * cnty_df["equalized_avg_loa_pct"] / 100
    * cnty_df["comm_tax_rate_eav"]
)
cnty_df["ind_avg_eff_rate"] = (
    0.2 * cnty_df["assess_ratio_comm"]
    * cnty_df["ind_tax_rate_eav"].fillna(cnty_df["comm_tax_rate_eav"])
)
cnty_df["all_prop_avg_eff_rate"] = (
    0.2 * cnty_df["assess_ratio_comm"] * cnty_df["tot_tax_rate_eav"]
)
cnty_df["ind_tax_rate_eav"] = cnty_df["ind_tax_rate_eav"].fillna(
    cnty_df["comm_tax_rate_eav"]
)

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.head(10))
print(cnty_df.describe())

# %%
# Attach Census county populations (pop_county) and county_fips, append the
# population-weighted "Statewide" row, and put the columns in the standard
# order. Every IDOR county name matches its Census name after normalization
# ("DeWitt" = "De Witt", "LaSalle", "St. Clair").
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=[
        "comm_ext", "comm_eav", "comm_tax_rate_eav", "comm_rate_pct_t8",
        "ind_ext", "ind_eav", "ind_tax_rate_eav", "tot_ext", "tot_eav",
        "tot_tax_rate_eav", "loa_3yr_avg_pct", "equal_factor_2024",
        "equalized_avg_loa_pct",
        "cook_at_eq_avg_avg_eff_rate", "ind_avg_eff_rate",
        "all_prop_avg_eff_rate",
    ],
)

# %%
# Validation checks (county rows only, plus the Statewide row)
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
assert (cnty_df["eff_rate_pers"] == 0).all()
cnty = cnty_df.iloc[:-1]
print(
    "Median county data center rate: "
    f"{cnty['avg_eff_prop_tax_rate'].median():.4%}"
)
print("Statewide rate excluding Cook (pop-weighted): "
      f"""{np.average(cnty.loc[cnty['county_name'] != 'Cook',
                                'avg_eff_prop_tax_rate'],
                       weights=cnty.loc[cnty['county_name'] != 'Cook',
                                        'pop_county']):.4%}""")

# %%
# Save this DataFrame as a csv file in the data/IL directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/IL/{OUT_FILE}")
# Then run the cross-state check from the repo root and explain any flags:
#   uv run python code/all/cross_state_stats.py --state IL

# %%
