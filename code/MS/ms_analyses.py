"""
Code for replicating analyses for Mississippi (MS) in DataCenterAtlas.org

Calculates average effective property tax rates by county for tax year 2021
(assessment roll of calendar year 2021, taxes due Feb. 1, 2022 and collected
in local fiscal year 2022) from:

1. Mississippi Department of Revenue (DOR), "Annual Report Fiscal Year 2022,"
   https://www.dor.ms.gov/sites/default/files/statistics/annual-reports/MSDOR%20Annual%20Report%20FY%202022.pdf,
   accessed Dec. 1, 2026, saved as data/MS/MSDOR Annual Report FY 2022.pdf.
   Calendar year 2021 assessed values by county and class, fee-in-lieu
   assessed values, and homestead exemption tax losses.
2. U.S. Census Bureau, 2022 Census of Governments: Finance, "2022 Individual
   Unit File" (released July 2026),
   https://www2.census.gov/programs-surveys/gov-finances/tables/2022/2022_Individual_Unit_File.zip,
   accessed Dec. 1, 2026: FY 2022 property tax revenue (item T01) of every
   Mississippi county, municipality, school district, community college
   district, and special district.
3. Mississippi DOR, "Combined Millage Rate Schedules.xlsx" (last modified
   Sept. 16, 2025),
   https://www.dor.ms.gov/sites/default/files/county-services/Combined%20Millage%20Rate%20Schedules.xlsx,
   linked from https://www.dor.ms.gov/county-services/property-tax-data,
   accessed Dec. 1, 2026: county average millage (county plus school levies)
   and millage by taxing unit, 1995-96 to 2024-25. Used for a comparison
   column, two school district imputations, and two county overrides.

Method: Tier B with the 20/80 rule, case 1.
- G_i = property taxes of every local government in county i (Census T01:
  county, municipalities, school and community college districts, levee,
  fire, utility, and other special districts; multi-county units allocated
  across their counties; drainage districts excluded) + the DOR homestead
  exemption tax loss (county, school, and municipal), so G_i is the tax the
  levies would raise with no homestead exemption.
- B_i = assessed value subject to all taxes, excluding fee-in-lieu property
  (whose payments are not property taxes in the Census data), plus the
  property subject only to the one-mill county levy and school taxes
  (Miss. Code Sec. 27-31-101 exemptions), weighted by the school share of
  taxes.
- tau_i = G_i / B_i is the value-weighted average levy per dollar of
  assessed value across all overlapping jurisdictions.
- Miss. Code Sec. 27-35-4 assesses Class II real property (all real property
  other than owner-occupied homes) and Class III personal property at 15%
  of true value, so AR_real = AR_pers = 0.15 and
  avg_eff_prop_tax_rate_i = 0.2 * 0.15 * tau_i + 0.8 * 0.15 * tau_i.

The extracted CSV files in data/MS/ are built by code/MS/ms_extract_sources.py
(pdftotext -layout plus regular expressions, checked against the printed
totals; the Census extract is checked against the published state totals).
If data/MS/2022_Individual_Unit_File.zip is present (it is excluded from git
by .gitignore), this script re-checks the Census extract against it.

Output: data/MS/cnty_prop_tax_rates_ms_2021.csv. See data/MS/README.md.
"""
# %%
# Import packages
import io
import os
import sys
import zipfile
from pathlib import Path
import numpy as np
import pandas as pd

# %%
# Set up some directory paths
proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "MS")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    PERS_SHARE, REAL_SHARE, add_20_80_rates, add_pop_and_statewide,
    order_columns, validate_cnty_df
)

DATA_YEAR = 2021  # tax year 2021 (DOR calendar year 2021 roll; Census FY 2022)
STATE_FIPS = 28
N_COUNTIES = 82
OUT_FILE = f"cnty_prop_tax_rates_ms_{DATA_YEAR}.csv"
# Miss. Const. art. 4, sec. 112 and Miss. Code Sec. 27-35-4: Class I
# (owner-occupied residential real property) 10%, Class II (all other real
# property) 15%, Class III (personal property except motor vehicles) 15%,
# Class IV (public utility property) 30%, Class V (motor vehicles) 30%.
AR_REAL = 0.15  # Class II
AR_PERS = 0.15  # Class III
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 30)


