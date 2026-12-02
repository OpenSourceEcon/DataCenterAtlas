"""
Code for replicating analyses for Missouri (MO) in DataCenterAtlas.org

Calculates average effective property tax rates by county for tax year 2025
from Missouri State Auditor, "2025 Property Tax Rates," Report No. 2026-006
(January 2026), https://auditor.mo.gov/AuditReport/ViewReport?report=2026006,
accessed Dec. 2, 2026 (Appendixes VII and VIII extracted to CSV by
code/MO/mo_extract_pdfs.py), plus the county merchants' and manufacturers'
replacement surtax on commercial real property (Mo. Const. art. X, sec. 6(a);
RSMo 139.600),
and the 3-cent state levy for the Blind Pension Fund (Mo. Const. art. III,
sec. 38(b)).

Method: Tier B (levies / value, by layer). For each county i and property
class (commercial real, personal), the tax rate per $100 of assessed value is

    tau_i = state 0.03
            + county government levies (countywide)
            + school districts: assessed-value-weighted mean total levy
              (operating + debt) over the districts whose primary county is i
            + every other authority (cities, villages, fire, ambulance,
              library, health, road, nursing home, junior college, sewer,
              etc.): levied rate x coverage share,
              coverage = min(1, authority AV in county i / county AV)
            [+ commercial surtax, real property only]

Authorities in St. Louis County (Appendix VIII) set separate rates by
subclass: we use the commercial real estate rate for real property and the
personal property rate for personal property. Every other levy applies one
rate to all property. Multi-county cities are split across counties with
Census place-part populations (sub-est2025_29.csv); the largest multi-county
special districts are spread over the counties they serve (MULTI_COUNTY
below). The class effective rates are

    eff_rate_real = 0.32   x (tau_real + surtax) / 100   (RSMo 137.115)
    eff_rate_pers = 1/3    x tau_pers / 100              (RSMo 137.115)

combined 20/80 with add_20_80_rates() (case 2). See data/MO/README.md.

The surtax rates are hard-coded from Show-Me Institute, "Missouri Commercial
Surcharge Tax Rate by County" (map, Aug. 2022; saved unmodified as
data/MO/Missouri-Commercial-Surcharge-Tax-Rate-by-County-2-scaled-1.jpg),
updated for Clay County's Nov. 2022 vote (1.59 -> 1.44, effective July 1,
2023). No state agency publishes a table of the 115 surtax rates.
"""
# %%
# Import packages
import os
import re
import sys
import unicodedata
from pathlib import Path
import numpy as np
import pandas as pd

# %%
# Set up some directory paths
proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "MO")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2025
STATE_FIPS = 29
N_COUNTIES = 115  # 114 counties plus St. Louis city
OUT_FILE = f"cnty_prop_tax_rates_mo_{DATA_YEAR}.csv"
STATE_LEVY = 0.03  # $ per $100 AV, Blind Pension Fund (art. III, sec. 38(b))
AR_REAL = 0.32  # commercial real property, subclass 3 (RSMo 137.115)
AR_PERS = 1 / 3  # tangible personal property (RSMo 137.115)
SRC7 = "2025_Property_Tax_Rates_App_VII.csv"
SRC8 = "2025_Property_Tax_Rates_App_VIII.csv"
SUBCNTY = "sub-est2025_29.csv"

