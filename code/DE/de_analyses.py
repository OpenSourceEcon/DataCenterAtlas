"""
Code for replicating analyses for Delaware (DE) in DataCenterAtlas.org

Calculates average effective property tax rates by county for fiscal year
2025-26 (July 1, 2025 - June 30, 2026; labeled 2026, the year it ends), the
first year in which all three counties taxed the values from the
court-ordered statewide reassessment. See data/DE/README.md.

Method: Tier B/D hybrid (statutory rates per $100 of assessed value, weighted
within each county, times an assessment ratio of 1). Delaware has no state
property tax. Real property is taxed by the county, the school district
(including the vocational-technical district, by far the largest piece), the
municipality, and, in Kent County, a library district. For county c:

    tau_c = county_c + library_c + school_c + muni_c   (per $100 of AV)

- county_c: county government rate on non-residential property. New Castle
  County (NCC) sets a lower rate inside each municipality, so its rate is the
  population-weighted mean over its 16 tax districts (Census Vintage 2025
  place populations, county parts, with the balance of the county
  unincorporated). Kent 0.0572 and Sussex 0.0214 everywhere.
- library_c: Kent County library district tax (0.0051; 0.0121 in the Milford
  district), charged everywhere but the incorporated City of Dover.
- school_c: non-residential-assessed-value-weighted mean, over the school
  district parts in the county, of the district's non-residential rate (NCC
  districts set split rates under HB 242 of 2025) + the vo-tech district's
  rate + the NCC crossing guard tax.
- muni_c: municipal property tax from the 2022 Census of Governments
  (FY 2022, the newest available) divided by the county's total FY 2025-26
  taxable assessed value, i.e. the assessed-value-weighted mean municipal
  rate (zero in unincorporated areas).

All three counties now assess at 100% of fair market value as of the
reassessment valuation date (Kent and Sussex July 1, 2023; NCC July 1, 2024;
9 Del. C. Sec. 8306(a)), so AR_real = 1. Delaware taxes no personal property
(9 Del. C. Sec. 8103), so this is case 3 of the 20/80 rule:
    avg_eff_prop_tax_rate_c = 0.2 * tau_c / 100.

Sources (raw files saved unmodified in data/DE/, accessed Dec. 2, 2026; run
code/DE/de_extract_sources.py first to rebuild the extracted CSVs):
- DDOE, "Assessment and Tax Rates - Delaware Public Schools 2025-26"
  (FY26-assessment-tax-rates-without-ncc-pool-split-rates9-19-25.pdf),
  extracted to ..._tab1.csv.
- New Castle County, "2025-2026 Tax Year (Residential and Commercial Rates)"
  (Tax-Rates-2025-2026.pdf), extracted to Tax-Rates-2025-2026_*.csv.
- Kent County Levy Court, "2025-2026 Tax Rate Chart" (web page, hard-coded
  below) and Sussex County, FY 2026 budget release (web page, hard-coded).
- U.S. Census Bureau, 2022 Census of Governments Individual Unit File,
  extracted to census_cog2022_de_property_tax_by_unit.csv.
- U.S. Census Bureau, Vintage 2025 subcounty population estimates
  (sub-est2025_10.csv).
- FHFA all-transactions house price index by state (hpi_at_state.csv), for
  a comparison column only.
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
data_dir = os.path.join(proj_dir, "data", "DE")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2026  # fiscal year 2025-26
STATE_FIPS = 10
N_COUNTIES = 3  # Kent, New Castle, Sussex
OUT_FILE = f"cnty_prop_tax_rates_de_{DATA_YEAR}.csv"
FIPS = {"Kent": "10001", "New Castle": "10003", "Sussex": "10005"}
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# %%
# County government and library rates per $100 of assessed value that are
# published only on web pages.
# Kent County Levy Court, "2025-2026 Tax Rate Chart,"
# https://www.kentcountyde.gov/My-Government/Departments/Finance/2025-2026-TAX-RATE-CHART
# (accessed Dec. 2, 2026). County tax .0572 in every school district;
# library tax .0051 (.0121 in the Milford district), "charged to each
# district of the county with the exception of the incorporated area of
# Dover"; vo-tech .0284; school rates equal to DDOE Table 1 (checked below).
KENT_COUNTY_RATE = 0.0572
KENT_LIB_RATE = {"Caesar Rodney": 0.0051, "Capital": 0.0051,
                 "Lake Forest": 0.0051, "Milford (KC)": 0.0121,
                 "Smyrna (KC)": 0.0051, "Woodbridge (KC)": 0.0051}
KENT_CHART_SCHOOL = {"Smyrna (KC)": 0.3285, "Capital": 0.5021,
                     "Caesar Rodney": 0.3060, "Lake Forest": 0.2695,
                     "Woodbridge (KC)": 0.3165, "Milford (KC)": 0.2633}
KENT_CHART_VOTECH = 0.0284
# Sussex County, "Sussex County adopts $285.1 million budget for Fiscal
# 2026," June 17, 2025, https://sussexcountyde.gov/node/28451 (accessed
# Dec. 2, 2026): the rate is "lowered from 44.5 cents to 2.14 cents per $100
# of assessed value." Sussex has no separate library tax.
SUSSEX_COUNTY_RATE = 0.0214

# %%
# School district parts by county (geographic), and the vo-tech district
# that overlays each. DDOE groups Milford (SC) under Kent and Woodbridge (KC)
# under Sussex by district office; we assign each part to the county it lies
# in.
SD_COUNTY = {
    "Appoquinimink": ("New Castle", "VT New Castle County"),
    "Brandywine": ("New Castle", "VT New Castle County"),
    "Christina": ("New Castle", "VT New Castle County"),
    "Colonial": ("New Castle", "VT New Castle County"),
    "Red Clay": ("New Castle", "VT New Castle County"),
    "Smyrna (NCC)": ("New Castle", "VT Polytech (NCC)"),
    "Caesar Rodney": ("Kent", "VT Polytech (KC)"),
    "Capital": ("Kent", "VT Polytech (KC)"),
    "Lake Forest": ("Kent", "VT Polytech (KC)"),
    "Milford (KC)": ("Kent", "VT Polytech (KC)"),
    "Smyrna (KC)": ("Kent", "VT Polytech (KC)"),
    "Woodbridge (KC)": ("Kent", "VT Polytech (KC)"),
    "Cape Henlopen": ("Sussex", "VT Sussex County"),
    "Delmar": ("Sussex", "VT Sussex County"),
    "Indian River": ("Sussex", "VT Sussex County"),
    "Laurel": ("Sussex", "VT Sussex County"),
    "Seaford": ("Sussex", "VT Sussex County"),
    "Woodbridge (SC)": ("Sussex", "VT Sussex County"),
    "Milford (SC)": ("Sussex", "VT Sussex County"),
}
# NCC crossing guard tax by school district (NCC rate sheet, TRS1-TRS6)
NCC_TRS = {"Brandywine": "BRANDYWINE", "Red Clay": "RED CLAY",
           "Christina": "CHRISTINA", "Colonial": "COLONIAL",
           "Appoquinimink": "APPOQUINIMINK", "Smyrna (NCC)": "SMYRNA"}

tab1 = pd.read_csv(
    os.path.join(
        data_dir,
        "FY26-assessment-tax-rates-without-ncc-pool-split-rates9-19-25_tab1.csv"
    ),
    dtype={"district": str, "av_res": np.float64, "av_nonres": np.float64,
           "av_tot": np.float64, "rate_res_per100": np.float64,
           "rate_nonres_per100": np.float64},
)
assert len(tab1) == 23 and tab1["district"].is_unique
ncc_cty = pd.read_csv(
    os.path.join(data_dir, "Tax-Rates-2025-2026_county_rates.csv"),
    dtype={"parcel_code": str, "tax_district": str,
           "county_res": np.float64, "county_comm": np.float64},
)
ncc_sch = pd.read_csv(
    os.path.join(data_dir, "Tax-Rates-2025-2026_school_rates.csv"),
)
print("DETAILS FOR tab1")
print(tab1.dtypes)
print(tab1.to_string())
print(ncc_cty.to_string())
print(ncc_sch.to_string())

# %%
# School component: one row per school district part
vt = tab1[tab1["district"].str.startswith("VT ")].set_index("district")
sd = tab1[~tab1["district"].str.startswith("VT ")].copy()
assert set(sd["district"]) == set(SD_COUNTY)
sd["county_name"] = sd["district"].map(lambda d: SD_COUNTY[d][0])
sd["vt_district"] = sd["district"].map(lambda d: SD_COUNTY[d][1])
sd["votech_res"] = sd["vt_district"].map(vt["rate_res_per100"])
sd["votech_nonres"] = sd["vt_district"].map(vt["rate_nonres_per100"])
xg = ncc_sch.set_index("school_district")
sd["xguard"] = sd["district"].map(NCC_TRS).map(xg["xguard_comm"]).fillna(0.0)
assert np.allclose(  # crossing guard tax is the same for RES and COMM
    sd["district"].map(NCC_TRS).map(xg["xguard_res"]).fillna(0.0),
    sd["xguard"],
)
sd["library"] = sd["district"].map(KENT_LIB_RATE).fillna(0.0)

# Each vo-tech district's assessed value equals the sum of the school
# district parts it overlays (so the county assignment is complete).
for v, grp in sd.groupby("vt_district"):
    assert np.isclose(grp["av_nonres"].sum(), vt.loc[v, "av_nonres"]), v
    assert np.isclose(grp["av_tot"].sum(), vt.loc[v, "av_tot"]), v
# DDOE rates match the county rate sheets
for _, r in sd[sd["county_name"] == "New Castle"].iterrows():
    s = xg.loc[NCC_TRS[r["district"]]]
    assert np.isclose(s["school_comm"], r["rate_nonres_per100"]), r
    assert np.isclose(s["school_res"], r["rate_res_per100"]), r
    assert np.isclose(s["votech_comm"], r["votech_nonres"]), r
for d, rate in KENT_CHART_SCHOOL.items():
    assert np.isclose(sd.loc[sd["district"] == d, "rate_nonres_per100"]
                      .item(), rate), d
assert np.isclose(vt.loc["VT Polytech (KC)", "rate_nonres_per100"],
                  KENT_CHART_VOTECH)
# Outside NCC, residential and non-residential rates are the same
assert (sd.loc[sd["county_name"] != "New Castle", "rate_res_per100"] ==
        sd.loc[sd["county_name"] != "New Castle", "rate_nonres_per100"]).all()

sd["sch_nonres"] = sd["rate_nonres_per100"] + sd["votech_nonres"] + sd["xguard"]
sd["sch_res"] = sd["rate_res_per100"] + sd["votech_res"] + sd["xguard"]
print(sd.to_string())


def wmean(df, col, w):
    return float(np.average(df[col], weights=df[w]))


cnty_df = pd.DataFrame({"county_name": ["Kent", "New Castle", "Sussex"]})
cnty_df["county_fips"] = cnty_df["county_name"].map(FIPS)
g = sd.groupby("county_name")
cnty_df["n_school_dist_parts"] = cnty_df["county_name"].map(g.size())
cnty_df["tot_assess_val"] = cnty_df["county_name"].map(g["av_tot"].sum())
cnty_df["nonres_assess_val"] = cnty_df["county_name"].map(
    g["av_nonres"].sum())
cnty_df["school_rate"] = cnty_df["county_name"].map(
    g.apply(wmean, "sch_nonres", "av_nonres", include_groups=False))
cnty_df["school_rate_res"] = cnty_df["county_name"].map(
    g.apply(wmean, "sch_res", "av_res", include_groups=False))
lib_gross = cnty_df["county_name"].map(
    g.apply(wmean, "library", "av_nonres", include_groups=False))
assert np.isclose(cnty_df["tot_assess_val"].sum(), 217_251_078_268)

# %%
# Population by place (county parts), Census Vintage 2025, July 1, 2025.
pop_year = min(DATA_YEAR, 2025)
sub = pd.read_csv(
    os.path.join(data_dir, "sub-est2025_10.csv"), encoding="latin-1",
    usecols=["SUMLEV", "COUNTY", "PLACE", "NAME", f"POPESTIMATE{pop_year}"],
    dtype={"SUMLEV": str, "COUNTY": str, "PLACE": str, "NAME": str},
)
sub = sub[sub["SUMLEV"].isin(["050", "157"])].rename(
    columns={f"POPESTIMATE{pop_year}": "pop"})
sub["county_name"] = sub["COUNTY"].map(
    {"001": "Kent", "003": "New Castle", "005": "Sussex"})
cty_pop = sub[sub["SUMLEV"] == "050"].set_index("county_name")["pop"]
parts = sub[sub["SUMLEV"] == "157"].copy()
for c, grp in parts.groupby("county_name"):
    assert grp["pop"].sum() == cty_pop[c], c  # parts incl. balance sum up

# Kent library tax: not charged in the incorporated City of Dover (in the
# Capital district). Subtract Dover's population share of the county.
dover_share = parts.loc[parts["NAME"] == "Dover city", "pop"].item() / \
    cty_pop["Kent"]
cnty_df["library_rate"] = lib_gross - np.where(
    cnty_df["county_name"] == "Kent", dover_share * KENT_LIB_RATE["Capital"],
    0.0)

# NCC county government rate by tax district, population weighted
NCC_PLACE = {
    "Arden village": "ARDEN", "Ardencroft village": "ARDENCROFT",
    "Ardentown village": "ARDENTOWN", "Bellefonte town": "BELLEFONTE",
    "Clayton town (pt.)": "CLAYTON", "Delaware City city": "DELAWARE CITY",
    "Elsmere town": "ELSMERE", "Middletown town": "MIDDLETOWN",
    "Newark city": "NEWARK", "New Castle city": "NEW CASTLE",
    "Newport town": "NEWPORT", "Odessa town": "ODESSA",
    "Smyrna town (pt.)": "SMYRNA", "Townsend town": "TOWNSEND",
    "Wilmington city": "WILMINGTON",
    "Balance of New Castle County": "UNINCORP AREAS",
}
ncc_parts = parts[parts["county_name"] == "New Castle"].copy()
assert set(ncc_parts["NAME"]) == set(NCC_PLACE)
ncc_parts["tax_district"] = ncc_parts["NAME"].map(NCC_PLACE)
ncc_parts = ncc_parts.merge(ncc_cty, on="tax_district", how="left",
                            validate="1:1")
assert ncc_parts["county_comm"].notna().all()
print(ncc_parts[["NAME", "pop", "county_res", "county_comm"]].to_string())
ncc_county_rate = wmean(ncc_parts, "county_comm", "pop")
ncc_county_rate_res = wmean(ncc_parts, "county_res", "pop")
cnty_df["county_rate"] = cnty_df["county_name"].map(
    {"Kent": KENT_COUNTY_RATE, "New Castle": ncc_county_rate,
     "Sussex": SUSSEX_COUNTY_RATE})
cnty_df["county_rate_res"] = cnty_df["county_name"].map(
    {"Kent": KENT_COUNTY_RATE, "New Castle": ncc_county_rate_res,
     "Sussex": SUSSEX_COUNTY_RATE})
cnty_df["ncc_uninc_county_rate"] = np.where(
    cnty_df["county_name"] == "New Castle",
    ncc_cty.loc[ncc_cty["parcel_code"] == "06-15", "county_comm"].item(),
    cnty_df["county_rate"])

# %%
# Municipal component: Census of Governments FY 2022 municipal property tax
# (type 2 units, thousands of dollars) / county FY 2025-26 assessed value.
cog = pd.read_csv(
    os.path.join(data_dir, "census_cog2022_de_property_tax_by_unit.csv"),
    dtype={"gov_id": str, "gov_type": str, "county_fips": str,
           "census_county_name": str, "unit_name": str, "fy_end_mmyy": str,
           "prop_tax_thous": np.int64, "data_year": str, "imput_flag": str},
)
muni = cog[cog["gov_type"] == "2"].copy()
assert len(muni) == 51
print(muni[["census_county_name", "unit_name", "prop_tax_thous",
            "imput_flag"]].to_string())
# Three towns cross county lines; the Census assigns each to one county.
# Split their levies by the population of each county part.
SPLIT = {"MILFORD CITY": "Milford city (pt.)",
         "SMYRNA TOWN": "Smyrna town (pt.)",
         "CLAYTON TOWN": "Clayton town (pt.)"}
rows = []
for _, r in muni.iterrows():
    if r["unit_name"] in SPLIT:
        p = parts[parts["NAME"] == SPLIT[r["unit_name"]]]
        for _, q in p.iterrows():
            rows.append((q["county_name"], r["unit_name"],
                         r["prop_tax_thous"] * q["pop"] / p["pop"].sum()))
    else:
        rows.append((r["census_county_name"], r["unit_name"],
                     float(r["prop_tax_thous"])))
muni_alloc = pd.DataFrame(rows, columns=["county_name", "unit_name",
                                         "prop_tax_thous"])
assert np.isclose(muni_alloc["prop_tax_thous"].sum(),
                  muni["prop_tax_thous"].sum())
cnty_df["muni_prop_tax_fy2022"] = cnty_df["county_name"].map(
    muni_alloc.groupby("county_name")["prop_tax_thous"].sum() * 1000)
cnty_df["muni_rate"] = (
    cnty_df["muni_prop_tax_fy2022"] / cnty_df["tot_assess_val"] * 100)

# %%
# Combined real property rate per $100 of assessed value
cnty_df["tot_rate_per100"] = (
    cnty_df["county_rate"] + cnty_df["library_rate"] +
    cnty_df["school_rate"] + cnty_df["muni_rate"])
cnty_df["tot_rate_res_per100"] = (
    cnty_df["county_rate_res"] + cnty_df["library_rate"] +
    cnty_df["school_rate_res"] + cnty_df["muni_rate"])
cnty_df["tax_rate_per_assessed"] = cnty_df["tot_rate_per100"] / 100
print(cnty_df.to_string())

# %%
# Data center rate: case 3 of the 20/80 rule. AR_real = 1 (assessed at 100%
# of fair market value as of the valuation date); no personal property tax.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=1.0,
    tax_rate_real="tax_rate_per_assessed",
    assess_ratio_pers=0.0,
    tax_rate_pers=0.0,
)

# Comparison columns (not used by the web tool):
# res_avg_eff_rate: same, using residential rates (NCC split rates matter).
cnty_df["res_avg_eff_rate"] = 0.2 * cnty_df["tot_rate_res_per100"] / 100
# hpi_adj_avg_eff_rate: AR_real = FHFA all-transactions house price index at
# the valuation date's quarter / index in 2025Q3 (the start of FY 2025-26),
# a rough adjustment for market growth since the valuation date.
hpi = pd.read_csv(
    os.path.join(data_dir, "hpi_at_state.csv"), header=None,
    names=["state", "yr", "qtr", "index_nsa"],
    dtype={"state": str, "yr": int, "qtr": int, "index_nsa": np.float64},
)
hpi = hpi[hpi["state"] == "DE"].set_index(["yr", "qtr"])["index_nsa"]
VAL_QTR = {"Kent": (2023, 3), "New Castle": (2024, 3), "Sussex": (2023, 3)}
cnty_df["hpi_assess_ratio"] = cnty_df["county_name"].map(
    lambda c: hpi[VAL_QTR[c]] / hpi[(2025, 3)])
cnty_df["hpi_adj_avg_eff_rate"] = (
    cnty_df["hpi_assess_ratio"] * cnty_df["avg_eff_prop_tax_rate"])
print(cnty_df.T.to_string())

# %%
# Attach Census county populations, put the columns in the standard order,
# and append the population-weighted "Statewide" row.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=["n_school_dist_parts", "tot_assess_val", "nonres_assess_val",
            "county_rate", "ncc_uninc_county_rate", "library_rate",
            "school_rate", "muni_prop_tax_fy2022", "muni_rate",
            "tot_rate_per100", "county_rate_res", "school_rate_res",
            "tot_rate_res_per100", "tax_rate_per_assessed",
            "res_avg_eff_rate", "hpi_assess_ratio", "hpi_adj_avg_eff_rate"],
)

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
print(
    "Median county data center rate: "
    f"{cnty_df['avg_eff_prop_tax_rate'].iloc[:-1].median():.4%}"
)
print(cnty_df.T.to_string())

# %%
# Save this DataFrame as a csv file in the data/DE directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/DE/{OUT_FILE}")

# %%
