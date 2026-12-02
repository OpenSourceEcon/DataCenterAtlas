"""
Code for replicating analyses for Nebraska (NE) in DataCenterAtlas.org

Calculates average effective property tax rates by county for tax year 2025
(January 1, 2025 valuation date; levies certified in fall 2025; taxes payable
in 2026) from Nebraska Department of Revenue (DOR), Property Assessment
Division, "2025 Annual Report"
(https://revenue.nebraska.gov/PAD/2025-annual-report-property-assessment-division,
accessed Dec. 2, 2026), the newest annual report published. Files, all saved
unmodified in data/NE/ from
https://revenue.nebraska.gov/sites/default/files/doc/pad/research/annual-reports/2025/:
- "annrpt2025 table 19.xlsx" (Excel/annrpt2025%20table%2019.xlsx): Table 19,
  "2025 Value & Taxes Levied by Taxing Subdivision & by Property Type", one
  sheet per county. The main source: value and taxes levied for
  "COMMERCIAL, INDUST., & MINERAL" real property and "COMMERCIAL & INDUST.
  EQUIP." personal property, plus taxes by taxing subdivision type.
- "annrpt2025 table 28A and 28B.xlsx" (Excel/...): Table 28A, "Real Property
  Tax Credit History of Funds and Tax Credit Rates" (2025 non-agland credit
  rate), and Table 28B (School District Property Tax Relief Credit funding).
- annrpt2025_table27A.csv and annrpt2025_table27B.csv, extracted from
  "annrpt2025 table 27A.pdf" (2025 Property Tax Credit by county) and
  "annrpt2025 table 27B.pdf" (School District Property Tax Relief Credit by
  county) by code/NE/ne_extract_pdfs.py.
- annrpt2025_table7.csv, extracted from "annrpt2025 table 7.pdf" (2025
  Taxable Value, Property Taxes Levied, and Average Property Tax Rate by
  County) by code/NE/ne_extract_pdfs.py; a cross-check and comparison rate.

Method: Tier B (taxes levied / taxable value by property class), 20/80 rule
case 1 in law. Nebraska assesses commercial real property at 100% of actual
(market) value (Neb. Rev. Stat. 77-201(1)) and taxable tangible personal
property at 100% of net book value (77-201(4), 77-120), and every levy applies
to both classes. For county i:

  tau_real_i = (commercial/industrial real taxes levied
                / commercial/industrial real value)
               - Real Property Tax Credit rate (statewide non-agland, 28A)
               - School District Property Tax Relief Credit_i / real value_i
  tau_pers_i = commercial & industrial equipment taxes levied
               / commercial & industrial equipment value
  rate_i = 0.2 * 1.0 * tau_real_i + 0.8 * 1.0 * tau_pers_i

The two real property credits are applied automatically on every real
property tax statement by statute (77-4209 to 77-4212; 77-7301 to 77-7305),
so they pass the incentive test (see data/NE/README.md). Taxes levied in the
DOR tables are before both credits. The class tax rates are the same levies
weighted by where each class's value sits in the county. See data/NE/README.md.
"""
# %%
# Import packages
import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import openpyxl