# Merchants' and manufacturers' replacement surtax, $ per $100 of commercial
# real property assessed value. Source: Show-Me Institute, "Map of Commercial
# Property Tax Surcharges in Missouri," Aug. 22, 2022,
# https://showmeinstitute.org/article/taxes/map-of-commercial-property-tax-surcharges-in-missouri/
# (map image https://showmeinstitute.org/wp-content/uploads/2025/09/Missouri-Commercial-Surcharge-Tax-Rate-by-County-2-scaled-1.jpg),
# accessed Dec. 2, 2026. Clay County: voters cut 1.59 to 1.44 in Nov. 2022,
# effective July 1, 2023 (Heartlander News, "One Missouri county passes 10%
# business tax cut, another defeats 51% reduction," Nov. 2022,
# https://heartlandernews.com/?p=4416, accessed Dec. 2, 2026).
SURTAX = {
    "Adair": 0.45, "Andrew": 0.18, "Atchison": 0.52, "Audrain": 0.60,
    "Barry": 0.33, "Barton": 0.33, "Bates": 0.20, "Benton": 0.35,
    "Bollinger": 0.13, "Boone": 0.61, "Buchanan": 0.93, "Butler": 0.22,
    "Caldwell": 0.13, "Callaway": 0.11, "Camden": 0.03,
    "Cape Girardeau": 0.37, "Carroll": 0.44, "Carter": 0.15, "Cass": 0.54,
    "Cedar": 0.63, "Chariton": 0.23, "Christian": 0.34, "Clark": 0.51,
    "Clay": 1.44, "Clinton": 0.41, "Cole": 0.58, "Cooper": 0.66,
    "Crawford": 0.36, "Dade": 0.31, "Dallas": 0.31, "Daviess": 0.51,
    "DeKalb": 0.72, "Dent": 1.21, "Douglas": 0.71, "Dunklin": 0.44,
    "Franklin": 0.48, "Gasconade": 0.31, "Gentry": 0.40, "Greene": 1.04,
    "Grundy": 0.49, "Harrison": 0.93, "Henry": 0.35, "Hickory": 0.32,
    "Holt": 0.78, "Howard": 1.38, "Howell": 0.78, "Iron": 0.28,
    "Jackson": 1.44, "Jasper": 1.02, "Jefferson": 0.24, "Johnson": 0.27,
    "Knox": 0.25, "Laclede": 1.03, "Lafayette": 0.42, "Lawrence": 0.50,
    "Lewis": 0.40, "Lincoln": 0.14, "Linn": 1.19, "Livingston": 0.64,
    "McDonald": 1.00, "Macon": 0.48, "Madison": 0.25, "Maries": 1.31,
    "Marion": 0.32, "Mercer": 1.29, "Miller": 0.14, "Mississippi": 0.25,
    "Moniteau": 0.65, "Monroe": 0.52, "Montgomery": 0.34, "Morgan": 0.15,
    "New Madrid": 0.23, "Newton": 0.40, "Nodaway": 1.14, "Oregon": 0.60,
    "Osage": 0.34, "Ozark": 0.43, "Pemiscot": 0.26, "Perry": 1.06,
    "Pettis": 0.93, "Phelps": 0.38, "Pike": 0.32, "Platte": 0.36,
    "Polk": 0.37, "Pulaski": 0.49, "Putnam": 1.13, "Ralls": 0.57,
    "Randolph": 0.13, "Ray": 0.29, "Reynolds": 0.01, "Ripley": 0.41,
    "St. Charles": 0.53, "St. Clair": 0.14, "Ste. Genevieve": 0.21,
    "St. Francois": 0.20, "St. Louis": 1.70, "St. Louis City": 1.64,
    "Saline": 0.40, "Schuyler": 0.27, "Scotland": 0.91, "Scott": 0.35,
    "Shannon": 0.41, "Shelby": 0.70, "Stoddard": 0.12, "Stone": 0.44,
    "Sullivan": 0.68, "Taney": 0.15, "Texas": 0.68, "Vernon": 0.71,
    "Warren": 0.70, "Washington": 0.34, "Wayne": 0.20, "Webster": 0.37,
    "Worth": 0.63, "Wright": 0.68,
}

# Large multi-county special districts that the Auditor lists only under
# their primary county, with the counties they serve (from each district's
# own description of its service area). Each is spread over these counties
# with a common coverage share min(1, district AV / sum of county AVs).
# Smaller multi-county districts stay in their primary county only.
MULTI_COUNTY = {
    "St. Louis Community College": ["St. Louis City", "St. Louis"],
    "Metro Zoological Park & Museum District": ["St. Louis City",
                                                "St. Louis"],
    "Metropolitan SwrD St. Louis": ["St. Louis City", "St. Louis"],
    "Metropolitan Community College": ["Jackson", "Clay", "Platte", "Cass"],
    "Mid Continent Library District": ["Jackson", "Clay", "Platte"],
    "Ozarks Technical Community College": ["Greene", "Christian"],
    "Scenic Regional Library District": ["Franklin", "Gasconade", "Warren"],
    "Trails Consolidated PLD": ["Johnson", "Lafayette"],
    "Barry-Lawrence County PLD": ["Barry", "Lawrence"],
    "Boonslick Regional Library District": ["Pettis", "Cooper", "Benton"],
    "Atchison-Holt Ambulance District": ["Atchison", "Holt"],
}
# St. Louis County's Special School District overlays every component
# district in the county, so it is a separate countywide layer, not one of
# the districts averaged in the school layer.
OVERLAY_SCHOOL = ["St Louis County Special School District"]

