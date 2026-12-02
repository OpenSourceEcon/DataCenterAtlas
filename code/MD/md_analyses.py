"""
Code for replicating analyses for Maryland (MD) in DataCenterAtlas.org

Calculates average effective property tax rates for fiscal 2027 (tax bills of
July 1, 2026) for Maryland's 24 county-equivalents (23 counties and Baltimore
City) from Maryland State Department of Assessments and Taxation (SDAT),
"2026-2027 Tax Rates & Homestead Credit Caps" (Nov. 2026 revision),
https://dat.maryland.gov/SiteAssets/Pages/Tax-Rates/Tax%20Rates%202026-2027%20-%20Tax%20Table%20%26%20Homestead%20Credit%20Caps_July%202026_1126-A.pdf,
accessed Dec. 2, 2026, plus county special district taxes, SDAT business
personal property exemptions, and Census municipal populations. See
data/MD/README.md.

Method: Tier C/D (published nominal rates of every overlapping jurisdiction,
municipalities weighted by population), 20/80 rule, case 2. Maryland levies
a State real property tax (11.2 cents per $100) but no State tax on business
personal property. Counties (and Baltimore City) and the 157 municipalities
levy real and personal property taxes; schools are funded through the county
budget (no school district levies). Four counties levy special district
taxes outside their general rate (Charles fire, Howard fire, Montgomery
MCPS/transit/fire/M-NCPPC/recreation, Prince George's M-NCPPC/WSTC/
stormwater). Many counties levy a lower county rate inside municipalities (tax
differentials), which the SDAT table reports on each municipality's row.

For SDAT row r (the county's unincorporated row or a municipality row) in
county i, all rates per $100 of assessed value:

    real_r = municipal real + county real (incl. differential) + State 0.112
             + county special district real rate
    pers_r = municipal pers x (1 - municipal exemption share)
             + county pers x (1 - county exemption share)
             + county special district personal rate
    tax_rate_c_i = sum_r w_r * c_r,  w_r = Census pop share (unincorporated
                   row gets 1 - sum of municipal shares)
    AR_real = AR_pers = 1

Real property is assessed at 100% of market value (Md. Tax-Property Title
8; increases phased in over 3 years, but new construction enters at full
value). Business personal property is assessed at its depreciated
cost (SDAT schedules), treated as market value, as in VA, TX, and FL.

Inputs in data/MD/:
- sdat_tax_rates_2026_2027.csv: SDAT 2026-2027 rate table (extracted from
  the PDF by code/MD/md_extract_pdfs.py)
- dls_cnty_muni_real_rates_fy2026.csv: Department of Legislative Services,
  "County and Municipal Real Property Tax Rates - Fiscal 2026" (extracted by
  code/MD/md_extract_pdfs.py), used to tell which special district taxes
  apply in each municipality
- Exemption Charts (2026 - 2027)_0626-A.pdf: SDAT personal property
  exemptions by county and municipality (read by hand; see PP_EXEMPT below)
- 86-ScheduleE-ALL-FY2027-APPR-Publication-Report.pdf, 2026 Real PropertyTax
  Rate Schedule.pdf (Montgomery), FY26 County & Town Tax Rates 7-1-25.pdf and
  Tax Facts 2027.pdf (Prince George's), 2026SpecialPropertyTaxRates.pdf
  (DLS): sources for the special district rates hard-coded below
- sub-est2025_24.csv: U.S. Census Bureau Vintage 2025 subcounty population
  estimates for Maryland,
  https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025_24.csv,
  accessed Dec. 2, 2026
"""
# %%
# Import packages
import os
import re
import sys
from pathlib import Path
import numpy as np
import pandas as pd

# %%
# Set up some directory paths
proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "MD")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    PERS_SHARE, REAL_SHARE, add_20_80_rates, add_pop_and_statewide,
    order_columns, validate_cnty_df
)