def key(s):
    """Upper-case county name without spaces ("Jefferson Davis" ->
    "JEFFERSONDAVIS", "DeSoto" -> "DESOTO")."""
    return s.str.upper().str.replace(" ", "", regex=False)


# %%
# DOR calendar year 2021 assessed values, fee-in-lieu values, and homestead
# exemption tax losses by county (extracted from the FY 2022 Annual Report)
av = pd.read_csv(os.path.join(
    data_dir, "MSDOR_AR_FY2022_cy2021_assessments_by_county.csv"),
    dtype={"county": str})
il = pd.read_csv(os.path.join(
    data_dir, "MSDOR_AR_FY2022_cy2021_in_lieu_true_value_by_county.csv"),
    dtype={"county": str})
hx = pd.read_csv(os.path.join(
    data_dir, "MSDOR_AR_FY2022_cy2021_homestead_exempt_av.csv"),
    dtype={"county": str})
hl = pd.read_csv(os.path.join(
    data_dir, "MSDOR_AR_FY2022_cy2021_homestead_tax_loss_cnty_school.csv"),
    dtype={"county": str})
hm = pd.read_csv(os.path.join(
    data_dir, "MSDOR_AR_FY2022_cy2021_homestead_tax_loss_muni.csv"),
    dtype={"municipality": str})
for df in [av, il, hx, hl]:
    assert len(df) == N_COUNTIES and df["county"].is_unique
# Printed totals (re-checked here; see ms_extract_sources.py)
assert av["tot_excl_school_only_av"].sum() == 32_197_527_676
assert av["tot_school_only_av"].sum() == 1_233_482_723
assert il["pers_in_lieu_av"].sum() == 475_859_754
assert il["real_in_lieu_av"].sum() == 221_907_171
assert hx["homestead_exempt_av"].sum() == 4_333_180_235
assert hl["hs_loss_regular"].sum() == 93_994_558
assert hm["hs_loss_muni"].sum() == 39_204_187 - 3  # $3 rounding in source

cnty_df = av.merge(il, on="county", how="inner", validate="1:1")
cnty_df = cnty_df.merge(hx, on="county", how="inner", validate="1:1")
cnty_df = cnty_df.merge(hl, on="county", how="inner", validate="1:1")
assert len(cnty_df) == N_COUNTIES
cnty_df["key"] = key(cnty_df["county"])
# Assessed value subject to all taxes, net of fee-in-lieu property
cnty_df["in_lieu_av"] = cnty_df["pers_in_lieu_av"] + cnty_df["real_in_lieu_av"]
cnty_df["base_av"] = cnty_df["tot_excl_school_only_av"] - cnty_df["in_lieu_av"]
cnty_df["hs_loss_cnty_school"] = (cnty_df["hs_loss_regular"]
                                  + cnty_df["hs_loss_elderly_disabled"])

print("DETAILS FOR DOR county data")
print(cnty_df.dtypes)
print(cnty_df.head(10))
print(cnty_df.describe())

# %%
# Census of Governments 2022: property tax (T01) by government unit
cog = pd.read_csv(
    os.path.join(data_dir, "census_cog2022_ms_property_tax_by_unit.csv"),
    dtype={"gov_id": str, "gov_type": str, "county_fips": str,
           "census_county_name": str, "unit_name": str,
           "spec_dist_func": str, "fy_end_mmdd": str,
           "prop_tax_thous": np.int64, "data_year": str, "imput_flag": str},
)
zip_path = os.path.join(data_dir, "2022_Individual_Unit_File.zip")
if os.path.exists(zip_path):
    # Rebuild the T01 amounts from the original Census file and compare.
    zf = zipfile.ZipFile(zip_path)
    recs = []
    with zf.open(
        "2022_Individual_Unit_files/2022FinEstDAT_07152026modp.txt"
    ) as f:
        for ln in io.TextIOWrapper(f, encoding="latin-1"):
            if ln.startswith("28") and ln[12:15] == "T01":
                recs.append((ln[:12], int(ln[15:27])))
    rebuilt = pd.DataFrame(recs, columns=["gov_id", "prop_tax_thous"])
    rebuilt = rebuilt.sort_values("gov_id").reset_index(drop=True)
    assert rebuilt.equals(cog[["gov_id", "prop_tax_thous"]]), (
        "census_cog2022_ms_property_tax_by_unit.csv does not match the zip"
    )
    print("Census extract matches 2022_Individual_Unit_File.zip")