# %%
# Read the extracted Auditor listings. Appendix VII: one rate on all
# property. Appendix VIII: separate rates by subclass (St. Louis County
# authorities and the City of Gladstone).
app7 = pd.read_csv(
    os.path.join(data_dir, SRC7),
    dtype={"county": str, "subdivision": str, "purpose": str,
           "assessed_value": np.float64, "ceiling": np.float64,
           "levied": np.float64, "revenue": np.float64},
)
app8 = pd.read_csv(os.path.join(data_dir, SRC8))
app7["rate_real"] = app7["levied"]
app7["rate_pers"] = app7["levied"]
app8["assessed_value"] = app8[["av_res", "av_ag", "av_com", "av_pers"]].sum(
    axis=1)
app8["rate_real"] = app8["levied_com"]  # commercial real estate rate
app8["rate_pers"] = app8["levied_pers"]
cols = ["county", "subdivision", "purpose", "assessed_value", "rate_real",
        "rate_pers", "revenue"]
lev = pd.concat([app7[cols], app8[cols]], ignore_index=True)
assert lev["county"].nunique() == N_COUNTIES
assert not lev.isna().any().any()
print("DETAILS FOR lev (one row per levy)")
print(lev.dtypes)
print(lev.head(10))
print(lev.describe())

# %%
# Classify each taxing authority (primary county x subdivision name).
lev["is_cnty_gov"] = (
    (lev["subdivision"] == lev["county"] + " County") |
    ((lev["county"] == "St. Louis City") &
     (lev["subdivision"] == "City of St. Louis"))
)
school_names = lev.loc[
    lev["purpose"].str.startswith("Operating Funds") |
    lev["purpose"].str.startswith("Article X"), "subdivision"
].unique()
lev["is_school"] = (lev["subdivision"].isin(school_names) &
                    ~lev["subdivision"].isin(OVERLAY_SCHOOL))
lev["is_city"] = (
    lev["subdivision"].str.match(r"^(City|Village|Town) of ") &
    ~lev["is_cnty_gov"]
)
assert lev.loc[lev["is_cnty_gov"], "county"].nunique() == N_COUNTIES
for name in list(MULTI_COUNTY) + OVERLAY_SCHOOL:
    assert (lev["subdivision"] == name).any(), name

# County assessed value (all taxable locally and state assessed property,
# net of abated value): the largest AV among the county government's levies.
cnty_av = lev[lev["is_cnty_gov"]].groupby("county")["assessed_value"].max()

# %%
# Census place parts by county, used to split multi-county cities' assessed
# value across counties by population.
sub = pd.read_csv(
    os.path.join(data_dir, SUBCNTY), encoding="latin-1",
    usecols=["SUMLEV", "COUNTY", "PLACE", "NAME", f"POPESTIMATE{DATA_YEAR}"],
    dtype={"SUMLEV": str, "COUNTY": str, "PLACE": str, "NAME": str},
)
cnty_names = pd.read_csv(
    os.path.join(data_dir, SUBCNTY), encoding="latin-1",
    usecols=["SUMLEV", "COUNTY", "NAME"], dtype=str,
)
cnty_names = cnty_names[cnty_names["SUMLEV"] == "050"].copy()
cnty_names["county"] = (
    cnty_names["NAME"].str.replace(" County", "", regex=False)
    .replace({"St. Louis city": "St. Louis City"})
)
fips_to_cnty = dict(zip(cnty_names["COUNTY"], cnty_names["county"]))
assert set(fips_to_cnty.values()) == set(cnty_av.index)
parts = sub[(sub["SUMLEV"] == "157") & (sub["PLACE"] != "99990")].copy()
parts["county"] = parts["COUNTY"].map(fips_to_cnty)
n_cnty = parts.groupby("PLACE")["county"].transform("nunique")
parts = parts[n_cnty > 1].copy()
parts["pop"] = parts[f"POPESTIMATE{DATA_YEAR}"].astype(np.float64)
parts["pop_share"] = parts["pop"] / parts.groupby("PLACE")["pop"].transform(
    "sum")


