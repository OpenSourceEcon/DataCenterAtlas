"""
Code for replicating analyses for Louisiana (LA) in DataCenterAtlas.org

Calculates average effective property tax rates by parish (Louisiana's
county-equivalents) for tax year 2024 (2025 for Orleans Parish, whose tax
year runs one year ahead) from:

1. Louisiana Tax Commission (LTC), "Annual Report 2024" (148 pages),
   https://stax.latax.la.gov/API/v1/UploadDocuments/1005, accessed Dec. 1,
   2026, saved unmodified as data/LA/102717130_Annual Report 2024.pdf (the
   file name the LTC server gives it). This is the newest complete LTC annual
   report we could find; see data/LA/README.md.
2. U.S. Census Bureau, 2022 Census of Governments: Finance, "2022 Individual
   Unit File" (released July 2026),
   https://www2.census.gov/programs-surveys/gov-finances/tables/2022/2022_Individual_Unit_File.zip,
   accessed Dec. 1, 2026, for property taxes of municipalities whose levies
   are missing from the LTC report.
3. Lafayette Parish Assessor's Office (LPAO), "2025 Annual Report",
   https://content.lafayetteassessor.com/uploads/LPAO_Annual_Report_2025_FINAL_181c88bc34.pdf,
   accessed Dec. 1, 2026, for City of Lafayette and other Lafayette Parish
   municipal levies (the Census reports the Lafayette City-Parish
   Consolidated Government as one unit, so it can't be used there).

Method: Tier B with the 20/80 rule, case 2.
- tau_i (tax per dollar of assessed value, all overlapping jurisdictions) =
  [LTC total local taxes (Table 42, levied on assessed value net of the
  homestead exemption) + municipal levies missing from the LTC report] /
  LTC total taxable value (Table 48, assessed value net of the homestead
  exemption). Without the municipal supplement this ratio is the LTC's
  published "Parishwide Millage" (Table 47); the script asserts that.
- La. Const. art. VII, sec. 18(B) assesses land and residential improvements
  at 10% of fair market value and "other property" (commercial improvements
  and business personal property) at 15%. A data center's real property is
  assumed to be LAND_SHARE_REAL = 10% land and 90% buildings, so
  AR_real = 0.1 * 0.10 + 0.9 * 0.15 = 0.145, and AR_pers = 0.15.
- avg_eff_prop_tax_rate_i = 0.2 * AR_real * tau_i + 0.8 * AR_pers * tau_i
  (code/all/cnty_tools.py).

Inputs extracted from the PDFs (pdftotext -layout plus a regex parser,
checked against the printed totals; the parser is not in the repository):
- ltc_ar2024_tab41_assessed_val_by_class.csv: Table 41, assessed value by
  parish of real estate, personal property, and public service property
- ltc_ar2024_tab42_local_taxes.csv: Table 42, "Statement Showing
  Distribution of Local Taxes for Year 2024", exclusive of homestead
  exemption: parish, road, school, levee, drainage, miscellaneous, total
- ltc_ar2024_tab47_48_millage_taxable_val.csv: Table 48 "Total Taxable
  Value" (total assessments, maximum homestead exemption, taxable value)
  and Table 47 "Parishwide Millage"
- ltc_ar2024_part2_local_tax_items.csv and
  ltc_ar2024_part2_parish_totals.csv: Part II "Local Taxes 2024", every
  levy by parish with its millage and amount, and each parish's printed
  totals
- LPAO_Annual_Report_2025_revenue_from_2025_millages.csv: LPAO 2025 Annual
  Report, "revenue from 2025 millages" table
- census_cog2022_la_property_tax_by_unit.csv: item T01 (property tax, in
  thousands of dollars) for every Louisiana government in the Census file,
  with the unit names from Fin_PID_2022.txt. The zip file itself is not in
  the repository (.gitignore excludes *.zip); if it is present in data/LA/,
  this script rebuilds the CSV from it and asserts that they match.

Output: data/LA/cnty_prop_tax_rates_la_2024.csv. See data/LA/README.md.
"""
# %%
# Import packages
import io
import os
import re
import sys
import zipfile
from pathlib import Path
import numpy as np
import pandas as pd