# Published Mississippi totals (22statetypepu.txt), $ thousands
assert cog.loc[cog["gov_type"] != "0", "prop_tax_thous"].sum() == 3_581_561
assert cog.loc[cog["gov_type"] == "0", "prop_tax_thous"].sum() == 29_025
cog["prop_tax"] = cog["prop_tax_thous"] * 1000.0
cog["key"] = key(cog["census_county_name"].fillna(""))
assert set(cog.loc[cog["gov_type"] != "0", "key"]) == set(cnty_df["key"])

# The state government's $29.0 million of property tax is not a general levy
# on local property (Mississippi has no statewide general property tax levy
# for state purposes), so it is left out.
loc = cog[cog["gov_type"] != "0"].copy()
TYPE_NAMES = {"1": "cnty", "2": "muni", "4": "spec", "5": "school"}
loc["kind"] = loc["gov_type"].map(TYPE_NAMES)
assert loc["kind"].notna().all()

# Drainage districts levy acreage assessments on land in the district based
# on benefits (Miss. Code Title 51, Chapters 29-33), not ad valorem taxes on
# buildings and equipment, so a data center's equipment would not pay them.
# The Rankin-Hinds-Pearl River Flood and Drainage Control District levies an
# ad valorem tax and is kept. Marsh Beat Drainage District (Tallahatchie,
# $4.95 million, imputed by the Census) is by far the largest one dropped.
drain = (loc["unit_name"].str.contains("DRAINAGE")
         & ~loc["unit_name"].str.contains("FLOOD AND DRAINAGE"))
print(f"Drainage districts dropped: {drain.sum()} units, "
      f"${loc.loc[drain, 'prop_tax'].sum():,.0f}")
drain_by_cnty = (loc[drain].groupby("key")["prop_tax"].sum()
                 .rename("drainage_dist_tax"))
loc = loc[~drain].copy()

# %%
# Multi-county units. The Census assigns each government to one county. Units
# whose taxes are levied in several counties are allocated across them:
# - community college districts that report their own property tax (the other
#   community colleges' levies are in the county totals), allocated by
#   assessed value (base_av);
# - the two Delta levee districts and their joint water management district,
#   allocated by the counties' assessed value of cultivatable land (a proxy
#   for the share of each county inside the Delta);
# - South Delta School District (Sharkey and Issaquena), by assessed value;
# - Baldwyn Separate School District (Lee and Prentiss), by the homestead tax
#   loss of the parts of the City of Baldwyn in each county.
YMD_LEVEE = ["COAHOMA", "DESOTO", "HOLMES", "HUMPHREYS", "LEFLORE", "QUITMAN",
             "SUNFLOWER", "TALLAHATCHIE", "TUNICA", "YAZOO"]
MS_LEVEE = ["BOLIVAR", "ISSAQUENA", "SHARKEY", "WASHINGTON"]
w_av = cnty_df.set_index("key")["base_av"].astype(np.float64)
w_land = cnty_df.set_index("key")["cultivatable_land_av"].astype(np.float64)
hm_idx = hm.set_index("municipality")["hs_loss_muni"].astype(np.float64)
w_baldwyn = pd.Series({"LEE": hm_idx["Baldwyn (Lee Cnty)"],
                       "PRENTISS": hm_idx["Baldwyn (Prentiss Cnty)"]})
