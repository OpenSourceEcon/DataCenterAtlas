"""
Code for replicating analyses for Iowa (IA) in DataCenterAtlas.org

Calculates average effective property tax rates by county for fiscal year
2026-27 (FY 2027: January 1, 2025 valuations, taxes payable July 2026 -
June 2027) from two Iowa Department of Management (DOM), Local Budget and
Finance, datasets on the Iowa Data Hub, both accessed Dec. 2, 2026:
- "Tax District Property Valuation Data" (dataset 909),
  https://data.iowa.gov/catalog/dataset/909: taxable and 100% (assessed)
  value by property class for every tax district, valuation year 2025;
- "Consolidated Property Tax Rates in Iowa by Tax District And Fiscal Year"
  (dataset 934), https://data.iowa.gov/catalog/dataset/934: the
  consolidated rate (all levy authorities) of every tax district, FY 2027.
The raw downloads are zips over 50 MB (gitignored by the repo's "*.zip"
rule). code/IA/ia_extract_zips.py saves the valuation year 2025 and FY 2027
rows, unmodified, as the two CSVs this script reads.

Method: Tier B (levies / value). A tax district is a unique combination of
levy authorities (county, city or township, school district, community
college, assessor, agricultural extension, hospital, fire, and other
districts). Its consolidated rate, in dollars per $1,000 of taxable value,
is the sum of every authority's rate. The county's average commercial rate
is the commercial-taxable-value-weighted mean of the district rates:

    comm_mills_j = sum_d rate_d * comm_txbl_d / sum_d comm_txbl_d

Tax increment (TIF) areas are split into "Base" and "Increment" districts.
The taxpayer pays the full consolidated rate on both; the increment
district's own cons_tax_rate in dataset 909 is only the part not diverted
to the TIF ("reserved" rates). We therefore take every district's rate from
dataset 934's consolidated_rate, which is the full rate for increment
districts too (checked below).

Assessment: commercial property is assessed at 100% of actual (market)
value, and taxable value is 90% of the value of each property unit above
$150,000 plus the residential percentage (44.5345% for AY 2025) of the first
$150,000 (Iowa Code 441.21(5)(b)(2), from AY 2022). For a large data center
the marginal (and nearly the average) ratio is 0.90, so AR_real = 0.90.

20/80 data center rule, case 3: personal property is not assessed or taxed
(Iowa Code 427A.2). Computers and manufacturing machinery that Iowa taxes as
real property (427A.1(1)(e), (j)) are exempt when first assessed on or after
Jan. 1, 1995 (427B.17(3)), and a qualifying data center's equipment, cooling,
power, and backup systems are exempt under 427.1(37). So eff_rate_pers = 0:

    avg_eff_prop_tax_rate_j = 0.2 * 0.90 * comm_mills_j / 1000

See data/IA/README.md.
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
data_dir = os.path.join(proj_dir, "data", "IA")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2027  # FY 2026-27 levies on January 1, 2025 valuations
STATE_FIPS = 19
N_COUNTIES = 99  # Iowa has 99 counties
# Commercial taxable value is 90% of each property unit's actual value above
# $150,000 (Iowa Code 441.21(5)(b)(2)(b)); assessed value = actual value.
ASSESS_RATIO_REAL = 0.90
OUT_FILE = f"cnty_prop_tax_rates_ia_{DATA_YEAR}.csv"
VAL_FILE = "tax_district_property_valuation_data_909_rows_val_year_2025.csv"
RATE_FILE = (
    "consolidated_property_tax_rates_in_iowa_by_tax_district_and_fiscal_year"
    "_934_rows_fy_2027.csv"
)

# %%
# Read the tax district valuations (dataset 909, valuation year 2025). One
# row per tax district; dist_num is the six-digit district number.
VAL_COLS = [
    "val_year", "county_num", "county_fips_code", "county_name", "dist_num",
    "valprp_type",
    "dist_name", "tif_type", "is_city_ag_land", "is_city_exempt",
    "is_deleted", "cons_tax_rate", "txbl_commercial", "txbl_industrial",
    "txbl_net", "pct100_commercial", "pct100_industrial",
]
val_df = pd.read_csv(
    os.path.join(data_dir, VAL_FILE),
    usecols=VAL_COLS,
    dtype={
        "val_year": np.int64, "county_num": str, "county_fips_code": str,
        "county_name": str,
        "dist_num": str, "valprp_type": str, "dist_name": str,
        "tif_type": str, "is_city_ag_land": bool, "is_city_exempt": bool,
        "is_deleted": bool, "cons_tax_rate": np.float64,
        "txbl_commercial": np.float64, "txbl_industrial": np.float64,
        "txbl_net": np.float64, "pct100_commercial": np.float64,
        "pct100_industrial": np.float64,
    },
)
assert (val_df["val_year"] == 2025).all()
assert val_df["dist_num"].is_unique

# Read the consolidated rates (dataset 934, FY 2027). tax_district_code is
# the district number without its leading zero.
rate_df = pd.read_csv(
    os.path.join(data_dir, RATE_FILE),
    usecols=["fiscal_year", "tax_district_code", "property_type",
             "consolidated_rate", "reserved_rates"],
    dtype={"fiscal_year": np.int64, "tax_district_code": str,
           "property_type": str,
           "consolidated_rate": np.float64, "reserved_rates": np.float64},
)
assert (rate_df["fiscal_year"] == 2027).all()
rate_df["dist_num"] = rate_df["tax_district_code"].str.zfill(6)
assert rate_df["dist_num"].is_unique

print("DETAILS FOR val_df")
print(val_df.dtypes)
print(val_df.head(10))
print(val_df.tail(10))
print(val_df.describe())
print("DETAILS FOR rate_df")
print(rate_df.dtypes)
print(rate_df.head(10))
print(rate_df.describe())

# %%
# Merge on the district number and check the two datasets against each other.
dist_df = val_df.merge(
    rate_df[["dist_num", "property_type", "consolidated_rate",
             "reserved_rates"]],
    on="dist_num", how="inner", validate="1:1",
)
assert len(dist_df) == len(val_df) == len(rate_df)
# The first two digits of the district number are the DOM county number
# (01-99, alphabetical, so FIPS = 19000 + 2 * county_num - 1). Dataset 934's
# own county field is wrong for 134 districts (e.g., Adair's NW Wind TIF
# districts are labeled Buchanan), and 409 district names differ only by
# school district renames after reorganizations, so we take the county from
# dataset 909 and link the two datasets by district number, confirmed by
# the rate identities below.
assert (dist_df["dist_num"].str[:2] == dist_df["county_num"]).all()
assert (
    dist_df["county_fips_code"].astype(np.int64)
    == 19000 + 2 * dist_df["county_num"].astype(np.int64) - 1
).all()
assert (
    dist_df["property_type"]
    == dist_df["valprp_type"].map({"Urban": "U", "Rural": "R"})
).all()
# The 380 districts flagged as deleted have no rate and no value; drop them.
deleted = dist_df["is_deleted"]
assert dist_df.loc[deleted, "consolidated_rate"].isna().all()
assert (dist_df.loc[deleted, ["txbl_net", "txbl_commercial"]] == 0).all().all()
dist_df = dist_df[~deleted].copy()
assert dist_df["consolidated_rate"].notna().all()
# For non-TIF and TIF base districts, dataset 909's cons_tax_rate equals the
# full consolidated rate. For TIF increment districts it equals only the
# reserved (non-diverted) rate, while dataset 934's consolidated_rate is the
# full rate the taxpayer pays.
incr = dist_df["tif_type"] == "Increment"
assert np.allclose(dist_df.loc[~incr, "cons_tax_rate"],
                   dist_df.loc[~incr, "consolidated_rate"], atol=1e-5)
assert np.allclose(dist_df.loc[incr, "cons_tax_rate"],
                   dist_df.loc[incr, "reserved_rates"], atol=1e-5)

# Districts with a city tax exemption ("CITY EXEMPT", mostly annexation
# phase-ins and local exemption resolutions, e.g. Altoona, Waukee, Council
# Bluffs) are local, discretionary breaks. Leave them out of the rate so
# they neither lower it nor dilute its base (SKILL.md incentive test). They
# hold 0.10% of commercial taxable value.
city_exempt_share = (
    dist_df.loc[dist_df["is_city_exempt"], "txbl_commercial"].sum()
    / dist_df["txbl_commercial"].sum()
)
print(f"Commercial taxable value in city-exempt districts: "
      f"{city_exempt_share:.4%}")
assert city_exempt_share < 0.002
dist_df = dist_df[~dist_df["is_city_exempt"]].copy()

# Tax on each class in each district at the full consolidated rate
# (dollars per $1,000 of taxable value).
dist_df["rate"] = dist_df["consolidated_rate"] / 1000
dist_df["comm_tax"] = dist_df["txbl_commercial"] * dist_df["rate"]
dist_df["ind_tax"] = dist_df["txbl_industrial"] * dist_df["rate"]
dist_df["all_tax"] = dist_df["txbl_net"] * dist_df["rate"]
dist_df["rural"] = dist_df["valprp_type"] == "Rural"
dist_df["rural_comm_txbl"] = dist_df["txbl_commercial"].where(
    dist_df["rural"], 0.0)
dist_df["rural_comm_tax"] = dist_df["comm_tax"].where(dist_df["rural"], 0.0)

print("DETAILS FOR dist_df (live districts used)")
print(dist_df.groupby("tif_type")[
    ["txbl_commercial", "comm_tax", "txbl_net", "all_tax"]
].sum())
print(dist_df.describe())

# %%
# Aggregate to counties.
cnty_df = dist_df.groupby(["county_fips_code", "county_name"],
                          as_index=False).agg(
    n_tax_districts=("dist_num", "size"),
    comm_txbl_val=("txbl_commercial", "sum"),
    comm_assessed_val=("pct100_commercial", "sum"),
    comm_tax=("comm_tax", "sum"),
    rural_comm_txbl_val=("rural_comm_txbl", "sum"),
    rural_comm_tax=("rural_comm_tax", "sum"),
    ind_txbl_val=("txbl_industrial", "sum"),
    ind_tax=("ind_tax", "sum"),
    all_txbl_val=("txbl_net", "sum"),
    all_tax=("all_tax", "sum"),
)
assert len(cnty_df) == N_COUNTIES
assert cnty_df["county_fips_code"].is_unique
assert (cnty_df[["comm_txbl_val", "rural_comm_txbl_val", "ind_txbl_val"]]
        > 0).all().all()
cnty_df = cnty_df.rename(columns={"county_fips_code": "county_fips"})

# Average consolidated rates (dollars per $1,000 of taxable value), weighted
# by each class's taxable value.
cnty_df["comm_mills"] = 1000 * cnty_df["comm_tax"] / cnty_df["comm_txbl_val"]
cnty_df["rural_comm_mills"] = (
    1000 * cnty_df["rural_comm_tax"] / cnty_df["rural_comm_txbl_val"]
)
cnty_df["ind_mills"] = 1000 * cnty_df["ind_tax"] / cnty_df["ind_txbl_val"]
cnty_df["all_prop_mills"] = 1000 * cnty_df["all_tax"] / cnty_df["all_txbl_val"]
cnty_df["comm_tax_rate"] = cnty_df["comm_mills"] / 1000
# Average commercial taxable/assessed ratio across existing parcels (below
# 0.90 because of the residential percentage on each unit's first $150,000).
cnty_df["comm_avg_txbl_ratio"] = (
    cnty_df["comm_txbl_val"] / cnty_df["comm_assessed_val"]
)
assert cnty_df["comm_avg_txbl_ratio"].between(0.445, 0.9).all()
# Comparison columns (not used in the rate):
# - average-parcel commercial real rate (existing commercial tax / assessed
#   value), which reflects the many small parcels below or near $150,000;
# - industrial real rate at the 90% ratio (industrial-value weights);
# - rural (outside city limits) commercial real rate at the 90% ratio.
cnty_df["comm_avg_parcel_eff_rate_real"] = (
    cnty_df["comm_tax"] / cnty_df["comm_assessed_val"]
)
cnty_df["ind_eff_rate_real"] = ASSESS_RATIO_REAL * cnty_df["ind_mills"] / 1000
cnty_df["rural_comm_eff_rate_real"] = (
    ASSESS_RATIO_REAL * cnty_df["rural_comm_mills"] / 1000
)
assert cnty_df["comm_mills"].between(15, 60).all()

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.head(10))
print(cnty_df.tail(10))
print(cnty_df.describe())

# %%
# 20/80 rule (code/all/cnty_tools.py), case 3:
#   eff_rate_real_j = 0.90 * comm_mills_j / 1000
#   eff_rate_pers_j = 0 (Iowa Code 427A.2: personal property not taxed)
#   avg_eff_prop_tax_rate_j = REAL_SHARE * eff_rate_real_j
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=ASSESS_RATIO_REAL,
    tax_rate_real="comm_tax_rate",
    assess_ratio_pers=0.0,
    tax_rate_pers="comm_tax_rate",
)

# %%
# Attach Census county populations (pop_county), append the
# population-weighted "Statewide" row, and put the columns in order. The
# source county names match the Census names (e.g., "O'Brien").
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=[
        "n_tax_districts", "comm_txbl_val", "comm_assessed_val", "comm_tax",
        "comm_avg_txbl_ratio", "comm_mills", "rural_comm_txbl_val",
        "rural_comm_tax", "rural_comm_mills", "ind_txbl_val", "ind_tax",
        "ind_mills", "all_txbl_val", "all_tax", "all_prop_mills",
        "comm_tax_rate", "comm_avg_parcel_eff_rate_real",
        "ind_eff_rate_real", "rural_comm_eff_rate_real",
    ],
)

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
assert (cnty_df["eff_rate_pers"] == 0).all()
cnty = cnty_df.iloc[:-1]
sw_comm_mills = 1000 * cnty["comm_tax"].sum() / cnty["comm_txbl_val"].sum()
sw_all_mills = 1000 * cnty["all_tax"].sum() / cnty["all_txbl_val"].sum()
print(f"Statewide commercial rate (value-weighted): ${sw_comm_mills:.4f} "
      "per $1,000 of taxable value")
print(f"Statewide all-property rate (value-weighted): ${sw_all_mills:.4f} "
      "per $1,000 (LSA: FY 2026 statewide consolidated rate $32.42171)")
print(f"Statewide all-property taxes at consolidated rates: "
      f"${cnty['all_tax'].sum() / 1e9:.3f} billion")
print(f"Median county commercial rate: ${cnty['comm_mills'].median():.4f}")
print(
    "Median county data center rate: "
    f"{cnty['avg_eff_prop_tax_rate'].median():.4%}"
)
print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.describe())

# %%
# Save this DataFrame as a csv file in the data/IA directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/IA/{OUT_FILE}")
# Then run the cross-state check from the repo root and explain any flags:
#   uv run python code/all/cross_state_stats.py --state IA
