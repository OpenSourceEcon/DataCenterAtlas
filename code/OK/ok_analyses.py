"""
Code for replicating analyses for Oklahoma (OK) in DataCenterAtlas.org

Calculates average effective property tax rates by county for 2024 (the
2024-2025 tax roll) from Oklahoma Tax Commission (OTC), Ad Valorem Division,
"Ad Valorem Statistics 2024" (2024StatBook.pdf),
https://oklahoma.gov/content/dam/ok/en/tax/documents/resources/publications/ad-valorem/2024StatBook.pdf,
accessed Nov. 30, 2026. This is the most recent edition the OTC has published.

Method: Tier B. Sum of estimated tax dollars on gross commercial real and
commercial personal property divided by the fair cash (market) value of that
property, by county. See data/OK/README.md.

The four input CSV files in data/OK/ were extracted from 2024StatBook.pdf
(pdftotext -layout plus a regex parser) and checked against the TOTALS rows
printed in the PDF:
- 2024StatBook_cnty_eff_millage_rate.csv: "2024 County Effective Millage Rate"
- 2024StatBook_gross_comm_real_prop.csv: "2024 Locally Valued Property",
  Commercial Real Estate / Commercial Improvements / Gross Commercial
  Properties
- 2024StatBook_gross_comm_pers_prop.csv: "2024 Gross Personal Property",
  Gross Commercial Personal Property columns
- 2024StatBook_net_locally_valued_prop.csv: "2024 Locally Valued Property",
  Net Personal and Net Real Property Subject to Tax (used only for an
  all-property comparison rate)
"""
# %%
# Import packages
import os
from pathlib import Path
import numpy as np
import pandas as pd

# %%
# Set up some directory paths
proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "OK")

DATA_YEAR = 2024
N_COUNTIES = 77  # Oklahoma has 77 counties
OUT_FILE = f"cnty_prop_tax_rates_ok_{DATA_YEAR}.csv"

# %%
# Read the extracted StatBook tables. Each county table has exactly 77 rows,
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
# The net locally valued table has county names in title case, which we use
# as the county name source.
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
assert len(emr_df) == N_COUNTIES and emr_df["county_name"].is_unique

print("DETAILS FOR emr_df")
print(emr_df.dtypes)
print(emr_df.describe())

# %%
# Merge the tables on the OTC county number, then attach the county effective
# millage rate by county name (the EMR table has no county number).
cnty_df = net_df.merge(real_df, on="co_num", how="inner", validate="1:1")
cnty_df = cnty_df.merge(pers_df, on="co_num", how="inner", validate="1:1")
cnty_df = cnty_df.merge(
    emr_df, on="county_name", how="inner", validate="1:1"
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
# Compute the average effective property tax rate on commercial property.
# The OTC estimates tax dollars as assessed value times the county effective
# millage rate, so
#   comm_est_tax / comm_fcv = eff_millage_rate * (comm_av / comm_fcv)
# which is the county effective millage rate times the commercial
# fractional assessment ratio, weighted by real vs. personal property value.
cnty_df["comm_real_assess_ratio"] = (
    cnty_df["comm_real_av"] / cnty_df["comm_real_fcv"]
)
cnty_df["comm_pers_assess_ratio"] = (
    cnty_df["comm_pers_av"] / cnty_df["comm_pers_fcv"]
)
cnty_df["comm_fcv"] = cnty_df["comm_real_fcv"] + cnty_df["comm_pers_fcv"]
cnty_df["comm_av"] = cnty_df["comm_real_av"] + cnty_df["comm_pers_av"]
cnty_df["comm_est_tax"] = (
    cnty_df["comm_real_est_tax"] + cnty_df["comm_pers_est_tax"]
)
cnty_df["avg_eff_prop_tax_rate"] = (
    cnty_df["comm_est_tax"] / cnty_df["comm_fcv"]
)
cnty_df["avg_eff_prop_tax_pct"] = cnty_df["avg_eff_prop_tax_rate"] * 100

# Comparison only: effective rate on all net (after exemptions) locally
# valued real and personal property, all classes. Not used by the web tool.
cnty_df["all_net_eff_rate"] = (
    (cnty_df["net_real_est_tax"] + cnty_df["net_pers_est_tax"]) /
    (cnty_df["net_real_fcv"] + cnty_df["net_pers_fcv"])
)

# Consistency check: implied commercial millage (tax / assessed value) should
# equal the published county effective millage rate up to rounding.
implied_emr = cnty_df["comm_est_tax"] / cnty_df["comm_av"]
assert np.allclose(implied_emr, cnty_df["eff_millage_rate"], rtol=1e-4), (
    "Commercial tax / assessed value does not match the county EMR"
)

# Standard column order: county_name, county_fips, intermediate inputs,
# avg_eff_prop_tax_rate, avg_eff_prop_tax_pct
cnty_df = cnty_df[
    [
        "county_name", "county_fips", "eff_millage_rate",
        "comm_real_fcv", "comm_real_av", "comm_real_est_tax",
        "comm_real_assess_ratio",
        "comm_pers_fcv", "comm_pers_av", "comm_pers_est_tax",
        "comm_pers_assess_ratio",
        "comm_fcv", "comm_av", "comm_est_tax", "all_net_eff_rate",
        "avg_eff_prop_tax_rate", "avg_eff_prop_tax_pct",
    ]
]
cnty_df = cnty_df.sort_values("county_name").reset_index(drop=True)
# Dollar values are whole dollars in the source; store them as integers.
dollar_cols = [
    "comm_real_fcv", "comm_real_av", "comm_real_est_tax", "comm_pers_fcv",
    "comm_pers_av", "comm_pers_est_tax", "comm_fcv", "comm_av",
    "comm_est_tax",
]
cnty_df[dollar_cols] = cnty_df[dollar_cols].round().astype(np.int64)

# %%
# Validation checks
assert len(cnty_df) == N_COUNTIES, (
    f"Expected {N_COUNTIES} counties, got {len(cnty_df)}"
)
assert not cnty_df["county_name"].duplicated().any(), "Duplicate counties"
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
assert cnty_df["avg_eff_prop_tax_rate"].notna().all(), "Missing rates"
assert (cnty_df["avg_eff_prop_tax_rate"] > 0).all(), "Non-positive rates"
out_of_range = cnty_df[
    (cnty_df["avg_eff_prop_tax_rate"] < 0.002) |
    (cnty_df["avg_eff_prop_tax_rate"] > 0.035)
]
if len(out_of_range) > 0:
    print("WARNING: counties outside the 0.2%-3.5% plausibility range:")
    print(out_of_range)

show_cols = [
    "county_name", "eff_millage_rate", "comm_real_assess_ratio",
    "comm_pers_assess_ratio", "all_net_eff_rate", "avg_eff_prop_tax_pct"
]
print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.describe())
print("Highest 5 counties:")
print(cnty_df.nlargest(5, "avg_eff_prop_tax_rate")[show_cols])
print("Lowest 5 counties:")
print(cnty_df.nsmallest(5, "avg_eff_prop_tax_rate")[show_cols])
print(
    "Statewide commercial rate (sum tax / sum FCV): "
    f"{cnty_df['comm_est_tax'].sum() / cnty_df['comm_fcv'].sum():.4%}"
)
print(
    "Median county commercial rate: "
    f"{cnty_df['avg_eff_prop_tax_rate'].median():.4%}"
)

# %%
# Save this DataFrame as a csv file in the data/OK directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/OK/{OUT_FILE}")

# %%