MULTI_COUNTY = {
    "ITAWAMBA COMMUNITY COLLEGE": (
        ["CHICKASAW", "ITAWAMBA", "LEE", "MONROE", "PONTOTOC"], w_av),
    "EAST CENTRAL COMMUNITY COLLEGE": (
        ["LEAKE", "NESHOBA", "NEWTON", "SCOTT", "WINSTON"], w_av),
    "YAZOO-MISSISSIPPI DELTA LEVEE DISTRICT": (YMD_LEVEE, w_land),
    "MISSISSIPPI RIVER LEVEE DISTRICT": (MS_LEVEE, w_land),
    "YAZOO MISSISSIPPI DELTA JOINT WATER MANAGEMENT DISTRICT": (
        YMD_LEVEE + MS_LEVEE, w_land),
    "SOUTH DELTA SCH DISTRICT": (["ISSAQUENA", "SHARKEY"], w_av),
    "BALDWYN MUNIC SEP SCHOOL DIST": (["LEE", "PRENTISS"], w_baldwyn),
}
rows = []
for _, r in loc.iterrows():
    if r["unit_name"] in MULTI_COUNTY:
        cnties, w = MULTI_COUNTY[r["unit_name"]]
        shares = w[cnties] / w[cnties].sum()
        for k in cnties:
            rows.append((k, r["kind"], r["prop_tax"] * shares[k]))
    else:
        rows.append((r["key"], r["kind"], r["prop_tax"]))
for nm in MULTI_COUNTY:
    assert (loc["unit_name"] == nm).sum() == 1, nm
alloc = pd.DataFrame(rows, columns=["key", "kind", "prop_tax"])
assert np.isclose(alloc["prop_tax"].sum(), loc["prop_tax"].sum())
tax = alloc.pivot_table(index="key", columns="kind", values="prop_tax",
                        aggfunc="sum", fill_value=0.0)
tax = tax[["cnty", "muni", "spec", "school"]].add_suffix("_tax")
cnty_df = cnty_df.merge(tax, left_on="key", right_index=True, how="left",
                        validate="1:1")
cnty_df = cnty_df.merge(drain_by_cnty, left_on="key", right_index=True,
                        how="left", validate="1:1")
cnty_df["drainage_dist_tax"] = cnty_df["drainage_dist_tax"].fillna(0.0)
assert not cnty_df[["cnty_tax", "muni_tax", "spec_tax",
                    "school_tax"]].isna().any().any()

# %%
# DOR millage schedules (comparison column, school imputations, overrides)
mill_cnty = pd.read_excel(
    os.path.join(data_dir, "Combined Millage Rate Schedules.xlsx"),
    sheet_name="per County", header=None, skiprows=4, nrows=N_COUNTIES,
    usecols="A,B,E", names=["county", "dor_avg_mills_2024_25",
                             "dor_avg_mills_2021_22"],
    dtype={"county": str},
)
mill_cnty["key"] = key(mill_cnty["county"].str.strip()).replace(
    {"GEEENE": "GREENE"})  # typo in the DOR workbook
for c in ["dor_avg_mills_2024_25", "dor_avg_mills_2021_22"]:
    mill_cnty[c] = pd.to_numeric(mill_cnty[c], errors="raise")
assert set(mill_cnty["key"]) == set(cnty_df["key"])
cnty_df = cnty_df.merge(
    mill_cnty[["key", "dor_avg_mills_2021_22", "dor_avg_mills_2024_25"]],
    on="key", how="left", validate="1:1")

mill_unit = pd.read_excel(
    os.path.join(data_dir, "Combined Millage Rate Schedules.xlsx"),
    sheet_name="per HE Report", header=0, usecols="A,B,F",
    names=["county", "unit", "mills_2021_22"], dtype={"county": str,
                                                      "unit": str},
)
mill_unit["county"] = mill_unit["county"].str.strip()
mill_unit["unit"] = mill_unit["unit"].str.strip()

# School districts with no Census record. The Humphreys County and Noxubee
# County school districts are not in the 2022 Census unit file, and their
# counties' T01 amounts are too small to include school taxes. Impute each
# district's taxes as its 2021-22 DOR school millage times the county's
# assessed value subject to school taxes net of homestead-exempt value.
MISSING_SCHOOL = {"HUMPHREYS": "Humphyreys County Schools",  # DOR spelling
                  "NOXUBEE": "Noxubee County Schools"}