# %%
# Set up some directory paths
proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "LA")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2024  # LTC tax year 2024 (Orleans Parish: 2025)
STATE_FIPS = 22
N_COUNTIES = 64  # Louisiana has 64 parishes
OUT_FILE = f"cnty_prop_tax_rates_la_{DATA_YEAR}.csv"
# La. Const. art. VII, sec. 18(B): land 10%, residential improvements 10%,
# public service property 25%, electric cooperative property 15%, and all
# other property (commercial and industrial improvements, business
# personal property) 15% of fair market value.
AR_LAND = 0.10
AR_OTHER = 0.15
LAND_SHARE_REAL = 0.10  # assumed land share of a data center's real property
AR_REAL = LAND_SHARE_REAL * AR_LAND + (1 - LAND_SHARE_REAL) * AR_OTHER
AR_PERS = AR_OTHER
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# LTC parish names that differ from the Census names (after title-casing)
LTC_NAME_FIXES = {
    "Desoto": "De Soto",
    "Lasalle": "LaSalle",
    "Pt. Coupee": "Pointe Coupee",
    "Pointe Coupee": "Pointe Coupee",
    "St. John": "St. John the Baptist",
    "St. John The Baptist": "St. John the Baptist",
    "Vermillion": "Vermilion",  # Part II spells it with two l's
}


def ltc_name(s):
    """LTC upper-case parish name -> Census parish name."""
    t = s.strip().title()
    return LTC_NAME_FIXES.get(t, t)


# %%
# Read the LTC tables (one row per parish; Orleans is the subtotal of its
# seven municipal districts) and check them against the printed totals.
t41 = pd.read_csv(os.path.join(
    data_dir, "ltc_ar2024_tab41_assessed_val_by_class.csv"),
    dtype={"parish": str})
t42 = pd.read_csv(os.path.join(data_dir, "ltc_ar2024_tab42_local_taxes.csv"),
                  dtype={"parish": str})
t48 = pd.read_csv(os.path.join(
    data_dir, "ltc_ar2024_tab47_48_millage_taxable_val.csv"),
    dtype={"parish": str})
items = pd.read_csv(os.path.join(
    data_dir, "ltc_ar2024_part2_local_tax_items.csv"),
    dtype={"parish": str, "category": str, "subgroup": str, "tax_name": str})
p2tot = pd.read_csv(os.path.join(
    data_dir, "ltc_ar2024_part2_parish_totals.csv"), dtype={"parish": str})
for df in [t41, t42, t48, p2tot]:
    df["county_name"] = df["parish"].map(ltc_name)
    assert len(df) == N_COUNTIES and df["county_name"].is_unique
items["county_name"] = items["parish"].map(ltc_name)

# Printed "TOTALS" rows of Tables 41, 42, and 48
assert round(t41["total_av"].sum()) == 72_342_141_588
assert round(t42["total_taxes"].sum(), 2) == 6_361_872_088.89
assert round(t48["total_taxable_value"].sum()) == 58_212_293_157
tax_cols = ["parish_taxes", "road_taxes", "school_taxes", "levee_taxes",
            "drainage_taxes", "misc_taxes"]
assert np.allclose(t42[tax_cols].sum(axis=1), t42["total_taxes"], atol=0.5)
# Part II line items sum to each parish's printed total, which equals the
# Table 42 total.
chk = p2tot.merge(items.groupby("county_name", as_index=False)["amount"]
                  .sum(), on="county_name", validate="1:1")
chk = chk.merge(t42[["county_name", "total_taxes"]], on="county_name",
                suffixes=("", "_t42"), validate="1:1")
assert np.allclose(chk["amount"], chk["total_taxes"], atol=0.5)
assert np.allclose(chk["total_taxes"], chk["total_taxes_t42"], atol=0.5)

print("DETAILS FOR t42")
print(t42.dtypes)
print(t42.describe())
print("DETAILS FOR t48")
print(t48.describe())

# %%
# Merge the LTC parish tables and compute the LTC average tax rate per
# dollar of taxable (non-homestead) assessed value. It reproduces the
# published Table 47 "Parishwide Millage" (one decimal) in every parish.
cnty_df = t42.drop(columns="parish").merge(
    t48.drop(columns="parish"), on="county_name", how="inner",
    validate="1:1")
cnty_df = cnty_df.merge(
    t41.drop(columns="parish")[["county_name", "real_estate_av",
                                "personal_prop_av", "public_service_av"]],
    on="county_name", how="inner", validate="1:1")
assert len(cnty_df) == N_COUNTIES and not cnty_df.isna().any().any()
cnty_df = cnty_df.rename(columns={"total_taxes": "ltc_tot_local_taxes",
                                  "total_taxable_value": "taxable_val",
                                  "parishwide_millage": "ltc_parishwide_mills"})
cnty_df["ltc_tax_rate"] = cnty_df["ltc_tot_local_taxes"] / cnty_df[
    "taxable_val"]
assert (
    (cnty_df["ltc_tax_rate"] * 1000 - cnty_df["ltc_parishwide_mills"])
    .abs() < 0.051
).all(), "LTC taxes / taxable value does not match Table 47"