def norm_place(name):
    s = unicodedata.normalize("NFKD", str(name)).lower()
    s = re.sub(r"\s*\(pt\.\)$", "", s)
    s = re.sub(r"^(city|village|town) of ", "", s)
    s = re.sub(r" (city|village|town)$", "", s)
    s = s.replace("saint ", "st. ")
    return re.sub(r"[\s.'\-]", "", s)


parts["key"] = parts["NAME"].map(norm_place)
city_names = lev.loc[lev["is_city"], ["county", "subdivision"]]
city_names = city_names.drop_duplicates()
city_names["key"] = city_names["subdivision"].map(norm_place)
# A Census multi-county place matches an Auditor city if the names match
# and the Auditor's primary county is one of the place's counties.
place_cnty = parts.groupby("key")["county"].apply(set)
city_names = city_names[city_names["key"].isin(place_cnty.index)]
city_names = city_names[[
    c in place_cnty[k] for c, k in zip(city_names["county"], city_names["key"])
]]
city_split = city_names.merge(
    parts[["key", "county", "pop_share"]].rename(
        columns={"county": "alloc_county"}), on="key", how="left",
)
assert np.allclose(city_split.groupby("subdivision")["pop_share"].sum(), 1)
print(f"{city_names['subdivision'].nunique()} multi-county cities split by "
      "Census population")

# %%
# Allocate every levy to the county or counties it covers, with coverage
# share = share of the county's assessed value the levy applies to.
alloc = []
# (1) County government: countywide levies (coverage 1). Purposes levied on
# slightly smaller AV (TIF/abatement differences) are still countywide.
g = lev[lev["is_cnty_gov"]].copy()
g["alloc_county"], g["cov"], g["layer"] = g["county"], 1.0, "county"
alloc.append(g)
# (2) Multi-county special districts listed in MULTI_COUNTY
for name, cnties in MULTI_COUNTY.items():
    g = lev[lev["subdivision"] == name]
    tot_av = cnty_av[cnties].sum()
    for c in cnties:
        h = g.copy()
        h["alloc_county"] = c
        h["cov"] = np.minimum(1.0, h["assessed_value"] / tot_av)
        h["layer"] = "other"
        alloc.append(h)
# (3) Multi-county cities, split by Census place-part population
g = lev.merge(city_split[["county", "subdivision", "alloc_county",
                          "pop_share"]],
              on=["county", "subdivision"], how="inner")
g["cov"] = np.minimum(
    1.0, g["assessed_value"] * g["pop_share"] / g["alloc_county"].map(cnty_av)
)
g["layer"] = "city"
alloc.append(g.drop(columns="pop_share"))
# (4) Everything else that isn't a school district: primary county only
done = set(MULTI_COUNTY) | set(city_split["subdivision"])
g = lev[~lev["is_cnty_gov"] & ~lev["is_school"] &
        ~lev["subdivision"].isin(done)].copy()
g["alloc_county"] = g["county"]
g["cov"] = np.minimum(1.0, g["assessed_value"] / g["county"].map(cnty_av))
g["layer"] = np.where(g["is_city"], "city", "other")
alloc.append(g)
alloc = pd.concat(alloc, ignore_index=True)
assert not alloc[["alloc_county", "cov"]].isna().any().any()
alloc["real"] = alloc["rate_real"] * alloc["cov"]
alloc["pers"] = alloc["rate_pers"] * alloc["cov"]
layers = alloc.pivot_table(index="alloc_county", columns="layer",
                           values=["real", "pers"], aggfunc="sum",
                           fill_value=0.0)
layers.columns = [f"{lay}_rate_{cls}" for cls, lay in layers.columns]

