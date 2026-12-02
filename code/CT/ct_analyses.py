"""
Code for replicating analyses for Connecticut (CT) in DataCenterAtlas.org

Calculates average effective property tax rates by planning region (the
Census county-equivalents for Connecticut since 2022) for fiscal year 2026
(July 1, 2025 - June 30, 2026; October 1, 2024 Grand List), from four files
published by the CT Office of Policy and Management (OPM), Intergovernmental
Policy and Planning Division, on the CT Open Data Portal (data.ct.gov), all
accessed Dec. 2, 2026:
- "Mill Rates for FY 2014-2027" (dataset emyx-j53e),
  https://data.ct.gov/Local-Government/Mill-Rates-for-FY-2014-2025/emyx-j53e,
  saved as data/CT/Mill_Rates_for_FY_2014-2027.csv;
- "Tax Levy by Municipality and Special Tax District, FY 2019-2027" (dataset
  he33-brru), https://data.ct.gov/d/he33-brru, saved as
  data/CT/Tax_Levy_by_Municipality_and_Special_Tax_District_FY_2019-2027.csv;
- "Equalized Net Grand List by Town (2011-2024 GL)" (dataset 8rr8-a322),
  https://data.ct.gov/d/8rr8-a322, saved as
  data/CT/Equalized_Net_Grand_List_by_Town_2011-2024_GL.csv;
- "Municipal Fiscal Indicators: Connecticut Totals and Averages, 2014-2023"
  (dataset ryvc-y5rf), https://data.ct.gov/d/ryvc-y5rf, saved as
  data/CT/Municipal_Fiscal_Indicators_Connecticut_Totals_and_Averages_2014-2023.csv
  (statewide comparison only).
Towns are mapped to planning regions with U.S. Census Bureau, "City and Town
Population Totals: 2020-2025" (Vintage 2025), sub-est2025_9.csv,
https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025_9.csv,
saved as data/CT/sub-est2025_9.csv.

Method: Tier B, by town, aggregated to the 9 planning regions. For each of the
169 towns:
- tax rate on real property (mills on assessed value) = all FY 2026 real
  property levies of the town and of every special taxing district inside it
  (fire districts, boroughs, the City of Groton, sewer and service districts)
  divided by the town's real property assessed value implied by the base
  levy (levy / mill rate). This weights each district's rate by the share of
  the town's real property it covers.
- tax rate on personal property = the town's real and personal property mill
  rate times (all personal property levies / the town's personal property
  levy), i.e., plus district personal property levies by coverage.
- assessment ratio on real property = OPM's sales-based assessment ratio for
  commercial, industrial, and public utility property ("CIP Ratio") for the
  2024 Grand List. Property is assessed at 70% of its value at the last
  revaluation (CGS 12-62a, 12-62), and new construction is valued as of the
  last revaluation, so the ratio to current market value is below 70% in most
  towns.
- assessment ratio on personal property = 70% (CGS 12-71, 12-63; personal
  property is valued every year, and OPM's equalized grand list uses 70%).
The planning region rate is the town rates weighted by total equalized net
grand list (OPM's full market value estimate of all taxable property). Case 2
of the 20/80 rule (business personal property, including data center
equipment, is taxed at the same mill rate, but the assessment ratios differ).
See data/CT/README.md.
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
data_dir = os.path.join(proj_dir, "data", "CT")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    REAL_SHARE, PERS_SHARE, add_20_80_rates, add_pop_and_statewide,
    order_columns, validate_cnty_df
)

DATA_YEAR = 2026  # fiscal year ending June 30, 2026 (Oct. 1, 2024 Grand List)
GL_YEAR = 2024
STATE_FIPS = 9
N_COUNTIES = 9  # 9 planning regions (Census county-equivalents since 2022)
N_TOWNS = 169
AR_PERS = 0.70  # statutory assessment ratio on personal property
OUT_FILE = f"cnty_prop_tax_rates_ct_{DATA_YEAR}.csv"
MILL_FILE = "Mill_Rates_for_FY_2014-2027.csv"
LEVY_FILE = "Tax_Levy_by_Municipality_and_Special_Tax_District_FY_2019-2027.csv"
ENGL_FILE = "Equalized_Net_Grand_List_by_Town_2011-2024_GL.csv"
MFI_FILE = (
    "Municipal_Fiscal_Indicators_Connecticut_Totals_and_Averages_2014-2023.csv"
)
POP_SUB_FILE = "sub-est2025_9.csv"
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# In three cities the town row is not the rate on real property; districts
# that partition the city carry the full ("alternative total") real property
# rate instead:
# - Stamford: the town row (27.17 mills) is the Personal Property District
#   rate; real property pays the rate of tax district A, B, C, or C/S (Stamford
#   Board of Finance mill rate resolution, May 22, 2025). The town row's real
#   property levy is 0.
# - Norwalk: the town row (32.00 mills) carries only personal property and
#   motor vehicle levies; real property pays the rate of taxing district 1st
#   through 6th (21.2829 city mills plus district mills).
# - Meriden: real property in the Second District pays 40.10 mills instead of
#   the city rate of 37.91 (personal property pays 37.91 everywhere).
# For these cities the base real property assessed value is the sum over the
# listed rows of levy / mill rate. Small add-on districts in these cities
# (Stamford Downtown SSD, River Turn, Norwalk Birchwood, Canfield Island) are
# handled like any other district.
ALT_TOTAL_ROWS = {
    80: ["Meriden", "Meriden - Meriden - District 2"],
    103: ["Norwalk - Norwalk 1st Downtown", "Norwalk - Norwalk 2nd South",
          "Norwalk - Norwalk 3rd East",
          "Norwalk - Norwalk 4th Sewered Main Area",
          "Norwalk - Norwalk 5th No Garbage Main Area",
          "Norwalk - Norwalk 6th Rowayton"],
    135: ["Stamford - Stamford A", "Stamford - Stamford B",
          "Stamford - Stamford C", "Stamford - Stamford CS"],
}

# %%
# Read the FY 2026 mill rates: 525 rows, the 169 towns plus 356 special
# taxing districts, flat-fee associations, and consolidated (dissolved)
# districts. Town rows are the rows whose name has no " - " district suffix.
mill_df = pd.read_csv(
    os.path.join(data_dir, MILL_FILE),
    usecols=["Fiscal Year End June 30", "Town Code", "Service District Code",
             "Municipality/District", "Mill Rate - Real & Personal Property",
             "Mill Rate - Motor Vehicle"],
    dtype={"Service District Code": str, "Municipality/District": str},
).rename(columns={
    "Fiscal Year End June 30": "fiscal_year", "Town Code": "town_code",
    "Service District Code": "district_code",
    "Municipality/District": "muni_district",
    "Mill Rate - Real & Personal Property": "mill_rate",
    "Mill Rate - Motor Vehicle": "mill_rate_mv",
})
mill_df = mill_df[mill_df["fiscal_year"] == DATA_YEAR].copy()
assert len(mill_df) == 525
mill_df["town_code"] = mill_df["town_code"].astype(int)
mill_df["is_town"] = ~mill_df["muni_district"].str.contains(" - ",
                                                             regex=False)
assert mill_df["is_town"].sum() == N_TOWNS
assert mill_df["muni_district"].is_unique

print("DETAILS FOR mill_df")
print(mill_df.dtypes)
print(mill_df.head(10))
print(mill_df.describe())

# %%
# Read the FY 2026 levies: one row per town or district, plus one blank row
# at the end of the FY 2026 block (no town code), which we drop. Levy rows
# match the mill rate rows one to one by town code and name. Consolidated
# Manchester and New Hartford districts have no levy (NaN -> 0).
levy_df = pd.read_csv(
    os.path.join(data_dir, LEVY_FILE),
    usecols=["Fiscal Year", "Town Code", "Municipality/District",
             "Net Real Property Levy", "Net Personal Property Levy",
             "Net Motor Vehicle Levy", "Total Tax Levy"],
    dtype={"Municipality/District": str},
).rename(columns={
    "Fiscal Year": "fiscal_year", "Town Code": "town_code",
    "Municipality/District": "muni_district",
    "Net Real Property Levy": "real_levy",
    "Net Personal Property Levy": "pers_levy",
    "Net Motor Vehicle Levy": "mv_levy", "Total Tax Levy": "tot_levy",
})
levy_df = levy_df[(levy_df["fiscal_year"] == DATA_YEAR) &
                  levy_df["town_code"].notna()].copy()
assert len(levy_df) == 525
levy_df["town_code"] = levy_df["town_code"].astype(int)
for c in ["real_levy", "pers_levy", "mv_levy", "tot_levy"]:
    levy_df[c] = levy_df[c].fillna(0.0)

row_df = mill_df.merge(levy_df.drop(columns="fiscal_year"),
                       on=["town_code", "muni_district"], how="inner",
                       validate="1:1")
assert len(row_df) == 525, "Levy rows don't match mill rate rows"

print("DETAILS FOR row_df (towns and districts)")
print(row_df.dtypes)
print(row_df.describe())

# %%
# Combined (town + district) tax rates on real and personal property, by
# town. base_av is the assessed value that the base rate applies to.
row_df["alt_total"] = [
    name in ALT_TOTAL_ROWS.get(tc, [])
    for tc, name in zip(row_df["town_code"], row_df["muni_district"])
]
assert row_df["alt_total"].sum() == sum(len(v) for v in ALT_TOTAL_ROWS.values())
row_df["real_base"] = np.where(
    row_df["town_code"].isin(list(ALT_TOTAL_ROWS)), row_df["alt_total"],
    row_df["is_town"],
)
assert (row_df.loc[row_df["real_base"], "mill_rate"] > 0).all()
row_df["real_base_av"] = np.where(
    row_df["real_base"], row_df["real_levy"] / row_df["mill_rate"] * 1e3, 0.0
)
row_df["town_real_levy"] = np.where(row_df["is_town"], row_df["real_levy"],
                                    0.0)
row_df["town_pers_levy"] = np.where(row_df["is_town"], row_df["pers_levy"],
                                    0.0)
town_df = row_df.groupby("town_code", as_index=False).agg(
    n_districts=("is_town", lambda s: int((~s).sum())),
    real_levy=("real_levy", "sum"), pers_levy=("pers_levy", "sum"),
    mv_levy=("mv_levy", "sum"), tot_levy=("tot_levy", "sum"),
    real_base_av=("real_base_av", "sum"),
    town_real_levy=("town_real_levy", "sum"),
    town_pers_levy=("town_pers_levy", "sum"),
)
towns = row_df.loc[row_df["is_town"], ["town_code", "muni_district",
                                       "mill_rate", "mill_rate_mv"]]
town_df = town_df.merge(towns, on="town_code", how="inner", validate="1:1")
town_df = town_df.rename(columns={"muni_district": "town_name",
                                  "mill_rate": "town_mill_rate"})
assert len(town_df) == N_TOWNS
# Mills on assessed value, town plus districts weighted by coverage
town_df["real_mills"] = town_df["real_levy"] / town_df["real_base_av"] * 1e3
town_df["pers_mills"] = (town_df["town_mill_rate"] * town_df["pers_levy"] /
                         town_df["town_pers_levy"])
# Base-only rates (no add-on districts), for comparison
town_df["real_mills_no_dist"] = (
    town_df["town_real_levy"] / town_df["real_base_av"] * 1e3
)
alt = town_df["town_code"].isin(list(ALT_TOTAL_ROWS))
town_df.loc[alt, "real_mills_no_dist"] = (
    row_df[row_df["alt_total"]].groupby("town_code")["real_levy"].sum()
    .reindex(town_df.loc[alt, "town_code"]).values /
    town_df.loc[alt, "real_base_av"] * 1e3
)
assert np.allclose(
    town_df.loc[~alt, "real_mills_no_dist"], town_df.loc[~alt, "town_mill_rate"]
)
assert (town_df["real_mills"] >= town_df["real_mills_no_dist"] - 1e-9).all()
assert (town_df["pers_mills"] >= town_df["town_mill_rate"] - 1e-9).all()

print("Towns with the largest district add-on to the real property rate:")
town_df["real_dist_add_mills"] = (town_df["real_mills"] -
                                  town_df["real_mills_no_dist"])
print(town_df.nlargest(12, "real_dist_add_mills")[
    ["town_name", "n_districts", "town_mill_rate", "real_mills_no_dist",
     "real_mills", "pers_mills"]].to_string())
print(town_df.loc[alt, ["town_name", "town_mill_rate", "real_mills_no_dist",
                        "real_mills", "pers_mills"]].to_string())

# %%
# Read the equalized net grand list for the 2024 Grand List (169 towns; the
# file's "Total" row is dropped). Ratios are assessed / market value in
# percent; equalized values are market values.
engl_df = pd.read_csv(
    os.path.join(data_dir, ENGL_FILE),
    usecols=["Town Code", "Town Name", "Grand List Year", "CIP Net",
             "CIP Ratio", "CIP Equalized", "Total Real Property",
             "Total Real Property Equalized", "Total Personal Property MVPP",
             "Total Personal Property Ratio",
             "Total Personal Property Equalized", "Total Net Assessment",
             "Total Equalized"],
    dtype={"Town Name": str},
).rename(columns={
    "Town Code": "town_code", "Town Name": "engl_name",
    "Grand List Year": "gl_year", "CIP Net": "cip_net",
    "CIP Ratio": "cip_ratio_pct", "CIP Equalized": "cip_eq_val",
    "Total Real Property": "real_net", "Total Real Property Equalized":
    "real_eq_val", "Total Personal Property MVPP": "mvpp_net",
    "Total Personal Property Ratio": "pers_ratio_pct",
    "Total Personal Property Equalized": "mvpp_eq_val",
    "Total Net Assessment": "tot_net", "Total Equalized": "tot_eq_val",
})
engl_df = engl_df[(engl_df["gl_year"] == GL_YEAR) &
                  (engl_df["engl_name"] != "Total")].copy()
assert len(engl_df) == N_TOWNS and engl_df["town_code"].is_unique
engl_df["town_code"] = engl_df["town_code"].astype(int)
# OPM equalizes personal property (incl. motor vehicles) at 70% everywhere.
assert (engl_df["pers_ratio_pct"] == 70).all()

print("DETAILS FOR engl_df")
print(engl_df.dtypes)
print(engl_df.describe())

town_df = town_df.merge(engl_df, on="town_code", how="inner", validate="1:1")
assert len(town_df) == N_TOWNS
assert (town_df["town_name"] == town_df["engl_name"]).all()

# Check: implied base real property assessed value vs. OPM's 2024 net real
# property grand list (they differ by grand list corrections, Board of
# Assessment Appeals changes, and fixed assessments).
gap = town_df["real_base_av"] / town_df["real_net"] - 1
print("Implied real AV / ENGL real net - 1:")
print(gap.describe())
print(town_df.loc[gap.abs() > 0.03, ["town_name", "real_base_av",
                                     "real_net"]].to_string())
assert (gap.abs() < 0.13).all() and gap.abs().median() < 0.01

# %%
# Town effective rates per dollar of market value
town_df["ar_real"] = town_df["cip_ratio_pct"] / 100
town_df["eff_real"] = town_df["ar_real"] * town_df["real_mills"] / 1e3
town_df["eff_pers"] = AR_PERS * town_df["pers_mills"] / 1e3
town_df["eff_real_no_dist"] = (town_df["ar_real"] *
                               town_df["real_mills_no_dist"] / 1e3)
town_df["eff_pers_no_dist"] = AR_PERS * town_df["town_mill_rate"] / 1e3
# All-property equalized rate (OPM's "equalized mill rate" concept): every
# levy, incl. motor vehicles and districts, / total equalized net grand list
town_df["all_prop_eq_rate"] = town_df["tot_levy"] / town_df["tot_eq_val"]

print("DETAILS FOR town_df")
print(town_df[["town_name", "town_mill_rate", "real_mills", "pers_mills",
               "cip_ratio_pct", "eff_real", "eff_pers",
               "all_prop_eq_rate"]].describe())

# %%
# Map the towns to planning regions with the Census subcounty file: SUMLEV
# 061 rows are the 169 towns (county subdivisions), with the planning region
# code in COUNTY; SUMLEV 050 rows give the planning region names.
sub_df = pd.read_csv(
    os.path.join(data_dir, POP_SUB_FILE), encoding="latin-1",
    usecols=["SUMLEV", "STATE", "COUNTY", "COUSUB", "NAME"],
    dtype={"SUMLEV": str, "STATE": str, "COUNTY": str, "COUSUB": str,
           "NAME": str},
)
reg_names = sub_df[sub_df["SUMLEV"] == "050"].copy()
reg_names["county_fips"] = reg_names["STATE"] + reg_names["COUNTY"]
reg_names["county_name"] = reg_names["NAME"].str.replace(
    " Planning Region", "", regex=False
)
assert len(reg_names) == N_COUNTIES
cousub = sub_df[sub_df["SUMLEV"] == "061"].copy()
assert len(cousub) == N_TOWNS
assert cousub["NAME"].str.endswith(" town").all()
cousub["town_name"] = cousub["NAME"].str.replace(" town$", "", regex=True)
cousub["county_fips"] = cousub["STATE"] + cousub["COUNTY"]
town_df = town_df.merge(cousub[["town_name", "county_fips"]], on="town_name",
                        how="left", validate="1:1")
assert town_df["county_fips"].notna().all(), "Unmatched town names"
town_df = town_df.merge(reg_names[["county_fips", "county_name"]],
                        on="county_fips", how="left", validate="m:1")
assert town_df["county_name"].notna().all()

# %%
# Aggregate to planning regions, weighting town rates by total equalized net
# grand list (market value of all taxable property). Comparison: weighting by
# commercial/industrial/public utility equalized value.
w = town_df["tot_eq_val"]
wc = town_df["cip_eq_val"]
for c in ["real_mills", "pers_mills", "eff_real", "eff_pers",
          "eff_real_no_dist", "eff_pers_no_dist", "real_mills_no_dist",
          "town_mill_rate"]:
    town_df[f"{c}_x_w"] = town_df[c] * w
for c in ["eff_real", "eff_pers"]:
    town_df[f"{c}_x_wc"] = town_df[c] * wc
sum_cols = [c for c in town_df.columns if c.endswith(("_x_w", "_x_wc"))] + [
    "tot_eq_val", "cip_eq_val", "cip_net", "tot_levy", "real_levy",
    "pers_levy", "n_districts"]
cnty_df = town_df.groupby(["county_name", "county_fips"], as_index=False)[
    sum_cols].sum()
cnty_df = cnty_df.merge(
    town_df.groupby("county_fips", as_index=False).agg(
        n_towns=("town_name", "size")),
    on="county_fips", how="inner", validate="1:1",
)
assert len(cnty_df) == N_COUNTIES and cnty_df["n_towns"].sum() == N_TOWNS
for c in ["real_mills", "pers_mills", "eff_real", "eff_pers",
          "eff_real_no_dist", "eff_pers_no_dist", "real_mills_no_dist",
          "town_mill_rate"]:
    cnty_df[c] = cnty_df[f"{c}_x_w"] / cnty_df["tot_eq_val"]
cnty_df["tax_rate_real_in"] = cnty_df["real_mills"] / 1e3
cnty_df["tax_rate_pers_in"] = cnty_df["pers_mills"] / 1e3
# Implied real assessment ratio, so that AR x tax rate = weighted eff_real
cnty_df["ar_real_in"] = cnty_df["eff_real"] / cnty_df["tax_rate_real_in"]
# eff_pers = 0.7 x weighted pers mills exactly
assert np.allclose(cnty_df["eff_pers"], AR_PERS * cnty_df["tax_rate_pers_in"])
# Average commercial/industrial assessment ratio (CIP net / CIP equalized)
cnty_df["cip_ratio"] = cnty_df["cip_net"] / cnty_df["cip_eq_val"]

# Comparison columns (not used in the rate)
cnty_df["no_dist_avg_eff_rate"] = (
    REAL_SHARE * cnty_df["eff_real_no_dist"] +
    PERS_SHARE * cnty_df["eff_pers_no_dist"]
)
cnty_df["cip_wtd_avg_eff_rate"] = (
    REAL_SHARE * cnty_df["eff_real_x_wc"] / cnty_df["cip_eq_val"] +
    PERS_SHARE * cnty_df["eff_pers_x_wc"] / cnty_df["cip_eq_val"]
)
cnty_df["all_prop_eq_rate"] = cnty_df["tot_levy"] / cnty_df["tot_eq_val"]
cnty_df = cnty_df.rename(columns={
    "town_mill_rate": "town_mill_rate_wtd",
    "real_mills": "real_mills_wtd", "pers_mills": "pers_mills_wtd",
})

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.head(10))
print(cnty_df.describe())

# %%
# 20/80 rule, case 2: personal property (incl. data center equipment) pays
# the same mill rates as real property, but at 70% of current value, while
# real property's ratio to current market value is the CIP sales ratio.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real="ar_real_in", tax_rate_real="tax_rate_real_in",
    assess_ratio_pers=AR_PERS, tax_rate_pers="tax_rate_pers_in",
)
assert np.allclose(cnty_df["eff_rate_real"], cnty_df["eff_real"])
assert np.allclose(cnty_df["eff_rate_pers"], cnty_df["eff_pers"])

# %%
# Attach Census populations by FIPS, put the columns in the standard order,
# and append the population-weighted "Statewide" row.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=["n_towns", "n_districts", "tot_eq_val", "cip_eq_val", "tot_levy",
            "town_mill_rate_wtd", "real_mills_wtd", "pers_mills_wtd",
            "cip_ratio", "no_dist_avg_eff_rate", "cip_wtd_avg_eff_rate",
            "all_prop_eq_rate"],
)

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
reg = cnty_df.iloc[:-1]
print("Median planning region data center rate: "
      f"{reg['avg_eff_prop_tax_rate'].median():.4%}")
print(cnty_df[["county_name", "county_fips", "n_towns", "real_mills_wtd",
               "pers_mills_wtd", "assess_ratio_real", "eff_rate_real",
               "eff_rate_pers", "no_dist_avg_eff_rate",
               "cip_wtd_avg_eff_rate", "all_prop_eq_rate",
               "avg_eff_prop_tax_pct"]].to_string())

# Statewide comparison: OPM's published equalized mill rate (all levies /
# equalized net grand list), Municipal Fiscal Indicators, FY 2023, vs. the
# same ratio computed here from the levy and ENGL files.
mfi = pd.read_csv(
    os.path.join(data_dir, MFI_FILE),
    usecols=["Level of Geography", "Calculation", "Fiscal Year End",
             "Equalized Mill Rate"],
)
mfi_2023 = mfi[(mfi["Level of Geography"] == "All Municipalities") &
               (mfi["Calculation"] == "Sum") &
               (mfi["Fiscal Year End"] == 2023)]["Equalized Mill Rate"]
assert len(mfi_2023) == 1
print(f"OPM MFI FY 2023 statewide equalized mill rate: {mfi_2023.iloc[0]}")
# Rebuild the FY 2023 figure from the same two data.ct.gov files (FY 2023
# levies / 2021 Grand List ENGL); it should be close to OPM's 16.82.
levy_all = pd.read_csv(os.path.join(data_dir, LEVY_FILE),
                       usecols=["Fiscal Year", "Total Tax Levy"])
engl_all = pd.read_csv(os.path.join(data_dir, ENGL_FILE),
                       usecols=["Town Name", "Grand List Year",
                                "Total Equalized"])
engl_all = engl_all[engl_all["Town Name"] != "Total"]
eq_mills_2023 = (
    levy_all.loc[levy_all["Fiscal Year"] == 2023, "Total Tax Levy"].sum() /
    engl_all.loc[engl_all["Grand List Year"] == 2021, "Total Equalized"].sum()
    * 1e3
)
print(f"Rebuilt FY 2023 statewide equalized mill rate: {eq_mills_2023:.2f}")
assert abs(eq_mills_2023 / mfi_2023.iloc[0] - 1) < 0.01
print("This file, FY 2026 levies / 2024 GL ENGL, statewide (mills): "
      f"{town_df['tot_levy'].sum() / town_df['tot_eq_val'].sum() * 1e3:.2f}")
town_dc = REAL_SHARE * town_df["eff_real"] + PERS_SHARE * town_df["eff_pers"]
print("Equalized-value-weighted state data center rate: "
      f"{town_dc.mul(w).sum() / w.sum():.4%}")
print("Town data center rates (min, median, max): "
      f"{town_dc.min():.4%}, {town_dc.median():.4%}, {town_dc.max():.4%}")
print(town_df.assign(dc=town_dc).nlargest(5, "dc")[
    ["town_name", "county_name", "real_mills", "pers_mills",
     "cip_ratio_pct", "dc"]].to_string())
print(town_df.assign(dc=town_dc).nsmallest(5, "dc")[
    ["town_name", "county_name", "real_mills", "pers_mills",
     "cip_ratio_pct", "dc"]].to_string())

# %%
# Save this DataFrame as a csv file in the data/CT directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/CT/{OUT_FILE}")