# %%
# Municipal levies missing from the LTC report.
#
# The LTC lists the levies collected on the parish tax roll. Many
# municipalities collect their own property taxes, and their levies are not
# in the report. A municipality counts as covered by the LTC if a Part II
# line in its parish with a positive amount names it and is not a parish,
# school, fire district, drainage, levee, harbor, recreation district, or
# other special district levy, or a fee. For every other municipality we add
# its FY 2022 property tax from the Census of Governments.
cog = pd.read_csv(
    os.path.join(data_dir, "census_cog2022_la_property_tax_by_unit.csv"),
    dtype={"gov_id": str, "gov_type": str, "county_fips": str,
           "census_county_name": str, "unit_name": str, "fy_end_mmyy": str,
           "prop_tax_thous": np.int64, "data_year": str, "imput_flag": str},
)
zip_path = os.path.join(data_dir, "2022_Individual_Unit_File.zip")
if os.path.exists(zip_path):
    # Rebuild the extract from the original Census file and compare.
    zf = zipfile.ZipFile(zip_path)
    pid = {}
    with zf.open("2022_Individual_Unit_files/Fin_PID_2022.txt") as f:
        for ln in io.TextIOWrapper(f, encoding="latin-1"):
            if ln.startswith("22"):
                pid[ln[:12]] = (ln[12:76].strip(), ln[76:111].strip(),
                                ln[140:144])
    recs = []
    with zf.open(
        "2022_Individual_Unit_files/2022FinEstDAT_07152026modp.txt"
    ) as f:
        for ln in io.TextIOWrapper(f, encoding="latin-1"):
            if ln.startswith("22") and ln[12:15] == "T01":
                recs.append((ln[:12], int(ln[15:27])))
    rebuilt = pd.DataFrame(recs, columns=["gov_id", "prop_tax_thous"])
    rebuilt = rebuilt.sort_values("gov_id").reset_index(drop=True)
    assert rebuilt.equals(cog[["gov_id", "prop_tax_thous"]]), (
        "census_cog2022_la_property_tax_by_unit.csv does not match the zip"
    )
    assert all(pid[g][0] == n for g, n in zip(cog["gov_id"],
                                              cog["unit_name"]))
    print("Census extract matches 2022_Individual_Unit_File.zip")

muni = cog[cog["gov_type"] == "2"].copy()  # type 2 = municipality
assert len(muni) == 247
muni["base"] = (
    muni["unit_name"].str.replace(r" (CITY|TOWN|VILLAGE)$", "", regex=True)
    .str.title()
)

# Consolidated governments: the Census unit includes parish government
# taxes, so it can't be added. Orleans (New Orleans) and Terrebonne (Houma)
# city levies are in the LTC report. East Baton Rouge and Lafayette are
# handled separately below.
CONSOLIDATED = {
    "NEW ORLEANS CITY": "in LTC report (Orleans Parish = City of New Orleans)",
    "TERREBONNE CONSOLIDATED GOVERNMENT": "in LTC report (City Ad Valorem "
    "Tax, City Police Protection, City Fire Protection)",
    "BATON ROUGE-EAST BATON ROUGE CITY-PARISH": "LTC report plus imputed "
    "B.R. Fire Dept. and CATS levies (see below)",
    "LAFAYETTE CITY-PARISH": "LPAO 2025 Annual Report (see below)",
}
# Names the LTC report spells differently
MUNI_ALIASES = {"Lake Charles": ["L.C."], "De Ridder": ["DeRidder"],
                "De Quincy": ["DeQuincy"]}
NOT_MUNI_LEVY = re.compile(
    r"parish|school|\bsd\b|sd\d|\bfire\b|\bfd\b|f/d|recreation|harbor|"
    r"drainage|\bd\.?d|gravity|levee|hospital|health|"
    r"port commission|mosquito|district|abatement|slum|grass|demolition|"
    r"tree|garbage|handling|\bwar\b|fee|jr\. high|road",
    re.IGNORECASE,
)


def norm(s):
    return re.sub(r"[.\s]+", " ", s.lower()).strip()


def ltc_muni_lines(row):
    """LTC Part II general municipal levies for a Census municipality."""
    sub = items[(items["county_name"] == ltc_name(row["census_county_name"]
                                                 .replace("St ", "St. ")
                                                 .replace("Terrebone",
                                                          "Terrebonne")))
                & (items["amount"] > 0)]
    names = [row["base"]] + MUNI_ALIASES.get(row["base"], [])
    pat = "|".join(r"\b" + re.escape(norm(n)) + r"(?!\w)" for n in names)
    hit = sub[sub["tax_name"].map(norm).str.contains(pat, regex=True)
              & ~sub["tax_name"].str.contains(NOT_MUNI_LEVY)]
    return hit


