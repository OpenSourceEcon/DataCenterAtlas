"""
Code for replicating analyses for South Dakota (SD) in DataCenterAtlas.org

Calculates average effective property tax rates by county for taxes payable
in 2024 (2023 assessments) from South Dakota Department of Revenue (DOR),
Property Tax Division, "Property Tax Statistical Report, Fiscal Year 2024,"
https://dor.sd.gov/media/3xhlmxbl/2024property-tax-statistical-report.pdf,
accessed Dec. 2, 2026, saved unmodified as
data/SD/2024property-tax-statistical-report.pdf. This is the newest edition
DOR has posted as of Dec. 2, 2026.

The script reads two CSV files that code/SD/sd_extract_pdfs.py extracted
from that PDF (pdftotext -layout plus regular expressions, checked against
the report's own totals and identities):
- 2024property-tax-statistical-report_county_recap.csv: "2023 Recap
  Information - Taxes Payable 2024," one page per county: taxable valuation
  and the amount of tax for all purposes by property class, inside and
  outside corporate limits, plus township, secondary road, and city totals.
- 2024property-tax-statistical-report_municipalities.csv: "Municipalities -
  Valuations, Levies, and Taxes - 2023 Pay 2024": taxable valuation and the
  city, county, and school levies of every municipality x school district.

Method: Tier B. South Dakota's non-agricultural, non-owner-occupied class,
"other property" (commercial, industrial, and rental residential property),
pays the school district's non-ag levy plus the county, city/town, township,
and special district levies. The county's tax rate per dollar of taxable
value on that class is
    tau_i = (other taxes inside + outside corporate limits)
            / (other taxable value inside + outside corporate limits),
which counts every overlapping levy (county, school, city/town, township,
secondary road, rural fire, ambulance, water development, sanitary, TIF).

Data-quality fallback: in six counties (Hamlin, Hand, Jerauld, McPherson,
Tripp, Union) the county page's "other" taxes are inconsistent with the
county's own levies (the page rate differs by more than 15% from a rate
rebuilt from the published levies), and the printed state summary does not
equal the sum of the county pages. For those counties tau_i is the
levy-based rate instead:
    inside  = taxable-value-weighted mean over the county's municipalities
              of TOTAL TAX RATE OTH (city + county + school non-ag levy);
    outside = the same mean of (TOTAL TAX RATE OTH - city levy), i.e.
              county + school non-ag levy, plus the county's township and
              secondary road taxes / their taxable value;
weighted by the county page's inside and outside "other" taxable values.

Assessment: property taxes are levied on valuations where the median level
of assessment is 85% of market value (SDCL 10-13-37; DOR equalization
factors, SDCL 10-12-31.1), so the real property tax per dollar of market
value is 0.85 * tau_i.

20/80 data center rule, case 3: personal property that is not centrally
assessed is exempt from ad valorem taxation (SDCL 10-4-6.1, since 1978), so
eff_rate_pers = 0 and
    avg_eff_prop_tax_rate_i = 0.2 * 0.85 * tau_i.
See data/SD/README.md.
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
data_dir = os.path.join(proj_dir, "data", "SD")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2024  # taxes payable in 2024 (2023 assessments)
STATE_FIPS = 46
N_COUNTIES = 66
ASSESS_RATIO_REAL = 0.85  # median level of assessment (SDCL 10-13-37)
# Use the levy-based rate where the county page's "other" rate differs from
# it by more than this share (see the docstring and README).
FALLBACK_TOL = 0.15
OUT_FILE = f"cnty_prop_tax_rates_sd_{DATA_YEAR}.csv"
RECAP_FILE = os.path.join(
    data_dir, "2024property-tax-statistical-report_county_recap.csv"
)
MUNI_FILE = os.path.join(
    data_dir, "2024property-tax-statistical-report_municipalities.csv"
)
# DOR county names that differ from the Census names
NAME_FIXES = {"Mc Cook": "McCook", "Mc Pherson": "McPherson"}

# %%
# Read the county recap table. The first 66 rows are the counties in the
# report's alphabetical order; nrows=N_COUNTIES drops the last row, the
# printed "State Summary" row, which we read separately for comparison.
recap_cols = [
    "county_name", "oth_in_val", "oth_in_tax", "oth_out_val", "oth_out_tax",
    "oo_in_val", "oo_in_tax", "oo_out_val", "oo_out_tax", "tot_real_val",
    "tot_real_tax", "twp_val", "twp_tax", "secrd_val", "secrd_tax",
]
recap_dtypes = {c: np.float64 for c in recap_cols[1:]}
recap_dtypes["county_name"] = str
recap = pd.read_csv(
    RECAP_FILE, header=0, usecols=recap_cols, nrows=N_COUNTIES,
    dtype=recap_dtypes,
)[recap_cols]
state_row = pd.read_csv(
    RECAP_FILE, header=0, usecols=recap_cols,
    skiprows=range(1, N_COUNTIES + 1), dtype=recap_dtypes,
)
assert len(state_row) == 1
assert state_row["county_name"].iloc[0] == "State Summary"
recap["county_name"] = recap["county_name"].str.strip().replace(NAME_FIXES)
assert len(recap) == N_COUNTIES and recap["county_name"].is_unique

print("DETAILS FOR recap")
print(recap.dtypes)
print(recap.keys())
print(recap.head(10))
print(recap.tail(10))
print(recap.describe())

# %%
# Read the municipalities table (one row per municipality x county x school
# district) and build the levy-based "other property" rates by county.
muni = pd.read_csv(
    MUNI_FILE, header=0,
    usecols=["city_name", "county_name", "txbl_val", "city_levy",
             "tot_rate_oth"],
    dtype={"city_name": str, "county_name": str, "txbl_val": np.float64,
           "city_levy": np.float64, "tot_rate_oth": np.float64},
)
muni["county_name"] = muni["county_name"].str.strip()
assert set(muni["county_name"]) <= set(recap["county_name"]), (
    set(muni["county_name"]) - set(recap["county_name"])
)
muni["wt_in"] = muni["txbl_val"] * muni["tot_rate_oth"]
muni["wt_out"] = muni["txbl_val"] * (muni["tot_rate_oth"] - muni["city_levy"])
lev = muni.groupby("county_name", as_index=False)[
    ["txbl_val", "wt_in", "wt_out"]
].sum()
lev["levy_in_mills"] = lev["wt_in"] / lev["txbl_val"]
lev["levy_out_base_mills"] = lev["wt_out"] / lev["txbl_val"]
print("DETAILS FOR lev")
print(lev.describe())

# %%
# County rates on "other" property, in mills (dollars per $1,000 of taxable
# value).
cnty_df = recap.merge(
    lev[["county_name", "levy_in_mills", "levy_out_base_mills"]],
    on="county_name", how="left", validate="1:1",
)
assert len(cnty_df) == N_COUNTIES
# Buffalo County has no incorporated municipality, so no levy-based rate.
no_muni = cnty_df.loc[cnty_df["levy_in_mills"].isna(), "county_name"].tolist()
assert no_muni == ["Buffalo"], no_muni
assert (cnty_df["oth_in_val"] > 0).sum() == N_COUNTIES - 1

# (1) County page rate: all "other" taxes / all "other" taxable value.
cnty_df["oth_val"] = cnty_df["oth_in_val"] + cnty_df["oth_out_val"]
cnty_df["oth_tax"] = cnty_df["oth_in_tax"] + cnty_df["oth_out_tax"]
cnty_df["page_oth_mills"] = 1000 * cnty_df["oth_tax"] / cnty_df["oth_val"]
cnty_df["page_oth_in_mills"] = (
    1000 * cnty_df["oth_in_tax"] / cnty_df["oth_in_val"]
).fillna(0.0)
cnty_df["page_oth_out_mills"] = (
    1000 * cnty_df["oth_out_tax"] / cnty_df["oth_out_val"]
)

# (2) Levy-based rate: inside = municipal all-purpose non-ag rate; outside =
# county + school non-ag levy + township/secondary road rate.
twp_val = cnty_df["twp_val"] + cnty_df["secrd_val"]
cnty_df["twp_mills"] = np.where(
    twp_val > 0,
    1000 * (cnty_df["twp_tax"] + cnty_df["secrd_tax"]) / twp_val.where(
        twp_val > 0, 1.0
    ),
    0.0,
)
cnty_df["levy_out_mills"] = (
    cnty_df["levy_out_base_mills"] + cnty_df["twp_mills"]
)
cnty_df["levy_oth_mills"] = (
    cnty_df["levy_in_mills"] * cnty_df["oth_in_val"]
    + cnty_df["levy_out_mills"] * cnty_df["oth_out_val"]
) / cnty_df["oth_val"]
cnty_df["page_to_levy_ratio"] = (
    cnty_df["page_oth_mills"] / cnty_df["levy_oth_mills"]
)

# (3) Use the county page rate unless it is inconsistent with the levies.
cnty_df["levy_fallback"] = (
    (cnty_df["page_to_levy_ratio"] - 1).abs() > FALLBACK_TOL
).astype(np.int64)
fallback = sorted(
    cnty_df.loc[cnty_df["levy_fallback"] == 1, "county_name"]
)
print("Counties using the levy-based rate:", fallback)
assert fallback == [
    "Hamlin", "Hand", "Jerauld", "McPherson", "Tripp", "Union"
], fallback
cnty_df["oth_rate_mills"] = np.where(
    cnty_df["levy_fallback"] == 1, cnty_df["levy_oth_mills"],
    cnty_df["page_oth_mills"],
)
# Buffalo keeps its page rate (no municipalities; levy columns set to 0).
for c in ["levy_in_mills", "levy_out_base_mills", "levy_out_mills",
          "levy_oth_mills", "page_to_levy_ratio"]:
    cnty_df[c] = cnty_df[c].fillna(0.0)
cnty_df["oth_tax_rate"] = cnty_df["oth_rate_mills"] / 1000
ratio_ok = cnty_df.loc[
    (cnty_df["levy_fallback"] == 0) & (cnty_df["county_name"] != "Buffalo"),
    "page_to_levy_ratio",
]
print("Page / levy ratio where the page rate is used:")
print(ratio_ok.describe())

# Comparison: printed state summary "other" taxes / taxable value (mills).
sw_mills = 1000 * (
    state_row["oth_in_tax"].iloc[0] + state_row["oth_out_tax"].iloc[0]
) / (state_row["oth_in_val"].iloc[0] + state_row["oth_out_val"].iloc[0])
val_wtd = np.average(cnty_df["oth_rate_mills"], weights=cnty_df["oth_val"])
print(f"State summary other-property rate: {sw_mills:.3f} mills; "
      f"other-value-weighted county rate: {val_wtd:.3f} mills")
# With the six fallback counties, the county rates reproduce the printed
# statewide rate (17.20 mills) within 0.2%; the county pages alone give
# 17.04 mills, because their "other" taxes fall $2.3 million short of the
# printed state total.
assert abs(val_wtd / sw_mills - 1) < 0.002, (val_wtd, sw_mills)
# DOR's own "Effective Tax Rates, Taxes Payable 2024" table (printed p. 6 of
# the same report; an image, so the number is typed here) gives a statewide
# effective tax rate on "other" property of 1.44% of market value. 0.85 x
# the statewide other-property rate reproduces it, which confirms the 85%
# assessment ratio.
DOR_SW_OTHER_EFF_RATE = 0.0144
assert abs(ASSESS_RATIO_REAL * sw_mills / 1000 - DOR_SW_OTHER_EFF_RATE) < 3e-4
print(f"0.85 x state summary rate = {ASSESS_RATIO_REAL * sw_mills / 10:.3f}% "
      f"(DOR published statewide 'other' effective rate: 1.44%)")

# %%
# Apply the 20/80 rule (code/all/cnty_tools.py), case 3:
#   eff_rate_real_i = 0.85 * oth_rate_mills_i / 1000
#   eff_rate_pers_i = 0 (personal property is exempt, SDCL 10-4-6.1)
#   avg_eff_prop_tax_rate_i = REAL_SHARE * eff_rate_real_i
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=ASSESS_RATIO_REAL,
    tax_rate_real="oth_tax_rate",
    assess_ratio_pers=0.0,
    tax_rate_pers="oth_tax_rate",
)

# %%
# Attach Census county populations (pop_county) and county_fips, put the
# columns in the standard order, and append the population-weighted
# "Statewide" row. Oglala Lakota County is FIPS 46102 (formerly Shannon,
# 46113); the Census file uses the current name and code.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
assert cnty_df.loc[
    cnty_df["county_name"] == "Oglala Lakota", "county_fips"
].iloc[0] == "46102"
cnty_df = order_columns(
    cnty_df,
    inputs=[
        "oth_in_val", "oth_in_tax", "oth_out_val", "oth_out_tax",
        "page_oth_in_mills", "page_oth_out_mills", "page_oth_mills",
        "levy_in_mills", "levy_out_mills", "levy_oth_mills",
        "page_to_levy_ratio", "levy_fallback", "oth_rate_mills",
        "oth_tax_rate",
    ],
)

# %%
# Validation checks (county rows only, plus the Statewide row)
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
assert (cnty_df["eff_rate_pers"] == 0).all()
print(
    "Median county data center rate: "
    f"{cnty_df['avg_eff_prop_tax_rate'].iloc[:-1].median():.4%}"
)
print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.describe())

# %%
# Save this DataFrame as a csv file in the data/SD directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/SD/{OUT_FILE}")
# Then run the cross-state check from the repo root and explain any flags:
#   uv run python code/all/cross_state_stats.py --state SD

# %%