DATA_YEAR = 2027  # fiscal 2027 (July 1, 2026 - June 30, 2027)
STATE_FIPS = 24
N_COUNTIES = 24  # 23 counties + Baltimore City
OUT_FILE = f"cnty_prop_tax_rates_md_{DATA_YEAR}.csv"
POP_COL = "POPESTIMATE2025"  # newest year in the Census file
PP_TO_REAL = 2.5  # county personal rate = 2.5 x real rate (see below)

# %%
# Census county-equivalents and municipal populations (Vintage 2025).
# SUMLEV 050 = county or Baltimore city; SUMLEV 157 = the part of an
# incorporated place in a county.
sub_df = pd.read_csv(
    os.path.join(data_dir, "sub-est2025_24.csv"), encoding="latin-1",
    usecols=["SUMLEV", "STATE", "COUNTY", "PLACE", "NAME", POP_COL],
    dtype={"SUMLEV": str, "STATE": str, "COUNTY": str, "PLACE": str,
           "NAME": str, POP_COL: np.int64},
)
geo_df = sub_df[sub_df["SUMLEV"] == "050"].copy()
geo_df["county_fips"] = geo_df["STATE"] + geo_df["COUNTY"]
geo_df["county_name"] = geo_df["NAME"].str.replace(" County$", "",
                                                   regex=True)
geo_df = geo_df.rename(columns={POP_COL: "pop_census"})[
    ["county_fips", "county_name", "pop_census"]]
assert len(geo_df) == N_COUNTIES
parts = sub_df[(sub_df["SUMLEV"] == "157")
               & (sub_df["PLACE"] != "99990")].copy()
parts["county_fips"] = parts["STATE"] + parts["COUNTY"]
parts["muni_key"] = parts["NAME"].str.replace(
    r" (town|city|village)( \(pt\.\))?$", "", regex=True)
parts = parts.merge(geo_df[["county_fips", "county_name"]], on="county_fips",
                    validate="m:1")
parts = parts.rename(columns={POP_COL: "pop_muni"})[
    ["county_name", "muni_key", "pop_muni"]]
# Baltimore city is a county-equivalent, not a municipality in a county
parts = parts[parts["county_name"] != "Baltimore city"]
assert not parts.duplicated(["county_name", "muni_key"]).any()
print(f"Census municipalities (county parts): {len(parts)}")

# %%
# SDAT 2026-2027 rate table (per $100 of assessed value). Some
# municipalities have one row per property class; keep the commercial (or
# industrial) row, which is the one a data center would pay. Pocomoke City
# reports "N" and "H" rows; "N" (non-homestead) is the one with the town's
# personal property rate and applies to businesses. Cheverly's general row
# (not "Apartments") applies to commercial property.
sdat = pd.read_csv(
    os.path.join(data_dir, "sdat_tax_rates_2026_2027.csv"),
    dtype={"county": str, "jurisdiction": str, "is_county_row": bool,
           "homestead_cap": str},
)
sdat["base"] = sdat["jurisdiction"].str.replace(r" - .*$", "", regex=True)
sdat["cls"] = sdat["jurisdiction"].str.extract(r" - (.*)$")[0]
has_comm = sdat.groupby(["county", "base"])["cls"].transform(
    lambda s: (s == "Commercial").any())
keep = (sdat["cls"].isna() & ~has_comm) | (sdat["cls"] == "Commercial")
keep &= sdat["jurisdiction"] != "Pocomoke City H"
sdat = sdat[keep].copy()
sdat["base"] = sdat["base"].replace({"Pocomoke City N": "Pocomoke City"})
assert not sdat.duplicated(["county", "base"]).any()

# Map SDAT municipality names to Census place names (without "town"/"city")
SDAT_TO_CENSUS = {
    "Sec. 3 Village of Chevy Chase": "Chevy Chase Section Three",
    "Sec. 5 Village of Chevy Chase": "Chevy Chase Section Five",
    "Town of Chevy Chase": "Chevy Chase",
    "Village of Martins Addition": "Martin's Additions",
    "Mt. Airy": "Mount Airy",
    "Mt. Lake Park": "Mountain Lake Park",
    "Port Tobacco": "Port Tobacco Village",
}
sdat["muni_key"] = sdat["base"].replace(SDAT_TO_CENSUS).str.replace(
    r"^(Town of|City of) ", "", regex=True)