# %%
# Set up some directory paths
proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "NE")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2025
STATE_FIPS = 31
N_COUNTIES = 93  # Nebraska has 93 counties
OUT_FILE = f"cnty_prop_tax_rates_ne_{DATA_YEAR}.csv"
T19_FILE = "annrpt2025 table 19.xlsx"
T28_FILE = "annrpt2025 table 28A and 28B.xlsx"
# Commercial real property and business personal property are both taxed at
# 100% of value (actual value and net book value), so AR = 1 for both.
AR_REAL = 1.0
AR_PERS = 1.0
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# %%
# Read Table 19. Each county sheet ("01Adams" ... "93York") has the same
# layout (0-based row indices from openpyxl): row 1 has the county number
# and "<NAME> COUNTY"; rows 4-7 have the 2025 levels of value in the 5th and
# 6th non-empty cells; rows 13-21 are taxing subdivisions A-I (value, taxes,
# average rate per $100, share); row 23 is the county total; rows 28-35 are
# property types A-H (value, taxes, average rate per $100, share).
SUBDIV = {
    "TOWNSHIPS": "township", "MISCELLANEOUS DISTRICTS": "misc_dist",
    "FIRE DISTRICTS": "fire_dist", "EDUCATIONAL SERVICE UNITS": "esu",
    "NATURAL RESOURCE DISTRICTS": "nrd", "COMMUNITY COLLEGE": "comm_coll",
    "COUNTY": "county", "CITY OR VILLAGE": "city", "SCHOOL DISTRICTS *":
    "school",
}
PTYPE = {
    "RAILROADS": "railroad", "PUBLIC SERVIC ENTITIES": "pub_serv",
    "COMMERCIAL & INDUST. EQUIP.": "comm_equip",
    "AGRIC. MACHINERY & EQUIP.": "ag_mach",
    "AG-OUTBLDG & FARM SITE LAND": "ag_outbldg",
    "AGRICULTURAL LAND": "ag_land",
    "COMMERCIAL, INDUST., &MINERAL": "comm_real",
    "RESIDENTIAL **": "resid",
}
wb = openpyxl.load_workbook(
    os.path.join(data_dir, T19_FILE), read_only=True, data_only=True
)
recs = []
for ws in wb.worksheets[1:]:  # sheet 0 is the state total
    rows = [list(r) for r in ws.iter_rows(min_row=1, max_row=40,
                                          values_only=True)]
    nonempty = [[c for c in r if c is not None] for r in rows]
    co_num, title = nonempty[1][1], nonempty[1][2]
    rec = {"co_num": int(co_num),
           "county_name": title.replace(" COUNTY", "").strip()}
    # Commercial level of value (TERC-certified median assessment/sales
    # ratio for commercial real property; statutory range 92%-100%)
    assert nonempty[5][4] == "Commercial:", nonempty[5]
    rec["lov_comm"] = float(nonempty[5][5])
    for r in nonempty[13:22]:
        key = SUBDIV[str(r[1]).strip()]
        rec[f"{key}_val"] = float(r[2])
        rec[f"{key}_tax"] = float(r[3])
    assert nonempty[23][0] == title, nonempty[23]
    rec["tot_val"] = float(nonempty[23][1])
    rec["tot_tax"] = float(nonempty[23][2])
    for r in nonempty[28:36]:
        key = PTYPE[str(r[1]).strip()]
        rec[f"{key}_val"] = float(r[2])
        rec[f"{key}_tax"] = float(r[3])
    recs.append(rec)
t19 = pd.DataFrame(recs).sort_values("co_num").reset_index(drop=True)
assert len(t19) == N_COUNTIES
assert t19["co_num"].tolist() == list(range(1, N_COUNTIES + 1))

# Checks: property types and taxing subdivisions each sum to the county
# total taxes; property type values sum to total value.
ptype_tax = t19[[f"{k}_tax" for k in PTYPE.values()]].sum(axis=1)
ptype_val = t19[[f"{k}_val" for k in PTYPE.values()]].sum(axis=1)
subdiv_tax = t19[[f"{k}_tax" for k in SUBDIV.values()]].sum(axis=1)
assert np.allclose(ptype_tax, t19["tot_tax"], atol=1.0)
assert np.allclose(subdiv_tax, t19["tot_tax"], atol=1.0)
assert np.allclose(ptype_val, t19["tot_val"], atol=1.0)
# School, county, ESU, NRD, and community college levies cover the whole
# county, so their value equals the county total value.
for k in ["school", "county", "comm_coll"]:
    assert np.allclose(t19[f"{k}_val"], t19["tot_val"], atol=50.0), k

print("DETAILS FOR t19")
print(t19.dtypes)
print(t19.head(10))
print(t19.tail(10))
print(t19[["tot_val", "tot_tax", "comm_real_val", "comm_equip_val"]]
      .describe())

# %%
# Table 28A: 2025 Real Property Tax Credit funding and eligible value. The
# credit is allocated to every parcel in proportion to its value, with
# agricultural land counted at 120% (77-4212), so the credit per dollar of
# non-agricultural real property value is the same statewide.
wb28 = openpyxl.load_workbook(
    os.path.join(data_dir, T28_FILE), read_only=True, data_only=True
)
t28a = [list(r) for r in wb28["Table 28A"].iter_rows(values_only=True)]
row25 = [r for r in t28a if r[0] == DATA_YEAR]
assert len(row25) == 1
row25 = row25[0]
ptc_nonag_funding, ptc_nonag_value = float(row25[2]), float(row25[4])
PTC_RATE = ptc_nonag_funding / ptc_nonag_value
assert abs(PTC_RATE - float(row25[9])) < 5e-7  # printed 0.00119
t28b = [list(r) for r in wb28["Table 28B"].iter_rows(values_only=True)]
sdptrc_funding = [float(r[2]) for r in t28b if r[1] == DATA_YEAR][0]
print(f"Real Property Tax Credit non-agland rate {PTC_RATE:.7f}; "
      f"SDPTRC funding ${sdptrc_funding:,.0f}")

