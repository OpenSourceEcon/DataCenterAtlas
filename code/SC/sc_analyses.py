"""
Code for replicating analyses for South Carolina (SC) in DataCenterAtlas.org

Calculates average effective property tax rates by county for tax year 2025
(property taxes billed in fall 2025 and due Jan. 15, 2026) from:

1. South Carolina Association of Counties (SCAC), "2025 South Carolina
   Property Tax Rates by County" (revised Feb. 2026), compiled from the 46
   county auditors,
   https://www.sccounties.org/sites/default/files/uploads/publications/property-tax-rates-by-county-2025.pdf,
   accessed Dec. 1, 2026. The S.C. Revenue and Fiscal Affairs Office (RFA)
   links to this report as the source for detailed millage rates; no state
   agency publishes all-jurisdiction millage. Every millage line was
   extracted to data/SC/property-tax-rates-by-county-2025_millages.csv by
   code/SC/sc_extract_pdfs.py (pdftotext -layout plus a regex parser).
2. RFA, "Estimated Value of One Mill for Tax Year 2024" (school districts),
   from the S.C. Department of Revenue (DOR) Index of Taxpaying Ability 2026,
   https://rfa.sc.gov/sites/rfa/files/2026-10/2024%20School%20Value%20of%20One%20Mill.pdf,
   accessed Dec. 1, 2026, extracted to data/SC/2024 School Value of One
   Mill.csv. The assessed value excluding owner-occupied property (the school
   operating tax base) weights school districts within a county.
3. U.S. Census Bureau, "City and Town Population Totals: 2020-2025"
   (Vintage 2025), sub-est2025_45.csv,
   https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025_45.csv,
   accessed Dec. 1, 2026, saved unmodified. The July 1, 2025 population of
   each incorporated place's part in each county (SUMLEV 157) gives the
   share of the county inside each municipality and the unincorporated
   share.

Method: Tier D with weights, 20/80 rule case 2. See data/SC/README.md.
- tau_i (combined millage on commercial property in county i, dollars of
  tax per dollar of assessed value) =
    county base millage (countywide)
  + school millage (operating + debt + other school levies; commercial
    property pays school operating millage, which owner-occupied homes do
    not), weighted across the county's own school districts by assessed
    value excluding owner-occupied property
  + municipal millage, each municipality weighted by its share of the
    county's population
  + other (special tax district) millages, by coverage: countywide = 1,
    unincorporated = unincorporated population share, a municipality = its
    population share, a set of alternative fire districts = their simple
    average times the unincorporated share, small or unmapped partial areas
    (subdivisions, watersheds, water/sewer districts, TIFs) = 0.
- S.C. Code Sec. 12-43-220(e) and (f): commercial real property of
  merchants and related businesses (including NAICS sector 51, which
  contains data centers, NAICS 518210) is assessed at 6% and their business
  personal property at 10.5% of fair market value. So
    avg_eff_prop_tax_rate_i = 0.2 * 0.06 * tau_i + 0.8 * 0.105 * tau_i.
- Fee-in-lieu-of-tax (FILOT, S.C. Code Title 12 Ch. 44, Title 4 Ch. 12 and
  29) agreements, multi-county industrial parks, and local option sales tax
  property tax credits are NOT built into the rate.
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
data_dir = os.path.join(proj_dir, "data", "SC")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2025
STATE_FIPS = 45
N_COUNTIES = 46  # South Carolina has 46 counties
OUT_FILE = f"cnty_prop_tax_rates_sc_{DATA_YEAR}.csv"
# S.C. Code Sec. 12-43-220(e) (real property not otherwise classified,
# including commercial real property) and (f) (business personal property
# not otherwise classified); see the DOR "South Carolina Tax Incentives for
# Economic Development" (Sept. 2025), Chapter 4, pp. 2-5.
ASSESS_RATIO_REAL = 0.06
ASSESS_RATIO_PERS = 0.105
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# %%
# Read the extracted SCAC millage lines (dollars per dollar of assessed
# value, i.e., mills / 1000), the RFA school district assessed values, and
# the Census population of municipalities by county.
mill_df = pd.read_csv(
    os.path.join(data_dir, "property-tax-rates-by-county-2025_millages.csv"),
    header=0,
    usecols=["county", "section", "desc", "mills_per_dollar"],
    dtype={"county": str, "section": str, "desc": str,
           "mills_per_dollar": np.float64},
)
sd_df = pd.read_csv(
    os.path.join(data_dir, "2024 School Value of One Mill.csv"),
    header=0,
    usecols=["school_district", "av_excl_owner_occ", "tot_assess_val"],
    dtype={"school_district": str, "av_excl_owner_occ": np.float64,
           "tot_assess_val": np.float64},
)
sub_df = pd.read_csv(
    os.path.join(data_dir, "sub-est2025_45.csv"),
    header=0,
    usecols=["SUMLEV", "COUNTY", "PLACE", "NAME", f"POPESTIMATE{DATA_YEAR}"],
    dtype={"SUMLEV": str, "COUNTY": str, "PLACE": str, "NAME": str},
    encoding="latin-1",
).rename(columns={f"POPESTIMATE{DATA_YEAR}": "pop"})
assert mill_df["county"].nunique() == N_COUNTIES
assert len(sd_df) == 72 and sd_df["school_district"].is_unique

print("DETAILS FOR mill_df")
print(mill_df.dtypes)
print(mill_df["section"].value_counts())
print(mill_df.describe())

# %%
# County populations and municipal (incorporated place) population shares.
cnty_pop = sub_df[sub_df["SUMLEV"] == "050"].copy()
cnty_pop["county"] = cnty_pop["NAME"].str.replace(" County", "", regex=False)
assert len(cnty_pop) == N_COUNTIES
assert set(cnty_pop["county"]) == set(mill_df["county"])
# SUMLEV 157 rows are the county parts of incorporated places, plus one
# "Balance of <County> County" row (PLACE 99990): the unincorporated area.
balance = sub_df[(sub_df["SUMLEV"] == "157") & (sub_df["PLACE"] == "99990")]
balance = balance.set_index("COUNTY")["pop"]
places = sub_df[(sub_df["SUMLEV"] == "157")
                & (sub_df["PLACE"] != "99990")].merge(
    cnty_pop[["COUNTY", "county", "pop"]].rename(columns={"pop": "cnty_pop"}),
    on="COUNTY", how="left", validate="m:1",
)
assert places["county"].notna().all()
# Names are "<Name> city/town", with " (pt.)" for multi-county places.
places["muni"] = places["NAME"].str.replace(r" (city|town)( \(pt\.\))?$", "",
                                            regex=True)
places["share"] = places["pop"] / places["cnty_pop"]
assert not places.duplicated(["county", "muni"]).any()
uninc_share = 1 - places.groupby("county")["share"].sum()
uninc_share = uninc_share.reindex(cnty_pop["county"]).fillna(1.0)
assert ((uninc_share > 0) & (uninc_share <= 1)).all()
# Check against the Census "Balance of" rows
bal_share = (balance / cnty_pop.set_index("COUNTY")["pop"]).rename(
    index=cnty_pop.set_index("COUNTY")["county"])
assert np.allclose(uninc_share, bal_share.reindex(uninc_share.index))
share = places.set_index(["county", "muni"])["share"]


def muni_share(county, names):
    """Sum of the population shares of the named municipalities in county."""
    return sum(share.get((county, n), 0.0) for n in names)


# %%
# Reassign lines that the PDF prints under the wrong section header.
# School-section lines that are fire, light, recycling, or public safety
# special tax districts (they have no school district name):
SCHOOL_SECTION_OTHER = {
    ("Chesterfield", "Alligator Fire"), ("Chesterfield", "Cash"),
    ("Chesterfield", "Cheraw - 02"), ("Chesterfield", "Harris Creek"),
    ("Georgetown", "Fire District #1 (County)"),
    ("Georgetown", "Fire District #2 (Midway)"),
    ("Georgetown", "Fire District #3 (MI/GC)"),
    ("Georgetown", "Recycling/Green boxes"),
    ("Greenville", "Community Light Districts"),
    ("McCormick", "Savannah Lakes Village"),
}
mill_df["name"] = mill_df["desc"].str.split(" | ", regex=False).str[0]
is_other = [
    (c, n) in SCHOOL_SECTION_OTHER
    for c, n in zip(mill_df["county"], mill_df["name"])
]
assert sum(is_other) == len(SCHOOL_SECTION_OTHER)
mill_df.loc[is_other, "section"] = "other"
# Richland's "Lexington 5 | School Bonds" line is printed under Municipal
# Millages; it is Lexington-Richland School District 5's debt levy.
fix = (mill_df["county"] == "Richland") & (
    mill_df["desc"] == "Lexington 5 | School Bonds")
assert fix.sum() == 1
mill_df.loc[fix, "section"] = "school"

# %%
# County base millage: the sum of the components. Each sum matches the
# printed "<County> County Total" to within 0.05 mills (Aiken's components
# add to 70.39 mills vs. a printed 70.34; Laurens's differ by 0.04 mills).
base = mill_df[mill_df["section"] == "county"].groupby("county")[
    "mills_per_dollar"].sum()
tot = mill_df[mill_df["section"] == "county_total"].set_index("county")[
    "mills_per_dollar"]
assert np.allclose(base.reindex(tot.index), tot, rtol=0, atol=6e-5)

# %%
# School millage. Map each SCAC school district to the RFA district(s) whose
# tax year 2024 assessed value excluding owner-occupied property weights it.
# Districts based in another county (e.g., Greenwood 51 in Abbeville County)
# get no weight: we can't split their value by county, and the part outside
# the home county is small in every case. SCAC lists some consolidated
# districts under their former numbers (Bamberg 1 and 2, Barnwell 19/29/45,
# Florence 4 = part of Florence 1, Orangeburg 3/4/5); each such group has
# identical millage, asserted below, so it is collapsed to one district.
SD_MAP = {
    ("Abbeville", "Abbeville"): ["Abbeville"],
    ("Aiken", "Aiken"): ["Aiken"],
    ("Allendale", "Allendale"): ["Allendale"],
    ("Bamberg", "Bamberg 1"): ["Bamberg"],
    ("Bamberg", "Bamberg 2"): ["Bamberg"],
    ("Barnwell", "Barnwell 45"): ["Barnwell"],
    ("Barnwell", "Blackville 19"): ["Barnwell"],
    ("Barnwell", "Williston 29"): ["Barnwell"],
    ("Beaufort", "Beaufort"): ["Beaufort"],
    ("Berkeley", "Berkeley"): ["Berkeley"],
    ("Calhoun", "Calhoun"): ["Calhoun"],
    ("Charleston", "Charleston"): ["Charleston"],
    ("Cherokee", "Cherokee School District"): ["Cherokee"],
    ("Chester", "Chester"): ["Chester"],
    ("Chesterfield", "Chesterfield"): ["Chesterfield"],
    ("Clarendon", "Clarendon 00"): ["Clarendon"],
    ("Colleton", "Colleton"): ["Colleton"],
    ("Darlington", "Darlington"): ["Darlington"],
    ("Dillon", "Dillon School District"): ["Dillon 3", "Dillon 4"],
    ("Dorchester", "Dorchester 2"): ["Dorchester 2"],
    ("Dorchester", "Dorchester 4"): ["Dorchester 4"],
    ("Edgefield", "Edgefield"): ["Edgefield"],
    ("Fairfield", "Fairfield"): ["Fairfield"],
    ("Florence", "Florence 1"): ["Florence 1"],
    ("Florence", "Florence 2"): ["Florence 2"],
    ("Florence", "Florence 3"): ["Florence 3"],
    ("Florence", "Florence 4"): ["Florence 1"],
    ("Florence", "Florence 5"): ["Florence 5"],
    ("Georgetown", "Georgetown"): ["Georgetown"],
    ("Greenville", "Greenville"): ["Greenville"],
    ("Greenwood", "Greenwood 50"): ["Greenwood 50"],
    ("Greenwood", "Greenwood 51"): ["Greenwood 51"],
    ("Greenwood", "Greenwood 52"): ["Greenwood 52"],
    ("Hampton", "Hampton County District"): ["Hampton"],
    ("Horry", "Horry"): ["Horry"],
    ("Jasper", "Jasper"): ["Jasper"],
    ("Kershaw", "Kershaw"): ["Kershaw"],
    ("Lancaster", "Lancaster"): ["Lancaster"],
    ("Laurens", "Laurens 55"): ["Laurens 55"],
    ("Laurens", "Laurens 56"): ["Laurens 56"],
    ("Lee", "Lee"): ["Lee"],
    ("Lexington", "Lexington 1"): ["Lexington 1"],
    ("Lexington", "Lexington 2"): ["Lexington 2"],
    ("Lexington", "Lexington 3"): ["Lexington 3"],
    ("Lexington", "Lexington 4"): ["Lexington 4"],
    ("Lexington", "Lexington 5"): ["Lexington 5"],
    ("Marion", "Marion"): ["Marion"],
    ("Marlboro", "Marlboro"): ["Marlboro"],
    ("McCormick", "McCormick"): ["McCormick"],
    ("Newberry", "Newberry"): ["Newberry"],
    ("Oconee", "Oconee"): ["Oconee"],
    ("Orangeburg", "Orangeburg 3"): ["Orangeburg"],
    ("Orangeburg", "Orangeburg 4"): ["Orangeburg"],
    ("Orangeburg", "Orangeburg 5"): ["Orangeburg"],
    ("Pickens", "Pickens"): ["Pickens"],
    ("Richland", "Richland 1"): ["Richland 1"],
    ("Richland", "Richland 2"): ["Richland 2"],
    ("Saluda", "Saluda 77"): ["Saluda"],
    ("Spartanburg", "Spartanburg 1"): ["Spartanburg 1"],
    ("Spartanburg", "Spartanburg 2"): ["Spartanburg 2"],
    ("Spartanburg", "Spartanburg 3"): ["Spartanburg 3"],
    ("Spartanburg", "Spartanburg 4"): ["Spartanburg 4"],
    ("Spartanburg", "Spartanburg 5"): ["Spartanburg 5"],
    ("Spartanburg", "Spartanburg 6"): ["Spartanburg 6"],
    ("Spartanburg", "Spartanburg 7"): ["Spartanburg 7"],
    ("Sumter", "Sumter"): ["Sumter"],
    ("Union", "Union"): ["Union"],
    ("Williamsburg", "Williamsburg"): ["Williamsburg"],
    ("York", "York 1"): ["York 1"],
    ("York", "Clover 2"): ["York 2"],
    ("York", "Rock Hill 3"): ["York 3"],
    ("York", "Fort Mill 4"): ["York 4"],
}
# School districts listed in a county other than their home county
SD_OUT_OF_COUNTY = {
    ("Abbeville", "Greenwood 51"), ("Anderson", "Pickens"),
    ("Cherokee", "Spartanburg District 2"), ("Greenville", "Anderson 2"),
    ("Greenville", "Spartanburg 1"), ("Laurens", "Greenville 52"),
    ("Laurens", "Ware Shoals 51"), ("Richland", "Lexington 5"),
    ("Saluda", "Aiken 2"), ("Saluda", "Lexington 55"),
    ("Spartanburg", "Greenville"),
}
for k in range(1, 6):
    SD_MAP[("Anderson", f"Anderson {k}")] = [f"Anderson {k}"]

sch = mill_df[mill_df["section"] == "school"].copy()
# Marion's lines have one field: "Marion County School District <purpose>"
sch.loc[sch["county"] == "Marion", "name"] = "Marion"
sch_tot = sch.groupby(["county", "name"], as_index=False)[
    "mills_per_dollar"].sum().rename(columns={"mills_per_dollar": "sd_mills"})
keys = set(zip(sch_tot["county"], sch_tot["name"]))
assert keys == set(SD_MAP) | SD_OUT_OF_COUNTY, (
    keys ^ (set(SD_MAP) | SD_OUT_OF_COUNTY))
sch_tot = sch_tot[[k in SD_MAP for k in zip(sch_tot["county"],
                                            sch_tot["name"])]].copy()
sch_tot["rfa_sd"] = [
    "+".join(SD_MAP[k]) for k in zip(sch_tot["county"], sch_tot["name"])
]
# Collapse SCAC sub-districts of one RFA district (identical millage)
chk = sch_tot.groupby(["county", "rfa_sd"])["sd_mills"].agg(["min", "max"])
assert np.allclose(chk["min"], chk["max"]), chk[chk["min"] != chk["max"]]
sch_tot = sch_tot.groupby(["county", "rfa_sd"], as_index=False)[
    "sd_mills"].first()
av = sd_df.set_index("school_district")["av_excl_owner_occ"]
sch_tot["sd_av_excl_oo"] = [
    sum(av[s] for s in k.split("+")) for k in sch_tot["rfa_sd"]
]
assert not sch_tot["rfa_sd"].str.split("+").explode().duplicated().any()
assert sch_tot["county"].nunique() == N_COUNTIES
sch_tot["w"] = sch_tot["sd_av_excl_oo"] / sch_tot.groupby("county")[
    "sd_av_excl_oo"].transform("sum")
school = (sch_tot["w"] * sch_tot["sd_mills"]).groupby(
    sch_tot["county"]).sum()
sd_share = sch_tot.set_index("rfa_sd")["w"]  # used for "District Five" rows
print("School districts used (weights within county):")
print(sch_tot.to_string())

# %%
# Municipal millage, weighted by each municipality's population share of the
# county. Combine split lines (operations + debt, bond, fire bond) by town.
mun = mill_df[mill_df["section"] == "muni"].copy()
mun["muni"] = (
    mun["name"].str.replace(r" \((Debt|Operations|NF)\)$", "", regex=True)
    .str.replace(r" (Fire )?Bond$", "", regex=True)
    .replace({"Hilton Head": "Hilton Head Island",
              "Sullivans Island": "Sullivan's Island"})
)
mun = mun.groupby(["county", "muni"], as_index=False)[
    "mills_per_dollar"].sum()
mun["share"] = [share.get(k, np.nan) for k in zip(mun["county"],
                                                     mun["muni"])]
# SCAC lists a few towns under a county they barely or don't enter (Census
# has no population part there); they get zero weight.
no_part = mun[mun["share"].isna()]
print("Municipal lines with no Census population in that county:")
print(no_part.to_string())
assert set(zip(no_part["county"], no_part["muni"])) == {
    ("Abbeville", "Ware Shoals"), ("Hampton", "Fairfax"),
}, no_part
mun["share"] = mun["share"].fillna(0.0)
muni = (mun["share"] * mun["mills_per_dollar"]).groupby(mun["county"]).sum()
muni_pop_share_taxed = mun.groupby("county")["share"].sum()
# Incorporated places SCAC lists no millage for (e.g., Kiawah Island,
# Seabrook Island, Pawleys Island levy no property tax) count as 0 mills.
unlisted = places.merge(mun[["county", "muni"]], on=["county", "muni"],
                        how="left", indicator=True)
unlisted = unlisted[unlisted["_merge"] == "left_only"]
print("Incorporated places with no SCAC municipal millage (0 mills):")
print(unlisted[["county", "muni", "pop", "share"]].to_string())

# %%
# Other (special tax district) millages. Each line's coverage, keyed by
# county and a regex on the line's description:
#   all              countywide
#   uninc            unincorporated areas (unincorporated population share)
#   muni:A;B         the named municipalities (their population shares)
#   uninc+muni:A;B   unincorporated areas plus the named municipalities
#   all-muni:A;B     the county less the named municipalities
#   sd:X / all-sd:X  school district X / the county less school district X
#                    (school district assessed value share)
#   fire:K           fire district K: the county's fire districts are
#                    alternatives, so their simple average (operations +
#                    debt of each) applies to the unincorporated share
#   part             a subdivision, watershed, water/sewer, recreation,
#                    lighting, or TIF district covering a small or unmapped
#                    part of the county: weight 0 (see README)
OTHER_SPEC = {
    "Aiken": [(r"College Acres", "part")],
    "Anderson": [
        (r"County Fire", "uninc+muni:Starr;Iva;West Pelzer;Clemson;"
                         "Pendleton"),
        (r"Anderson County Sewer|Big Creek|Broadmouth|Brushy Creek|Cobbs Glen"
         r"|Homeland Park|Piedmont Public|Sedgewood|Three & Twenty"
         r"|Village Hills", "part"),
    ],
    "Bamberg": [(r"Rural Fire", "uninc")],
    "Barnwell": [(r"Public Safety|Rural Fire", "uninc")],
    "Beaufort": [
        (r"Bluffton Fire", "fire:Bluffton"), (r"Burton Fire", "fire:Burton"),
        (r"Daufuskie Fire", "fire:Daufuskie"), (r"LI/SH Fire", "fire:LISH"),
        (r"Sheldon Fire", "fire:Sheldon"),
        (r"Broad Creek|Fripp Island|Hilton Head PSD", "part"),
    ],
    "Berkeley": [
        (r"Goose Creek Park", "muni:Goose Creek"),
        (r"Devon Forest|Sangaree", "part"),
    ],
    "Charleston": [
        (r"Awendaw", "fire:Awendaw-McClellanville"),
        (r"East Cooper Fire", "fire:East Cooper"),
        (r"N\. Charleston Fire", "fire:North Charleston"),
        (r"St\. Johns Fire", "fire:St. Johns"),
        (r"St\. Paul'?s Fire", "fire:St. Pauls"),
        (r"W St\. Andrews Fire", "fire:West St. Andrews"),
        (r"Cooper River PPC|James Island PSD|N\. Charleston PSD"
         r"|St\. Andrews P[PS][CD]", "part"),
    ],
    "Cherokee": [(r"(.+?) Fire Dis", "fire:{0}")],
    "Chester": [(r"(.+?) Fire District", "fire:{0}")],
    "Chesterfield": [(r"(Alligator|Cash|Cheraw - 02|Harris Creek)",
                      "fire:{0}")],
    "Clarendon": [
        (r"Emergency Services|Library Special", "all"),
        (r"Rural Fire", "uninc+muni:Turbeville;Paxville;Summerton"),
    ],
    "Colleton": [(r"County Fire", "uninc")],
    "Darlington": [
        (r"Countywide Fire Debt", "all"),
        (r"Countywide Fire \|", "fire:Countywide"),
        (r"(Darlington|Hartsville|Palmetto) Fire", "fire:{0}"),
        (r"Hartsville Community Center", "muni:Hartsville"),
    ],
    "Dorchester": [(r"Fire Operating", "uninc")],
    "Edgefield": [(r"County Fire", "uninc")],
    "Florence": [
        (r"Fire Districts", "uninc"),
        (r"Lynches Lake|Salem Pole Cat", "part"),
    ],
    "Georgetown": [
        (r"Fire District #(\d)", "fire:{0}"),
        (r"Recycling", "all"),
    ],
    "Greenville": [
        (r"Fire Districts|Sanitation", "uninc"),
        (r"Community Light|Greenville Memorial|Marietta|Piedmont Sewer",
         "part"),
    ],
    "Greenwood": [(r"Metro Sewer", "part")],
    "Hampton": [(r"Fire Capital|Rural Fire", "uninc")],
    "Horry": [
        (r"Replacement|Fire District \||Solid Waste Program", "uninc"),
        (r".*Watershed|Eagle Trace|Legends Drive|Mt\. Gilead"
         r"|Murrells Inlet Fire|Myrtle Beach MID", "part"),
    ],
    "Jasper": [(r"Cherry Point", "part")],
    "Kershaw": [(r"County Fire", "uninc")],
    "Lancaster": [(r"Reid Point", "part")],
    "Laurens": [
        (r"County Fire", "uninc"),
        (r"Education Colleges", "all"),
        (r"Water & Sewer Bond", "uninc+muni:Cross Hill"),
    ],
    "Lexington": [
        (r"ICRC", "sd:Lexington 5"),
        (r"LCRAC", "all-sd:Lexington 5"),
        (r"Rural Fire", "all-muni:Cayce;West Columbia"),
        (r"Hollow Creek|Irmo Fire", "part"),
    ],
    "Marlboro": [(r"Rural Fire", "all-muni:Bennettsville;Clio")],
    "McCormick": [(r"Savannah Lakes", "part")],
    "Oconee": [
        (r"Municipal Fire", "uninc"),
        (r"Keowee", "part"),
    ],
    "Orangeburg": [
        (r"Santee Fire", "muni:Santee"),
        (r".*Lights|Empire Estates|Fox Run|Health Drainage|Northwood"
         r"|Whitaker", "part"),
    ],
    "Pickens": [
        (r"County Fire", "uninc+muni:Liberty;Six Mile"),
        (r"County Sewer", "uninc"),
        (r"Georges Creek|Oolenoy|Sedgewood", "part"),
    ],
    "Richland": [
        (r"Recreation", "all-muni:Columbia"),
        (r"Stormwater", "uninc"),
        (r"East Richland PSD|Windsor Lake", "part"),
    ],
    "Spartanburg": [(r".*", "part")],
    "Sumter": [(r"Fire Districts", "uninc")],
    "Union": [(r"Fire Districts", "uninc")],
    "Williamsburg": [(r"Fire Districts", "uninc")],
    "York": [
        (r"Fire Districts|Rural Fire|Solid Waste", "uninc"),
        (r"Rockhill Landscape", "muni:Rock Hill"),
        (r"Fishing Creek|Lake Wylie|Recreation", "part"),
    ],
}

oth = mill_df[mill_df["section"] == "other"].copy().reset_index(drop=True)
specs = []
for r in oth.itertuples():
    hits = [(m, s) for rx, s in OTHER_SPEC.get(r.county, [])
            if (m := re.match(rx, r.desc))]
    assert len(hits) == 1, (r.county, r.desc, len(hits))
    m, s = hits[0]
    specs.append(s.format(*m.groups()))
oth["spec"] = specs
assert set(oth["county"]) == set(OTHER_SPEC)


def weight(county, spec):
    kind, _, arg = spec.partition(":")
    names = arg.split(";") if arg else []
    u = uninc_share[county]
    if kind == "all":
        return 1.0
    if kind == "uninc":
        return u
    if kind == "muni":
        return muni_share(county, names)
    if kind == "uninc+muni":
        return u + muni_share(county, names)
    if kind == "all-muni":
        return 1.0 - muni_share(county, names)
    if kind == "sd":
        return sd_share[arg]
    if kind == "all-sd":
        return 1.0 - sd_share[arg]
    if kind == "part":
        return 0.0
    raise ValueError(spec)


nonfire = oth[~oth["spec"].str.startswith("fire:")].copy()
nonfire["w"] = [weight(c, s) for c, s in zip(nonfire["county"],
                                             nonfire["spec"])]
assert ((nonfire["w"] >= 0) & (nonfire["w"] <= 1)).all()
other = (nonfire["w"] * nonfire["mills_per_dollar"]).groupby(
    nonfire["county"]).sum()
# Fire district groups: sum operations + debt by district, average across
# the county's districts, apply to the unincorporated share.
fire = oth[oth["spec"].str.startswith("fire:")]
fire_dist = fire.groupby(["county", "spec"])["mills_per_dollar"].sum()
fire_avg = fire_dist.groupby("county").mean()
print("Fire district groups (mills per dollar by district):")
print(fire_dist.to_string())
other = other.add(fire_avg * uninc_share.reindex(fire_avg.index),
                  fill_value=0.0)
excluded = nonfire[nonfire["spec"] == "part"]
print("Partial-area special district lines left out (weight 0):")
print(excluded[["county", "desc", "mills_per_dollar"]].to_string())
# Unincorporated-area millage for a comparison column: the other millages
# that apply in unincorporated areas (all, uninc, uninc+muni, all-muni,
# all-sd at full weight, plus the fire average).
uninc_kinds = ("all", "uninc", "uninc+muni", "all-muni", "all-sd")
other_uninc = nonfire[nonfire["spec"].str.split(":").str[0].isin(
    uninc_kinds)].groupby("county")["mills_per_dollar"].sum()
other_uninc = other_uninc.add(fire_avg, fill_value=0.0)

# %%
# Assemble the county DataFrame. All millages are in dollars per dollar of
# assessed value (mills / 1000).
cnty_df = pd.DataFrame({"county_name": sorted(cnty_pop["county"])})
c = cnty_df["county_name"]
cnty_df["uninc_pop_share"] = c.map(uninc_share)
cnty_df["county_base_rate"] = c.map(base)
cnty_df["school_rate"] = c.map(school)
cnty_df["muni_rate_wtd"] = c.map(muni).fillna(0.0)
cnty_df["other_rate_wtd"] = c.map(other).fillna(0.0)
cnty_df["tot_rate"] = cnty_df[[
    "county_base_rate", "school_rate", "muni_rate_wtd", "other_rate_wtd"
]].sum(axis=1)
cnty_df["tot_rate_mills"] = cnty_df["tot_rate"] * 1000
# Comparison: combined rate in the unincorporated area, where many large
# industrial sites are (no municipal millage, full special district fire).
cnty_df["uninc_area_rate"] = (
    cnty_df["county_base_rate"] + cnty_df["school_rate"]
    + c.map(other_uninc).fillna(0.0)
)
assert not cnty_df.isna().any().any()
assert (cnty_df["tot_rate"] > 0.15).all() and (cnty_df["tot_rate"] < 0.7).all()

# 20/80 rule, case 2: the same combined millage on both classes, but real
# property is assessed at 6% and business personal property at 10.5%.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=ASSESS_RATIO_REAL,
    tax_rate_real="tot_rate",
    assess_ratio_pers=ASSESS_RATIO_PERS,
    tax_rate_pers="tot_rate",
)

# Comparison only (NOT the main rate): a typical negotiated fee-in-lieu-of-
# tax (FILOT) agreement under S.C. Code Sec. 12-44-50 assesses both real and
# personal property at 6% (4% for very large "enhanced investments") at a
# millage fixed for the life of the agreement. FILOTs need county council
# approval, so they stay out of avg_eff_prop_tax_rate.
cnty_df["filot_6pct_eff_rate"] = 0.06 * cnty_df["tot_rate"]

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.head(10))
print(cnty_df.tail(10))
print(cnty_df.describe())

# %%
# Attach Census county populations, append the population-weighted
# "Statewide" row, and put the columns in the standard order.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df, inputs=[
    "uninc_pop_share", "county_base_rate", "school_rate", "muni_rate_wtd",
    "other_rate_wtd", "tot_rate", "tot_rate_mills", "uninc_area_rate",
    "filot_6pct_eff_rate",
])

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
cn = cnty_df[cnty_df["county_name"] != "Statewide"]
print("County median rate (%):", round(cn["avg_eff_prop_tax_pct"].median(), 4))
print("County median combined millage:", round(cn["tot_rate_mills"].median(),
                                                1))
print("Statewide pop-weighted combined millage:",
      round(cnty_df["tot_rate_mills"].iloc[-1], 1))
print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.describe())

# %%
# Save this DataFrame as a csv file in the data/SC directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/SC/{OUT_FILE}")
# Then run the cross-state check from the repo root:
#   uv run python code/all/cross_state_stats.py --state SC
