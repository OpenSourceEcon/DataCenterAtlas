"""
Code for replicating analyses for Oklahoma (OK) in DataCenterAtlas.org

Calculates average effective property tax rates by county for 2024 (the
2024-2025 tax roll) from Oklahoma Tax Commission (OTC), Ad Valorem Division,
"Ad Valorem Statistics 2024" (2024StatBook.pdf),
https://oklahoma.gov/content/dam/ok/en/tax/documents/resources/publications/ad-valorem/2024StatBook.pdf,
accessed Nov. 30, 2026. This is the most recent edition the OTC has published.

Method: Tier B. The average effective tax rate on a representative data center
in county i is a value-weighted average of the effective rates on its real
property (j=1, land and buildings, 20% of market value) and its tangible
personal property (j=2, servers and equipment, 80% of market value):

    avg_eff_prop_tax_rate_i = 0.2 * AR_{i,1} * tau_{i,1}
                              + 0.8 * AR_{i,2} * tau_{i,2}

AR_{i,j} is the county's fractional assessment ratio for property class j and
tau_{i,j} is the tax rate per dollar of assessed value. In Oklahoma every
taxing jurisdiction's millage applies to all assessed value, real and personal,
so tau_{i,1} = tau_{i,2} = the OTC 2024 county effective millage rate.
See data/OK/README.md.

The input CSV files in data/OK/ were extracted from 2024StatBook.pdf
(pdftotext -layout plus a regex parser) and checked against the PDF:
- 2024StatBook_cnty_eff_millage_rate.csv: "2024 County Effective Millage Rate"
- 2024StatBook_cnty_fract_assess_pct.csv: "2024 Real Property" and "2024
  Personal Property" "Fractional Assessment Percentages Applied"
- 2024StatBook_gross_comm_real_prop.csv: "2024 Locally Valued Property",
  Commercial Real Estate / Commercial Improvements / Gross Commercial
  Properties (cross-check and comparison rate only)
- 2024StatBook_gross_comm_pers_prop.csv: "2024 Gross Personal Property",
  Gross Commercial Personal Property columns (cross-check and comparison
  rate only)
- 2024StatBook_net_locally_valued_prop.csv: "2024 Locally Valued Property",
  Net Personal and Net Real Property Subject to Tax (county names, county
  numbers, and an all-property comparison rate only)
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
data_dir = os.path.join(proj_dir, "data", "OK")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2024
STATE_FIPS = 40
N_COUNTIES = 77  # Oklahoma has 77 counties
OUT_FILE = f"cnty_prop_tax_rates_ok_{DATA_YEAR}.csv"
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# %%
# Read the extracted StatBook tables. The county tables have exactly 77 rows,
# one per county, keyed by the OTC county number (co_num 01-77). The OTC
# numbers counties alphabetically with "Mc" names sorted before "Ma" names,
# which is the same order as the Census county FIPS codes. So
# FIPS = 40000 + 2 * co_num - 1.
emr_df = pd.read_csv(
    os.path.join(data_dir, "2024StatBook_cnty_eff_millage_rate.csv"),
    header=0,
    names=["county_name", "eff_millage_rate"],
    dtype={"county_name": str, "eff_millage_rate": np.float64},
)
fap_df = pd.read_csv(
    os.path.join(data_dir, "2024StatBook_cnty_fract_assess_pct.csv"),
    header=0,
    names=["county_name", "fract_assess_pct_real", "fract_assess_pct_pers"],
    dtype={
        "county_name": str, "fract_assess_pct_real": np.float64,
        "fract_assess_pct_pers": np.float64,
    },
)
real_df = pd.read_csv(
    os.path.join(data_dir, "2024StatBook_gross_comm_real_prop.csv"),
    header=0,
    usecols=[
        "co_num", "comm_real_fcv", "comm_real_av", "comm_real_est_tax"
    ],
    dtype={
        "co_num": int, "comm_real_fcv": np.float64,
        "comm_real_av": np.float64, "comm_real_est_tax": np.float64
    },
)
pers_df = pd.read_csv(
    os.path.join(data_dir, "2024StatBook_gross_comm_pers_prop.csv"),
    header=0,
    usecols=[
        "co_num", "comm_pers_fcv", "comm_pers_av", "comm_pers_est_tax"
    ],
    dtype={
        "co_num": int, "comm_pers_fcv": np.float64,
        "comm_pers_av": np.float64, "comm_pers_est_tax": np.float64
    },
)
# The net locally valued table has county numbers and county names in title
# case, which we use as the county name source.
net_df = pd.read_csv(
    os.path.join(data_dir, "2024StatBook_net_locally_valued_prop.csv"),
    header=0,
    dtype={
        "co_num": int, "county_name": str, "net_pers_fcv": np.float64,
        "net_pers_av": np.float64, "net_pers_est_tax": np.float64,
        "net_real_fcv": np.float64, "net_real_av": np.float64,
        "net_real_est_tax": np.float64,
    },
)
for df in [real_df, pers_df, net_df]:
    assert len(df) == N_COUNTIES and df["co_num"].is_unique
for df in [emr_df, fap_df]:
    assert len(df) == N_COUNTIES and df["county_name"].is_unique

print("DETAILS FOR emr_df")
print(emr_df.dtypes)
print(emr_df.describe())
print("DETAILS FOR fap_df")
print(fap_df.dtypes)
print(fap_df.describe())

# %%
# Merge the tables on the OTC county number, then attach the county effective
# millage rate and assessment percentages by county name (those tables have
# no county number).
cnty_df = net_df.merge(real_df, on="co_num", how="inner", validate="1:1")
cnty_df = cnty_df.merge(pers_df, on="co_num", how="inner", validate="1:1")
cnty_df = cnty_df.merge(
    emr_df, on="county_name", how="inner", validate="1:1"
)
cnty_df = cnty_df.merge(
    fap_df, on="county_name", how="inner", validate="1:1"
)
assert len(cnty_df) == N_COUNTIES, "County merge dropped rows"
assert not cnty_df.isna().any().any(), "NaNs after merge"

cnty_df["county_fips"] = (40000 + 2 * cnty_df["co_num"] - 1).astype(str)

# The OTC spells Le Flore County "LeFlore"; the Census name is "Le Flore".
cnty_df["county_name"] = cnty_df["county_name"].replace(
    {"LeFlore": "Le Flore"}
)

print("DETAILS FOR merged cnty_df")
print(cnty_df.dtypes)
print(cnty_df.keys())
print(cnty_df.head(10))
print(cnty_df.tail(10))
print(cnty_df.describe())

# %%
# Compute the average effective property tax rate on a representative data
# center with the 20/80 rule (code/all/cnty_tools.py):
#   avg_eff_prop_tax_rate_i = REAL_SHARE * AR_{i,1} * tau_{i,1}
#                             + PERS_SHARE * AR_{i,2} * tau_{i,2}
# The same county effective millage rate applies to real and personal
# assessed value, so tau_{i,1} = tau_{i,2} = eff_millage_rate.
cnty_df["fract_assess_ratio_real"] = cnty_df["fract_assess_pct_real"] / 100
cnty_df["fract_assess_ratio_pers"] = cnty_df["fract_assess_pct_pers"] / 100
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real="fract_assess_ratio_real",
    tax_rate_real="eff_millage_rate",
    assess_ratio_pers="fract_assess_ratio_pers",
    tax_rate_pers="eff_millage_rate",
)

# Cross-check: the published assessment percentages should equal commercial
# assessed value / commercial fair cash value in each county, and commercial
# estimated tax / commercial assessed value should equal the county effective
# millage rate (the OTC computes estimated tax as AV * EMR).
implied_ar_real = cnty_df["comm_real_av"] / cnty_df["comm_real_fcv"]
implied_ar_pers = cnty_df["comm_pers_av"] / cnty_df["comm_pers_fcv"]
assert np.allclose(implied_ar_real, cnty_df["assess_ratio_real"], atol=1e-3)
assert np.allclose(implied_ar_pers, cnty_df["assess_ratio_pers"], atol=1e-3)
implied_emr = (
    (cnty_df["comm_real_est_tax"] + cnty_df["comm_pers_est_tax"]) /
    (cnty_df["comm_real_av"] + cnty_df["comm_pers_av"])
)
assert np.allclose(implied_emr, cnty_df["eff_millage_rate"], rtol=1e-4), (
    "Commercial tax / assessed value does not match the county EMR"
)

# Comparison only (not used by the web tool):
# comm_wgt_eff_rate weights real and personal property by each county's
# existing commercial property base instead of the 20/80 data center mix.
cnty_df["comm_wgt_eff_rate"] = (
    (cnty_df["comm_real_est_tax"] + cnty_df["comm_pers_est_tax"]) /
    (cnty_df["comm_real_fcv"] + cnty_df["comm_pers_fcv"])
)
# all_net_eff_rate is the effective rate on all net (after exemptions)
# locally valued real and personal property of every class.
cnty_df["all_net_eff_rate"] = (
    (cnty_df["net_real_est_tax"] + cnty_df["net_pers_est_tax"]) /
    (cnty_df["net_real_fcv"] + cnty_df["net_pers_fcv"])
)

# %%
# Attach Census county populations (pop_county), put the columns in the
# standard order, and append the population-weighted "Statewide" row.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df, inputs=["eff_millage_rate", "comm_wgt_eff_rate",
                     "all_net_eff_rate"]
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
# Save this DataFrame as a csv file in the data/OK directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/OK/{OUT_FILE}")

# %%
