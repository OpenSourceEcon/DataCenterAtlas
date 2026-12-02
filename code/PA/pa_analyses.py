"""
Code for replicating analyses for Pennsylvania (PA) in DataCenterAtlas.org

Calculates average effective property tax rates by county for tax year 2025
(county and municipal calendar year 2025 rates; school district fiscal year
2025-26 rates, levied on the same 2025 assessment rolls). The file is named
for 2026, the year school FY 2025-26 ends. See data/PA/README.md.

Method: Tier B (millage x assessment ratio, like OK). Pennsylvania real
estate is taxed by the county, the municipality (city, borough, township, or
town), and the school district. There is no state property tax. For each
STEB school district x municipality segment s in county c we add the three
millage rates, average them over the county weighted by each segment's
assessed value, and convert to a rate per dollar of market value with the
county's STEB common level ratio (CLR), the official ratio of assessed value
to sale price:

    tau_real_c = sum_s AV_s * (county_mills_c + muni_mills_s
                               + school_mills_s) / sum_s AV_s / 1000
    eff_rate_real_c = CLR_c * tau_real_c

20/80 data center rule, case 3: Pennsylvania has no tax on tangible personal
property (machinery and equipment are not real estate under the Consolidated
County Assessment Law, 53 Pa.C.S. Sec. 8811(c)), so eff_rate_pers = 0 and
    avg_eff_prop_tax_rate_c = 0.2 * eff_rate_real_c.

Sources (all saved unmodified in data/PA/, accessed Dec. 2, 2026):
- PA State Tax Equalization Board (STEB), "2025 School District Yearly Market
  Value Report" (revised July 15, 2026),
  2025-Market-Value-Report-Revised-7.15.2026.xlsx,
  https://dced.pa.gov/download/ted-market-value-2025/ : market and assessed
  value for each school district x municipality segment (the weights).
- STEB, "2025 Common Level Ratios - Certified" (May 20, 2026),
  RATIO-2025-with-COD_PRD-5.20.2026.pdf,
  https://dced.pa.gov/download/common-level-ratio-2025/ , extracted by
  code/PA/pa_extract_pdfs.py to RATIO-2025-with-COD_PRD-5.20.2026_clr.csv.
- PA DCED Municipal Statistics, "County Tax Information" and "Municipal Tax
  Information," reporting year 2025, CountyTaxSummary_Dyn_Excel_2025.xls and
  taxes_Dyn_Excel_2025.xls, https://apps.dced.pa.gov/munstats-public/ ,
  extracted by code/PA/pa_extract_xls.py to CountyTaxSummary_Dyn_Excel_2025.csv
  and taxes_Dyn_Excel_2025_real_estate.csv: county and municipal millage.
- PA Department of Education (PDE), "Real Estate Tax Rates" FY 2025-26 and
  FY 2024-25, "finances retaxrates 2025-2026.xlsx" and "real estate tax rates
  2024-2025.xlsx",
  https://www.pa.gov/agencies/education/programs-and-services/schools/grants-and-funding/school-finances/financial-data/financial-data-elements
  : school district millage by school district and county. The FY 2024-25
  file supplies calendar year 2025 rates for the two school districts on a
  calendar fiscal year (Pittsburgh and Scranton).
- PDE, Annual Financial Report data, "finances afr revenues 2024-2025.xlsx",
  sheet "2024-25 Taxes Coll & Eq Mills" (current and interim real estate
  taxes collected), from the "AFR Data: Summary Level" page: a check on the
  school rates (Crawford Central SD's published millage is kept; see the
  README).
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
data_dir = os.path.join(proj_dir, "data", "PA")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2026  # school FY 2025-26 (ends 2026); county/municipal CY 2025
STATE_FIPS = 42
N_COUNTIES = 67  # Pennsylvania has 67 counties, including Philadelphia
OUT_FILE = f"cnty_prop_tax_rates_pa_{DATA_YEAR}.csv"
STEB_FILE = "2025-Market-Value-Report-Revised-7.15.2026.xlsx"
N_SEGMENTS = 2627  # STEB school district x municipality rows
CLR_FILE = "RATIO-2025-with-COD_PRD-5.20.2026_clr.csv"
CTY_FILE = "CountyTaxSummary_Dyn_Excel_2025.csv"
MUNI_FILE = "taxes_Dyn_Excel_2025_real_estate.csv"
PDE_FILE = "finances retaxrates 2025-2026.xlsx"
PDE_FILE_PREV = "real estate tax rates 2024-2025.xlsx"
AFR_FILE = "finances afr revenues 2024-2025.xlsx"
# Two small school districts (Aliquippa SD and Clairton City SD) tax land
# and buildings at different rates. We blend the two rates assuming land is
# 25% of assessed value; the blend barely moves the Beaver and Allegheny
# county averages.
SPLIT_RATE_LAND_SHARE = 0.25


def norm_muni(name):
    """Normalize a municipality name so STEB and DCED spellings match:
    upper case, Borough -> BORO, Township -> TWP, Mount -> MT, and no
    punctuation or spaces."""
    x = name.upper().replace("BOROUGH", "BORO").replace("TOWNSHIP", "TWP")
    x = re.sub(r"\bMOUNT\b", "MT", x)
    return re.sub(r"[^A-Z0-9]", "", x)


# %%
# STEB segments: one row per school district x municipality x county. Rows
# 7-2633 of the sheet; the rows below them are blank, the statewide totals,
# and notes.
seg = pd.read_excel(
    os.path.join(data_dir, STEB_FILE),
    header=5,
    nrows=N_SEGMENTS,
    usecols="A:J",
    names=["aun", "sd_num", "sd_name", "muni_num", "muni_name", "cty_num",
           "county_name", "sd_county", "steb_mkt_val", "steb_assess_val"],
    dtype={"aun": str, "sd_num": str, "sd_name": str, "muni_num": str,
           "muni_name": str, "cty_num": str, "county_name": str,
           "sd_county": str, "steb_mkt_val": np.float64,
           "steb_assess_val": np.float64},
)
assert seg["aun"].str.fullmatch(r"\d{9}").all()
assert (seg["steb_assess_val"] > 0).all() and (seg["steb_mkt_val"] > 0).all()
# STEB's statewide totals row (row 2636 of the sheet)
tot_row = pd.read_excel(os.path.join(data_dir, STEB_FILE), header=None,
                        skiprows=2635, nrows=1, usecols="A,I,J")
assert str(tot_row.iloc[0, 0]).strip() == "STATEWIDE TOTALS"
assert np.isclose(seg["steb_mkt_val"].sum(), tot_row.iloc[0, 1])
assert np.isclose(seg["steb_assess_val"].sum(), tot_row.iloc[0, 2])
seg["county_name"] = seg["county_name"].replace({"Mckean": "McKean"})
assert seg["county_name"].nunique() == N_COUNTIES
seg["county_uc"] = seg["county_name"].str.upper()
print("DETAILS FOR seg")
print(seg.dtypes)
print(seg.head(10))
print(seg.tail(10))
print(seg.describe())

# %%
# County millage (DCED). Philadelphia is a consolidated city-county with no
# separate county levy; its real estate tax is in the municipal file.
cty = pd.read_csv(os.path.join(data_dir, CTY_FILE), dtype={"County": str})
cty = cty.loc[cty["Tax Name"] == "Real Estate Total(mills)",
              ["County", "Tax Amount"]].rename(
    columns={"County": "county_uc", "Tax Amount": "county_mills"})
cty = pd.concat([cty, pd.DataFrame(
    {"county_uc": ["PHILADELPHIA"], "county_mills": [0.0]})],
    ignore_index=True)
assert len(cty) == N_COUNTIES and cty["county_uc"].is_unique
print("DETAILS FOR cty")
print(cty.describe())

# %%
# Municipal millage (DCED). The "REAL ESTATE - TOTAL (mills)" row sums every
# municipal real estate levy (general purpose, debt service, fire, library,
# street lighting, and so on). Cities with a land/building split rate report
# a "blended rate". The municipal rate doesn't depend on the school district,
# so keep one row per municipality.
muni = pd.read_csv(
    os.path.join(data_dir, MUNI_FILE),
    dtype={"County": str, "Municipality ID": str, "Municipality": str,
           "School District ID": str},
)
muni = muni[muni["Tax Name"] == "REAL ESTATE - TOTAL (mills)"]
g = muni.groupby("Municipality ID")["Municipal Tax Amount"]
assert (g.min() == g.max()).all(), "Municipal rate varies by school district"
# Philadelphia: DCED's municipal amount (13.998 mills) is the combined City
# and School District rate. Keep the school share from PDE (below) and
# assign the remainder to the City.
phl = muni["County"] == "PHILADELPHIA"
assert phl.sum() == 1 and muni.loc[phl, "School District Tax Amount"].isna().all()
assert np.isclose(muni.loc[phl, "Municipal Tax Amount"].item(), 13.998)
# Scranton (Lackawanna County): DCED reports the city's blended land/building
# rate as 0.0996, a rate per dollar instead of mills (0.0986 in 2024). The
# city's 2026 rate after the countywide reassessment (6.351 mills on
# assessments about 20 times higher; the CLR was 5.1%) confirms that the
# 2025 blended rate is about 100 mills. Convert to 99.6 mills.
scr = (muni["County"] == "LACKAWANNA") & (muni["Municipality"] == "SCRANTON CITY")
assert scr.sum() == 1 and muni.loc[scr, "Municipal Tax Amount"].item() == 0.0996
muni.loc[scr, "Municipal Tax Amount"] = 99.6
# Wilkes-Barre (Luzerne County): DCED reports 141.33 mills in 2024, 2025,
# and 2026, ten times the plausible rate. Luzerne assesses near market value
# (CLR 87.4%), so 141.33 mills would be a city tax of 12% of market value a
# year and a levy of about $195 million on the city's $1.38 billion of
# assessed value. We treat it as a misplaced decimal: 14.133 mills.
wb = (muni["County"] == "LUZERNE") & (muni["Municipality"] == "WILKES BARRE CITY")
assert wb.sum() == 1 and muni.loc[wb, "Municipal Tax Amount"].item() == 141.33
muni.loc[wb, "Municipal Tax Amount"] = 14.133
# Noyes Township (Clinton County): 0.0003 mills in 2025 (0.0004 in 2026)
# against 0.3 in 2024, the same decimal error; use 0.3 mills.
noy = (muni["County"] == "CLINTON") & (muni["Municipality"] == "NOYES TWP")
assert noy.sum() == 1 and muni.loc[noy, "Municipal Tax Amount"].item() == 0.0003
muni.loc[noy, "Municipal Tax Amount"] = 0.3
muni = muni.drop_duplicates("Municipality ID")
muni["key"] = muni["County"] + "|" + muni["Municipality"].map(norm_muni)
assert muni["key"].is_unique
muni = muni[["key", "Municipal Tax Amount"]].rename(
    columns={"Municipal Tax Amount": "muni_mills_dced"})
print("DETAILS FOR muni")
print(muni.describe())

# STEB names that don't match DCED names after normalization
STEB_TO_DCED = {
    "ALLEGHENY|MCKEESROCKBORO": "ALLEGHENY|MCKEESROCKSBORO",
    "ARMSTRONG|PARKERCITYBORO": "ARMSTRONG|PARKERCITY",
    "BEAVER|RACOONTWP": "BEAVER|RACCOONTWP",
    "BERKS|ADAMSTOWNBORO": "LANCASTER|ADAMSTOWNBORO",  # mostly in Lancaster
    "CENTRE|CURTAINTWP": "CENTRE|CURTINTWP",
    # Sandy Township merged into the City of DuBois on Jan. 1, 2025
    "CLEARFIELD|SANDYTWP": "CLEARFIELD|DUBOISCITY",
    "CLARION|STRATTONVILLEBORO": "CLARION|STRATTANVILLEBORO",
    "HUNTINGDON|ROCKHILLFURNACEBORO": "HUNTINGDON|ROCKHILLBORO",
    "LUZERNE|BEARCREEKVILLAGE": "LUZERNE|BEARCREEKVILLAGEBORO",
    "MERCER|CITYOFHERMITAGE": "MERCER|HERMITAGECITY",
    "MERCER|CITYOFHERMITAGEWHEATLANDBORO": "MERCER|HERMITAGECITY",
    "MONTGOMERY|UPPERMORELAND": "MONTGOMERY|UPPERMORELANDTWP",
    "NORTHUMBERLAND|ZERBETWPTREVORTON": "NORTHUMBERLAND|ZERBETWP",
    "SCHUYLKILL|UPPERMAHANTONGOTWP": "SCHUYLKILL|UPPERMAHANTANGOTWP",
    "SUSQUEHANNA|SUSQUEHANNABORO": "SUSQUEHANNA|SUSQUEHANNADEPOTBORO",
    "VENANGO|OILCITYCITY": "VENANGO|OILCITY",
    "WARREN|WARRENBORO": "WARREN|WARRENCITY",
    "WESTMORELAND|LATROBECITY": "WESTMORELAND|LATROBEBORO",
}
seg["key"] = seg["county_uc"] + "|" + seg["muni_name"].map(norm_muni)
seg["key"] = seg["key"].replace(STEB_TO_DCED)
seg = seg.merge(muni, on="key", how="left", validate="m:1")
# Four small boroughs and townships have no 2025 row in the DCED file. Give
# them the assessed-value-weighted average municipal rate of the other
# municipalities in their county. Together they are 0.01% of statewide
# market value.
IMPUTED = ["CRAWFORD|EASTFAIRFIELDTWP", "LAWRENCE|SOUTHNEWCASTLEBORO",
           "LAWRENCE|NEWWILMINGTONBORO", "SOMERSET|CALLIMONTBORO"]
missing = seg.loc[seg["muni_mills_dced"].isna(), "key"]
assert sorted(missing) == sorted(IMPUTED), sorted(missing)
seg["muni_imputed"] = seg["muni_mills_dced"].isna()
ok = ~seg["muni_imputed"]
cty_avg = (
    (seg.loc[ok, "muni_mills_dced"] * seg.loc[ok, "steb_assess_val"])
    .groupby(seg.loc[ok, "county_uc"]).sum()
    / seg.loc[ok, "steb_assess_val"].groupby(seg.loc[ok, "county_uc"]).sum()
)
seg["muni_mills"] = seg["muni_mills_dced"].fillna(
    seg["county_uc"].map(cty_avg))
print("Imputed municipal rates:")
print(seg.loc[seg["muni_imputed"], ["county_name", "muni_name",
                                    "steb_mkt_val", "muni_mills"]])
print("Imputed share of market value:",
      seg.loc[seg["muni_imputed"], "steb_mkt_val"].sum()
      / seg["steb_mkt_val"].sum())
seg = seg.drop(columns="muni_mills_dced")

# %%
# School district millage (PDE, FY 2025-26), by school district (AUN) and
# county. Multi-county school districts set a separate rate in each county.
def read_pde(fname):
    df = pd.read_excel(
        os.path.join(data_dir, fname), header=0, usecols="A:F",
        names=["aun", "sd_name_pde", "county_name", "info", "school_mills",
               "cc_mills"],
        dtype={"aun": str, "sd_name_pde": str, "county_name": str,
               "info": str, "school_mills": np.float64,
               "cc_mills": np.float64},
    )
    df["cc_mills"] = df["cc_mills"].fillna(0.0)
    df["county_name"] = df["county_name"].replace({"Mckean": "McKean"})
    return df


pde = read_pde(PDE_FILE)
pde_prev = read_pde(PDE_FILE_PREV)
assert len(pde) == 607 and pde["aun"].nunique() == 500
print("PDE rows with a note:")
print(pde[pde["info"].notna()])
reg = pde[pde["info"].isna()].copy()
# (a) Calendar-year school districts (Pittsburgh, Scranton): the FY 2025-26
# file has the 2026 calendar year (blank); use calendar year 2025 from the
# FY 2024-25 file.
cal = pde_prev[pde_prev["info"].fillna("").str.contains("2025 Calendar Year")]
assert sorted(cal["sd_name_pde"]) == ["Pittsburgh SD", "Scranton SD"]
# (b) Split-rate school districts: blend the land and building rates.
split = pde[pde["info"].isin(["Land", "Buildings"])].copy()
split["w"] = np.where(split["info"] == "Land", SPLIT_RATE_LAND_SHARE,
                      1 - SPLIT_RATE_LAND_SHARE)
split["school_mills"] = split["school_mills"] * split["w"]
split = split.groupby(["aun", "sd_name_pde", "county_name"], as_index=False)[
    ["school_mills", "cc_mills"]].sum()
assert sorted(split["sd_name_pde"]) == ["Aliquippa SD", "Clairton City SD"]
# (c) Rows for oil, gas, and mineral properties in three Elk County school
# districts are dropped; the regular rate applies to everything else.
# (d) Three Delaware County school districts list rates by municipality.
by_muni = {
    # (AUN, PDE "Municipality / Other Info"): STEB municipality names
    ("125231232", "Chester City"): ["Chester City"],
    ("125231232", "Chester Twp/Upland Boro"): ["Chester Township",
                                                "Upland Borough"],
    ("125234103", "Bethel Twp"): ["Bethel Township"],
    ("125234103", "Chester Heights/Concord Twp"): [
        "Chester Heights Borough", "Concord Township"],
    ("125239603", "Nether Twp / Rose Boro"): [
        "Nether Providence Township", "Rose Valley Borough"],
    ("125239603", "Rutledge / Swarthmore Boro"): [
        "Rutledge Borough", "Swarthmore Borough"],
}
rows = []
for (aun, info), names in by_muni.items():
    r = pde[(pde["aun"] == aun) & (pde["info"] == info)]
    assert len(r) == 1, (aun, info)
    for nm in names:
        rows.append({"aun": aun, "muni_name": nm,
                     "school_mills_m": r["school_mills"].item(),
                     "cc_mills_m": r["cc_mills"].item()})
muni_sd = pd.DataFrame(rows)

sd = pd.concat([reg, cal, split], ignore_index=True)[
    ["aun", "county_name", "school_mills", "cc_mills"]]
sd = sd[sd["school_mills"].notna()]
# (e) The Beaver County part of Ellwood City Borough is in Ellwood City Area
# SD, which PDE lists only under Lawrence County. DCED reports the same rate
# (21.05 mills) for the Beaver County part, so copy the Lawrence row.
ell = sd[(sd["aun"] == "104372003") & (sd["county_name"] == "Lawrence")]
assert len(ell) == 1 and ell["school_mills"].item() == 21.05
sd = pd.concat([sd, ell.assign(county_name="Beaver")], ignore_index=True)
assert not sd.duplicated(["aun", "county_name"]).any()
seg = seg.merge(sd, on=["aun", "county_name"], how="left", validate="m:1")
seg = seg.merge(muni_sd, on=["aun", "muni_name"], how="left", validate="m:1")
has_m = seg["school_mills_m"].notna()
assert has_m.sum() == 10 and seg.loc[has_m, "school_mills"].isna().all()
seg.loc[has_m, "school_mills"] = seg.loc[has_m, "school_mills_m"]
seg.loc[has_m, "cc_mills"] = seg.loc[has_m, "cc_mills_m"]
seg = seg.drop(columns=["school_mills_m", "cc_mills_m"])
# Check that every segment found a school rate.
missing = seg.loc[seg["school_mills"].isna(), ["sd_name", "county_name"]]
assert missing.empty, f"No PDE school rate for:\n{missing}"
# Community college levies (Delaware County school districts) are real
# estate taxes too.
seg["school_mills"] = seg["school_mills"] + seg["cc_mills"]

# Check the school rates against what each district actually collected:
# PDE Annual Financial Report (AFR) data, FY 2024-25, "Current and Interim
# Real Estate Taxes Collected." Our gross levy (STEB assessed value x FY
# 2025-26 millage) should exceed collections by a modest margin (a year of
# levy growth, homestead/farmstead exclusions, and uncollected taxes).
afr = pd.read_excel(
    os.path.join(data_dir, AFR_FILE),
    sheet_name="2024-25 Taxes Coll & Eq Mills",
    header=0, usecols="A,B,E", nrows=500,
    names=["aun", "sd_name_afr", "re_collected"],
    dtype={"aun": str, "sd_name_afr": str, "re_collected": np.float64},
)
assert afr["aun"].is_unique and len(afr) == 500
seg["school_levy"] = seg["steb_assess_val"] * seg["school_mills"] / 1000
chk = seg.groupby("aun", as_index=False)["school_levy"].sum().merge(
    afr, on="aun", how="left", validate="1:1")
chk = chk[chk["re_collected"] > 0].copy()
chk["levy_to_coll"] = chk["school_levy"] / chk["re_collected"]
print("Levy / AFR collections by school district:")
print(chk["levy_to_coll"].describe())
print(chk.sort_values("levy_to_coll").head(5))
print(chk.sort_values("levy_to_coll").tail(5))
# One clear outlier: Crawford Central SD (Crawford and Mercer counties).
# PDE and the district's budget both give 11.795 mills, but at that rate the
# district's STEB assessed value ($457 million) would yield $5.4 million,
# 24% of the $22.6 million it collected. Every other district's ratio is
# between 0.88 and 1.85. User decision (Dec. 2026): keep the lower published
# millage rather than scaling it to the median ratio. The check is printed,
# not applied.
CC_AUN = "105201352"
others = chk.loc[chk["aun"] != CC_AUN, "levy_to_coll"]
assert others.between(0.85, 2.0).all(), others.describe()
med_ratio = others.median()
cc = chk.loc[chk["aun"] == CC_AUN, "levy_to_coll"].item()
assert cc < 0.3, cc
print(f"Crawford Central SD: levy/collections {cc:.3f} vs median "
      f"{med_ratio:.3f}; published school millage kept "
      f"({seg.loc[seg['aun'] == CC_AUN, 'school_mills'].iloc[0]})")
seg = seg.drop(columns="school_levy")

# Philadelphia: City share = DCED combined rate - PDE school rate
is_phl = seg["county_name"] == "Philadelphia"
seg.loc[is_phl, "muni_mills"] = (
    seg.loc[is_phl, "muni_mills"] - seg.loc[is_phl, "school_mills"])

# %%
# Combine with the county millage and the CLR, and aggregate segments to
# counties weighted by assessed value.
seg = seg.merge(cty, on="county_uc", how="left", validate="m:1")
assert seg["county_mills"].notna().all()
seg["tot_mills"] = seg["county_mills"] + seg["muni_mills"] + seg["school_mills"]
assert (seg["tot_mills"] > 0).all()
print("DETAILS FOR seg (with millage)")
print(seg[["county_mills", "muni_mills", "school_mills", "tot_mills"]].describe())

w = seg["steb_assess_val"]
for c in ["county_mills", "muni_mills", "school_mills", "tot_mills"]:
    seg[c + "_x_av"] = seg[c] * w
seg["levy_est"] = seg["tot_mills"] / 1000 * w
cnty_df = seg.groupby("county_name", as_index=False).agg(
    n_segments=("aun", "size"),
    steb_assess_val=("steb_assess_val", "sum"),
    steb_mkt_val=("steb_mkt_val", "sum"),
    county_mills_x_av=("county_mills_x_av", "sum"),
    muni_mills_x_av=("muni_mills_x_av", "sum"),
    school_mills_x_av=("school_mills_x_av", "sum"),
    tot_mills_x_av=("tot_mills_x_av", "sum"),
    levy_est=("levy_est", "sum"),
)
for c in ["county_mills", "muni_mills", "school_mills", "tot_mills"]:
    cnty_df[c] = cnty_df[c + "_x_av"] / cnty_df["steb_assess_val"]
    cnty_df = cnty_df.drop(columns=c + "_x_av")

clr = pd.read_csv(os.path.join(data_dir, CLR_FILE),
                  dtype={"county_name": str, "clr_pct": np.float64})
cnty_df = cnty_df.merge(clr[["county_name", "clr_pct"]], on="county_name",
                        how="inner", validate="1:1")
assert len(cnty_df) == N_COUNTIES and not cnty_df.isna().any().any()
cnty_df["clr"] = cnty_df["clr_pct"] / 100
cnty_df["tax_rate_per_assessed"] = cnty_df["tot_mills"] / 1000
# Comparison only: estimated levy / STEB market value. STEB's market values
# lag sale prices (its aggregate assessed-to-market ratios are well above the
# sales-based CLRs), so this overstates the rate on market value.
cnty_df["steb_mv_eff_rate_real"] = cnty_df["levy_est"] / cnty_df["steb_mkt_val"]
print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.head(10))
print(cnty_df.describe())

# %%
# 20/80 real/personal combination, case 3: no tax on business tangible
# personal property in Pennsylvania, so assess_ratio_pers = 0.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real="clr",
    tax_rate_real="tax_rate_per_assessed",
    assess_ratio_pers=0.0,
    tax_rate_pers=0.0,
)

# %%
# Attach Census county populations, append the population-weighted
# Statewide row, and put the columns in the standard order.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df, inputs=[
    "n_segments", "steb_assess_val", "steb_mkt_val", "levy_est",
    "county_mills", "muni_mills", "school_mills", "tot_mills", "clr_pct",
    "steb_mv_eff_rate_real",
])

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.describe())
cnty = cnty_df[cnty_df["county_name"] != "Statewide"]
print("Median county rate (%):", cnty["avg_eff_prop_tax_pct"].median())

# %%
# Save this DataFrame as a csv file in the data/PA directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/PA/{OUT_FILE}")
# Then run the cross-state check from the repo root and explain any flags:
#   uv run python code/all/cross_state_stats.py --state PA

# %%