# %%
# Read the extracted Tables 7, 27A, and 27B (county number = DOR order).
t7 = pd.read_csv(
    os.path.join(data_dir, "annrpt2025_table7.csv"), header=0,
    dtype={"co_num": int, "county_name_dor": str, "total_value": np.float64,
           "taxes_levied": np.float64, "avg_tax_rate_pct": np.float64},
)
t27a = pd.read_csv(
    os.path.join(data_dir, "annrpt2025_table27A.csv"), header=0,
    usecols=["co_num", "ptc_credit"],
    dtype={"co_num": int, "ptc_credit": np.float64},
)
t27b = pd.read_csv(
    os.path.join(data_dir, "annrpt2025_table27B.csv"), header=0,
    usecols=["co_num", "sdptrc_credit", "sdptrc_unused"],
    dtype={"co_num": int, "sdptrc_credit": np.float64,
           "sdptrc_unused": np.float64},
)
for df in [t7, t27a, t27b]:
    assert len(df) == N_COUNTIES and df["co_num"].is_unique
# Table 28B funding = credit applied + unused credit (Table 27B), within
# 0.01% ($8,278 of $797.3 million in 2025)
assert abs(t27b["sdptrc_credit"].sum() + t27b["sdptrc_unused"].sum()
           - sdptrc_funding) < 1e-4 * sdptrc_funding

cnty_df = t19.merge(t7, on="co_num", how="inner", validate="1:1")
cnty_df = cnty_df.merge(t27a, on="co_num", how="inner", validate="1:1")
cnty_df = cnty_df.merge(t27b, on="co_num", how="inner", validate="1:1")
assert len(cnty_df) == N_COUNTIES, "County merge dropped rows"
assert not cnty_df.isna().any().any(), "NaNs after merge"
assert (cnty_df["county_name"] == cnty_df["county_name_dor"]).all()
# Table 19 county totals equal Table 7
assert np.allclose(cnty_df["tot_val"], cnty_df["total_value"], atol=1.0)
assert np.allclose(cnty_df["tot_tax"], cnty_df["taxes_levied"], atol=0.01)

# Census capitalization (the DOR prints names in capitals)
cnty_df["county_name"] = cnty_df["county_name"].str.title().replace(
    {"Mcpherson": "McPherson"}
)

print("DETAILS FOR merged cnty_df")
print(cnty_df.dtypes)
print(cnty_df.keys())
print(cnty_df.head(10))
print(cnty_df.tail(10))

# %%
# Class tax rates per dollar of taxable value (before credits)
cnty_df["comm_real_tax_rate_gross"] = (
    cnty_df["comm_real_tax"] / cnty_df["comm_real_val"]
)
cnty_df["comm_equip_tax_rate"] = (
    cnty_df["comm_equip_tax"] / cnty_df["comm_equip_val"]
)
cnty_df["all_prop_tax_rate"] = cnty_df["tot_tax"] / cnty_df["tot_val"]
# Real property credits per dollar of commercial real property value.
# 1. Real Property Tax Credit (Property Tax Credit Act): statewide rate per
#    dollar of non-agricultural real property value.
cnty_df["ptc_rate"] = PTC_RATE
# 2. School District Property Tax Relief Credit (LB 34, 2024): each county's
#    credit is spread over its parcels in proportion to their school district
#    (non-bond, non-override) taxes on real property (77-7305). We don't
#    observe school taxes by property type, so we spread the county credit
#    over all taxable real property value (total value less commercial and
#    agricultural equipment; centrally assessed railroad and public service
#    value, part of which is personal property, is left in). This assumes
#    commercial property faces the county's average school operating levy
#    per dollar of taxable value.
cnty_df["real_val"] = (
    cnty_df["tot_val"] - cnty_df["comm_equip_val"] - cnty_df["ag_mach_val"]
)
cnty_df["sdptrc_rate"] = cnty_df["sdptrc_credit"] / cnty_df["real_val"]
cnty_df["comm_real_tax_rate_net"] = (
    cnty_df["comm_real_tax_rate_gross"] - cnty_df["ptc_rate"]
    - cnty_df["sdptrc_rate"]
)
# Sanity checks on the credits: the SDPTRC credit is about 30% of school
# operating taxes, so it must be well below total school taxes.
assert (cnty_df["sdptrc_credit"] < 0.45 * cnty_df["school_tax"]).all()
assert (cnty_df["comm_real_tax_rate_net"] > 0).all()

