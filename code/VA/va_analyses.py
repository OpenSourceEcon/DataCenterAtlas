"""
Code for replicating analyses for Virginia (VA) in DataCenterAtlas.org

Calculates average effective property tax rates for tax year 2025 for all 133
Virginia county-equivalents (95 counties and 38 independent cities) from
Virginia Department of Taxation (Virginia Tax), "Tax Rates for County, City,
Town, and Districts. TY 2025" (2025-local-tax-rates.pdf),
https://www.tax.virginia.gov/sites/default/files/inline-files/2025-local-tax-rates.pdf,
accessed Dec. 1, 2026 (the newest edition; TY 2026 rates are published the
following spring), plus locality data center equipment rates (see
DC_TPP_RATES below). See data/VA/README.md.

Method: Tier C/D (published nominal rates, all overlapping levies), 20/80
rule, case 2. Virginia has no state property tax and no separate school
levies (school divisions are funded by the county or city budget), so the
overlapping levies are the county or city rate, a town rate inside the 190
incorporated towns (towns sit inside counties), and special district levies.
For county-equivalent i:

    tax_rate_real_i = county/city real estate rate
                      + countywide district levies (Fairfax stormwater and
                        pest, Manassas fire and rescue, Prince Edward EMS)
                      + Northern Virginia commercial and industrial (C&I)
                        transportation tax, Va. Code 58.1-3221.3 (Fairfax
                        County and Arlington)
                      + sum over towns t of (pop_t / pop_i) * town rate_t
    tax_rate_pers_i = data center computer equipment rate where the locality
                      has adopted that classification (Va. Code
                      58.1-3506(A)(43)), else the general business TPP rate
                      + Prince Edward's countywide EMS levy on TPP
                      + sum over towns t of (pop_t / pop_i) * town TPP rate_t
    AR_real = AR_pers = 1

Real estate is assessed at 100% of fair market value (Va. Const. art. X,
sec. 2; Va. Code 58.1-3201), and a newly built data center is appraised at
or near cost, so AR_real = 1. Business TPP is assessed at "fair market
value", which localities set with percent-of-original-cost depreciation
schedules (Va. Code 58.1-3503(B)), so assessed value is the legal measure of
market value and AR_pers = 1. All rates are per $100 of assessed value
(divided by 100 below).

Inputs in data/VA/ (the four extracted CSVs are built from the PDFs by
code/VA/va_extract_pdfs.py with pdftotext -layout plus regexes, checked with
asserts):
- 2025-local-tax-rates_counties_cities.csv: Tables 1 and 2
- 2025-local-tax-rates_towns.csv: Table 3
- 2025-local-tax-rates_districts.csv: Tables 4 and 5
- 2025 ASRS Report_tables_1_2_3.csv: Virginia Tax, "Assessment/Sales Ratio
  Study TY 2025" (Aug. 1, 2026), median assessment/sales ratios (comparison
  column only)
- sub-est2025_51.csv: U.S. Census Bureau, Vintage 2025 subcounty population
  estimates for Virginia (town populations by county, for the town weights),
  https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025_51.csv,
  accessed Dec. 1, 2026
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
data_dir = os.path.join(proj_dir, "data", "VA")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    PERS_SHARE, REAL_SHARE, add_20_80_rates, add_pop_and_statewide,
    order_columns, validate_cnty_df
)

DATA_YEAR = 2025  # tax year 2025 (calendar year; Jan. 1, 2025 assessment)
STATE_FIPS = 51
N_COUNTIES = 133  # 95 counties + 38 independent cities
OUT_FILE = f"cnty_prop_tax_rates_va_{DATA_YEAR}.csv"
POP_COL = f"POPESTIMATE{DATA_YEAR}"

# %%
# Census county-equivalents and town populations (Vintage 2025 subcounty
# file). SUMLEV 050 = county or independent city; SUMLEV 157 = the part of
# an incorporated place (town or city) in a county.
sub_df = pd.read_csv(
    os.path.join(data_dir, "sub-est2025_51.csv"), encoding="latin-1",
    usecols=["SUMLEV", "STATE", "COUNTY", "PLACE", "NAME", POP_COL],
    dtype={"SUMLEV": str, "STATE": str, "COUNTY": str, "PLACE": str,
           "NAME": str, POP_COL: np.int64},
)
geo_df = sub_df[sub_df["SUMLEV"] == "050"].copy()
geo_df["county_fips"] = geo_df["STATE"] + geo_df["COUNTY"]
# Census-style county_name: drop " County"; independent cities keep " city"
# ("Fairfax" is the county, "Fairfax city" the city).
geo_df["county_name"] = geo_df["NAME"].str.replace(" County$", "",
                                                   regex=True)
geo_df["loc_type"] = np.where(geo_df["NAME"].str.endswith(" city"), "city",
                              "county")
geo_df["pop_census"] = geo_df[POP_COL]
geo_df = geo_df[["county_fips", "county_name", "loc_type", "pop_census"]]
assert len(geo_df) == N_COUNTIES
assert (geo_df["loc_type"] == "city").sum() == 38

# %%
# Virginia Tax Tables 1 and 2: county and city levies (per $100)
loc_df = pd.read_csv(
    os.path.join(data_dir, "2025-local-tax-rates_counties_cities.csv"),
    dtype={"locality": str, "loc_type": str, "two_rate_flag": bool,
           "real_estate": np.float64, "tpp": np.float64,
           "mach_tools": np.float64, "merch_cap": np.float64},
)
loc_df["county_name"] = np.where(
    loc_df["loc_type"] == "city", loc_df["locality"] + " city",
    loc_df["locality"].replace({"Richmond County": "Richmond",
                                "Roanoke County": "Roanoke"}),
)
loc_df = loc_df.rename(columns={"real_estate": "cnty_real_rate",
                                "tpp": "cnty_tpp_rate_general"})
cnty_df = geo_df.merge(
    loc_df[["county_name", "loc_type", "cnty_real_rate",
            "cnty_tpp_rate_general"]],
    on=["county_name", "loc_type"], how="outer", validate="1:1",
    indicator=True,
)
assert (cnty_df["_merge"] == "both").all(), cnty_df[cnty_df["_merge"]
                                                    != "both"]
cnty_df = cnty_df.drop(columns="_merge")

print("DETAILS FOR loc_df")
print(loc_df.dtypes)
print(loc_df.head(10))
print(loc_df.describe())

# %%
# Special district levies (Tables 4 and 5). Most districts cover only part
# of a locality (business improvement districts, sanitary districts, CDAs,
# Metrorail and Route 28 transportation districts) and are left out. Added:
# levies that cover the whole locality, or (C&I tax) all commercial and
# industrial property in it. Stafford's "Fire and Emergency" levy ($0.0131)
# is already inside its $0.924 rate (Stafford FY2026 budget), so it is not
# added again.
dist_df = pd.read_csv(
    os.path.join(data_dir, "2025-local-tax-rates_districts.csv"),
    dtype={"table": int, "locality": str, "district": str,
           "real_estate": np.float64, "tpp": np.float64,
           "mach_tools": np.float64, "merch_cap": np.float64},
)
WIDE_DISTRICTS = {  # (Virginia Tax locality, district) -> county_name
    ("Fairfax", "Stormwater"): "Fairfax",
    ("Fairfax", "Pest Infestation"): "Fairfax",
    ("Prince Edward", "County Wide EMS Levy"): "Prince Edward",
    # Manassas city's $0.19 fire and rescue levy is citywide, on top of the
    # $1.07 general rate ($1.26 total; City of Manassas FY2026 adopted
    # budget).
    ("Manassas", "Fire and Rescue"): "Manassas city",
}
CI_DISTRICTS = {("Fairfax", "Transportation"): "Fairfax"}
keys = list(zip(dist_df["locality"], dist_df["district"]))
assert all(k in keys for k in list(WIDE_DISTRICTS) + list(CI_DISTRICTS))
dist_df["county_name"] = [WIDE_DISTRICTS.get(k, CI_DISTRICTS.get(k))
                          for k in keys]
dist_df["kind"] = ["wide" if k in WIDE_DISTRICTS else
                   "ci" if k in CI_DISTRICTS else None for k in keys]
wide = dist_df[dist_df["kind"] == "wide"].groupby("county_name")[
    ["real_estate", "tpp"]].sum()
ci = dist_df[dist_df["kind"] == "ci"].groupby("county_name")[
    "real_estate"].sum()
# Arlington's C&I transportation tax is $0.125 per $100 in TY 2025 (Arlington
# County, "Commercial real estate assessments,"
# https://www.arlingtonva.us/Government/Topics/Real-Estate/Tax-Payments/Commercial-real-estate-assessments,
# and Arlington FY 2026 adopted budget: CY 2025 base rate $1.033, commercial
# transportation rate unchanged at $0.125; accessed Dec. 1, 2026). Virginia
# Tax's Table 4 lists "Arlington Transportation 0.013", which appears to be
# a reporting error (0.0125 or a misplaced decimal), so it is replaced.
ci["Arlington"] = 0.125
assert dist_df.loc[(dist_df["locality"] == "Arlington")
                   & (dist_df["district"] == "Transportation"),
                   "real_estate"].item() == 0.013
cnty_df["dist_real_rate"] = cnty_df["county_name"].map(
    wide["real_estate"]).fillna(0.0)
cnty_df["dist_tpp_rate"] = cnty_df["county_name"].map(wide["tpp"]).fillna(
    0.0)
cnty_df["ci_transp_rate"] = cnty_df["county_name"].map(ci).fillna(0.0)

# %%
# Towns (Table 3). Town levies are on top of the county levies inside the
# town. Weight each town's rates by its share of the county's population
# (Census Vintage 2025 place-in-county parts), which apportions the four
# towns that straddle two counties. Painter (Accomack) did not report and is
# set to 0. Virginia Tax lists Belle Haven under "Bedford"; the Census puts
# it in Accomack and Northampton, which the population parts handle.
town_df = pd.read_csv(
    os.path.join(data_dir, "2025-local-tax-rates_towns.csv"),
    dtype={"town": str, "county": str, "real_estate": np.float64,
           "tpp": np.float64, "mach_tools": np.float64,
           "merch_cap": np.float64},
)
town_df[["real_estate", "tpp"]] = town_df[["real_estate", "tpp"]].fillna(0.0)
parts = sub_df[(sub_df["SUMLEV"] == "157")
               & sub_df["NAME"].str.contains(" town")].copy()
parts["town"] = parts["NAME"].str.replace(r" town( \(pt\.\))?$", "",
                                          regex=True)
parts["county_fips"] = parts["STATE"] + parts["COUNTY"]
parts = parts.rename(columns={POP_COL: "pop_town_part"})
# Virginia Tax names that differ from the Census: "Charlotte C.H." is
# Charlotte Court House; Pamplin City reports separate rates for its
# Appomattox (51011) and Prince Edward (51147) parts.
town_df["census_town"] = town_df["town"].replace({
    "Charlotte C.H.": "Charlotte Court House",
    "Pamplin City - APX": "Pamplin City",
    "Pamplin City - PE": "Pamplin City",
})
town_df["only_fips"] = town_df["town"].map({"Pamplin City - APX": "51011",
                                            "Pamplin City - PE": "51147"})
town_parts = town_df.merge(
    parts[["town", "county_fips", "pop_town_part"]].rename(
        columns={"town": "census_town"}),
    on="census_town", how="left", validate="m:m",
)
missing = town_parts.loc[town_parts["county_fips"].isna(), "town"].tolist()
assert not missing, f"Towns not in Census: {missing}"
town_parts = town_parts[town_parts["only_fips"].isna()
                        | (town_parts["only_fips"]
                           == town_parts["county_fips"])].copy()
assert not town_parts.duplicated(["census_town", "county_fips"]).any()
assert set(parts["town"]) == set(town_df["census_town"]), (
    set(parts["town"]) ^ set(town_df["census_town"])
)
assert len(town_parts) == len(parts)
town_parts = town_parts.merge(geo_df[["county_fips", "pop_census"]],
                              on="county_fips", how="left", validate="m:1")
town_parts["pop_wgt"] = town_parts["pop_town_part"] / town_parts["pop_census"]
town_parts["wgt_real"] = town_parts["pop_wgt"] * town_parts["real_estate"]
town_parts["wgt_tpp"] = town_parts["pop_wgt"] * town_parts["tpp"]
town_sum = town_parts.groupby("county_fips").agg(
    n_towns=("town", "size"), town_pop_share=("pop_wgt", "sum"),
    town_real_rate_wgt=("wgt_real", "sum"),
    town_tpp_rate_wgt=("wgt_tpp", "sum"),
)
cnty_df = cnty_df.merge(town_sum, on="county_fips", how="left",
                        validate="1:1")
cnty_df[["n_towns", "town_pop_share", "town_real_rate_wgt",
         "town_tpp_rate_wgt"]] = cnty_df[[
             "n_towns", "town_pop_share", "town_real_rate_wgt",
             "town_tpp_rate_wgt"]].fillna(0.0)
cnty_df["n_towns"] = cnty_df["n_towns"].astype(np.int64)
assert cnty_df["n_towns"].sum() == len(town_parts)
assert (cnty_df["town_pop_share"] < 1).all()

print("DETAILS FOR town_parts")
print(town_parts.describe())
print(cnty_df.nlargest(10, "town_pop_share")[
    ["county_name", "n_towns", "town_pop_share", "town_real_rate_wgt",
     "town_tpp_rate_wgt"]])

# %%
# Data center computer equipment TPP rates (per $100), TY 2025. Va. Code
# 58.1-3506(A)(43) makes "computer equipment and peripherals used in a data
# center" a separate class of TPP that a locality may tax at a different
# rate. Where a locality has set that rate, it is the rate servers actually
# pay, so it is used for the personal property class (it is a general
# statutory classification that applies to every data center in the
# locality, not a negotiated incentive). Virginia Tax publishes only each
# locality's general TPP rate and no statewide source lists the data center
# rate, so these come from locality sources and JLARC; each entry gives the
# source, accessed Dec. 1, 2026. src: "official" = locality or state
# document; "jlarc" = JLARC Report 598, "Data Centers in Virginia" (Dec.
# 2024), Figure 2-5, p. 18 (data/VA/Rpt598.pdf; 2024 computer equipment
# rates), assumed unchanged in 2025; "secondary" = news or trade press only.
# Localities not listed use their general TPP rate from Virginia Tax.
DC_TPP_RATES = {
    # Prince William County, "Tax Rates - 2025 Final" (data/VA/Tax Rates -
    # 2025 Final.pdf), https://www.pwcva.gov/assets/2025-06/Tax%20Rates%20-%202025%20Final.pdf:
    # "Computer Equipment and Peripheral used in a data center $4.15"
    # (general business equipment $3.70). TY 2026: $4.50.
    "Prince William": (4.15, "official"),
    # Loudoun County, "Business Tax Rates,"
    # https://www.loudoun.gov/1570/Business-Tax-Rates: "Computer Equipment
    # in a Data Center: $4.15" (the general rate).
    "Loudoun": (4.15, "official"),
    # Henrico County, "Business Personal Property Tax,"
    # https://henrico.gov/services/business-personal-property-tax/: "$2.60
    # per $100.00 of the assessed value of computers and peripherals used in
    # a data center" (1 MW or more); Henrico legal notice: calendar year
    # 2025 levy $2.60 (it was $0.40 for 2017-2024).
    "Henrico": (2.60, "official"),
    # Fauquier is left at Virginia Tax's $3.45 (also JLARC Fig. 2-5's 2024
    # computer equipment rate). Search-engine excerpts of Fauquier's FY 2026
    # budget list "Data Center Computer Equipment $4.15" for TY 2024 and
    # TY 2025, but the county site blocks automated access, so we could not
    # read the document, and it conflicts with both state sources.
    # Louisa County Board of Supervisors, FY 2027 public hearing notice
    # (Mar. 2026), "Current Tax Rates": "Business Personal Property - Data
    # Center Equipment ... $1.25" (business FF&E $1.90).
    "Louisa": (1.25, "official"),
    # Mecklenburg County Board of Supervisors minutes, May 12, 2025 (FY 2026
    # tax levy ordinance): "computer equipment and peripherals used in a
    # data center ... 58.1-3506(A)(43) ... $0.66",
    # https://www.mecklenburgva.com/AgendaCenter/ViewFile/Minutes/_05122025-186
    "Mecklenburg": (0.66, "official"),
    # Powhatan County, "Taxes," https://powhatanva.gov/325/Taxes: "Data
    # Center - $0.40" (Resolution R-2024-53 fixing the CY 2025 rate).
    "Powhatan": (0.40, "official"),
    # Stafford County Treasurer, "Tax Rates,"
    # https://staffordcountyva.gov/government/elected_and_appointed_officials/treasurer/tax_rates.php:
    # data center computer equipment (58.1-3506(A)(43)) $1.25; JLARC Fig.
    # 2-5 ("Fredericksburg region") $1.25 in 2024.
    "Stafford": (1.25, "official"),
    # Frederick County tax rate resolution (2024 assessment year),
    # https://fcva.us/home/showpublisheddocument/26696/638478424431230000:
    # "$1.25 Computer Equipment & Peripherals used in a Data Center".
    "Frederick": (1.25, "official"),
    # City of Manassas FY 2026 adopted budget, Executive Summary: "$3.60
    # Data Center Personal Property Tax Rate" (the general rate),
    # https://cms9files.revize.com/manassasva/Finance/Budget%20Division/2026/Adopted/Section%2001%20-%20Executive%20Summary%20Online.pdf
    "Manassas city": (3.60, "official"),
    # City of Virginia Beach Commissioner of the Revenue, "Tax Rates,"
    # https://cor.virginiabeach.gov/businesses/tax-rates-important-dates-deadlines:
    # "Computer Equipment and Peripherals Used in a Data Center ... $0.40".
    "Virginia Beach city": (0.40, "official"),
    # Wise County, "Data Centers," https://www.wisecounty.org/410/Data-Centers:
    # "regionally approved data center equipment tax rate of 0.24/$100"
    # (Lonesome Pine Regional Industrial Facilities Authority); JLARC Fig.
    # 2-5: Wise $0.24.
    "Wise": (0.24, "official"),
    # Hanover County Economic Development, "Cost of Doing Business,"
    # https://www.hanovervirginia.com/locate-your-business/cost-of-doing-business:
    # data center equipment $0.45 (class created 2023).
    "Hanover": (0.45, "official"),
    # JLARC Fig. 2-5 (2024): Chesterfield $0.24.
    "Chesterfield": (0.24, "jlarc"),
    # JLARC Fig. 2-5 (2024): "Fredericksburg region" $1.25 (city of
    # Fredericksburg, Caroline, King George, Spotsylvania, Stafford). King
    # George's own page gives only its $3.25 business rate and its Amazon
    # rate was set by agreement, so King George is left at $3.25.
    "Spotsylvania": (1.25, "jlarc"),
    "Fredericksburg city": (1.25, "jlarc"),
    "Caroline": (1.25, "jlarc"),
    # Secondary sources only:
    # Chesapeake: $0.48 for computer equipment and peripherals in a data
    # center (City Council, Feb. 2018; Coastal Virginia Magazine,
    # https://covabizmag.com/chesapeake-city-council-makes-strategic-move-to-attract-business-in-data-center-sector/).
    "Chesapeake city": (0.48, "secondary"),
    # Goochland: $0.40 data center BPP rate before the 2026 increase to
    # $0.44 (https://www.goochlandva.us/592/Tax-Rates shows $0.44).
    "Goochland": (0.40, "secondary"),
    # Prince Edward: $1.00 data center class from TY 2022 (DatacenterDynamics,
    # https://datacenterdynamics.com/en/news/virginias-prince-edward-county-establishes-new-data-center-tax).
    "Prince Edward": (1.00, "secondary"),
    # Lonesome Pine RIFA regional $0.24 rate (see Wise) for the other
    # members: Dickenson, Lee, Scott, and the city of Norton.
    "Dickenson": (0.24, "secondary"),
    "Lee": (0.24, "secondary"),
    "Scott": (0.24, "secondary"),
    "Norton city": (0.24, "secondary"),
}
assert set(DC_TPP_RATES) <= set(cnty_df["county_name"])
cnty_df["dc_tpp_rate_src"] = cnty_df["county_name"].map(
    {k: v[1] for k, v in DC_TPP_RATES.items()}).fillna("general")
cnty_df["cnty_tpp_rate"] = cnty_df["county_name"].map(
    {k: v[0] for k, v in DC_TPP_RATES.items()}).fillna(
        cnty_df["cnty_tpp_rate_general"])

# %%
# Assessment/sales ratio study (comparison column only)
asrs_df = pd.read_csv(
    os.path.join(data_dir, "2025 ASRS Report_tables_1_2_3.csv"),
    usecols=["locality", "loc_type", "median_ratio_all", "nominal_rate_2025",
             "eff_true_rate_2025"],
    dtype={"locality": str, "loc_type": str, "median_ratio_all": np.float64,
           "nominal_rate_2025": np.float64,
           "eff_true_rate_2025": np.float64},
)
asrs_df["county_name"] = np.where(
    asrs_df["loc_type"] == "city", asrs_df["locality"] + " city",
    asrs_df["locality"].replace({"King & Queen": "King and Queen"}),
)
cnty_df = cnty_df.merge(
    asrs_df[["county_name", "loc_type", "median_ratio_all"]],
    on=["county_name", "loc_type"], how="left", validate="1:1",
)
assert cnty_df["median_ratio_all"].notna().all()

# %%
# Combined class tax rates per dollar of assessed value (all inputs are per
# $100, so divide by 100), then the 20/80 rule with AR_real = AR_pers = 1.
cnty_df["tax_rate_real_per100"] = (
    cnty_df["cnty_real_rate"] + cnty_df["dist_real_rate"]
    + cnty_df["ci_transp_rate"] + cnty_df["town_real_rate_wgt"]
)
cnty_df["tax_rate_pers_per100"] = (
    cnty_df["cnty_tpp_rate"] + cnty_df["dist_tpp_rate"]
    + cnty_df["town_tpp_rate_wgt"]
)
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
# (1) general business TPP rate instead of the data center rate
cnty_df["avg_eff_rate_general_tpp"] = (
    REAL_SHARE * cnty_df["eff_rate_real"]
    + PERS_SHARE * (cnty_df["cnty_tpp_rate_general"]
                    + cnty_df["dist_tpp_rate"]
                    + cnty_df["town_tpp_rate_wgt"]) / 100
)
# (2) unincorporated area only (no town levies)
cnty_df["avg_eff_rate_uninc"] = (
    REAL_SHARE * (cnty_df["tax_rate_real_per100"]
                  - cnty_df["town_real_rate_wgt"]) / 100
    + PERS_SHARE * (cnty_df["tax_rate_pers_per100"]
                    - cnty_df["town_tpp_rate_wgt"]) / 100
)
# (3) real property assessed at the ASRS TY 2025 median assessment/sales
# ratio (all sales) instead of 100% of market value
cnty_df["avg_eff_rate_asrs_real"] = (
    REAL_SHARE * cnty_df["median_ratio_all"] * cnty_df["tax_rate_real_dec"]
    + PERS_SHARE * cnty_df["eff_rate_pers"]
)

# (4) sensitivity: business TPP assessed below economic market value.
# Localities' percent-of-cost schedules for data center computer equipment
# are steep (Loudoun TY 2025: 50, 40, 30, 20, 10% of cost in years 1-5,
# mean 30%; https://www.loudoun.gov/6301), while straight-line economic
# value over a 5-year refresh averages about 50% of cost (90, 70, 50, 30,
# 10% at each Jan. 1). So assessed / economic market value is about
# 0.30 / 0.50 = 0.6. Main rate keeps AR_pers = 1 (the schedule value is the
# legal fair market value, Va. Code 58.1-3503).
AR_PERS_SENS = 0.6
cnty_df["avg_eff_rate_ar_pers_0_6"] = (
    REAL_SHARE * cnty_df["tax_rate_real_dec"]
    + PERS_SHARE * AR_PERS_SENS * cnty_df["tax_rate_pers_dec"]
)

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.head(10))
print(cnty_df.describe())

# %%
# Attach Census populations (matched on county_fips), append the
# population-weighted Statewide row, and order the columns.
cnty_df = cnty_df.drop(columns=["loc_type", "pop_census"])
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df, inputs=[
    "cnty_real_rate", "dist_real_rate", "ci_transp_rate", "n_towns",
    "town_pop_share", "town_real_rate_wgt", "tax_rate_real_per100",
    "cnty_tpp_rate_general", "dc_tpp_rate_src", "cnty_tpp_rate",
    "dist_tpp_rate", "town_tpp_rate_wgt", "tax_rate_pers_per100",
    "median_ratio_all", "avg_eff_rate_general_tpp", "avg_eff_rate_uninc",
    "avg_eff_rate_asrs_real", "avg_eff_rate_ar_pers_0_6",
])

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
cn = cnty_df[cnty_df["county_name"] != "Statewide"]
assert (cn["assess_ratio_real"] == 1).all() and (
    cn["assess_ratio_pers"] == 1).all()
# Spot checks (per $100): Loudoun real 0.805 + 7 towns and part of Herndon; Fairfax County real
# 1.123 + 0.033 + 0.001 + C&I 0.125 + towns (Clifton, Herndon, Vienna).
lo = cn.set_index("county_name")
assert lo.loc["Loudoun", "n_towns"] == 8  # 7 towns + part of Herndon
assert np.isclose(lo.loc["Fairfax", "tax_rate_real_per100"]
                  - lo.loc["Fairfax", "town_real_rate_wgt"], 1.282)
assert lo.loc["Fairfax city", "n_towns"] == 0
print("Data center TPP rate sources:")
print(cn["dc_tpp_rate_src"].value_counts())
print(cn[["avg_eff_prop_tax_pct"]].describe())
print("Medians (%) of the main rate and the comparison rates:")
print((100 * cn[["avg_eff_prop_tax_rate", "avg_eff_rate_general_tpp",
                 "avg_eff_rate_uninc", "avg_eff_rate_asrs_real",
                 "avg_eff_rate_ar_pers_0_6"]].median()).round(3).to_string())
print("Statewide (pop-weighted, %):")
print((100 * cnty_df.iloc[-1][[
    "avg_eff_prop_tax_rate", "avg_eff_rate_general_tpp",
    "avg_eff_rate_uninc", "avg_eff_rate_asrs_real",
    "avg_eff_rate_ar_pers_0_6"]].astype(float)).round(3).to_string())

# %%
# Save this DataFrame as a csv file in the data/VA directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/VA/{OUT_FILE}")
# Then run the cross-state check from the repo root:
#   uv run python code/all/cross_state_stats.py --state VA

# %%
