"""
Code for replicating analyses for Tennessee (TN) in DataCenterAtlas.org

Calculates average effective property tax rates by county for tax year 2025
from Tennessee Comptroller of the Treasury, Division of Property Assessments,
for the State Board of Equalization, "2025 Tax Aggregate Report of
Tennessee" (2025TaxAggregateReport.pdf),
https://comptroller.tn.gov/content/dam/cot/pa/documents/tax-aggregate-reports/2025TaxAggregateReport.pdf,
accessed Dec. 2, 2026 (the newest edition; the 2026 report is published
late in the following year). See data/TN/README.md.

Method: Tier B/D hybrid (published nominal rates of every overlapping levy,
weighted by industrial and commercial assessed value, converted to market
value with the State Board of Equalization appraisal ratio), 20/80 rule,
case 2. Tennessee has no state property tax. Counties levy a county rate
(schools are funded through it, or through a city school system's city
rate); cities, special school districts (SSDs), and a few fire and
industrial park districts levy on top. Table VI of the report gives, for
the county and for each taxing city, SSD, or district part in the county,
the county rate that applies there, the city or SSD rate, and the total. For
county i with county-wide rate b_i and sub-county rows j:

    tau_{i,c} = b_i + sum_j (AV^c_j / AV^c_i) * (total_j - b_i)

where AV^c is the industrial and commercial (I&C) assessed value of class c
(real at 40%, tangible personal at 30%; Table II). total_j - b_i is what
property in row j pays above the county-wide rate, including the lower
county rate inside some cities with their own school systems. Cities inside
an SSD pay both (Carroll, Gibson, Henry, Marion, Obion, Scott, Wilson), so
the add-ons stack; Williamson's Franklin SSD rows are already split into
disjoint parts. Then, with the county appraisal ratio AR_i (appraised value
/ market value; Table I, equal to the SBOE notice):

    avg_eff_prop_tax_rate_i = 0.2 * (0.40 * AR_i) * tau_{i,real} / 100
                              + 0.8 * (0.30 * AR_i) * tau_{i,pers} / 100

The State Board uses the appraisal ratio to equalize locally assessed
business tangible personal property with real property (SBOE notice: "the
factor used to equalize locally assessed tangible personal property ...
[shall not] exceed 1.0000"), so it applies to both classes.

Inputs in data/TN/ (the four CSVs are extracted from the PDF by
code/TN/tn_extract_pdfs.py with pdftotext -layout and checked against the
printed state totals):
- 2025TaxAggregateReport_table1.csv: Table I (appraisal ratio, assessments)
- 2025TaxAggregateReport_table2.csv: Table II (assessments by subclass)
- 2025TaxAggregateReport_table3.csv: Table III (estimated current value by
  subclass; implied personal property ratio, comparison only)
- 2025TaxAggregateReport_table6.csv: Table VI (2025 actual tax rates)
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
data_dir = os.path.join(proj_dir, "data", "TN")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    PERS_SHARE, REAL_SHARE, add_20_80_rates, add_pop_and_statewide,
    load_cnty_pop, norm_name, order_columns, validate_cnty_df
)

DATA_YEAR = 2025  # tax year 2025 (Jan. 1, 2025 assessment date)
STATE_FIPS = 47
N_COUNTIES = 95
OUT_FILE = f"cnty_prop_tax_rates_tn_{DATA_YEAR}.csv"
STEM = "2025TaxAggregateReport"
# Constitutional assessment levels (Tenn. Const. art. II, sec. 28; T.C.A.
# 67-5-801, 67-5-901): industrial and commercial real 40%, industrial and
# commercial tangible personal 30%, residential and farm real 25%.
IC_REAL_LEVEL = 0.40
IC_PERS_LEVEL = 0.30
RES_LEVEL = 0.25

# %%
# Read the extracted tables. Every table has the same 416 rows (95 counties
# + 321 cities, SSDs, and districts) in the same order, keyed by county,
# jurisdiction, level, and seq (order within the county).
KEY = ["county", "jurisdiction", "level", "seq"]
t1 = pd.read_csv(
    os.path.join(data_dir, f"{STEM}_table1.csv"),
    usecols=KEY + ["appraisal_ratio", "total_av"],
    dtype={"county": str, "jurisdiction": str, "level": str, "seq": int,
           "appraisal_ratio": np.float64, "total_av": np.float64},
)
t2 = pd.read_csv(
    os.path.join(data_dir, f"{STEM}_table2.csv"),
    usecols=KEY + ["ic_real_av", "res_real_av", "ic_pers_av"],
    dtype={"county": str, "jurisdiction": str, "level": str, "seq": int,
           "ic_real_av": np.float64, "res_real_av": np.float64,
           "ic_pers_av": np.float64},
)
t3 = pd.read_csv(
    os.path.join(data_dir, f"{STEM}_table3.csv"),
    usecols=KEY + ["ic_pers_val"],
    dtype={"county": str, "jurisdiction": str, "level": str, "seq": int,
           "ic_pers_val": np.float64},
)
t6 = pd.read_csv(
    os.path.join(data_dir, f"{STEM}_table6.csv"),
    usecols=KEY + ["multi_county", "cnty_rate_2025", "city_ssd_rate_2025",
                   "total_rate_2025"],
    dtype={"county": str, "jurisdiction": str, "level": str, "seq": int,
           "multi_county": bool, "cnty_rate_2025": np.float64,
           "city_ssd_rate_2025": np.float64, "total_rate_2025": np.float64},
)
rows = t6.merge(t1, on=KEY, how="inner", validate="1:1")
rows = rows.merge(t2, on=KEY, how="inner", validate="1:1")
rows = rows.merge(t3, on=KEY, how="inner", validate="1:1")
assert len(rows) == 416 and (rows["level"] == "county").sum() == N_COUNTIES
assert not rows.drop(columns="appraisal_ratio").isna().any().any()

print("DETAILS FOR rows")
print(rows.dtypes)
print(rows.head(10))
print(rows.describe())

# %%
# County-level values: county-wide rate b_i, appraisal ratio, and the class
# assessed values that serve as weights.
cty = rows[rows["level"] == "county"].set_index("county")
assert (cty["city_ssd_rate_2025"] == 0).all()
sub = rows[rows["level"] == "sub"].copy()
sub["base_rate"] = sub["county"].map(cty["total_rate_2025"])
sub["addon"] = sub["total_rate_2025"] - sub["base_rate"]
for c in ["ic_real_av", "ic_pers_av", "total_av", "res_real_av"]:
    sub[f"wt_{c}"] = sub[c] / sub["county"].map(cty[c])
    # A city, SSD, or district part can't hold more value than its county.
    assert (sub[f"wt_{c}"] <= 1 + 1e-9).all(), sub.loc[
        sub[f"wt_{c}"] > 1, ["county", "jurisdiction", f"wt_{c}"]]
    sub[f"wadd_{c}"] = sub[f"wt_{c}"] * sub["addon"]

# The only negative add-ons are rows where the county levies a lower rate
# than its county-wide rate (cities or SSDs with their own schools) and the
# row's own rate does not make up the difference.
print("Rows with negative add-ons:")
print(sub.loc[sub["addon"] < 0, ["county", "jurisdiction", "base_rate",
                                 "cnty_rate_2025", "city_ssd_rate_2025",
                                 "addon"]])

agg = sub.groupby("county").agg(
    n_sub_districts=("jurisdiction", "size"),
    ic_real_wtd_addon=("wadd_ic_real_av", "sum"),
    ic_pers_wtd_addon=("wadd_ic_pers_av", "sum"),
    total_av_wtd_addon=("wadd_total_av", "sum"),
    res_wtd_addon=("wadd_res_real_av", "sum"),
    ic_real_sub_share_sum=("wt_ic_real_av", "sum"),
)
cnty_df = cty[["appraisal_ratio", "total_rate_2025", "ic_real_av",
               "ic_pers_av", "ic_pers_val"]].join(agg, how="left")
cnty_df = cnty_df.rename(columns={"total_rate_2025": "cnty_rate_per100"})
fill = ["n_sub_districts", "ic_real_wtd_addon", "ic_pers_wtd_addon",
        "total_av_wtd_addon", "res_wtd_addon", "ic_real_sub_share_sum"]
cnty_df[fill] = cnty_df[fill].fillna(0.0)
cnty_df["n_sub_districts"] = cnty_df["n_sub_districts"].astype(np.int64)
cnty_df = cnty_df.reset_index()
# Shares sum to more than 1 only where SSDs cover the county and cities sit
# inside them (stacked levies).
print("Counties where sub-county I&C real shares sum to more than 1:")
print(cnty_df.loc[cnty_df["ic_real_sub_share_sum"] > 1,
                  ["county", "n_sub_districts", "ic_real_sub_share_sum"]])

# %%
# Census county names (Census capitalization, e.g. "DeKalb", "McMinn") and
# FIPS codes, matched on normalized names.
pop = load_cnty_pop(STATE_FIPS, DATA_YEAR)
name_map = dict(zip(pop["census_name"].map(norm_name), pop["census_name"]))
fips_map = dict(zip(pop["census_name"], pop["county_fips"]))
cnty_df["county_name"] = cnty_df["county"].map(norm_name).map(name_map)
assert cnty_df["county_name"].notna().all(), cnty_df.loc[
    cnty_df["county_name"].isna(), "county"]
cnty_df["county_fips"] = cnty_df["county_name"].map(fips_map)
cnty_df = cnty_df.drop(columns="county")

# %%
# Class tax rates per $100 of assessed value and per $1, then the 20/80 rule.
cnty_df["tax_rate_real_per100"] = (
    cnty_df["cnty_rate_per100"] + cnty_df["ic_real_wtd_addon"]
)
cnty_df["tax_rate_pers_per100"] = (
    cnty_df["cnty_rate_per100"] + cnty_df["ic_pers_wtd_addon"]
)
cnty_df["tax_rate_real_dec"] = cnty_df["tax_rate_real_per100"] / 100
cnty_df["tax_rate_pers_dec"] = cnty_df["tax_rate_pers_per100"] / 100
cnty_df["ar_real"] = IC_REAL_LEVEL * cnty_df["appraisal_ratio"]
cnty_df["ar_pers"] = IC_PERS_LEVEL * cnty_df["appraisal_ratio"]
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real="ar_real",
    tax_rate_real="tax_rate_real_dec",
    assess_ratio_pers="ar_pers",
    tax_rate_pers="tax_rate_pers_dec",
)

# %%
# Comparison columns (not used by the web tool):
# (1) county-wide rate only: an unincorporated site outside any city, SSD,
#     or district
cnty_df["avg_eff_rate_cnty_only"] = (
    (REAL_SHARE * IC_REAL_LEVEL + PERS_SHARE * IC_PERS_LEVEL)
    * cnty_df["appraisal_ratio"] * cnty_df["cnty_rate_per100"] / 100
)
# (2) city/SSD/district add-ons weighted by total assessed value (all
#     classes) instead of I&C assessed value
cnty_df["avg_eff_rate_total_av_wts"] = (
    (REAL_SHARE * IC_REAL_LEVEL + PERS_SHARE * IC_PERS_LEVEL)
    * cnty_df["appraisal_ratio"]
    * (cnty_df["cnty_rate_per100"] + cnty_df["total_av_wtd_addon"]) / 100
)
# (3) personal property not equalized (AR_pers = 0.30): the upper bound if
#     a data center's equipment were assessed at 30% of its full schedule
#     value
cnty_df["avg_eff_rate_pers_unequalized"] = (
    REAL_SHARE * cnty_df["eff_rate_real"]
    + PERS_SHARE * IC_PERS_LEVEL * cnty_df["tax_rate_pers_dec"]
)
# (4) personal property ratio implied by the Comptroller's Table III value
#     estimate for all I&C personal property in the county (assessed / 0.30 /
#     estimated current value); it lies between the appraisal ratio and 1
#     because not all business personal property is equalized
cnty_df["pers_ratio_t3_implied"] = (
    cnty_df["ic_pers_av"] / IC_PERS_LEVEL / cnty_df["ic_pers_val"]
)
assert (cnty_df["pers_ratio_t3_implied"]
        >= cnty_df["appraisal_ratio"] - 0.002).all()
assert (cnty_df["pers_ratio_t3_implied"] <= 1.0005).all()
cnty_df["avg_eff_rate_pers_t3_ratio"] = (
    REAL_SHARE * cnty_df["eff_rate_real"]
    + PERS_SHARE * IC_PERS_LEVEL * cnty_df["pers_ratio_t3_implied"]
    * cnty_df["tax_rate_pers_dec"]
)
# (5) check only: effective rate on residential property (25% level),
#     weighted by residential assessed value, to compare with published
#     homeowner effective rates
cnty_df["res_eff_rate_check"] = (
    RES_LEVEL * cnty_df["appraisal_ratio"]
    * (cnty_df["cnty_rate_per100"] + cnty_df["res_wtd_addon"]) / 100
)

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.head(10))
print(cnty_df.describe())

# %%
# Attach Census populations (matched on county_fips), append the
# population-weighted Statewide row, and order the columns.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df, inputs=[
    "appraisal_ratio", "cnty_rate_per100", "n_sub_districts",
    "ic_real_av", "ic_real_sub_share_sum", "ic_real_wtd_addon",
    "tax_rate_real_per100", "ic_pers_av", "ic_pers_wtd_addon",
    "tax_rate_pers_per100", "total_av_wtd_addon", "ic_pers_val",
    "pers_ratio_t3_implied", "avg_eff_rate_cnty_only",
    "avg_eff_rate_total_av_wts", "avg_eff_rate_pers_unequalized",
    "avg_eff_rate_pers_t3_ratio", "res_eff_rate_check",
])

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
cn = cnty_df[cnty_df["county_name"] != "Statewide"].set_index("county_name")
assert np.allclose(cn["assess_ratio_real"], 0.4 * cn["appraisal_ratio"])
assert np.allclose(cn["assess_ratio_pers"], 0.3 * cn["appraisal_ratio"])
# Spot checks (per $100): Davidson GSD 2.782 everywhere, plus the Urban
# Services District's 0.032 (USD total 2.814) and satellite city rates.
assert np.isclose(cn.loc["Davidson", "cnty_rate_per100"], 2.782)
assert np.isclose(cn.loc["Shelby", "cnty_rate_per100"], 2.69)
assert 2.69 < cn.loc["Shelby", "tax_rate_real_per100"] < 2.69 + 2.5808
print("Median county rate (%):",
      round(100 * cn["avg_eff_prop_tax_rate"].median(), 4))
print("Medians (%) of the main rate and the comparison rates:")
cmp_cols = ["avg_eff_prop_tax_rate", "avg_eff_rate_cnty_only",
            "avg_eff_rate_total_av_wts", "avg_eff_rate_pers_unequalized",
            "avg_eff_rate_pers_t3_ratio", "res_eff_rate_check"]
print((100 * cn[cmp_cols].median()).round(3).to_string())
print("Statewide (pop-weighted, %):")
print((100 * cnty_df.iloc[-1][cmp_cols].astype(float)).round(3).to_string())

# %%
# Save this DataFrame as a csv file in the data/TN directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/TN/{OUT_FILE}")
# Then run the cross-state check from the repo root:
#   uv run python code/all/cross_state_stats.py --state TN

# %%