# Information and comparison columns (not used in the rate):
# - comm_coll_rate: community college taxes per dollar of county value. The
#   LB 1107 refundable income tax credit refunds 100% of community college
#   taxes paid on real property, but it must be claimed on an income tax
#   return, so it is left out of the rate (README).
# - cc_credit_avg_eff_rate: our rate if that credit were also applied.
# - gross_avg_eff_rate: our rate with no real property credits.
# - lov_adj_avg_eff_rate: real property assessed at the county's commercial
#   level of value (median assessment/sales ratio) instead of 100%.
# - dor_avg_tax_rate: the DOR's published all-property average rate (Table
#   7: all taxes levied / all taxable value, incl. agland at 75%).
cnty_df["comm_coll_rate"] = cnty_df["comm_coll_tax"] / cnty_df["tot_val"]
cnty_df["dor_avg_tax_rate"] = cnty_df["avg_tax_rate_pct"] / 100

# %%
# Compute the average effective property tax rate on a representative data
# center with the 20/80 rule (code/all/cnty_tools.py). AR = 1 for both
# classes; the class tax rates differ only because the same levies are
# weighted by where each class's value is and because the real property
# credits apply only to real property.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=AR_REAL,
    tax_rate_real="comm_real_tax_rate_net",
    assess_ratio_pers=AR_PERS,
    tax_rate_pers="comm_equip_tax_rate",
)
r, p = cnty_df["real_share"], cnty_df["pers_share"]
cnty_df["gross_avg_eff_rate"] = (
    r * cnty_df["comm_real_tax_rate_gross"] + p * cnty_df["eff_rate_pers"]
)
cnty_df["cc_credit_avg_eff_rate"] = (
    r * (cnty_df["eff_rate_real"] - cnty_df["comm_coll_rate"])
    + p * cnty_df["eff_rate_pers"]
)
cnty_df["lov_adj_avg_eff_rate"] = (
    r * cnty_df["lov_comm"] * cnty_df["comm_real_tax_rate_net"]
    + p * cnty_df["eff_rate_pers"]
)
print(cnty_df[["county_name", "comm_real_tax_rate_gross", "ptc_rate",
               "sdptrc_rate", "comm_real_tax_rate_net",
               "comm_equip_tax_rate", "all_prop_tax_rate",
               "avg_eff_prop_tax_rate"]].to_string())
ratio = cnty_df["comm_equip_tax_rate"] / cnty_df["comm_real_tax_rate_gross"]
print("Equipment rate / commercial real rate (gross):")
print(ratio.describe())

# %%
# Attach Census county populations (pop_county) and county FIPS codes, put
# the columns in the standard order, and append the population-weighted
# "Statewide" row. The DOR numbers counties alphabetically but puts
# McPherson after Madison, so FIPS comes from the Census names.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=[
        "co_num", "tot_val", "tot_tax", "comm_real_val", "comm_real_tax",
        "comm_equip_val", "comm_equip_tax", "ag_mach_val", "real_val",
        "school_tax", "comm_coll_tax", "ptc_credit", "sdptrc_credit",
        "lov_comm", "all_prop_tax_rate", "comm_real_tax_rate_gross",
        "ptc_rate", "sdptrc_rate", "comm_real_tax_rate_net",
        "comm_equip_tax_rate", "comm_coll_rate", "dor_avg_tax_rate",
        "gross_avg_eff_rate", "cc_credit_avg_eff_rate",
        "lov_adj_avg_eff_rate",
    ],
)

# %%
# Validation checks (county rows only, plus the Statewide row)
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
cn = cnty_df.iloc[:-1]
print(
    "Median county data center rate: "
    f"{cn['avg_eff_prop_tax_rate'].median():.4%}"
)
print("Statewide taxes levied / taxable value (DOR Table 7 1.4738%): "
      f"{cn['tot_tax'].sum() / cn['tot_val'].sum():.4%}")
print("Statewide commercial real taxes / value (before credits): "
      f"{cn['comm_real_tax'].sum() / cn['comm_real_val'].sum():.4%}")
print("Statewide commercial equipment taxes / value: "
      f"{cn['comm_equip_tax'].sum() / cn['comm_equip_val'].sum():.4%}")

# %%
# Save this DataFrame as a csv file in the data/NE directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/NE/{OUT_FILE}")

# %%