# (5) School districts: AV-weighted mean of each district's total levy
# (operating + debt service) over the districts whose primary county is the
# county. Multi-county districts count only in their primary county, so
# this is a mean rate, not a coverage-weighted sum.
sch = lev[lev["is_school"]].groupby(["county", "subdivision"]).agg(
    av=("assessed_value", "max"), real=("rate_real", "sum"),
    pers=("rate_pers", "sum"),
).reset_index()
sch_rate = sch.groupby("county").apply(
    lambda d: pd.Series({
        "school_rate_real": np.average(d["real"], weights=d["av"]),
        "school_rate_pers": np.average(d["pers"], weights=d["av"]),
        "n_school_dist": len(d),
    }), include_groups=False,
)
assert len(sch_rate) == N_COUNTIES, "A county has no primary school district"

# %%
# Assemble the county table. Rates are $ per $100 of assessed value.
cnty_df = pd.DataFrame({"county_av": cnty_av})
cnty_df = cnty_df.join(layers, how="left").join(sch_rate, how="left")
cnty_df = cnty_df.fillna(0.0)
cnty_df["state_rate"] = STATE_LEVY
cnty_df["surtax_rate"] = cnty_df.index.map(SURTAX)
assert cnty_df["surtax_rate"].notna().all() and len(SURTAX) == N_COUNTIES
for cls in ["real", "pers"]:
    cnty_df[f"tot_levy_rate_{cls}"] = (
        cnty_df["state_rate"] + cnty_df[f"county_rate_{cls}"] +
        cnty_df[f"school_rate_{cls}"] + cnty_df[f"city_rate_{cls}"] +
        cnty_df[f"other_rate_{cls}"]
    )
# Tax per dollar of assessed value (per $100 / 100); surtax on real only.
cnty_df["tax_rate_real_av"] = (
    cnty_df["tot_levy_rate_real"] + cnty_df["surtax_rate"]) / 100
cnty_df["tax_rate_pers_av"] = cnty_df["tot_levy_rate_pers"] / 100

# Comparison: all revenue of authorities whose primary county is the county
# divided by county AV, plus the state levy (no multi-county allocation,
# schools by coverage, Appendix VIII by its actual revenue mix).
prim_rev = lev.groupby("county")["revenue"].sum()
cnty_df["prim_rev_per_100_av"] = prim_rev / cnty_df["county_av"] * 100 + \
    STATE_LEVY
cnty_df = cnty_df.reset_index(names="county_name")
cnty_df["county_name"] = cnty_df["county_name"].replace(
    {"St. Louis City": "St. Louis city"})

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.head(10))
print(cnty_df.tail(10))
print(cnty_df.describe().T)

# %%
# 20/80 rule (case 2): commercial real at 32% and personal property at
# 33 1/3% of true value, each at its own tax rate per dollar of AV.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=AR_REAL,
    tax_rate_real="tax_rate_real_av",
    assess_ratio_pers=AR_PERS,
    tax_rate_pers="tax_rate_pers_av",
)
# Comparison: the same rate without the commercial surtax.
cnty_df["avg_eff_rate_no_surtax"] = (
    cnty_df["avg_eff_prop_tax_rate"] -
    cnty_df["real_share"] * AR_REAL * cnty_df["surtax_rate"] / 100
)

# %%
# Attach Census county populations, append the Statewide row, order columns.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=[
        "county_av", "n_school_dist", "state_rate", "county_rate_real",
        "school_rate_real", "city_rate_real", "other_rate_real",
        "tot_levy_rate_real", "surtax_rate", "county_rate_pers",
        "school_rate_pers", "city_rate_pers", "other_rate_pers",
        "tot_levy_rate_pers", "prim_rev_per_100_av", "avg_eff_rate_no_surtax",
    ],
)

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
cnty = cnty_df.iloc[:-1]
print(f"Median county data center rate: "
      f"{cnty['avg_eff_prop_tax_rate'].median():.4%}")
print("Levy rate (per $100) on real property, county distribution:")
print(cnty["tot_levy_rate_real"].describe())
print("Our levy rate vs. primary-county revenue / AV:")
print((cnty["tot_levy_rate_pers"] / cnty["prim_rev_per_100_av"]).describe())

# %%
# Save this DataFrame as a csv file in the data/MO directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/MO/{OUT_FILE}")
# Then run the cross-state check from the repo root:
#   uv run python code/all/cross_state_stats.py --state MO

# %%