muni["county_name"] = (
    muni["census_county_name"].str.replace("St ", "St. ", regex=False)
    .replace({"Terrebone": "Terrebonne"}).map(ltc_name)
)
assert muni["county_name"].isin(cnty_df["county_name"]).all()
muni["ltc_lines"] = muni.apply(
    lambda r: "; ".join(ltc_muni_lines(r)["tax_name"]), axis=1)
muni["ltc_amount"] = muni.apply(
    lambda r: ltc_muni_lines(r)["amount"].sum(), axis=1)
muni["status"] = np.where(muni["ltc_lines"] != "", "in LTC report",
                          "added from Census")
for name, why in CONSOLIDATED.items():
    assert (muni["unit_name"] == name).sum() == 1, name
    muni.loc[muni["unit_name"] == name, "status"] = why
# Other Lafayette Parish municipalities come from the LPAO report too
laf_other = (muni["county_name"] == "Lafayette") & (
    ~muni["unit_name"].isin(CONSOLIDATED))
muni.loc[laf_other, "status"] = "LPAO 2025 Annual Report (see below)"
muni["census_add"] = np.where(muni["status"] == "added from Census",
                              muni["prop_tax_thous"] * 1000.0, 0.0)
pd.set_option("display.width", 200)
pd.set_option("display.max_colwidth", 80)
print("Municipal coverage (Census FY 2022 property tax, $ thousands):")
print(muni.groupby("status")["prop_tax_thous"].agg(["count", "sum"]))
print(muni.loc[muni["status"] == "in LTC report",
               ["county_name", "unit_name", "prop_tax_thous", "ltc_amount",
                "ltc_lines"]].to_string())
print(muni.loc[muni["status"] == "added from Census",
               ["county_name", "unit_name", "prop_tax_thous", "fy_end_mmyy",
                "imput_flag"]].to_string())
muni_add = (muni.groupby("county_name", as_index=False)["census_add"].sum()
            .rename(columns={"census_add": "muni_add_census"}))

# %%
# Lafayette Parish: City of Lafayette and the other municipalities' 2025
# levies from the LPAO 2025 Annual Report ("revenue from 2025 millages").
# The Downtown Development Sub-District levy is already in the LTC report.
laf = pd.read_csv(os.path.join(
    data_dir, "LPAO_Annual_Report_2025_revenue_from_2025_millages.csv"),
    dtype={"section": str, "levy": str, "mills": np.float64,
           "revenue": np.float64})
assert round(laf["revenue"].sum(), 2) == 288_314_896.38  # printed total
laf_muni = laf[laf["section"].isin(["City of Lafayette", "Municipalities"])
               & ~laf["levy"].str.startswith("DOWNTOWN DEV")]
assert len(laf_muni) == 14
assert items.loc[(items["county_name"] == "Lafayette")
                 & items["tax_name"].str.startswith("Downtown Dev"),
                 "amount"].sum() > 0
MUNI_ADD_LAFAYETTE = laf_muni["revenue"].sum()
print(f"Lafayette Parish municipal levies (LPAO 2025): "
      f"${MUNI_ADD_LAFAYETTE:,.2f}")

# %%
# East Baton Rouge Parish: the LTC report lists the B.R. Fire Dept. (6.00
# mills) and B.R. Capital Area Transit System (CATS, 10.60 mills) levies on
# City of Baton Rouge property with amounts of $0.00. We impute each as its
# millage times the City of Baton Rouge taxable value implied by the "City
# of Baton Rouge General Fund" line in the same report (amount / millage).
# Baker and Zachary general fund levies (also $0.00 in the LTC report) are
# added from the Census above. Smaller $0.00 lines (Baker CATS, Zachary Fire
# District #1, Downtown Development District, Consolidated Road Lighting
# Dist. #1) are left out.
ebr = items[items["county_name"] == "East Baton Rouge"].set_index("tax_name")
br_gf = ebr.loc["City of Baton Rouge General Fund"]
br_base = br_gf["amount"] / (br_gf["mills"] / 1000)
EBR_IMPUTE = ["B.R. Fire Dept", "B.R. Capital Area Transit System"]
for nm in EBR_IMPUTE:
    assert ebr.loc[nm, "amount"] == 0 and ebr.loc[nm, "mills"] > 0
