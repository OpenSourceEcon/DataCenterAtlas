"""
Code for replicating analyses for Kentucky (KY) in DataCenterAtlas.org

Calculates average effective property tax rates by county for tax year 2025
(assessment date Jan. 1, 2025; bills mailed in the fall of 2025) for all 120
Kentucky counties from Kentucky Department of Revenue, Office of Property
Valuation, "Kentucky Property Tax Rates 2025" (the "2025 Property Tax Rate
Book"),
https://revenue.ky.gov/News/Publications/Property%20Tax%20Rate%20Books/2025%20Property%20Tax%20Rate%20Book.xlsx
(and the .pdf of the same name), accessed Dec. 2, 2026. This is the newest
edition; the 2026 Rate Book is published in early 2027. See
data/KY/README.md.

Method: Tier D weighted (published statutory rates of every overlapping
jurisdiction, combined with population weights), 20/80 rule, case 2. All
property is assessed at 100% of fair cash value (Ky. Const. sec. 172), but
real property and tangible personal property (TPP) have different state and
local rates. For county i and class c in {real, pers} (rates in cents per
$100 of assessed value):

    tau_{i,c} = state_c                              (Table I: 10.6 real,
                                                      45 computer equipment)
              + county-wide total_{i,c}              (fiscal court, health,
                                                      library, extension,
                                                      soil, ambulance, ...)
              + school_{i,c}                         (county school district,
                                                      with independent
                                                      districts weighted by
                                                      their population share)
              + sum_t (pop_t,i / pop_i) * city_{t,c}  (cities, population
                                                      weighted; unincorporated
                                                      area pays no city tax)
              + countywide special districts_{i,c}  (ambulance, college)
              + uninc_share_i * mean fire district rate_{i,c}
    AR_real = AR_pers = 1

Inputs in data/KY/ (all saved unmodified):
- 2025 Property Tax Rate Book.xlsx: sheet "Rate Book Report" (Table III,
  local rates by county and taxing district, TDID), sheet "Rate Book Info"
  (Table I, state rates). The PDF of the same name is the printed version.
- sub-est2025_21.csv: U.S. Census Bureau, Vintage 2025 subcounty population
  estimates for Kentucky (city populations by county and the "Balance of"
  unincorporated rows),
  https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025_21.csv,
  accessed Dec. 2, 2026.
- sd24-ky.txt: U.S. Census Bureau, Small Area Income and Poverty Estimates
  (SAIPE), 2024 school district estimates for Kentucky (total population by
  school district),
  https://www2.census.gov/programs-surveys/saipe/datasets/2024/2024-school-districts/sd24-ky.txt,
  accessed Dec. 2, 2026.
- Tax Rate Levied as of April 30 2026.xlsx: Kentucky Department of Education,
  2025-26 school district tax rates levied,
  https://education.ky.gov/districts/SEEK/Documents/Tax%20Rate%20Levied%20as%20of%20April%2030%202026.xlsx,
  accessed Dec. 2, 2026 (cross-check of the Rate Book school rates only).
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
data_dir = os.path.join(proj_dir, "data", "KY")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    PERS_SHARE, REAL_SHARE, add_20_80_rates, add_pop_and_statewide,
    order_columns, validate_cnty_df
)

DATA_YEAR = 2025  # tax year 2025 (Jan. 1, 2025 assessment date)
STATE_FIPS = 21
N_COUNTIES = 120
OUT_FILE = f"cnty_prop_tax_rates_ky_{DATA_YEAR}.csv"
RATE_BOOK = "2025 Property Tax Rate Book.xlsx"
POP_COL = f"POPESTIMATE{DATA_YEAR}"

# %%
# Table I, state rates (cents per $100), from sheet "Rate Book Info". Data
# center land and buildings are "COMMERCIAL LAND & IMPROVEMENTS" (KRS
# 132.020, 10.6 cents in 2025, set each July by the Department of Revenue).
# Servers and network gear are "COMPUTER EQUIPMENT" (KRS 132.020(1), 45
# cents), subject to the FULL county, school, and city rates. Cooling and
# electrical equipment is "TANGIBLE PROPERTY NOT ELSEWHERE SPECIFIED" (also 45
# cents and FULL local rates). Manufacturing machinery (15 cents, state only)
# does not apply: a data center does not manufacture tangible goods.
info = pd.read_excel(
    os.path.join(data_dir, RATE_BOOK), sheet_name="Rate Book Info",
    header=None, usecols="A,E:I", names=["prop_type", "statute", "state",
                                         "county", "school", "city"],
    dtype=object,
)
info["prop_type"] = info["prop_type"].astype(str).str.strip()


def state_rate(prop_type):
    row = info[info["prop_type"] == prop_type]
    assert len(row) == 1, prop_type
    row = row.iloc[0]
    assert row["county"] == "FULL" and row["school"] == "FULL" and (
        row["city"] == "FULL"), prop_type
    return float(row["state"])


STATE_REAL = state_rate("COMMERCIAL")
STATE_PERS = state_rate("COMPUTER EQUIPMENT")
assert STATE_PERS == state_rate("TANGIBLE PROPERTY NOT ELSEWHERE SPECIFIED")
assert (STATE_REAL, STATE_PERS) == (10.6, 45.0)
print(f"State rates: real {STATE_REAL}, computer equipment {STATE_PERS}")

# %%
# Table III, local rates by county and taxing district (sheet "Rate Book
# Report"). Each county block starts with a "2025 Tax Year" header row (some
# blocks repeat it on continuation pages) and lists one row per taxing
# district: TDID, TD TYPE (COUNTY, SCHOOL, CITY, SPECIAL), name, and rates by
# property class. Columns G and H are "REAL ESTATE" and "TANGIBLE PERSONAL".
# The "COUNTY WIDE TOTAL" row sums the COUNTY-type districts.
raw = pd.read_excel(
    os.path.join(data_dir, RATE_BOOK), sheet_name="Rate Book Report",
    header=None, usecols="A:H", dtype=object,
)
recs, tots = [], []
cnty = None
for r in raw.itertuples(index=False):
    a = r[0]
    if a == "2025 Tax Year":
        cnty = str(r[2]).strip()
        continue
    if a == "COUNTY WIDE TOTAL":
        tots.append({"rb_county": cnty, "tot_real": float(r[6]),
                     "tot_pers": float(r[7])})
        continue
    if isinstance(a, (int, np.integer)):
        recs.append({"rb_county": cnty, "tdid": int(a),
                     "td_type": str(r[1]).strip(),
                     "td_name": re.sub(r"\s+", " ", str(r[2])).strip(),
                     "rate_real": float(r[6]), "rate_pers": float(r[7])})
td_df = pd.DataFrame(recs)
tot_df = pd.DataFrame(tots)
# "ADAIR COUNTY 001" -> county number 1 and name "Adair"
td_df["co_num"] = td_df["rb_county"].str.extract(r"(\d{3})$")[0].astype(int)
tot_df["co_num"] = tot_df["rb_county"].str.extract(r"(\d{3})$")[0].astype(
    int)
assert td_df["tdid"].is_unique
assert td_df["co_num"].nunique() == N_COUNTIES and len(tot_df) == N_COUNTIES
assert td_df[["rate_real", "rate_pers"]].notna().all().all()
print(td_df["td_type"].value_counts())
# Counts match Table II "No. districts reporting": 405 cities, 176 school
# districts, 227 special districts.
assert (td_df["td_type"] == "CITY").sum() == 405
assert (td_df["td_type"] == "SCHOOL").sum() == 176
assert (td_df["td_type"] == "SPECIAL").sum() == 227

# County-wide total = sum of COUNTY-type districts (checked against the
# printed "COUNTY WIDE TOTAL" row)
cw = td_df[td_df["td_type"] == "COUNTY"].groupby("co_num")[
    ["rate_real", "rate_pers"]].sum()
tot_df = tot_df.set_index("co_num").join(cw)
assert np.allclose(tot_df["tot_real"], tot_df["rate_real"], atol=1e-6)
assert np.allclose(tot_df["tot_pers"], tot_df["rate_pers"], atol=1e-6)
# Table II averages (equal-weighted over districts). School (65.1261 real,
# 66.3875 tangible), special district (10.7215, 7.5178), and county tangible
# (38.4373) averages are reproduced to 4 decimals. County real (32.6828 vs.
# 32.7128) and city (21.2177 vs. 21.2115 real, 22.5508 vs. 22.5145 tangible,
# zeros included) differ slightly: Table II was apparently computed before a
# few rates were revised in Table III.
sch_rows = td_df[td_df["td_type"] == "SCHOOL"]
spc_rows = td_df[td_df["td_type"] == "SPECIAL"]
city_rows = td_df[td_df["td_type"] == "CITY"]
assert np.isclose(sch_rows["rate_real"].mean(), 65.1261, atol=5e-5)
assert np.isclose(sch_rows["rate_pers"].mean(), 66.3875, atol=5e-5)
assert np.isclose(spc_rows["rate_real"].mean(), 10.7215, atol=5e-5)
assert np.isclose(spc_rows["rate_pers"].mean(), 7.5178, atol=5e-5)
assert np.isclose(tot_df["tot_pers"].mean(), 38.4373, atol=5e-5)
assert np.isclose(tot_df["tot_real"].mean(), 32.7128, atol=0.05)
assert np.isclose(city_rows["rate_real"].mean(), 21.2115, atol=0.05)
assert np.isclose(city_rows["rate_pers"].mean(), 22.5145, atol=0.05)

# %%
# Census geography: county FIPS, county populations, city populations by
# county (SUMLEV 157 = the part of an incorporated place in a county), and
# the unincorporated "Balance of X County" rows (SUMLEV 061 parts). The
# Rate Book numbers counties 001-120 alphabetically, which is Census FIPS
# order, so FIPS = 21000 + 2 * co_num - 1 (checked by name below).
sub_df = pd.read_csv(
    os.path.join(data_dir, "sub-est2025_21.csv"), encoding="latin-1",
    usecols=["SUMLEV", "COUNTY", "PLACE", "COUSUB", "NAME",
             "POPESTIMATE2024", POP_COL],
    dtype={"SUMLEV": str, "COUNTY": str, "PLACE": str, "COUSUB": str,
           "NAME": str, "POPESTIMATE2024": np.int64, POP_COL: np.int64},
)
geo = sub_df[sub_df["SUMLEV"] == "050"].copy()
geo["county_fips"] = "21" + geo["COUNTY"]
geo["county_name"] = geo["NAME"].str.replace(" County$", "", regex=True)
geo = geo.rename(columns={POP_COL: "pop_cnty",
                          "POPESTIMATE2024": "pop_cnty_2024"})
geo = geo[["COUNTY", "county_fips", "county_name", "pop_cnty",
           "pop_cnty_2024"]]
assert len(geo) == N_COUNTIES
names = td_df.drop_duplicates("co_num")[["co_num", "rb_county"]].copy()
names["county_fips"] = (21000 + 2 * names["co_num"] - 1).astype(str)
names = names.merge(geo, on="county_fips", how="left", validate="1:1")
assert (names["rb_county"].str.replace(r" COUNTY \d{3}$", "", regex=True)
        == names["county_name"].str.upper()).all()
cnty_df = names[["co_num", "county_fips", "county_name", "COUNTY",
                 "pop_cnty", "pop_cnty_2024"]].copy()
cnty_df = cnty_df.merge(
    tot_df[["tot_real", "tot_pers"]].rename(
        columns={"tot_real": "cnty_wide_real", "tot_pers": "cnty_wide_pers"}),
    left_on="co_num", right_index=True, how="left", validate="1:1")

# Unincorporated population share: the subcounty file's "Balance of X County"
# rows. Louisville/Jefferson County metro government (balance) and
# Lexington-Fayette urban county are consolidated governments: their whole
# area pays the COUNTY-type rates, they have no separate CITY row in the Rate
# Book, and they are treated as the "balance" (no city tax) here.
bal = sub_df[sub_df["NAME"].str.startswith("Balance of ")
             | sub_df["NAME"].str.startswith("Louisville/Jefferson County")
             | sub_df["NAME"].str.startswith("Lexington-Fayette")]
bal = bal[bal["SUMLEV"].isin(["157", "061", "071"])]
bal = bal.groupby("COUNTY")[POP_COL].sum().rename("pop_uninc")
cnty_df = cnty_df.merge(bal, left_on="COUNTY", right_index=True, how="left",
                        validate="1:1")
# McCreary County has no incorporated city, so the file has no place or
# "Balance of" rows for it: the whole county is unincorporated.
no_bal = cnty_df["pop_uninc"].isna()
assert cnty_df.loc[no_bal, "county_name"].tolist() == ["McCreary"]
cnty_df.loc[no_bal, "pop_uninc"] = cnty_df.loc[no_bal, "pop_cnty"]
cnty_df["pop_uninc"] = cnty_df["pop_uninc"].astype(np.int64)
cnty_df["uninc_share"] = cnty_df["pop_uninc"] / cnty_df["pop_cnty"]

print("DETAILS FOR cnty_df (geography)")
print(cnty_df.describe())

# %%
# Cities. Weight each city's rate by its population share of the county
# (Census place-in-county parts, so cities that straddle counties are split).
# Census cities that do not appear in the Rate Book (14 small cities, e.g.,
# Blandville, Ewing, Hollyvilla) are treated as levying no city tax. Many
# cities levy no TPP tax (rate 0), which the Rate Book shows as 0.
city = td_df[td_df["td_type"] == "CITY"].copy()


def norm_city(s):
    s = s.upper().replace(".", "").replace("'", "").replace("SAINT ", "ST ")
    return re.sub(r"\s+", " ", s).strip()


# Rate Book spellings that differ from the Census
city["key"] = city["td_name"].map(norm_city).replace({
    "LACENTER": "LA CENTER", "MIDDLESBORO": "MIDDLESBOROUGH",
    "LAGRANGE": "LA GRANGE",
})
parts = sub_df[(sub_df["SUMLEV"] == "157")
               & sub_df["NAME"].str.contains(r" city(?: \(pt\.\))?$")].copy()
parts["key"] = parts["NAME"].str.replace(r" city( \(pt\.\))?$", "",
                                         regex=True).map(norm_city)
parts = parts.merge(cnty_df[["COUNTY", "co_num", "pop_cnty"]], on="COUNTY",
                    how="left", validate="m:1")
city = city.merge(parts[["co_num", "key", POP_COL, "pop_cnty"]],
                  on=["co_num", "key"], how="left", validate="1:1")
missing = city.loc[city[POP_COL].isna(), ["rb_county", "td_name"]]
assert missing.empty, missing
city["pop_wgt"] = city[POP_COL] / city["pop_cnty"]
city["w_real"] = city["pop_wgt"] * city["rate_real"]
city["w_pers"] = city["pop_wgt"] * city["rate_pers"]
city_sum = city.groupby("co_num").agg(
    n_cities=("td_name", "size"), city_pop_share=("pop_wgt", "sum"),
    city_real_wgt=("w_real", "sum"), city_pers_wgt=("w_pers", "sum"))
cnty_df = cnty_df.merge(city_sum, left_on="co_num", right_index=True,
                        how="left", validate="1:1")
for c in ["n_cities", "city_pop_share", "city_real_wgt", "city_pers_wgt"]:
    cnty_df[c] = cnty_df[c].fillna(0.0)
cnty_df["n_cities"] = cnty_df["n_cities"].astype(np.int64)
# Every Census city's population is either matched or a non-levying city,
# so the city share + unincorporated share <= 1.
assert (cnty_df["city_pop_share"] + cnty_df["uninc_share"] <= 1 + 1e-9).all()
print("City rows with TPP rate 0:",
      (city["rate_pers"] == 0).sum(), "of", len(city))

# %%
# School districts. Every county has a county school district; 51 Rate Book
# rows are independent districts (mostly city systems) inside it. Weight
# each independent district by its share of the county's population (SAIPE
# 2024 district population / Census July 1, 2024 county population); the
# county district gets the rest:
#   school_i = r_county_dist + sum_d (pop_d,i / pop_i) (r_d - r_county_dist)
sch = td_df[td_df["td_type"] == "SCHOOL"].copy()
sch["dist"] = sch["td_name"].str.replace(r"^GENERAL ", "", regex=True)
sch["is_cnty_dist"] = (sch["dist"].str.endswith(" COUNTY")
                       & ~sch["dist"].str.contains(" IN "))
# Each county has exactly one county school district row
cd = sch[sch["is_cnty_dist"]].copy()
assert cd["co_num"].is_unique and len(cd) == N_COUNTIES
cd = cd.set_index("co_num")
cnty_df["school_cnty_dist_real"] = cnty_df["co_num"].map(cd["rate_real"])
cnty_df["school_cnty_dist_pers"] = cnty_df["co_num"].map(cd["rate_pers"])

saipe = []
with open(os.path.join(data_dir, "sd24-ky.txt"), encoding="latin-1") as f:
    for line in f:
        m = re.match(r"^21 (\d{5}) (.+?)\s{2,}(\d+)\s+(\d+)\s+(\d+)\s", line)
        assert m, line
        saipe.append({"leaid": m.group(1), "sd_name": m.group(2).strip(),
                      "pop_dist": int(m.group(3))})
saipe = pd.DataFrame(saipe)
# 171 public school districts (120 county, 51 independent) plus the Fort
# Campbell and Fort Knox Department of Defense schools (federal land)
assert len(saipe) == 173 and saipe["sd_name"].is_unique

ind = sch[~sch["is_cnty_dist"]].copy()
ind["sd_name"] = (ind["dist"].str.replace(" INDEPENDENT", "", regex=False)
                  .str.title() + " Independent School District")
ind["sd_name"] = ind["sd_name"].replace({
    "Erlanger Elsmere Independent School District":
        "Erlanger-Elsmere Independent School District",
    "Walton-Verona Independent School District":
        "Walton-Verona Independent School District",
    "Raceland Independent School District":
        "Raceland-Worthington Independent School District",
})
# Districts listed in more than one county. The SAIPE population is for the
# whole district, so it is split between counties:
# - Caverna (Barren, Hart): by the July 1, 2024 populations of its two
#   cities, Cave City (Barren) and Horse Cave (Hart).
# - Corbin (Knox, Whitley): by the two county parts of the city of Corbin.
# - Russell Independent (Boyd, Greenup): all in Greenup, where Russell,
#   Flatwoods, and Bellefonte are; the Boyd part is a few rural tracts.
# - Walton-Verona: all in Boone; the Kenton part ("WALTON VERONA IND SCHOOL
#   IN KENTON COUNTY") is tiny and gets weight 0.
# - "KENTON CO BOARD EDUCATION IN BOONE COUNTY": the Kenton County district's
#   small Boone part gets weight 0.
ZERO_WEIGHT = ["WALTON VERONA IND SCHOOL IN KENTON COUNTY",
               "KENTON CO BOARD EDUCATION IN BOONE COUNTY"]
ind = ind[~ind["dist"].isin(ZERO_WEIGHT)].copy()
ind = ind.merge(saipe, on="sd_name", how="left", validate="m:1")
assert ind["pop_dist"].notna().all(), ind[ind["pop_dist"].isna()]
p24 = parts.set_index(["co_num", "key"])["POPESTIMATE2024"]


def city_pop24(co, key):
    return float(p24.loc[(co, key)])


split = {
    # (co_num, district) -> share of the district's population in co_num
    (5, "CAVERNA INDEPENDENT"):
        city_pop24(5, "CAVE CITY")
        / (city_pop24(5, "CAVE CITY") + city_pop24(50, "HORSE CAVE")),
    (50, "CAVERNA INDEPENDENT"):
        city_pop24(50, "HORSE CAVE")
        / (city_pop24(5, "CAVE CITY") + city_pop24(50, "HORSE CAVE")),
    (61, "CORBIN INDEPENDENT"):
        city_pop24(61, "CORBIN")
        / (city_pop24(61, "CORBIN") + city_pop24(118, "CORBIN")),
    (118, "CORBIN INDEPENDENT"):
        city_pop24(118, "CORBIN")
        / (city_pop24(61, "CORBIN") + city_pop24(118, "CORBIN")),
    (10, "RUSSELL INDEPENDENT"): 0.0,
    (45, "RUSSELL INDEPENDENT"): 1.0,
}
ind["cnty_share_of_dist"] = [split.get((c, d), 1.0)
                             for c, d in zip(ind["co_num"], ind["dist"])]
# Any district still listed in two counties must have been split above
multi = ind[ind.duplicated("sd_name", keep=False)]
assert all((c, d) in split for c, d in zip(multi["co_num"], multi["dist"]))
ind = ind.merge(cnty_df[["co_num", "pop_cnty_2024"]], on="co_num",
                how="left", validate="m:1")
ind["pop_wgt"] = (ind["cnty_share_of_dist"] * ind["pop_dist"]
                  / ind["pop_cnty_2024"])
ind["r_cd_real"] = ind["co_num"].map(cd["rate_real"])
ind["r_cd_pers"] = ind["co_num"].map(cd["rate_pers"])
ind["w_real"] = ind["pop_wgt"] * (ind["rate_real"] - ind["r_cd_real"])
ind["w_pers"] = ind["pop_wgt"] * (ind["rate_pers"] - ind["r_cd_pers"])
ind_sum = ind.groupby("co_num").agg(
    n_ind_districts=("dist", "size"), ind_school_pop_share=("pop_wgt", "sum"),
    ind_adj_real=("w_real", "sum"), ind_adj_pers=("w_pers", "sum"))
cnty_df = cnty_df.merge(ind_sum, left_on="co_num", right_index=True,
                        how="left", validate="1:1")
for c in ["n_ind_districts", "ind_school_pop_share", "ind_adj_real",
          "ind_adj_pers"]:
    cnty_df[c] = cnty_df[c].fillna(0.0)
cnty_df["n_ind_districts"] = cnty_df["n_ind_districts"].astype(np.int64)
assert (cnty_df["ind_school_pop_share"] < 0.8).all()
cnty_df["school_real"] = cnty_df["school_cnty_dist_real"] + cnty_df[
    "ind_adj_real"]
cnty_df["school_pers"] = cnty_df["school_cnty_dist_pers"] + cnty_df[
    "ind_adj_pers"]
print(ind[["rb_county", "dist", "pop_dist", "pop_wgt", "rate_real",
           "r_cd_real"]].sort_values("pop_wgt").tail(10).to_string())

# Cross-check: Rate Book school rates vs. KDE 2025-26 "Total Real Estate" and
# "Total Tangible" by district (same school year, tax year 2025)
kde = pd.read_excel(
    os.path.join(data_dir, "Tax Rate Levied as of April 30 2026.xlsx"),
    header=2, usecols="A,M,N", names=["district", "kde_real", "kde_pers"],
    dtype={"district": str},
)
kde = kde[kde["district"].str.match(r"^\d{3} ", na=False)].copy()
kde["dist"] = kde["district"].str[4:].str.upper().str.replace(
    "-", " ", regex=False)
chk = sch.copy()
chk["dist"] = chk["dist"].str.replace("-", " ", regex=False)
chk = chk[~chk["td_name"].str.contains(" IN ")].merge(
    kde, on="dist", how="left")
print("Rate Book school rates found in KDE file:",
      chk["kde_real"].notna().sum(), "of", len(chk))
assert chk["kde_real"].notna().all()
diff = chk[((chk["rate_real"] - chk["kde_real"]).abs() > 0.05)
           | ((chk["rate_pers"] - chk["kde_pers"]).abs() > 0.05)]
# Five districts differ (Adair, Ashland Ind., Boyd, Jackson Ind., LaRue); we
# keep the Rate Book, which is what county clerks put on the tax bills.
assert len(diff) == 5
print("School rows where the Rate Book and KDE differ by > 0.05 cents:")
print(diff[["rb_county", "dist", "rate_real", "kde_real", "rate_pers",
            "kde_pers"]].to_string())

# %%
# Special districts (TD TYPE "SPECIAL", 227 rows). Classified by name:
# - fire: fire protection districts and fire/EMS districts (KRS 75). They
#   cover parts of a county, usually its unincorporated area, and we have no
#   boundaries or values. As in North Carolina, the county's equal-weighted
#   mean fire district rate is applied to its unincorporated population
#   share (uninc_share * mean fire rate).
# - countywide: ambulance/EMS taxing districts that cover the whole county,
#   and the Paducah Junior College levy in McCracken (the "- CO" row; the
#   "-CITY" row is the same 1.4-cent levy collected inside Paducah).
# - partial (left out): watershed, floodplain, and drainage ditch districts
#   (real property only, small areas of farmland), sewer, garbage/refuse,
#   street cleaning and lights (Lexington's full urban services area), road
#   maintenance, downtown management, floodwall, partial ambulance districts,
#   Hickman's fire apparatus levy, and Louisville's Urban Services District
#   (the pre-2003 City of Louisville, 31.9 real / 56.6 TPP).
sp = td_df[td_df["td_type"] == "SPECIAL"].copy()
COUNTYWIDE = {
    "HICKMAN COUNTY 053": ["AMBULANCE"],
    "MENIFEE COUNTY 083": ["AMBULANCE"],
    "PENDLETON COUNTY 096": ["AMBULANCE"],
    "WEBSTER COUNTY 117": ["AMBULANCE"],
    # Grant and Greenup each have two 10-cent ambulance districts that
    # together cover the county; one 10-cent levy is applied countywide.
    "GRANT COUNTY 041": ["GRANT COUNTY AMBULANCE"],
    "GREENUP COUNTY 045": ["GC AMBULANCE AUTHORITY"],
    "MCCRACKEN COUNTY 073": ["PADUCAH JR COLLEGE - CO"],
}
PARTIAL_FIRE = ["HICKMAN/FIRE APP"]  # city of Hickman fire apparatus levy
sp["kind"] = "partial"
is_fire = (sp["td_name"].str.contains("FIRE")
           & ~sp["td_name"].isin(PARTIAL_FIRE))
sp.loc[is_fire, "kind"] = "fire"
for k, v in COUNTYWIDE.items():
    m = (sp["rb_county"] == k) & sp["td_name"].isin(v)
    assert m.sum() == len(v), (k, v)
    sp.loc[m, "kind"] = "countywide"
print(sp["kind"].value_counts())
print("Partial special districts left out:")
print(sp.loc[sp["kind"] == "partial", "td_name"].str.replace(
    r"[#\d].*$", "", regex=True).str.strip().value_counts().head(20))
fire = sp[sp["kind"] == "fire"].groupby("co_num").agg(
    n_fire_districts=("td_name", "size"),
    fire_mean_real=("rate_real", "mean"),
    fire_mean_pers=("rate_pers", "mean"))
cw_sp = sp[sp["kind"] == "countywide"].groupby("co_num")[
    ["rate_real", "rate_pers"]].sum().rename(
        columns={"rate_real": "spec_cw_real", "rate_pers": "spec_cw_pers"})
cnty_df = cnty_df.merge(fire, left_on="co_num", right_index=True, how="left",
                        validate="1:1")
cnty_df = cnty_df.merge(cw_sp, left_on="co_num", right_index=True,
                        how="left", validate="1:1")
for c in ["n_fire_districts", "fire_mean_real", "fire_mean_pers",
          "spec_cw_real", "spec_cw_pers"]:
    cnty_df[c] = cnty_df[c].fillna(0.0)
cnty_df["n_fire_districts"] = cnty_df["n_fire_districts"].astype(np.int64)
cnty_df["spec_real"] = (cnty_df["spec_cw_real"]
                        + cnty_df["uninc_share"] * cnty_df["fire_mean_real"])
cnty_df["spec_pers"] = (cnty_df["spec_cw_pers"]
                        + cnty_df["uninc_share"] * cnty_df["fire_mean_pers"])

# %%
# Combined class rates (cents per $100 of assessed value), then the 20/80
# rule with AR_real = AR_pers = 1 (100% of fair cash value).
cnty_df["state_real"] = STATE_REAL
cnty_df["state_pers"] = STATE_PERS
for c in ["real", "pers"]:
    cnty_df[f"local_{c}"] = (
        cnty_df[f"cnty_wide_{c}"] + cnty_df[f"school_{c}"]
        + cnty_df[f"city_{c}_wgt"] + cnty_df[f"spec_{c}"]
    )
    cnty_df[f"tax_rate_{c}_per100"] = (cnty_df[f"state_{c}"]
                                       + cnty_df[f"local_{c}"])
    cnty_df[f"tax_rate_{c}_dec"] = cnty_df[f"tax_rate_{c}_per100"] / 10_000
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=1.0,
    tax_rate_real="tax_rate_real_dec",
    assess_ratio_pers=1.0,
    tax_rate_pers="tax_rate_pers_dec",
)
# Comparison columns:
# (1) unincorporated site in the county school district: no city tax, county
#     school district rate, full mean fire district rate (where large data
#     center sites usually are)
for c in ["real", "pers"]:
    cnty_df[f"_uninc_{c}"] = (
        cnty_df[f"state_{c}"] + cnty_df[f"cnty_wide_{c}"]
        + cnty_df[f"school_cnty_dist_{c}"] + cnty_df[f"spec_cw_{c}"]
        + cnty_df[f"fire_mean_{c}"]) / 10_000
cnty_df["avg_eff_rate_uninc"] = (REAL_SHARE * cnty_df["_uninc_real"]
                                 + PERS_SHARE * cnty_df["_uninc_pers"])
# (2) local levies only (no state levy)
cnty_df["avg_eff_rate_local_only"] = (
    REAL_SHARE * cnty_df["local_real"] + PERS_SHARE * cnty_df["local_pers"]
) / 10_000
cnty_df = cnty_df.drop(columns=["_uninc_real", "_uninc_pers"])

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.head(10))
print(cnty_df.describe())

# %%
# Attach Census populations (matched on county_fips), append the
# population-weighted Statewide row, and order the columns.
cnty_df = cnty_df.drop(columns=["co_num", "COUNTY", "pop_cnty",
                                "pop_cnty_2024", "pop_uninc"])
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df, inputs=[
    "state_real", "cnty_wide_real", "school_cnty_dist_real", "ind_adj_real",
    "school_real", "city_real_wgt", "spec_cw_real", "fire_mean_real",
    "spec_real", "local_real", "tax_rate_real_per100",
    "state_pers", "cnty_wide_pers", "school_cnty_dist_pers", "ind_adj_pers",
    "school_pers", "city_pers_wgt", "spec_cw_pers", "fire_mean_pers",
    "spec_pers", "local_pers", "tax_rate_pers_per100",
    "n_cities", "city_pop_share", "uninc_share", "n_ind_districts",
    "ind_school_pop_share", "n_fire_districts",
    "avg_eff_rate_uninc", "avg_eff_rate_local_only",
])
cnty_df = cnty_df.drop(columns=[c for c in cnty_df.columns
                                if c.endswith("_dec")], errors="ignore")

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
cn = cnty_df[cnty_df["county_name"] != "Statewide"].set_index("county_name")
assert (cn["assess_ratio_real"] == 1).all() and (
    cn["assess_ratio_pers"] == 1).all()
assert not cnty_df["county_fips"].duplicated().any()
# Spot checks against the Rate Book (cents per $100). Adair: county-wide
# 46.0 / 51.66, school 57.3 / 57.3, Columbia 18.6 / 18.6, no special.
assert np.isclose(cn.loc["Adair", "cnty_wide_real"], 46.0)
assert np.isclose(cn.loc["Adair", "school_real"], 57.3)
assert np.isclose(cn.loc["Adair", "spec_real"], 0.0)
# Fayette (Lexington-Fayette urban county): no cities, one school district.
assert cn.loc["Fayette", "n_cities"] == 0 and np.isclose(
    cn.loc["Fayette", "tax_rate_real_per100"], 10.6 + 18.68 + 79.8)
print("Medians (%) of the main rate and comparison rates:")
print((100 * cn[["avg_eff_prop_tax_rate", "avg_eff_rate_uninc",
                 "avg_eff_rate_local_only", "eff_rate_real",
                 "eff_rate_pers"]].median()).round(3).to_string())
print("Statewide (pop-weighted, %):")
print((100 * cnty_df.iloc[-1][["avg_eff_prop_tax_rate", "avg_eff_rate_uninc",
                               "avg_eff_rate_local_only", "eff_rate_real",
                               "eff_rate_pers"]].astype(float)).round(3)
      .to_string())
print("Min / max:",
      cn["avg_eff_prop_tax_pct"].idxmin(),
      round(cn["avg_eff_prop_tax_pct"].min(), 3),
      cn["avg_eff_prop_tax_pct"].idxmax(),
      round(cn["avg_eff_prop_tax_pct"].max(), 3))

# %%
# Save this DataFrame as a csv file in the data/KY directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/KY/{OUT_FILE}")
# Then run the cross-state check from the repo root:
#   uv run python code/all/cross_state_stats.py --state KY

# %%
