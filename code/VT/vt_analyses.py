"""
Code for replicating analyses for Vermont (VT) in DataCenterAtlas.org

Calculates average effective property tax rates by county for fiscal year
2026 (FY2026, July 1, 2025 - June 30, 2026; tax rates applied to the April 1,
2025 grand list) from the Vermont Department of Taxes, Division of Property
Valuation and Review (PVR), "PVR Annual Report Data: 2025" town-level Excel
files, https://tax.vermont.gov/data-and-statistics/pvr-annual-report-data/2025,
accessed Dec. 2, 2026. All files are saved unmodified in data/VT/:
- 2025-tax-rates-taxes-and-tax-rates-by-county.xlsx: "Tax Rates: Taxes and
  Tax Rates by County". One row per town (District ID 0) with the
  nonhomestead education, municipal, and local agreement tax rates as applied
  to tax bills (dollars per $100 of listed value), plus one row per
  sub-municipal district (incorporated villages, fire, police, highway, and
  downtown districts) with the district taxes collected.
- 2025-education-and-municipal-listed-and-equalized-grand-list-by-town.xlsx:
  each town's common level of appraisal (CLA = listed / market value, %) and
  active-TIF flag.
- 2025-education-and-municipal-listed-values-and-equalized-values-by-
  category-town.xlsx: listed and equalized education value by property
  category, used for the commercial (C) + industrial (I) value weights and
  the C+I assessment ratio (listed / equalized C+I value).
- 2025-personal-property-taxation-in-vermont.xlsx: municipal listed value of
  business machinery and equipment (M&E) and inventory by town. A town with
  positive M&E value taxes M&E; the others have voted to exempt it.
- 2025-tax-rates-effective-tax-rates-by-county.xlsx: PVR's published
  effective (CLA-adjusted) rates by town, used only as a cross-check.

Method: Tier B/D hybrid, built from town tax rates. For town t (all rates
per dollar of market value):
    eff_real_t = AR_CI_t * (nonhomestead ed rate_t + municipal rate_t
                            + local agreement rate_t + district add-on_t) / 100
AR_CI_t is the town's listed / equalized value of C+I property (PVR's
applied ratio for those categories; the CLA if the town has none).
    eff_pers_t = 1 * (municipal rate_t + local agreement rate_t
                      + district add-on_t) / 100   if town t taxes M&E
               = 0                                  otherwise
The education property tax does not apply to business machinery, equipment,
or inventory (32 V.S.A. Sec. 5401(10)(D)), and towns may exempt M&E from the
municipal tax by vote. Personal property is listed at fair market value
(PVR's equalization takes it at its listed value), so AR_pers = 1. The
district add-on is each town's sub-municipal district taxes divided by its
municipal grand list (the coverage-weighted average district rate). County
taxes are paid by towns out of their municipal taxes, so they are already in
the municipal rate. County rates are averages over towns weighted by each
town's equalized commercial + industrial value. 20/80 rule: case 2.
See data/VT/README.md.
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
data_dir = os.path.join(proj_dir, "data", "VT")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2026  # FY2026 (2025 grand list); FY end-year convention
GL_YEAR = 2025  # grand list (tax) year in the PVR files
STATE_FIPS = 50
N_COUNTIES = 14  # Vermont has 14 counties
N_TOWNS = 260  # town rows in the PVR tax rate file
N_ME_TOWNS = 42  # PVR 2026 Annual Report, Table 5: towns that tax M&E in 2025
OUT_FILE = f"cnty_prop_tax_rates_vt_{DATA_YEAR}.csv"
RATES_FILE = "2025-tax-rates-taxes-and-tax-rates-by-county.xlsx"
CLA_FILE = "2025-education-and-municipal-listed-and-equalized-grand-list-by-town.xlsx"
CAT_FILE = (
    "2025-education-and-municipal-listed-values-and-equalized-values-by-"
    "category-town.xlsx"
)
PP_FILE = "2025-personal-property-taxation-in-vermont.xlsx"
EFF_FILE = "2025-tax-rates-effective-tax-rates-by-county.xlsx"
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# %%
# Tax rates file. Row 1 is a title and row 2 the column names. Each town has
# one row with District ID 0 (town-wide rates and grand lists) and one row
# per sub-municipal district (district taxes collected and district rate).
# Rates are dollars per $1 of grand list = per $100 of listed value.
rates_raw = pd.read_excel(
    os.path.join(data_dir, RATES_FILE),
    sheet_name="TaxRates",
    header=1,
    usecols=[
        "Tax Year", "County Name", "Town Code", "Town Name", "District ID",
        "Municipal Grand List", "Nonhomestead Tax Rate", "Municipal Tax Rate",
        "Local Agreement Tax Rate", "Sub-Municipal District Taxes Collected",
    ],
    dtype={"County Name": str, "Town Name": str},
)
assert (rates_raw["Tax Year"] == GL_YEAR).all()
town = rates_raw[rates_raw["District ID"] == 0].copy()
dist = rates_raw[rates_raw["District ID"] != 0].copy()
assert len(town) == N_TOWNS and town["Town Code"].is_unique
dist_taxes = (
    dist.groupby("Town Code")["Sub-Municipal District Taxes Collected"].sum()
    .rename("subdist_taxes")
)
town = town.merge(dist_taxes, left_on="Town Code", right_index=True,
                  how="left")
town["subdist_taxes"] = town["subdist_taxes"].fillna(0.0)
town = town.rename(columns={
    "County Name": "county_name", "Town Code": "town_code",
    "Town Name": "town_name", "Municipal Grand List": "muni_grand_list",
    "Nonhomestead Tax Rate": "nonhs_ed_rate",
    "Municipal Tax Rate": "muni_rate",
    "Local Agreement Tax Rate": "local_agree_rate",
}).drop(columns=["Tax Year", "District ID",
                 "Sub-Municipal District Taxes Collected"])
town["county_name"] = town["county_name"].str.strip()
# Coverage-weighted sub-municipal district rate per $100 of listed value:
# district taxes / town municipal grand list (grand list = 1% of listed value)
town["subdist_rate"] = town["subdist_taxes"] / town["muni_grand_list"]
assert town["muni_grand_list"].gt(0).all()

print("DETAILS FOR town (tax rates)")
print(town.dtypes)
print(town.head(10))
print(town.describe())

# %%
# Common level of appraisal (CLA, %) by town. Rows 3-263 are towns, including
# the six Essex County Unified Towns and Gores (each listed with the unified
# CLA) and one combined "Essex County Unified UTG" row that the merge below
# drops. The trailing rows are footnotes, dropped by the Tax Year filter.
cla = pd.read_excel(
    os.path.join(data_dir, CLA_FILE),
    sheet_name="COD_CLA_EEGL",
    header=1,
    usecols=["Tax Year", "Town Code", "CLA",
             "Active TIF District (1=TIF District)*"],
)
cla = cla[pd.to_numeric(cla["Tax Year"], errors="coerce") == GL_YEAR].copy()
cla["town_code"] = cla["Town Code"].astype(np.int64)
cla = cla.rename(columns={
    "CLA": "cla_pct", "Active TIF District (1=TIF District)*": "tif"
})[["town_code", "cla_pct", "tif"]]

# Listed and equalized education value by category. The equalized value of
# commercial (C) + industrial (I) property is the town weight, and listed /
# equalized C+I value (the "Applied Ratio" PVR's equalization study assigns
# to those categories) is the real property assessment ratio. Listed value
# includes the TIF excess, to match the equalized value. Footnote row dropped
# by the filter.
cat = pd.read_excel(
    os.path.join(data_dir, CAT_FILE),
    sheet_name="LVEQbyCAT",
    header=1,
    usecols=["Tax Year", "Town Code", "Category Code",
             "Education Listed Value (Including TIF)*",
             "Equalized Education Value"],
)
cat = cat[pd.to_numeric(cat["Tax Year"], errors="coerce") == GL_YEAR].copy()
cat["town_code"] = cat["Town Code"].astype(np.int64)
ci_val = (
    cat[cat["Category Code"].isin(["C", "I"])]
    .groupby("town_code")["Equalized Education Value"].sum()
    .rename("eq_ci_val")
)
ci_listed = (
    cat[cat["Category Code"].isin(["C", "I"])]
    .groupby("town_code")["Education Listed Value (Including TIF)*"].sum()
    .rename("listed_ci_val")
)
tot_val = (
    cat.groupby("town_code")["Equalized Education Value"].sum()
    .rename("eq_tot_val")
)

# Business personal property on the municipal grand list. Rows 1-2 are a
# title and a note; row 3 holds the column names.
pp = pd.read_excel(
    os.path.join(data_dir, PP_FILE),
    sheet_name="PPTaxation",
    header=2,
    names=["town_code", "town_name_pp", "ed_cable_val", "muni_cable_val",
           "muni_inventory_val", "muni_me_val"],
    dtype={"town_code": np.int64, "town_name_pp": str},
)
assert len(pp) == N_TOWNS and pp["town_code"].is_unique
pp["taxes_me"] = (pp["muni_me_val"] > 0).astype(np.int64)
assert pp["taxes_me"].sum() == N_ME_TOWNS, "M&E town count != PVR Table 5"

# PVR effective rates (cross-check only)
eff = pd.read_excel(
    os.path.join(data_dir, EFF_FILE),
    sheet_name="EFT2025",
    header=1,
    usecols=["Tax Year", "Town Code", "School Effective Tax Rate Nonhomestead",
             "Local Agreement Effective Tax Rate",
             "Municipal Effective Tax Rate"],
)
eff = eff[pd.to_numeric(eff["Tax Year"], errors="coerce") == GL_YEAR].copy()
eff["town_code"] = eff["Town Code"].astype(np.int64)
eff = eff.drop(columns=["Tax Year", "Town Code"])
# The six Essex County Unified Towns and Gores show "-" (PVR reports them
# only in the combined UTG row); they are skipped in the cross-check.
EFF_COLS = [c for c in eff.columns if c != "town_code"]
for c in EFF_COLS:
    eff[c] = pd.to_numeric(eff[c].replace("-", np.nan))

# %%
# Merge everything onto the 260 town rows
town = town.merge(cla, on="town_code", how="left", validate="1:1")
town = town.merge(ci_val, left_on="town_code", right_index=True, how="left")
town = town.merge(ci_listed, left_on="town_code", right_index=True,
                  how="left")
town = town.merge(tot_val, left_on="town_code", right_index=True, how="left")
town = town.merge(pp[["town_code", "muni_me_val", "taxes_me"]],
                  on="town_code", how="left", validate="1:1")
town = town.merge(eff, on="town_code", how="left", validate="1:1")
assert len(town) == N_TOWNS
assert not town.drop(columns=EFF_COLS).isna().any().any(), (
    "NaNs after town merge"
)
assert town[EFF_COLS].isna().any(axis=1).sum() == 6  # Essex UTG members

# Town effective rates per dollar of market value. AR_real is the C+I
# applied ratio; the few towns with no C+I property (zero weight) use the CLA.
town["cla"] = town["cla_pct"] / 100
town["ar_real_town"] = np.where(
    town["eq_ci_val"] > 0,
    town["listed_ci_val"] / town["eq_ci_val"].where(town["eq_ci_val"] > 0, 1),
    town["cla"],
)
town["muni_tot_rate"] = (
    town["muni_rate"] + town["local_agree_rate"] + town["subdist_rate"]
)
town["eff_real_town"] = (
    town["ar_real_town"] * (town["nonhs_ed_rate"] + town["muni_tot_rate"])
    / 100
)
# Comparison versions: no sub-municipal districts; CLA instead of C+I ratio
town["eff_real_town_nodist"] = town["ar_real_town"] * (
    town["nonhs_ed_rate"] + town["muni_rate"] + town["local_agree_rate"]
) / 100
town["eff_real_town_cla"] = (
    town["cla"] * (town["nonhs_ed_rate"] + town["muni_tot_rate"]) / 100
)
town["tax_rate_pers_town"] = town["taxes_me"] * town["muni_tot_rate"] / 100

# Cross-check against PVR's published effective rates (per $100 of market
# value; PVR rounds to 4 decimals and uses an unrounded CLA). PVR's school
# nonhomestead effective rate is the nonhomestead rate x CLA except in TIF
# towns, where PVR divides by an equalized value that includes the TIF
# excess, so only non-TIF towns are checked. PVR's municipal effective rate is
# municipal taxes / equalized municipal grand list, which includes business
# personal property and utility property at their own ratios, so it is not
# comparable to rate x CLA and is not checked.
pvr_nh = town["School Effective Tax Rate Nonhomestead"]
ours_nh = town["cla"] * town["nonhs_ed_rate"]
chk = pvr_nh.notna() & (town["tif"] == 0)
assert np.allclose(ours_nh[chk], pvr_nh[chk], atol=0.002), (
    town.loc[chk & ~np.isclose(ours_nh, pvr_nh, atol=0.002), "town_name"]
)
print(f"Nonhomestead check: {chk.sum()} non-TIF towns, max |diff| = "
      f"{(ours_nh - pvr_nh)[chk].abs().max():.5f} per $100")

print("DETAILS FOR merged town")
print(town[["county_name", "town_name", "cla_pct", "nonhs_ed_rate",
            "muni_rate", "subdist_rate", "taxes_me", "eq_ci_val",
            "eff_real_town", "tax_rate_pers_town"]].describe())
print("Towns that tax business M&E:")
print(town.loc[town["taxes_me"] == 1,
               ["county_name", "town_name", "muni_me_val",
                "tax_rate_pers_town"]].to_string())

# %%
# Aggregate towns to counties, weighting by equalized commercial + industrial
# value (w). The county real assessment ratio is the w-weighted CLA and the
# county real tax rate is the w-weighted effective rate divided by it, so
# assess_ratio_real * tax_rate_real = the w-weighted effective real rate.
def wavg(g, col, wcol):
    return float(np.average(g[col], weights=g[wcol]))


rows = []
for cname, g in town.groupby("county_name", sort=True):
    assert g["eq_ci_val"].sum() > 0, cname
    eff_real = wavg(g, "eff_real_town", "eq_ci_val")
    ar_real = wavg(g, "ar_real_town", "eq_ci_val")
    me_share = float(
        g.loc[g["taxes_me"] == 1, "eq_ci_val"].sum() / g["eq_ci_val"].sum()
    )
    rows.append({
        "county_name": cname,
        "n_towns": len(g),
        "n_towns_tax_me": int(g["taxes_me"].sum()),
        "eq_ci_val": g["eq_ci_val"].sum(),
        "eq_tot_val": g["eq_tot_val"].sum(),
        "muni_me_val": g["muni_me_val"].sum(),
        "me_taxing_ci_share": me_share,
        "wtd_nonhs_ed_rate_listed": wavg(g, "nonhs_ed_rate", "eq_ci_val"),
        "wtd_muni_rate_listed": wavg(g, "muni_rate", "eq_ci_val"),
        "wtd_subdist_rate_listed": wavg(g, "subdist_rate", "eq_ci_val"),
        "cla_wtd": wavg(g, "cla", "eq_ci_val"),
        "ar_real_ci_wtd": ar_real,
        "tax_rate_real_listed": eff_real / ar_real,
        "tax_rate_pers_listed": wavg(g, "tax_rate_pers_town", "eq_ci_val"),
        "eff_rate_real_nodist": wavg(g, "eff_real_town_nodist", "eq_ci_val"),
        "eff_rate_real_cla": wavg(g, "eff_real_town_cla", "eq_ci_val"),
        "eff_rate_real_totval_wtd": wavg(g, "eff_real_town", "eq_tot_val"),
        "eff_rate_pers_totval_wtd": wavg(g, "tax_rate_pers_town",
                                         "eq_tot_val"),
    })
cnty_df = pd.DataFrame(rows)
assert len(cnty_df) == N_COUNTIES
assert cnty_df["n_towns"].sum() == N_TOWNS
assert cnty_df["n_towns_tax_me"].sum() == N_ME_TOWNS

# 20/80 rule, case 2: real property pays the nonhomestead education tax plus
# municipal taxes on CLA-adjusted value; business M&E pays only municipal
# taxes, at listed = market value, and only where the town taxes M&E.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real="ar_real_ci_wtd", tax_rate_real="tax_rate_real_listed",
    assess_ratio_pers=1.0, tax_rate_pers="tax_rate_pers_listed",
)
# Comparison only: towns weighted by total equalized education value
cnty_df["avg_eff_rate_totval_wtd"] = (
    cnty_df["real_share"] * cnty_df["eff_rate_real_totval_wtd"]
    + cnty_df["pers_share"] * cnty_df["eff_rate_pers_totval_wtd"]
)

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.to_string())

# %%
# Attach Census county populations (pop_county), put the columns in the
# standard order, and append the population-weighted "Statewide" row.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=[
        "n_towns", "n_towns_tax_me", "eq_ci_val", "eq_tot_val", "muni_me_val",
        "me_taxing_ci_share", "wtd_nonhs_ed_rate_listed",
        "wtd_muni_rate_listed", "wtd_subdist_rate_listed", "cla_wtd", "ar_real_ci_wtd",
        "tax_rate_real_listed", "tax_rate_pers_listed",
        "eff_rate_real_nodist", "eff_rate_real_cla",
        "eff_rate_real_totval_wtd",
        "eff_rate_pers_totval_wtd", "avg_eff_rate_totval_wtd",
    ],
)

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
print(
    "Median county data center rate: "
    f"{cnty_df['avg_eff_prop_tax_rate'].iloc[:-1].median():.4%}"
)

# %%
# Save this DataFrame as a csv file in the data/VT directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/VT/{OUT_FILE}")

# %%
