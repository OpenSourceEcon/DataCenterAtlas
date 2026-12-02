"""
Code for replicating analyses for New Jersey (NJ) in DataCenterAtlas.org

Calculates average effective property tax rates by county for 2025 from:

1. NJ Department of the Treasury, Division of Taxation, Property
   Administration, "General Tax Rates by Year" (GTRhistory.xlsx), sheet
   "Effective Tax Rates 1997-2025",
   https://www.nj.gov/treasury/taxation/lpt/GTRhistory.xlsx, linked from
   "General Tax Rates by County and Municipality" on the Division's Local
   Property Tax "Statistical Data" page,
   https://www.nj.gov/treasury/taxation/lpt/statdata.shtml, accessed Dec. 2,
   2026. The same 2025 general and effective tax rates are published in
   https://www.nj.gov/treasury/taxation/pdf/lpt/gtr/2025taxrates.pdf.
2. NJ Department of Community Affairs (DCA), Division of Local Government
   Services (DLGS), "2025 Property Tax Information" files, from
   https://www.nj.gov/dca/dlgs/resources/Property_Tax_info.shtml, accessed
   Dec. 2, 2026: the 2025 Abstract of Ratables (25abstract.xls, with its
   "Taxing Districts" sheet of fire and other special district taxes), the
   2025 Property Value Classification (25lirateables.xls, assessed value by
   property class), and the Municipal Tax Summary (25taxes.xls). These .xls
   files are extracted to CSVs by code/NJ/nj_extract_xls.py.

Method: Tier A, built from the 564 municipalities. Each municipality's real
property rate is its 2025 general levy (county, school, and municipal) plus
its fire district and garbage district taxes (levied separately from the
general tax rate), divided by its 2025 equalized (true) value from the 2025
State Equalization Table, i.e., using the Director's ratio of assessed to true
value promulgated Oct. 1, 2025 (user decision, Dec. 2026: the newer ratio
reflects current market values, so it better represents what a newly built
data center would pay). The county rate is the mean of municipal rates
weighted by commercial plus industrial (Class 4A + 4B) true value at the same
Oct. 1, 2025 ratio. New Jersey does not tax business personal
property (N.J.S.A. 54:4-1; only local exchange telephone equipment is taxed),
so the rule is case 3:
    avg_eff_prop_tax_rate = 0.2 * real property effective rate.
See data/NJ/README.md.

Comparison columns (not used in the rate): the same rate weighted by total
true value; the Division of Taxation's published effective rate without
special districts; and the rate using the older county equalization ratio
(promulgated Oct. 1, 2024, the tax year 2025 Chapter 123 ratio that the
Division of Taxation uses for its published 2025 effective rates), i.e.,
general tax rate x county ratio + district taxes / true value.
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
data_dir = os.path.join(proj_dir, "data", "NJ")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2025
STATE_FIPS = 34
N_COUNTIES = 21  # New Jersey has 21 counties
N_MUNIS = 564  # and 564 municipalities
OUT_FILE = f"cnty_prop_tax_rates_nj_{DATA_YEAR}.csv"
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# %%
# 1. Published 2025 general and effective tax rates (Division of Taxation).
# Rows 0-3 are headers. Each county's municipalities are followed by a blank
# row, which we drop. Column D is 2025. This workbook numbers municipalities
# alphabetically within each county, which differs from the official
# county/district codes used by the abstract in Middlesex and Monmouth (e.g.,
# Old Bridge is 1215 here and 1209 in the abstract), so we match on names.
def read_gtr(sheet, name):
    df = pd.read_excel(
        os.path.join(data_dir, "GTRhistory.xlsx"), sheet_name=sheet,
        header=None, skiprows=4, usecols="A:D",
        names=["county_uc", "gtr_code", "district", name],
        dtype={"county_uc": str, "gtr_code": str, "district": str},
    )
    df = df[df["gtr_code"].notna()].copy()
    df["gtr_code"] = df["gtr_code"].str.strip().str.zfill(4)
    df[name] = df[name].astype(np.float64)
    # Three former municipalities have no 2025 rate: Pine Valley (merged
    # into Pine Hill in 2022) and Princeton Borough and Township (merged into
    # Princeton in 2013).
    gone = df[name].isna()
    assert sorted(df.loc[gone, "district"]) == [
        "PINE VALLEY BORO", "PRINCETON BORO", "PRINCETON TWP"]
    return df[~gone].copy()


# The two sheets use the same codes. Keep the general rate sheet's names: the
# effective rate sheet still calls Woodland Park (1616) "West Paterson".
gtr_df = read_gtr("General Tax Rates 1997-2025", "gen_tax_rate_pub")
gtr_df = gtr_df.merge(
    read_gtr("Effective Tax Rates 1997-2025", "eff_tax_rate_pub")[
        ["gtr_code", "eff_tax_rate_pub"]],
    on="gtr_code", how="inner", validate="1:1",
)
assert len(gtr_df) == N_MUNIS
gtr_df["county"] = gtr_df["county_uc"].str.title()

# Abbreviated or differently spelled names in the workbook, mapped to the
# abstract's names, one fix per name.
GTR_FIXES = {
    "E RUTHERFORD BORO": "East Rutherford Borough",
    "HASBROUCK HGHTS BORO": "Hasbrouck Heights Borough",
    "SO HACKENSACK TWP": "South Hackensack Township",
    "UPPER SADDLE RIV BORO": "Upper Saddle River Borough",
    "NO HANOVER TWP": "North Hanover Township",
    "MT LAUREL TWP": "Mount Laurel Township",
    "MT HOLLY TWP": "Mount Holly Township",
    "MAPLE SHADE TWP": "Maple Shade Borough",
    "CHERRY HILL TWNSHP": "Cherry Hill Township",
    "SOUTH ORANGE VILLAGE TW": "South Orange Village",
    "ORANGE CITY TWP": "Orange City",
    "NORTH CALDWELL TWP": "North Caldwell Borough",
    "ESSEX FELLS TWP": "Essex Fells Borough",
    "CALDWELL BORO TWP": "Caldwell Borough",
    "GLEN RIDGE TWP": "Glen Ridge Borough",
    "SO HARRISON TWP": "South Harrison Township",
    "SPRING LAKE HEIGHTS BOR": "Spring Lake Heights Borough",
    "PARSIPPANY TR HLS TWP": "Parsippany Troy Hills Township",
    "DOVER TWP": "Toms River Township",  # renamed in 2006
    "PT PLEASANT BEACH BORO": "Point Pleasant Beach Borough",
    "LOWER ALLOWAY CREEK TWP": "Lower Alloways Creek Township",
    "SO BOUND BROOK BORO": "South Bound Brook Borough",
}
gtr_df["district"] = gtr_df["district"].str.strip().replace(GTR_FIXES)


def type_key(s):
    """Name key that keeps the municipal type (Egg Harbor City vs. Egg
    Harbor Twp): lower case, township -> twp, borough -> boro, 'city city'
    -> city, letters only."""
    s = s.lower().replace("-", " ")
    s = re.sub(r"\btownship\b", "twp", s)
    s = re.sub(r"\bborough\b", "boro", s)
    s = re.sub(r"\bcity city\b", "city", s)
    return re.sub(r"[^a-z]", "", s)


gtr_df["tkey"] = gtr_df["district"].map(type_key)
assert not gtr_df.duplicated(["county", "tkey"]).any()

print("DETAILS FOR gtr_df")
print(gtr_df.dtypes)
print(gtr_df.head(10))
print(gtr_df.tail(10))
print(gtr_df.describe())

# %%
# 2. Abstract of Ratables (DLGS compilation of the 21 county abstracts),
# extracted by nj_extract_xls.py. Columns used (abstract column numbers):
#   col_6   net valuation taxable (land, improvements, and telephone
#           machinery and equipment), assessed value
#   col_7   general tax rate per $100
#   col_8   county equalization ratio (percent)
#   col_11  net valuation for county tax apportionment (true value at the
#           county ratio, plus equalization adjustments and the assumed
#           equalized value of payments in lieu of taxes)
#   col_12D total levy on which the tax rate is computed (county, school,
#           and municipal purposes)
abs_df = pd.read_csv(
    os.path.join(data_dir, "25abstract_abstracts.csv"),
    usecols=["mcode", "municipality", "county", "col_5", "col_6", "col_7",
             "col_8", "col_11", "col_12D"],
    dtype={"mcode": str, "municipality": str, "county": str},
).rename(columns={
    "col_5": "telephone_me_val", "col_6": "net_val_taxable",
    "col_7": "gen_tax_rate", "col_8": "cnty_eq_ratio_pct",
    "col_11": "val_cnty_apport", "col_12D": "tot_levy",
})
assert len(abs_df) == N_MUNIS and abs_df["mcode"].is_unique

# 3. Property Value Classification: assessed value by class. Commercial
# (Class 4A) and Industrial (Class 4B) are the weights.
cls_df = pd.read_csv(
    os.path.join(data_dir, "25lirateables.csv"),
    usecols=["Muni Code", "Commercial Value", "Industrial Value",
             "Total Value"],
    dtype={"Muni Code": str},
).rename(columns={
    "Muni Code": "mcode", "Commercial Value": "comm_assess_val",
    "Industrial Value": "ind_assess_val", "Total Value": "land_impr_val",
})
assert len(cls_df) == N_MUNIS

# 4. DCA Municipal Tax Summary: the 2025 State Equalization Table ratio
# (Director's ratio promulgated Oct. 1, 2025) and equalized value, which give
# the main rate's denominator.
dca_df = pd.read_csv(
    os.path.join(data_dir, "25taxes_municipal_tax_summary.csv"),
    usecols=["MuniCode", "State Equalization Table Average Ratio",
             "CY Equalized Property Value (Pre-Appeal)",
             "CY Total EQ Rate (REAP Not Included)"],
    dtype={"MuniCode": str},
).rename(columns={
    "MuniCode": "mcode",
    "State Equalization Table Average Ratio": "state_eq_ratio_pct",
    "CY Equalized Property Value (Pre-Appeal)": "state_eq_val",
    "CY Total EQ Rate (REAP Not Included)": "dca_eq_rate",
})
assert len(dca_df) == N_MUNIS

abs_df["tkey"] = abs_df["municipality"].map(type_key)
muni_df = (
    abs_df.merge(gtr_df[["county", "tkey", "eff_tax_rate_pub",
                         "gen_tax_rate_pub"]],
                 on=["county", "tkey"], how="inner", validate="1:1")
    .merge(cls_df, on="mcode", how="inner", validate="1:1")
    .merge(dca_df, on="mcode", how="inner", validate="1:1")
)
assert len(muni_df) == N_MUNIS and not muni_df.isna().any().any()

# The published general rate is the abstract's general rate. The published
# effective rate is NOT exactly the general rate times the county ratio: it
# is the total levy divided by the net valuation for county tax
# apportionment (col_11), whose denominator also includes the assumed
# equalized value of PILOT (payment in lieu of tax) properties and other
# equalization adjustments. Those properties don't pay the general levy, so
# the published rate slightly understates the tax on a fully taxable
# property. The Oct. 1, 2024 comparison rate therefore uses general rate x
# county ratio, the tax per $1 of true value on property that is not abated,
# and the published rate is kept as another comparison.
assert np.allclose(muni_df["gen_tax_rate"], muni_df["gen_tax_rate_pub"],
                   atol=5e-4)
# This holds to 5e-4 everywhere except Nutley (Essex), whose published
# effective rate (2.426) is 1% above its abstract levy / col_11 (2.401),
# presumably a later revision of one of the two files.
pub_gap = (muni_df["tot_levy"] / muni_df["val_cnty_apport"] * 100
           - muni_df["eff_tax_rate_pub"]).abs()
assert muni_df.loc[pub_gap > 5e-4, "municipality"].tolist() == [
    "Nutley Township"]
implied = muni_df["gen_tax_rate"] * muni_df["cnty_eq_ratio_pct"] / 100
gap = muni_df["eff_tax_rate_pub"] / implied - 1
print("Published effective rate / (general rate x county ratio) - 1:")
print(gap.describe())
print(muni_df.assign(gap=gap).nsmallest(8, "gap")[
    ["municipality", "county", "gen_tax_rate", "cnty_eq_ratio_pct",
     "eff_tax_rate_pub", "gap"]].to_string())
assert (gap < 0.01).all()
# The general tax rate is the total levy divided by net valuation taxable.
lev_rate = muni_df["tot_levy"] / muni_df["net_val_taxable"] * 100
assert (np.abs(lev_rate - muni_df["gen_tax_rate"]) < 5e-3).all()

# %%
# 5. Special taxing districts (sheet "Taxing Districts" of the abstract).
# Fire district taxes (N.J.S.A. 40A:14-70 et seq.) and garbage district taxes
# are levied on all taxable property in the district but are NOT in the
# general tax rate, so we add them. Special improvement and business
# improvement districts (downtown commercial assessments), water districts
# (Chester's tiny district; Stillwater's flat fee per user), and Allamuchy's
# and Washington Borough's "S" districts (no ratables or budgets published)
# are left out.
td_df = pd.read_csv(os.path.join(data_dir,
                                 "25abstract_taxing_districts.csv"))
dist = td_df["district"]
is_fire = dist.str.contains(r"Fire|^F\d|^#\d", regex=True)
is_garb = dist.str.contains(r"Garb|^G\d", regex=True)
td_df["kind"] = np.select([is_fire, is_garb], ["fire", "garbage"],
                          default="other")
print("Special taxing districts by kind:")
print(td_df["kind"].value_counts())
print("Left out (kind = other):")
print(td_df.loc[td_df["kind"] == "other",
                ["county", "municipality", "district"]].to_string())
# Allamuchy's garbage district (G01) charges a flat fee of $223.69 per unit,
# not an ad valorem tax, so it is left out too.
flat = td_df["tax_rate"].astype(str).str.contains("Flat|flat")
print("Flat-fee districts left out:")
print(td_df.loc[flat, ["county", "municipality", "district", "tax_rate"]])
td_df = td_df[(td_df["kind"] != "other") & ~flat].copy()

# Match district municipalities to municipality codes. The sheet uses short
# names ("Buena Vista Twp", "Parsippany"). Strip type words and punctuation,
# match within county, and fix one at a time the names that are ambiguous
# after stripping (a borough and a township of the same name) or spelled
# differently.
TD_FIXES = {
    ("Burlington", "Bordentown Twp"): "0304",
    ("Burlington", "Burlington Twp"): "0306",
    ("Camden", "Berlin Twp"): "0406",
    ("Camden", "Gloucester Twp"): "0415",
    ("Mercer", "Hopewell Boro"): "1105",
    ("Mercer", "Hopewell Twp"): "1106",
    ("Monmouth", "Freehold Twp"): "1316",
    ("Monmouth", "Neptune Twp"): "1334",
    ("Morris", "Mt. Olive"): "1427",  # Mount Olive Township
    ("Morris", "Parsippany"): "1429",  # Parsippany-Troy Hills Township
    ("Ocean", "Plumstead Twp"): "1523",  # Plumsted Township
    ("Warren", "Washington Twp"): "2122",
}


def name_key(s):
    s = re.sub(r"\b(twp|township|boro|borough|city|town|village|of)\b", "",
               s.lower())
    return re.sub(r"[^a-z]", "", s)


muni_df["key"] = muni_df["municipality"].map(name_key)
keys = muni_df.loc[~muni_df.duplicated(["county", "key"], keep=False),
                   ["county", "key", "mcode"]]
td_df["key"] = td_df["municipality"].map(name_key)
td_df = td_df.merge(keys, on=["county", "key"], how="left",
                    validate="m:1")
fix = pd.Series([TD_FIXES.get((c, m)) for c, m in
                 zip(td_df["county"], td_df["municipality"])],
                index=td_df.index)
assert td_df.loc[fix.notna(), "mcode"].isna().all()
td_df["mcode"] = td_df["mcode"].fillna(fix)
assert td_df["mcode"].notna().all(), td_df[td_df["mcode"].isna()]

# Budgets are the district taxes to be raised. One fire district (Washington
# Twp, Warren, F01) publishes only its rate: we apply that rate (per $100 of
# assessed value) to the whole township's net valuation taxable.
td_df["ratables"] = pd.to_numeric(td_df["ratables"], errors="coerce")
td_df["budget"] = pd.to_numeric(td_df["budget"], errors="coerce")
td_df["tax_rate"] = pd.to_numeric(td_df["tax_rate"], errors="coerce")
td_df = td_df.merge(muni_df[["mcode", "net_val_taxable"]], on="mcode",
                    how="left", validate="m:1")
no_budget = td_df["budget"].isna()
print("Districts with a rate but no budget:")
print(td_df.loc[no_budget, ["county", "municipality", "district",
                            "tax_rate"]].to_string())
assert no_budget.sum() == 1
td_df.loc[no_budget, "budget"] = (
    td_df.loc[no_budget, "tax_rate"] / 100
    * td_df.loc[no_budget, "net_val_taxable"]
)
sd_df = td_df.groupby("mcode", as_index=False).agg(
    fire_levy=("budget", lambda x: x[td_df.loc[x.index, "kind"] == "fire"]
               .sum()),
    garbage_levy=("budget", lambda x: x[td_df.loc[x.index, "kind"]
                                        == "garbage"].sum()),
    sd_ratables=("ratables", "sum"),
)
muni_df = muni_df.merge(sd_df, on="mcode", how="left", validate="1:1")
for c in ["fire_levy", "garbage_levy", "sd_ratables"]:
    muni_df[c] = muni_df[c].fillna(0.0)
muni_df["sd_levy"] = muni_df["fire_levy"] + muni_df["garbage_levy"]
# Coverage check: district ratables should not exceed the municipality's
# net valuation taxable (fire and garbage districts may overlap, so compare
# fire districts only).
fire_rat = td_df[td_df["kind"] == "fire"].groupby("mcode")["ratables"].sum()
cov = (fire_rat / muni_df.set_index("mcode")["net_val_taxable"]).dropna()
print("Fire district ratables / net valuation taxable:")
print(cov.describe())
assert (cov < 1.02).all()
print(f"Municipalities with fire or garbage district taxes: "
      f"{(muni_df['sd_levy'] > 0).sum()}; total ${muni_df['sd_levy'].sum():,.0f}"
      f" ({muni_df['sd_levy'].sum() / muni_df['tot_levy'].sum():.2%} of "
      "general levies)")

# %%
# Municipal real property effective rates (per $1 of market value).
# Main rate (Oct. 1, 2025 State Equalization Table ratio):
#   eff_rate_muni_steq = (general levy + special district taxes)
#                        / State Equalization Table true value
# Comparison (Oct. 1, 2024 county ratio, tax year 2025 Chapter 123):
#   true value (county ratio) = net valuation taxable / county ratio
#   eff_rate_gen  = general tax rate / 100 x county ratio
#   eff_rate_sd   = special district taxes / true value
#   eff_rate_muni = eff_rate_gen + eff_rate_sd
muni_df["cnty_eq_ratio"] = muni_df["cnty_eq_ratio_pct"] / 100
muni_df["true_val"] = muni_df["net_val_taxable"] / muni_df["cnty_eq_ratio"]
muni_df["ci_assess_val"] = (muni_df["comm_assess_val"]
                            + muni_df["ind_assess_val"])
muni_df["ci_true_val"] = muni_df["ci_assess_val"] / muni_df["cnty_eq_ratio"]
muni_df["eff_rate_gen"] = (muni_df["gen_tax_rate"] / 100
                           * muni_df["cnty_eq_ratio"])
muni_df["eff_rate_pub"] = muni_df["eff_tax_rate_pub"] / 100
muni_df["eff_rate_sd"] = muni_df["sd_levy"] / muni_df["true_val"]
muni_df["eff_rate_muni"] = muni_df["eff_rate_gen"] + muni_df["eff_rate_sd"]
# Main rate: the same taxes over the newer (Oct. 1, 2025) equalized value.
assert (muni_df["state_eq_val"] > 0).all()
assert (muni_df["state_eq_ratio_pct"] > 0).all()
muni_df["state_eq_ratio"] = muni_df["state_eq_ratio_pct"] / 100
muni_df["ci_true_val_steq"] = (muni_df["ci_assess_val"]
                               / muni_df["state_eq_ratio"])
muni_df["eff_rate_gen_steq"] = muni_df["tot_levy"] / muni_df["state_eq_val"]
muni_df["eff_rate_sd_steq"] = muni_df["sd_levy"] / muni_df["state_eq_val"]
muni_df["eff_rate_muni_steq"] = (muni_df["eff_rate_gen_steq"]
                                 + muni_df["eff_rate_sd_steq"])
# DCA's CY Total EQ Rate is total levy / State Equalization Table value.
assert np.allclose(muni_df["tot_levy"] / muni_df["state_eq_val"] * 100,
                   muni_df["dca_eq_rate"], atol=5e-3)

print("DETAILS FOR muni_df")
print(muni_df.dtypes)
print(muni_df[["municipality", "county", "gen_tax_rate", "cnty_eq_ratio",
               "eff_rate_gen", "eff_rate_sd", "eff_rate_muni",
               "ci_true_val"]].describe())
print("Highest municipal real property effective rates:")
print(muni_df.nlargest(8, "eff_rate_muni_steq")[
    ["municipality", "county", "gen_tax_rate", "state_eq_ratio_pct",
     "eff_rate_muni_steq", "ci_true_val_steq"]].to_string())
print("Municipalities with the largest special district add-on:")
print(muni_df.nlargest(8, "eff_rate_sd")[
    ["municipality", "county", "sd_levy", "true_val", "eff_rate_sd"]]
    .to_string())
print(f"Municipalities with no commercial or industrial value: "
      f"{(muni_df['ci_assess_val'] <= 0).sum()}")

# %%
# Aggregate to counties: weighted means of municipal rates, weighted by
# commercial + industrial true value (main) or total true value (comparison),
# each at the same equalization ratio as the rate.
def wmean(g, col, w):
    return np.average(g[col], weights=g[w])


rows = []
for cnty, g in muni_df.groupby("county"):
    rows.append({
        "county_name": cnty,
        "n_munis": len(g),
        "tot_levy": g["tot_levy"].sum(),
        "sd_levy": g["sd_levy"].sum(),
        "net_val_taxable": g["net_val_taxable"].sum(),
        "state_eq_val": g["state_eq_val"].sum(),
        "ci_assess_val": g["ci_assess_val"].sum(),
        "ci_true_val_steq": g["ci_true_val_steq"].sum(),
        "ci_share_true_val": (g["ci_true_val_steq"].sum()
                              / g["state_eq_val"].sum()),
        "eff_rate_gen_ci_wtd": wmean(g, "eff_rate_gen_steq",
                                     "ci_true_val_steq"),
        "eff_rate_sd_ci_wtd": wmean(g, "eff_rate_sd_steq",
                                    "ci_true_val_steq"),
        "real_rate_ci_wtd": wmean(g, "eff_rate_muni_steq",
                                  "ci_true_val_steq"),
        "real_rate_tv_wtd": wmean(g, "eff_rate_muni_steq", "state_eq_val"),
        "true_val_ch123": g["true_val"].sum(),
        "ci_true_val_ch123": g["ci_true_val"].sum(),
        "real_rate_ch123_ci_wtd": wmean(g, "eff_rate_muni", "ci_true_val"),
        "eff_rate_pub_ci_wtd": wmean(g, "eff_rate_pub", "ci_true_val"),
    })
cnty_df = pd.DataFrame(rows)
assert len(cnty_df) == N_COUNTIES
assert cnty_df["n_munis"].sum() == N_MUNIS
# Total-true-value weighting = county (levies + district taxes) / true value.
assert np.allclose(cnty_df["real_rate_tv_wtd"],
                   (cnty_df["tot_levy"] + cnty_df["sd_levy"])
                   / cnty_df["state_eq_val"], rtol=1e-3)
# The comparison rates go into the output as data center rates (x 0.2), so
# they compare directly with avg_eff_prop_tax_rate.
for c in ["real_rate_tv_wtd", "real_rate_ch123_ci_wtd"]:
    cnty_df[c.replace("real_rate", "dc_rate")] = 0.2 * cnty_df[c]
cnty_df["dc_rate_pub_ci_wtd"] = 0.2 * cnty_df["eff_rate_pub_ci_wtd"]

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.to_string())
print(cnty_df.describe())

# %%
# 20/80 rule, case 3: New Jersey does not tax business tangible personal
# property (N.J.S.A. 54:4-1; machinery and equipment used in business are
# personal property, N.J.S.A. 54:4-1.15, -1.16), so assess_ratio_pers = 0.
# The real property rate is already per dollar of market (true) value, so
# assess_ratio_real = 1.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=1.0, tax_rate_real="real_rate_ci_wtd",
    assess_ratio_pers=0.0, tax_rate_pers="real_rate_ci_wtd",
)

# %%
# Attach Census county populations (pop_county), append the
# population-weighted "Statewide" row, and order the columns. As in every
# state file, the Statewide row holds population-weighted means, so its
# counts and dollar totals are not state totals.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=["n_munis", "tot_levy", "sd_levy", "net_val_taxable",
            "state_eq_val", "ci_assess_val", "ci_true_val_steq",
            "ci_share_true_val", "eff_rate_gen_ci_wtd", "eff_rate_sd_ci_wtd",
            "real_rate_ci_wtd", "real_rate_tv_wtd", "true_val_ch123",
            "ci_true_val_ch123", "real_rate_ch123_ci_wtd",
            "eff_rate_pub_ci_wtd", "dc_rate_tv_wtd", "dc_rate_ch123_ci_wtd",
            "dc_rate_pub_ci_wtd"],
)

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
cty = cnty_df.iloc[:-1]
print(f"Median county data center rate: "
      f"{cty['avg_eff_prop_tax_rate'].median():.4%}")
tv = (muni_df["tot_levy"].sum() + muni_df["sd_levy"].sum()) \
    / muni_df["state_eq_val"].sum()
print(f"State real property rate, all taxes / true value: {tv:.4%}")
print(f"State real property rate, C+I true value weighted: "
      f"{np.average(muni_df['eff_rate_muni_steq'], weights=muni_df['ci_true_val_steq']):.4%}")
tv_old = (muni_df["tot_levy"].sum() + muni_df["sd_levy"].sum()) \
    / muni_df["true_val"].sum()
print(f"Same, Oct. 1, 2024 county ratio: {tv_old:.4%}")
print("Main vs. comparison data center rates (percent):")
print(cnty_df[["county_name", "avg_eff_prop_tax_pct"]].assign(
    tv_wtd=cnty_df["dc_rate_tv_wtd"] * 100,
    ch123=cnty_df["dc_rate_ch123_ci_wtd"] * 100,
    pub=cnty_df["dc_rate_pub_ci_wtd"] * 100,
    sd_add=cnty_df["eff_rate_sd_ci_wtd"] * 20,
).to_string())

# %%
# Save this DataFrame as a csv file in the data/NJ directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/NJ/{OUT_FILE}")
# Then run the cross-state check from the repo root:
#   uv run python code/all/cross_state_stats.py --state NJ

# %%