EBR_ADD = sum(ebr.loc[nm, "mills"] / 1000 * br_base for nm in EBR_IMPUTE)
print(f"City of Baton Rouge taxable value implied by its general fund levy: "
      f"${br_base:,.0f}; imputed fire + CATS levies: ${EBR_ADD:,.0f}")
zero = items[(items["amount"] == 0) & (items["mills"] > 0)]
print("LTC Part II levies with a millage but $0.00 amount:")
print(zero[["county_name", "tax_name", "mills"]].to_string())

# %%
# Combine: tau_i = (LTC local taxes + municipal supplement) / taxable value
cnty_df = cnty_df.merge(muni_add, on="county_name", how="left",
                        validate="1:1")
cnty_df["muni_add_census"] = cnty_df["muni_add_census"].fillna(0.0)
cnty_df["muni_add_lpao"] = np.where(
    cnty_df["county_name"] == "Lafayette", MUNI_ADD_LAFAYETTE, 0.0)
cnty_df["ebr_imputed_add"] = np.where(
    cnty_df["county_name"] == "East Baton Rouge", EBR_ADD, 0.0)
cnty_df["muni_supplement"] = (
    cnty_df["muni_add_census"] + cnty_df["muni_add_lpao"]
    + cnty_df["ebr_imputed_add"]
)
cnty_df["tot_local_taxes"] = (
    cnty_df["ltc_tot_local_taxes"] + cnty_df["muni_supplement"]
)
cnty_df["tax_rate"] = cnty_df["tot_local_taxes"] / cnty_df["taxable_val"]
cnty_df["muni_supplement_share"] = (
    cnty_df["muni_supplement"] / cnty_df["tot_local_taxes"]
)
# Comparison only: the 20/80 rate from the LTC levies alone
cnty_df["ltc_only_avg_eff_rate"] = cnty_df["ltc_tax_rate"] * (
    0.2 * AR_REAL + 0.8 * AR_PERS)
assert not cnty_df.isna().any().any()

print("DETAILS FOR merged cnty_df")
print(cnty_df.dtypes)
print(cnty_df.head(10))
print(cnty_df.tail(10))
print(cnty_df.describe())
print("Largest municipal supplements (share of total local taxes):")
print(cnty_df.nlargest(10, "muni_supplement_share")[
    ["county_name", "ltc_tot_local_taxes", "muni_supplement",
     "muni_supplement_share"]].to_string())

# Comparison with the Census: all local governments' FY 2022 property
# taxes (parish, municipal, special district, and school district units)
# relative to our 2024 totals. Expect a ratio well below 1: FY 2022 mostly
# reflects tax year 2021 levies, and the LTC's own total local taxes rose
# from $5.51 billion (2022 Annual Report) to $6.36 billion (2024).
cog_local = (cog[cog["gov_type"].isin(["1", "2", "4", "5"])]
             .groupby("county_fips")["prop_tax_thous"].sum() * 1000.0)
print("Census FY 2022 local property tax / our 2024 total (statewide): "
      f"{cog_local.sum() / cnty_df['tot_local_taxes'].sum():.3f}")

# %%
# 20/80 rule, case 2: AR_real = 0.145 (10% land at 10%, 90% improvements
# at 15%), AR_pers = 0.15, and the same combined tax rate tau_i applies to
# real and personal assessed value.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=AR_REAL, tax_rate_real="tax_rate",
    assess_ratio_pers=AR_PERS, tax_rate_pers="tax_rate",
)

# %%
# Attach Census county populations (pop_county) and FIPS codes, append the
# population-weighted "Statewide" row, and put the columns in the standard
# order. Census parish names (without " Parish") match after norm_name().
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df, inputs=[
    "real_estate_av", "personal_prop_av", "public_service_av",
    "total_assessments", "max_homestead_exemption", "taxable_val",
] + tax_cols + [
    "ltc_tot_local_taxes", "ltc_parishwide_mills", "ltc_tax_rate",
    "muni_add_census", "muni_add_lpao", "ebr_imputed_add", "muni_supplement",
    "muni_supplement_share", "tot_local_taxes", "ltc_only_avg_eff_rate",
])
for nm in ["St. John the Baptist", "LaSalle", "East Baton Rouge",
           "Jefferson Davis", "De Soto", "Pointe Coupee", "Vermilion"]:
    assert nm in cnty_df["county_name"].values, nm

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
print(
    "Median parish data center rate: "
    f"{cnty_df['avg_eff_prop_tax_rate'].iloc[:-1].median():.4%}"
)

# %%
# Save this DataFrame as a csv file in the data/LA directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/LA/{OUT_FILE}")
# Then run the cross-state check from the repo root:
#   uv run python code/all/cross_state_stats.py --state LA

# %%