cnty_df["school_tax_imputed"] = 0.0
for k, unit in MISSING_SCHOOL.items():
    sel = (mill_unit["county"] == k) & (mill_unit["unit"] == unit)
    assert sel.sum() == 1, unit
    mills = float(mill_unit.loc[sel, "mills_2021_22"].iloc[0])
    i = cnty_df.index[cnty_df["key"] == k][0]
    assert cnty_df.loc[i, "school_tax"] == 0
    base = (cnty_df.loc[i, "base_av"] + cnty_df.loc[i, "tot_school_only_av"]
            - cnty_df.loc[i, "homestead_exempt_av"])
    cnty_df.loc[i, "school_tax_imputed"] = mills / 1000 * base
    print(f"{k}: imputed school taxes {mills} mills x ${base:,.0f} = "
          f"${mills / 1000 * base:,.0f}")
cnty_df["school_tax"] = cnty_df["school_tax"] + cnty_df["school_tax_imputed"]

# %%
# Combine: taxes before the homestead exemption over the taxable base.
# The municipal homestead tax loss is published only by municipality; we
# allocate its $39.2 million total to counties by their municipal taxes.
cnty_df["local_prop_tax"] = cnty_df[["cnty_tax", "muni_tax", "spec_tax",
                                     "school_tax"]].sum(axis=1)
cnty_df["hs_loss_muni"] = (hm["hs_loss_muni"].sum() * cnty_df["muni_tax"]
                           / cnty_df["muni_tax"].sum())
cnty_df["hs_tax_loss"] = cnty_df["hs_loss_cnty_school"] + cnty_df[
    "hs_loss_muni"]
cnty_df["gross_levy"] = cnty_df["local_prop_tax"] + cnty_df["hs_tax_loss"]
# Property subject only to the one-mill levy and school taxes pays roughly
# the school share of the levies.
cnty_df["school_share"] = cnty_df["school_tax"] / cnty_df["local_prop_tax"]
cnty_df["taxable_base_av"] = (cnty_df["base_av"] + cnty_df["school_share"]
                              * cnty_df["tot_school_only_av"])
cnty_df["census_tax_rate"] = cnty_df["gross_levy"] / cnty_df[
    "taxable_base_av"]

# Check against the DOR's published county average millage, which covers the
# county and school levies only. The county and school part of our rate,
# (county taxes + school taxes + county and school homestead tax loss) /
# taxable base, is 0.94 times the DOR millage in the median county (taxes
# collected fall a little short of taxes levied, and the DOR averages school
# district millages without value weights). Two counties have DOR millages
# that are clearly wrong (Clay 56.00 and Winston 46.00, below their "County
# Funds" millage alone). The next most extreme ratios are Jasper (0.68,
# whose 2021-22 DOR millage of 136.52 is out of line with its 107 in the
# unit schedule and 105 in 2024-25) and Tishomingo (1.28). Three counties
# are outside [0.66, 1.30]:
# - Kemper (0.18) and Choctaw (0.64): most of the assessed value is one plant
#   (Mississippi Power's Kemper County energy facility; the Red Hills lignite
#   mine and power plant) that pays far less than the full levy, so the
#   average says nothing about the levy a new data center would pay;
# - Jefferson (1.38): the Census imputed the county government's property
#   tax ($6.98 million, 129 mills on the taxable base by itself).
# In these three counties we use the DOR 2021-22 county average millage
# plus the municipal and special district taxes (and municipal homestead tax
# loss) per dollar of taxable base.
cnty_df["cnty_school_mills"] = 1000 * (
    cnty_df["cnty_tax"] + cnty_df["school_tax"]
    + cnty_df["hs_loss_cnty_school"]) / cnty_df["taxable_base_av"]
cnty_df["cnty_school_to_dor_ratio"] = (
    cnty_df["cnty_school_mills"] / cnty_df["dor_avg_mills_2021_22"])
dor_ok = cnty_df["dor_avg_mills_2021_22"] >= 60
override = dor_ok & ((cnty_df["cnty_school_to_dor_ratio"] < 0.66)
                     | (cnty_df["cnty_school_to_dor_ratio"] > 1.30))
assert sorted(cnty_df.loc[override, "county"]) == [
    "Choctaw", "Jefferson", "Kemper"], (
    cnty_df.loc[override, ["county", "cnty_school_to_dor_ratio"]])