sdat["county_name"] = sdat["county"]
sdat.loc[sdat["is_county_row"], "muni_key"] = None
muni = sdat[~sdat["is_county_row"]].merge(
    parts, on=["county_name", "muni_key"], how="outer", validate="1:1",
    indicator=True)
assert (muni["_merge"] == "both").all(), muni[muni["_merge"] != "both"][
    ["county_name", "muni_key", "_merge"]]
muni = muni.drop(columns="_merge")
print(f"SDAT municipality rows matched to Census: {len(muni)}")

# %%
# County special district taxes not included in SDAT's county rate (real
# property, per $100). DLS, "Special County Property Tax Rates" (fiscal 2025
# and 2026, data/MD/2026SpecialPropertyTaxRates.pdf) lists exactly four
# counties with such taxes: Charles, Howard, Montgomery, Prince George's.
# DLS's fiscal 2026 county/municipal table gives the special rate that
# applies inside each municipality; we update it to fiscal 2027 below.
# - Charles: fire and rescue tax $0.064 real, $0.16 personal, countywide,
#   unchanged in FY 2027 (Charles County FY 2027 budget; Charles County Code
#   54-1.1).
# - Howard: fire and rescue tax $0.206 real, $0.515 personal, countywide,
#   unchanged in FY 2027 (Howard County Council resolution for FY 2027 and
#   Howard County "Real Property Tax" page, accessed Dec. 2, 2026).
# - Prince George's: M-NCPPC $0.294, WSTC $0.026, stormwater $0.054 (area 1)
#   = $0.374 outside municipalities, unchanged in FY 2027 ("Tax Facts 2027,"
#   data/MD/Tax Facts 2027.pdf, via the Internet Archive because the county
#   site blocks scripted downloads). Municipalities outside parts of these
#   districts (Bowie, District Heights, Greenbelt, Laurel) pay less, as in
#   the DLS table. Personal rates are 2.5x (CR-079-2025, "Tax Rates Approved
#   FY2026," data/MD/FY26 County & Town Tax Rates 7-1-25.pdf: class 38
#   M-NCPPC 0.735, stormwater 0.135, WSTC 0.065).
# - Montgomery: SDAT's county rate ($0.6706) excludes the $0.047 MCPS
#   (school) portion of the general fund rate ($0.7176 real, $1.794
#   personal), and the special service area taxes: transit 0.0828, fire
#   0.1196, M-NCPPC advance land 0.0010, metropolitan 0.0650, regional
#   0.0212, recreation 0.0329 (Montgomery County FY 2027 approved budget,
#   Schedule E-2, data/MD/86-ScheduleE-ALL-FY2027-APPR-Publication-Report.pdf,
#   and "2026 Levy Year Real Property Tax Rate Schedule," data/MD/2026 Real
#   PropertyTax Rate Schedule.pdf). Full set 0.3225 (DLS FY 2026: 0.318);
#   Rockville, Gaithersburg, Washington Grove pay transit, fire, and advance
#   land only, 0.2034 (DLS FY 2026: 0.2056); Barnesville, Brookeville,
#   Laytonsville, Poolesville also pay recreation, 0.2363 (DLS FY 2026:
#   0.2376). Personal rates are 2.5x each real rate (Schedule E-2).
MC_FULL = 0.0828 + 0.1196 + 0.0010 + 0.0650 + 0.0212 + 0.0329
MC_MUNI_PARKS = 0.0828 + 0.1196 + 0.0010
MC_MUNI_REC = MC_MUNI_PARKS + 0.0329
MC_FY26_TO_FY27 = {0.318: MC_FULL, 0.2056: MC_MUNI_PARKS,
                   0.2376: MC_MUNI_REC}
MCPS_RATE = 0.047
assert np.isclose(MC_FULL, 0.3225) and np.isclose(MC_MUNI_PARKS, 0.2034)
assert np.isclose(MC_MUNI_REC, 0.2363)

