"""
Code for replicating analyses for Rhode Island (RI) in DataCenterAtlas.org

Calculates average effective property tax rates by county for fiscal year
2026 (FY2026; Dec. 31, 2024 assessment date, tax roll year 2025) from the
Rhode Island Department of Revenue, Division of Municipal Finance, "FY 2026
Rhode Island Tax Rates by Class of Property",
https://municipalfinance.ri.gov/sites/g/files/xkgbur546/files/2025-11/2025-Tax-Rates-12-31-24%20Final.pdf,
plus the Division's FY2026 "Statewide Net Assessed Value by Class of
Property" and "Statewide Tax Levy by Class of Property", its 2025 (FY2026)
fire district tax rates (updated 5/27/2026), and the 2023 AEWAV report (12/31/22
assessment ratios, comparison only), all accessed Dec. 2, 2026. The PDFs are
extracted to CSVs by code/RI/ri_extract_pdfs.py. Town-to-county mapping and
town populations come from U.S. Census Bureau Vintage 2025 subcounty
estimates (sub-est2025_44.csv). See data/RI/README.md.

Method: Tier D weighted (official municipal class rates, aggregated to
counties). Rhode Island has no county government; its 39 cities and towns
levy the property tax (schools are town departments, so the town rate covers
them), and fire districts levy separately in 11 towns. For town t
(rates per $1,000 of assessed value):
    tau_real_t = commercial real estate rate_t + fire add-on (commercial)_t
    tau_pers_t = tangible personal property rate_t + fire add-on (TPP)_t
The fire add-on is the mean of the reported rates of the town's fire-service
districts (no district boundaries or values are published). Property is
assessed at 100% of full and fair cash value (R.I. Gen. Laws 44-5-12), with
revaluations or statistical updates every 3 years, so AR = 1 for both
classes. County rate = town rates weighted by commercial/industrial net
assessed value. 20/80 rule: case 2 (TPP rates are higher than commercial
real estate rates in most towns).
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
data_dir = os.path.join(proj_dir, "data", "RI")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2026  # FY2026 (12/31/2024 assessment); FY end-year convention
STATE_FIPS = 44
N_COUNTIES = 5  # Bristol, Kent, Newport, Providence, Washington
N_MUNI = 39  # 8 cities and 31 towns
OUT_FILE = f"cnty_prop_tax_rates_ri_{DATA_YEAR}.csv"
RATES_FILE = "2025-Tax-Rates-12-31-24 Final.csv"
NAV_FILE = "Statewide-Net-Assessed-Value-by-Class-of-Property-12-31-24.csv"
LEVY_FILE = "Statewide-Tax-Levy-by-Class-of-Property-12-31-24A.csv"
FIRE_FILE = "2025-Fire-District-Tax-Rates-by-Municipality (updated)_0.csv"
AEWAV_FILE = "2023-AEWAV-as-of-2025.csv"
SUBEST_FILE = "sub-est2025_44.csv"
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# %%
# Town tax rates by class, per $1,000 of assessed value. RRE = residential
# real estate, COMM = commercial real estate (Class 2, R.I. Gen. Laws
# 44-5-11.8: commercial and industrial real estate), PP = tangible personal
# property (Class 3), MV = motor vehicles (excise repealed, all 0).
rates = pd.read_csv(
    os.path.join(data_dir, RATES_FILE),
    dtype={"municipality": str, "notes": str, "rre_rate": np.float64,
           "comm_rate": np.float64, "pp_rate": np.float64,
           "mv_rate": np.float64},
)
assert len(rates) == N_MUNI and rates["municipality"].is_unique
rates["comm_rate_published"] = rates["comm_rate"]
# Known problem, one fix: West Warwick taxes real property at four rates.
# The table's COMM column shows $22.62, but note 4 of the same PDF lists
# $25.20 for "combination, commercial I, commercial II, industrial, commercial
# condo, comm./ind. vacant land, comm. buildings on leased land, utilities and
# rails, other vacant land". (The note's other labels are shuffled; $22.62 is
# the six-or-more-unit apartment rate.) The town's FY2027 rates
# (https://westwarwickri.gov/tax-assessor, accessed Dec. 2, 2026) are
# $14.85 / $15.89 / $23.51 / $26.20 (commercial & industrial), each 3.9%
# above $14.29 / $15.29 / $22.62 / $25.20, which confirms $25.20 as the
# FY2026 commercial rate.
rates.loc[rates["municipality"] == "West Warwick", "comm_rate"] = 25.20
# Notes 1: Cumberland and East Providence figures are for their FY2025.

print("DETAILS FOR rates")
print(rates.dtypes)
print(rates.describe())

# %%
# Net assessed value and levy by class (weights and cross-checks)
nav = pd.read_csv(os.path.join(data_dir, NAV_FILE))
levy = pd.read_csv(os.path.join(data_dir, LEVY_FILE))
aewav = pd.read_csv(os.path.join(data_dir, AEWAV_FILE))
for df in [nav, levy, aewav]:
    assert len(df) == N_MUNI and df["municipality"].is_unique

# %%
# Fire district rates, per $1,000 of assessed value. Blank = "N/R" (not
# reported). Districts flagged non_fire_service (Bonnet Shores, Pojac Point,
# Portsmouth Water & Fire, North Tiverton, Stone Bridge, Buttonwoods) are
# small water, recreation, or road districts in towns with a town-wide
# municipal fire department; they are left out.
fire = pd.read_csv(os.path.join(data_dir, FIRE_FILE),
                   dtype={"municipality": str, "fire_district": str})
# Known problems, one fix each (both in the PDF itself):
# (1) West Glocester has an additional large-commercial real property rate,
#     "Real Propety - LG Comm $2.33" (footnote ***), which applies to a data
#     center instead of its $1.93 commercial rate.
wg = (fire["municipality"] == "Glocester") & (
    fire["fire_district"] == "West Glocester")
assert fire.loc[wg, "comm_rate"].iloc[0] == 1.93
fire.loc[wg, "comm_rate"] = 2.33
# (2) Hope Valley/Wyoming (one district straddling Hopkinton and Richmond)
#     shows commercial $0.0890 on its Hopkinton line but $0.8950 on its
#     Richmond line, with residential $0.89 / $0.895; the Hopkinton
#     commercial value has a dropped digit. Use its residential rate.
hv = (fire["municipality"] == "Hopkinton") & (
    fire["fire_district"] == "Hope Valley/Wyoming")
assert fire.loc[hv, "comm_rate"].iloc[0] == 0.089
fire.loc[hv, "comm_rate"] = fire.loc[hv, "res_rate"].iloc[0]

fire_svc = fire[fire["non_fire_service"] == 0]
# Mean of reported rates over each town's fire-service districts. With no
# district values or boundaries, the simple mean stands in for the rate a
# site in the town would pay.
fire_add = fire_svc.groupby("municipality").agg(
    n_fire_districts=("fire_district", "size"),
    fire_comm_rate=("comm_rate", "mean"),
    fire_pp_rate=("pp_rate", "mean"),
).reset_index()
fire_add[["fire_comm_rate", "fire_pp_rate"]] = (
    fire_add[["fire_comm_rate", "fire_pp_rate"]].fillna(0.0)
)
assert set(fire_add["municipality"]) <= set(rates["municipality"])
print("Fire district add-ons by town (per $1,000):")
print(fire_add.to_string())

# %%
# Town-to-county mapping and town populations from the Census subcounty
# estimates (SUMLEV 061 = county subdivisions; in RI each city or town is
# one county subdivision in exactly one county).
sub = pd.read_csv(os.path.join(data_dir, SUBEST_FILE), encoding="latin-1",
                  dtype={"SUMLEV": str, "STATE": str, "COUNTY": str,
                         "COUSUB": str})
sub = sub[sub["SUMLEV"] == "061"].copy()
sub["municipality"] = sub["NAME"].str.replace(r" (town|city)$", "",
                                              regex=True)
sub["county_fips"] = sub["STATE"] + sub["COUNTY"]
sub = sub.rename(columns={"POPESTIMATE2025": "pop_town"})[
    ["municipality", "county_fips", "pop_town"]]
assert len(sub) == N_MUNI and sub["municipality"].is_unique

# %%
# Merge everything onto the 39 towns
town = rates.merge(sub, on="municipality", how="left", validate="1:1")
town = town.merge(nav, on="municipality", how="left", validate="1:1")
town = town.merge(levy, on="municipality", how="left", validate="1:1")
town = town.merge(aewav, on="municipality", how="left", validate="1:1")
town = town.merge(fire_add, on="municipality", how="left", validate="1:1")
for c in ["n_fire_districts", "fire_comm_rate", "fire_pp_rate"]:
    town[c] = town[c].fillna(0)
assert len(town) == N_MUNI
assert not town.drop(columns=["notes"]).isna().any().any(), "NaNs in merge"

# Town tax rates per dollar of assessed (= market) value
town["tau_real_town"] = (town["comm_rate"] + town["fire_comm_rate"]) / 1000
town["tau_pers_town"] = (town["pp_rate"] + town["fire_pp_rate"]) / 1000
town["tau_real_town_nofire"] = town["comm_rate"] / 1000
town["tau_pers_town_nofire"] = town["pp_rate"] / 1000
# Comparison: real rate x the 12/31/22 AEWAV ratio of assessment (all
# property, two years older than the FY2026 rolls; a lower bound)
town["ar_aewav_2022"] = town["assess_ratio_pct_2022"] / 100
town["eff_real_town_aewav"] = town["ar_aewav_2022"] * town["tau_real_town"]

# Cross-check: commercial levy / commercial NAV should reproduce the
# published commercial rate, except where the Division estimates the
# residential/commercial split (Bristol, Cumberland, Little Compton, Newport,
# Westerly; NAV and levy PDF notes) or the town has several commercial-class
# rates (West Warwick).
town["comm_levy_rate"] = 1000 * town["comm_ind_levy"] / town["comm_ind_nav"]
town["pp_levy_rate"] = 1000 * town["tpp_levy"] / town["tpp_nav"]
split_est = ["Bristol", "Cumberland", "Little Compton", "Newport", "Westerly",
             "West Warwick"]
ok = ~town["municipality"].isin(split_est)
gap = (town["comm_levy_rate"] - town["comm_rate"]).abs()
print("Commercial levy/NAV vs. published rate (mills):")
print(town[["municipality", "comm_rate", "comm_levy_rate", "pp_rate",
            "pp_levy_rate"]].to_string())
assert (gap[ok] < 0.40).all(), town.loc[ok & (gap >= 0.40), "municipality"]
assert np.allclose(town["pp_levy_rate"], town["pp_rate"], atol=0.12)

print("DETAILS FOR town")
print(town[["municipality", "county_fips", "comm_rate", "pp_rate",
            "fire_comm_rate", "fire_pp_rate", "comm_ind_nav"]].to_string())

# %%
# Aggregate towns to counties, weighting by commercial/industrial net
# assessed value (w), a proxy for where nonresidential development locates.
def wavg(g, col, wcol="comm_ind_nav"):
    return float(np.average(g[col], weights=g[wcol]))


rows = []
for fips, g in town.groupby("county_fips", sort=True):
    rows.append({
        "county_fips": fips,
        "n_towns": len(g),
        "n_towns_fire_dist": int((g["n_fire_districts"] > 0).sum()),
        "comm_ind_nav": g["comm_ind_nav"].sum(),
        "tpp_nav": g["tpp_nav"].sum(),
        "tot_nav": g["tot_nav"].sum(),
        "wtd_comm_rate_mills": wavg(g, "comm_rate"),
        "wtd_pp_rate_mills": wavg(g, "pp_rate"),
        "wtd_fire_comm_rate_mills": wavg(g, "fire_comm_rate"),
        "wtd_fire_pp_rate_mills": wavg(g, "fire_pp_rate"),
        "tau_real": wavg(g, "tau_real_town"),
        "tau_pers": wavg(g, "tau_pers_town"),
        "eff_rate_real_nofire": wavg(g, "tau_real_town_nofire"),
        "eff_rate_pers_nofire": wavg(g, "tau_pers_town_nofire"),
        "ar_aewav_2022_wtd": wavg(g, "ar_aewav_2022"),
        "eff_rate_real_aewav": wavg(g, "eff_real_town_aewav"),
        "eff_rate_real_totval_wtd": wavg(g, "tau_real_town", "tot_nav"),
        "eff_rate_pers_totval_wtd": wavg(g, "tau_pers_town", "tot_nav"),
        # Comparison: levy-based rates on the county's existing commercial
        # and TPP base (all towns, no fire districts)
        "comm_levy_per_nav": g["comm_ind_levy"].sum() / g["comm_ind_nav"].sum(),
        "tpp_levy_per_nav": g["tpp_levy"].sum() / g["tpp_nav"].sum(),
    })
cnty_df = pd.DataFrame(rows)
assert len(cnty_df) == N_COUNTIES and cnty_df["n_towns"].sum() == N_MUNI

# 20/80 rule, case 2: both classes assessed at 100% of market value, but the
# tangible personal property rate differs from (usually exceeds) the
# commercial real estate rate.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=1.0, tax_rate_real="tau_real",
    assess_ratio_pers=1.0, tax_rate_pers="tau_pers",
)
# Comparison columns (not used by the web tool)
rs, ps = cnty_df["real_share"], cnty_df["pers_share"]
cnty_df["avg_eff_rate_nofire"] = (
    rs * cnty_df["eff_rate_real_nofire"] + ps * cnty_df["eff_rate_pers_nofire"]
)
cnty_df["avg_eff_rate_aewav_real"] = (
    rs * cnty_df["eff_rate_real_aewav"] + ps * cnty_df["eff_rate_pers"]
)
cnty_df["avg_eff_rate_totval_wtd"] = (
    rs * cnty_df["eff_rate_real_totval_wtd"]
    + ps * cnty_df["eff_rate_pers_totval_wtd"]
)
cnty_df["avg_eff_rate_levy_based"] = (
    rs * cnty_df["comm_levy_per_nav"] + ps * cnty_df["tpp_levy_per_nav"]
)

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.to_string())

# %%
# Attach Census county populations (pop_county) and county names, put the
# columns in the standard order, and append the population-weighted
# "Statewide" row. add_pop_and_statewide() matches on county_fips; add the
# Census county names first.
names = {"44001": "Bristol", "44003": "Kent", "44005": "Newport",
         "44007": "Providence", "44009": "Washington"}
cnty_df["county_name"] = cnty_df["county_fips"].map(names)
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=[
        "n_towns", "n_towns_fire_dist", "comm_ind_nav", "tpp_nav", "tot_nav",
        "wtd_comm_rate_mills", "wtd_pp_rate_mills",
        "wtd_fire_comm_rate_mills", "wtd_fire_pp_rate_mills",
        "eff_rate_real_nofire", "eff_rate_pers_nofire", "avg_eff_rate_nofire",
        "ar_aewav_2022_wtd", "eff_rate_real_aewav", "avg_eff_rate_aewav_real",
        "eff_rate_real_totval_wtd", "eff_rate_pers_totval_wtd",
        "avg_eff_rate_totval_wtd", "comm_levy_per_nav", "tpp_levy_per_nav",
        "avg_eff_rate_levy_based",
    ],
)

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
# Census county names must match the mapping above
from cnty_tools import load_cnty_pop  # noqa: E402
census = load_cnty_pop(STATE_FIPS, DATA_YEAR).set_index("county_fips")
assert all(census.loc[f, "census_name"] == n for f, n in names.items())
# Statewide checks against the Division's totals
cnty = cnty_df.iloc[:-1]
print("Statewide commercial levy / commercial NAV: "
      f"{levy['comm_ind_levy'].sum() / nav['comm_ind_nav'].sum():.5f}")
print("Statewide TPP levy / TPP NAV: "
      f"{levy['tpp_levy'].sum() / nav['tpp_nav'].sum():.5f}")
print("C/I-NAV-weighted statewide data center rate: "
      f"{np.average(cnty['avg_eff_prop_tax_rate'], weights=cnty['comm_ind_nav']):.5f}")
print(
    "Median county data center rate: "
    f"{cnty['avg_eff_prop_tax_rate'].median():.4%}"
)

# %%
# Save this DataFrame as a csv file in the data/RI directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/RI/{OUT_FILE}")

# %%