assert sorted(cnty_df.loc[~dor_ok, "county"]) == ["Clay", "Winston"]
assert (dor_ok & ~override).sum() == 77
r = cnty_df.loc[dor_ok & ~override, "cnty_school_to_dor_ratio"]
print("County+school mills / DOR county average millage (77 counties): "
      f"median {r.median():.3f}, min {r.min():.3f}, max {r.max():.3f}")
cnty_df["override_dor_millage"] = override.astype(np.int64)
cnty_df["tax_rate"] = np.where(
    override,
    cnty_df["dor_avg_mills_2021_22"] / 1000
    + (cnty_df["muni_tax"] + cnty_df["spec_tax"] + cnty_df["hs_loss_muni"])
    / cnty_df["taxable_base_av"],
    cnty_df["census_tax_rate"],
)
cnty_df["tax_rate_mills"] = cnty_df["tax_rate"] * 1000
assert not cnty_df.isna().any().any()

print("DETAILS FOR merged cnty_df")
print(cnty_df.dtypes)
print(cnty_df[["county", "taxable_base_av", "local_prop_tax", "hs_tax_loss",
               "census_tax_rate", "tax_rate_mills", "dor_avg_mills_2021_22",
               "cnty_school_to_dor_ratio"]].sort_values("tax_rate_mills")
      .to_string())
print(cnty_df.describe())
print("Statewide gross levy / taxable base (mills): "
      f"{cnty_df['gross_levy'].sum() / cnty_df['taxable_base_av'].sum() * 1000:.2f}")

# %%
# 20/80 rule, case 1: Class II real and Class III personal property are both
# assessed at 15% of true value and pay the same levies.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=AR_REAL, tax_rate_real="tax_rate",
    assess_ratio_pers=AR_PERS, tax_rate_pers="tax_rate",
)
# Comparison only: the DOR published county average millage for 2024-25
# (county and school levies; no municipal or special district levies; some
# values in the workbook are clearly wrong, e.g. Winston 46.00, Clay 56.23).
cnty_df["dor_avg_mills_2024_25_rate"] = (
    (REAL_SHARE * AR_REAL + PERS_SHARE * AR_PERS)
    * cnty_df["dor_avg_mills_2024_25"] / 1000
)

# %%
# Attach Census county populations (pop_county) and FIPS codes, append the
# population-weighted "Statewide" row, and put the columns in the standard
# order.
cnty_df = cnty_df.rename(columns={"county": "county_name"})
# Use the Census spelling (the DOR writes "Desoto")
cnty_df["county_name"] = cnty_df["county_name"].replace({"Desoto": "DeSoto"})
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df, inputs=[
    "pers_class_3_5_av", "real_class_1_av", "real_class_2_av",
    "pub_svc_class_4_av", "tot_excl_school_only_av", "tot_school_only_av",
    "in_lieu_av", "base_av", "homestead_exempt_av", "cnty_tax", "muni_tax",
    "spec_tax", "school_tax", "school_tax_imputed", "drainage_dist_tax",
    "local_prop_tax", "hs_loss_cnty_school", "hs_loss_muni", "hs_tax_loss",
    "gross_levy", "school_share", "taxable_base_av", "census_tax_rate",
    "cnty_school_mills", "dor_avg_mills_2021_22", "cnty_school_to_dor_ratio",
    "override_dor_millage",
    "tax_rate_mills", "dor_avg_mills_2024_25", "dor_avg_mills_2024_25_rate",
])
assert cnty_df.loc[cnty_df["county_name"] == "DeSoto"].shape[0] == 1

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
cn = cnty_df.iloc[:-1]
print(f"Median county data center rate: "
      f"{cn['avg_eff_prop_tax_rate'].median():.4%}")
print(f"Statewide (population-weighted): "
      f"{cnty_df['avg_eff_prop_tax_rate'].iloc[-1]:.4%}")

# %%
# Save this DataFrame as a csv file in the data/MS directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/MS/{OUT_FILE}")
# Then run the cross-state check from the repo root:
#   uv run python code/all/cross_state_stats.py --state MS

# %%