dls = pd.read_csv(os.path.join(data_dir,
                               "dls_cnty_muni_real_rates_fy2026.csv"))
DLS_TO_CENSUS = {
    "Chevy Chase, Sec. 3": "Chevy Chase Section Three",
    "Chevy Chase, Sec. 5": "Chevy Chase Section Five",
    "Mt. Rainier": "Mount Rainier",
    "Port Tobacco": "Port Tobacco Village",
}
dls["muni_key"] = dls["jurisdiction"].replace(DLS_TO_CENSUS)
dls_sp = dls[dls["kind"] == "muni"].set_index(["county", "muni_key"])[
    "cnty_special_rate"]
sp4 = ["Charles", "Howard", "Montgomery", "Prince George's"]
dls_keys = dls_sp.index
assert set(dls_keys[dls_keys.get_level_values(0).isin(sp4)]) == set(
    parts.loc[parts["county_name"].isin(sp4)].set_index(
        ["county_name", "muni_key"]).index)
dls_cnty_sp = dls[dls["kind"] == "county"].set_index("county")[
    "cnty_special_rate"]
assert set(dls_cnty_sp[dls_cnty_sp > 0].index) == {
    "Charles", "Howard", "Montgomery", "Prince George's"}


def special_real(county, key):
    """County special district real rate per $100 for a row (key None =
    unincorporated)."""
    if county not in ("Charles", "Howard", "Montgomery", "Prince George's"):
        return 0.0
    fy26 = dls_cnty_sp[county] if key is None else dls_sp[(county, key)]
    if county == "Montgomery":
        return MCPS_RATE + MC_FY26_TO_FY27[round(fy26, 4)]
    return fy26  # Charles, Howard, Prince George's unchanged in FY 2027


# %%
# Business personal property exemptions. SDAT, "Personal Property Assessment
# Exemptions for the 2026/27 Tax Year" (June 22, 2026; data/MD/Exemption
# Charts (2026 - 2027)_0626-A.pdf). Nearly every county exempts commercial
# and manufacturing inventory and manufacturing machinery, none of which
# describes a data center. Data center equipment is "all other personal
# property." These jurisdictions exempt ALL other personal property (note
# (1) in the chart), by local law applying to every business, so the
# exemption is structural and goes into the rate (like Vermont town and
# Alaska borough exemptions). Values are the exempt share.
CNTY_PP_EXEMPT = {  # county governments
    "Caroline": 1.0, "Dorchester": 1.0, "Frederick": 1.0, "Garrett": 1.0,
    "Kent": 1.0, "Queen Anne's": 1.0, "Talbot": 1.0,
}
MUNI_PP_EXEMPT = {  # (county, municipality) -> exempt share
    ("Calvert", "Chesapeake Beach"): 1.0,
    ("Cecil", "Port Deposit"): 1.0,
    ("Frederick", "Brunswick"): 1.0,
    ("Frederick", "Frederick"): 1.0,
    ("Kent", "Chestertown"): 1.0,
    ("Kent", "Galena"): 1.0,
    ("Kent", "Millington"): 1.0,
    ("Queen Anne's", "Centreville"): 1.0,
    ("Queen Anne's", "Millington"): 1.0,
    ("St. Mary's", "Leonardtown"): 1.0,
    ("Talbot", "Oxford"): 1.0,
    ("Wicomico", "Pittsville"): 0.25,  # "all other property 25% exempt"
}
# North Beach: "Town exemptions to be same as the county" (Calvert taxes
# other personal property, and North Beach's personal rate is 0 anyway).
# Oakland ($20,000) and Pocomoke City ($100,000) exempt only the first
# dollars of assessed value: negligible for a data center.

# %%
# Row-level combined rates (per $100)
cnty_rows = sdat[sdat["is_county_row"]].copy()
cnty_rows["muni_key"] = None
cnty_rows["pop_muni"] = np.nan
rows = pd.concat([cnty_rows, muni], ignore_index=True)
rows = rows.merge(geo_df, on="county_name", how="left", validate="m:1")
assert rows["county_fips"].notna().all()
rows["special_real"] = [special_real(c, None if k is None or pd.isna(k)
                                     else k)
                        for c, k in zip(rows["county_name"],
                                        rows["muni_key"])]
rows["special_pers"] = PP_TO_REAL * rows["special_real"]
rows["cnty_pp_exempt"] = rows["county_name"].map(CNTY_PP_EXEMPT).fillna(0.0)
rows["muni_pp_exempt"] = [MUNI_PP_EXEMPT.get((c, k), 0.0) for c, k in
                          zip(rows["county_name"], rows["muni_key"])]
assert set(MUNI_PP_EXEMPT) <= set(zip(rows["county_name"], rows["muni_key"]))
rows["real_rate"] = (rows["muni_real"] + rows["cnty_real"]
                     + rows["state_real"] + rows["special_real"])
rows["pers_rate"] = (rows["muni_pers"] * (1 - rows["muni_pp_exempt"])
                     + rows["cnty_pers"] * (1 - rows["cnty_pp_exempt"])
                     + rows["special_pers"])
rows["pers_rate_no_exempt"] = (rows["muni_pers"] + rows["cnty_pers"]
                               + rows["special_pers"])
rows["real_rate_no_special"] = rows["real_rate"] - rows["special_real"]
rows["pers_rate_no_special"] = rows["pers_rate"] - rows["special_pers"]

# Population weights: each municipality's share of the county population,
# and the remainder for the county's unincorporated row.
rows["w"] = rows["pop_muni"] / rows["pop_census"]
muni_share = rows.groupby("county_name")["w"].sum()
is_c = rows["is_county_row"]
rows.loc[is_c, "w"] = 1 - rows.loc[is_c, "county_name"].map(muni_share)
assert np.allclose(rows.groupby("county_name")["w"].sum(), 1.0)
assert (rows["w"] > 0).all()

print("DETAILS FOR rows")
print(rows[["county_name", "jurisdiction", "w", "real_rate",
            "pers_rate"]].to_string())

# %%
# Aggregate to counties: population-weighted means of the row rates
wcols = ["real_rate", "pers_rate", "pers_rate_no_exempt",
         "real_rate_no_special", "pers_rate_no_special", "special_real",
         "special_pers"]
agg = rows.assign(**{c: rows[c] * rows["w"] for c in wcols}).groupby(
    "county_name")[wcols].sum()
unc = rows[is_c].set_index("county_name")
cnty_df = geo_df.set_index("county_name").join(agg)
cnty_df["n_munis"] = rows[~is_c].groupby("county_name").size()
cnty_df["n_munis"] = cnty_df["n_munis"].fillna(0).astype(np.int64)
cnty_df["muni_pop_share"] = muni_share.reindex(cnty_df.index).fillna(0.0)
cnty_df["cnty_real_rate_sdat"] = unc["cnty_real"]
cnty_df["cnty_pers_rate_sdat"] = unc["cnty_pers"]
cnty_df["cnty_pp_exempt"] = unc["cnty_pp_exempt"]
cnty_df["uninc_real_rate"] = unc["real_rate"]
cnty_df["uninc_pers_rate"] = unc["pers_rate"]
cnty_df = cnty_df.reset_index().rename(columns={
    "real_rate": "tax_rate_real_per100", "pers_rate": "tax_rate_pers_per100",
    "special_real": "special_real_rate_wgt",
    "special_pers": "special_pers_rate_wgt"})
cnty_df["tax_rate_real_dec"] = cnty_df["tax_rate_real_per100"] / 100
cnty_df["tax_rate_pers_dec"] = cnty_df["tax_rate_pers_per100"] / 100
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=1.0,
    tax_rate_real="tax_rate_real_dec",
    assess_ratio_pers=1.0,
    tax_rate_pers="tax_rate_pers_dec",
)

# Comparison columns:
# (1) unincorporated area only (no municipal levies or differentials)
cnty_df["avg_eff_rate_uninc"] = (
    REAL_SHARE * cnty_df["uninc_real_rate"]
    + PERS_SHARE * cnty_df["uninc_pers_rate"]) / 100
# (2) ignoring the "all other personal property" exemptions (statutory
#     county and municipal personal rates everywhere)
cnty_df["avg_eff_rate_no_pp_exempt"] = (
    REAL_SHARE * cnty_df["tax_rate_real_per100"]
    + PERS_SHARE * cnty_df["pers_rate_no_exempt"]) / 100
# (3) SDAT rates only (no county special district taxes or MCPS portion)
cnty_df["avg_eff_rate_no_special"] = (
    REAL_SHARE * cnty_df["real_rate_no_special"]
    + PERS_SHARE * cnty_df["pers_rate_no_special"]) / 100

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.head(10))
print(cnty_df.describe())

# %%
# Attach Census populations (matched on county_fips), append the
# population-weighted Statewide row, and order the columns.
cnty_df = cnty_df.drop(columns=["pop_census"])
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df, inputs=[
    "n_munis", "muni_pop_share", "cnty_real_rate_sdat",
    "cnty_pers_rate_sdat", "cnty_pp_exempt", "special_real_rate_wgt",
    "special_pers_rate_wgt", "uninc_real_rate", "uninc_pers_rate",
    "tax_rate_real_per100", "tax_rate_pers_per100", "pers_rate_no_exempt",
    "avg_eff_rate_uninc", "avg_eff_rate_no_pp_exempt",
    "avg_eff_rate_no_special",
])

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
cn = cnty_df[cnty_df["county_name"] != "Statewide"].set_index("county_name")
# Spot checks (per $100). Baltimore city: 2.248 + 0.112 real, 5.62 pers.
assert np.isclose(cn.loc["Baltimore city", "tax_rate_real_per100"], 2.36)
assert np.isclose(cn.loc["Baltimore city", "tax_rate_pers_per100"], 5.62)
# Howard (no municipalities): 1.044 + 0.206 + 0.112; 2.61 + 0.515.
assert np.isclose(cn.loc["Howard", "tax_rate_real_per100"], 1.362)
assert np.isclose(cn.loc["Howard", "tax_rate_pers_per100"], 3.125)
# Montgomery unincorporated: 0.6706 + 0.047 + 0.3225 + 0.112 = 1.1521, the
# "TOTAL TAX RATE" of the county's 2026 levy year schedule.
assert np.isclose(cn.loc["Montgomery", "uninc_real_rate"], 1.1521)
assert np.isclose(cn.loc["Montgomery", "uninc_pers_rate"],
                  2.5 * (1.1521 - 0.112))
# Prince George's unincorporated personal 2.5 + 0.735 + 0.135 + 0.065 =
# 3.435 (CR-079-2025 class 38).
assert np.isclose(cn.loc["Prince George's", "uninc_pers_rate"], 3.435)
# Every county personal rate in SDAT is 0 or 2.5x the county real rate on
# the unincorporated row (within rounding), the cap in Tax-Prop. 6-302(b).
r = cn["cnty_pers_rate_sdat"] / cn["cnty_real_rate_sdat"]
assert ((cn["cnty_pers_rate_sdat"] == 0) | np.isclose(r, 2.5, atol=0.01)
        | (r < 2.5)).all()
print("County personal / real rate ratio:")
print(r.round(4).to_string())
print(cn[["avg_eff_prop_tax_pct"]].describe())
print("Medians (%) of the main rate and the comparison rates:")
comp = ["avg_eff_prop_tax_rate", "avg_eff_rate_uninc",
        "avg_eff_rate_no_pp_exempt", "avg_eff_rate_no_special"]
print((100 * cn[comp].median()).round(3).to_string())
print("Statewide (pop-weighted, %):")
print((100 * cnty_df.iloc[-1][comp].astype(float)).round(3).to_string())

# %%
# Save this DataFrame as a csv file in the data/MD directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/MD/{OUT_FILE}")
# Then run the cross-state check from the repo root:
#   uv run python code/all/cross_state_stats.py --state MD

# %%
