"""
Code for replicating analyses for Kansas (KS) in DataCenterAtlas.org

Calculates average effective property tax rates by county for tax year 2025
(taxes levied in November 2025, payable December 2025 and May 2026) from:

1. Kansas Department of Revenue (KDOR), Property Valuation Division (PVD),
   "2025 Real and Personal Property Value and Tax Summary," one PDF per county
   plus a statewide PDF, https://www.ksrevenue.gov/PVDMAPS/<County>.pdf,
   linked from the PVD "Data by County" map,
   https://www.ksrevenue.gov/PVDMap.html (created May 15, 2026), accessed
   Dec. 2, 2026, saved unmodified in data/KS/PVDMAPS/.
2. KDOR PVD, "Average County Levies on Tangible Property Valuation" (Table
   IV), 2023-2025, https://www.ksrevenue.gov/pdf/23-25tableivavglevies.pdf,
   accessed Dec. 2, 2026, saved as data/KS/23-25tableivavglevies.pdf
   (rural and urban average levies; comparison columns only).

code/KS/ks_extract_pdfs.py extracts both into the CSV files this script
reads (data/KS/PVDMAPS_2025_cnty_value_tax.csv and
data/KS/23-25tableivavglevies.csv) and checks them against the printed
totals.

Method: Tier B (levies / value). For each county the PVD reports total
taxable (assessed) value and the 2025 ad valorem tax levied by every type of
taxing district: the state (1.5 mills), county, cities, townships, unified
school districts (the 20-mill statewide school levy, "UNFD General," and all
other school levies, "UNFD Other"), community colleges, and special districts
(fire, library, hospital, TIF, recreation, and so on). Every one of these
levies is a mill rate on assessed value, so sum of taxes / assessed value is
the assessed-value-weighted average combined mill rate over every overlapping
jurisdiction in the county. One adjustment: residential property is exempt
from the 20-mill statewide school levy on its first $75,000 of appraised value
(K.S.A. 79-201x), so that levy raises less than 20 mills on average (16.6
mills statewide). Commercial property pays the full 20 mills (K.S.A.
72-5142), so the commercial mill rate is

    comm_mills_i = 1000 * (all taxes_i - USD general taxes_i) / AV_i + 20

Commercial and industrial real property is assessed at 25% of market value
(Kan. Const. art. 11, sec. 1), so eff_rate_real = 0.25 * comm_mills / 1000.

20/80 data center rule, case 3: commercial and industrial machinery and
equipment (class 2, subclass 5) acquired by qualified purchase or lease, or
brought into Kansas to expand or create a business, after June 30, 2006 is
exempt (K.S.A. 79-223). A new data center's servers, networking, cooling,
and electrical equipment are such property, so eff_rate_pers = 0 and

    avg_eff_prop_tax_rate_i = 0.2 * 0.25 * comm_mills_i / 1000.

See data/KS/README.md.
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
data_dir = os.path.join(proj_dir, "data", "KS")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, load_cnty_pop, order_columns,
    validate_cnty_df,
)

DATA_YEAR = 2025  # taxes levied for tax year 2025
STATE_FIPS = 20
N_COUNTIES = 105  # Kansas has 105 counties
# Commercial and industrial real property: 25% of market value (Kan. Const.
# art. 11, sec. 1(a), class 1 subclass (6)).
ASSESS_RATIO_REAL = 0.25
# Statewide school finance levy (K.S.A. 72-5142): 20 mills on all taxable
# tangible property; residential property is exempt on the first $75,000 of
# appraised value (K.S.A. 79-201x), commercial property is not.
USD_GEN_MILLS = 20.0
# State levy (K.S.A. 76-6b01, 76-6b04): 1.0 + 0.5 mills, repealed from tax
# year 2026 by 2025 SB 35.
STATE_MILLS = 1.5
OUT_FILE = f"cnty_prop_tax_rates_ks_{DATA_YEAR}.csv"

# %%
# Read the extracted PVD county value and tax summaries. Rows 1-105 are the
# counties in alphabetical order; the last row is the "Statewide" PDF, which
# nrows=N_COUNTIES leaves out (it is used as a check in ks_extract_pdfs.py).
src = pd.read_csv(
    os.path.join(data_dir, "PVDMAPS_2025_cnty_value_tax.csv"),
    nrows=N_COUNTIES, dtype={"co_num": str, "county_src": str},
)
assert len(src) == N_COUNTIES and src["county_src"].is_unique
tax_cols = [c for c in src.columns if c.startswith("tax_")]
av_cols = [c for c in src.columns if c.startswith("av_")]
src[tax_cols + av_cols] = src[tax_cols + av_cols].astype(np.float64)

# Table IV rural, urban, and countywide average levies (comparison only).
t4 = pd.read_csv(
    os.path.join(data_dir, "23-25tableivavglevies.csv"),
    usecols=["county_src", "rural_2025", "urban_2025", "county_2025"],
    dtype={"county_src": str, "rural_2025": np.float64,
           "urban_2025": np.float64, "county_2025": np.float64},
)
t4 = t4.rename(columns={"rural_2025": "t4_rural_mills",
                        "urban_2025": "t4_urban_mills",
                        "county_2025": "t4_county_mills"})

print("DETAILS FOR src")
print(src.dtypes)
print(src.head(10))
print(src.tail(5))
print(src[["tot_taxable_val", "tot_adval_tax"] + tax_cols[:7]].describe())

# %%
cnty_df = src.merge(t4, on="county_src", how="inner", validate="1:1")
assert len(cnty_df) == N_COUNTIES
# The PVD numbers counties 001-105 in strict alphabetical order (Marion,
# Marshall, McPherson), which differs from the Census FIPS order (McPherson
# 20113 before Marion 20115 and Marshall 20117), so we take county_fips from
# the Census file by name. The PVD county names already match the Census
# names exactly.
cnty_df["county_name"] = cnty_df["county_src"]
pop = load_cnty_pop(STATE_FIPS, DATA_YEAR)
cnty_df = cnty_df.merge(
    pop[["census_name", "county_fips"]].rename(
        columns={"census_name": "county_name"}),
    on="county_name", how="left", validate="1:1",
)
assert cnty_df["county_fips"].notna().all(), "County name not in Census"
assert len(cnty_df) == N_COUNTIES

# %%
# Mill rates per $1,000 of assessed value. The numerator is the sum of the
# district taxes (the printed total ad valorem tax is the clerk-certified
# amount, which differs from the district sum by less than 1%).
av = cnty_df["tot_taxable_val"]
cnty_df["tot_dist_tax"] = cnty_df[tax_cols].sum(axis=1)
cnty_df["all_prop_mills"] = 1000 * cnty_df["tot_dist_tax"] / av
cnty_df["state_mills"] = 1000 * cnty_df["tax_state"] / av
cnty_df["usd_general_mills"] = 1000 * cnty_df["tax_usd_general"] / av
cnty_df["tif_mills"] = 1000 * cnty_df["tax_tif"] / av
# The state levy is 1.5 mills on all assessed value in every county.
assert np.allclose(cnty_df["state_mills"], STATE_MILLS, atol=1e-4)
# The residential exemption can only lower the 20-mill levy's yield.
assert (cnty_df["usd_general_mills"] < USD_GEN_MILLS).all()
assert (cnty_df["usd_general_mills"] > 12).all()
# Residential exemption effect: mills the average property doesn't pay on
# the statewide school levy, which commercial property does pay.
cnty_df["res_exempt_adj_mills"] = USD_GEN_MILLS - cnty_df["usd_general_mills"]
cnty_df["comm_mills"] = (
    cnty_df["all_prop_mills"] + cnty_df["res_exempt_adj_mills"]
)
cnty_df["comm_tax_rate"] = cnty_df["comm_mills"] / 1000
cnty_df["res_av_share"] = cnty_df["av_residential"] / av
cnty_df["comm_real_av_share"] = cnty_df["av_commercial_real"] / av
# Table IV's county average should equal all taxes / AV (within rounding
# and the certified-vs-calculated tax gap).
assert np.allclose(cnty_df["all_prop_mills"], cnty_df["t4_county_mills"],
                   rtol=0.01)

# Comparison columns (not used by the rate):
# - rural and urban data center rates from Table IV's rural and urban average
#   levies plus the county's residential-exemption adjustment (approximate:
#   the adjustment is a county average, not split by rural/urban);
# - the rate without the 1.5-mill state levy, which 2025 SB 35 repealed
#   from tax year 2026.
real_dc = 0.2 * ASSESS_RATIO_REAL  # used only for the comparison columns
cnty_df["rural_avg_eff_rate"] = real_dc * (
    cnty_df["t4_rural_mills"] + cnty_df["res_exempt_adj_mills"]
) / 1000
cnty_df["urban_avg_eff_rate"] = real_dc * (
    cnty_df["t4_urban_mills"] + cnty_df["res_exempt_adj_mills"]
) / 1000
cnty_df["ty2026_no_state_levy_rate"] = real_dc * (
    cnty_df["comm_mills"] - STATE_MILLS
) / 1000

print("DETAILS FOR cnty_df mills")
print(cnty_df[["all_prop_mills", "usd_general_mills", "res_exempt_adj_mills",
               "comm_mills", "t4_rural_mills", "t4_urban_mills"]].describe())

# %%
# 20/80 rule (code/all/cnty_tools.py), case 3:
#   eff_rate_real_i = 0.25 * comm_mills_i / 1000
#   eff_rate_pers_i = 0 (post-2006 C&I machinery and equipment exempt,
#                        K.S.A. 79-223)
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=ASSESS_RATIO_REAL,
    tax_rate_real="comm_tax_rate",
    assess_ratio_pers=0.0,
    tax_rate_pers="comm_tax_rate",
)
assert np.allclose(real_dc * cnty_df["comm_tax_rate"],
                   cnty_df["avg_eff_prop_tax_rate"])

# %%
# Attach Census county populations (pop_county), append the
# population-weighted "Statewide" row, and put the columns in order.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=[
        "tot_taxable_val", "av_commercial_real", "av_residential",
        "res_av_share", "comm_real_av_share", "tot_dist_tax",
        "tax_usd_general", "tax_tif", "all_prop_mills", "state_mills",
        "usd_general_mills", "tif_mills", "res_exempt_adj_mills",
        "comm_mills", "comm_tax_rate", "t4_county_mills", "t4_rural_mills",
        "t4_urban_mills", "rural_avg_eff_rate", "urban_avg_eff_rate",
        "ty2026_no_state_levy_rate",
    ],
)

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
assert (cnty_df["eff_rate_pers"] == 0).all()
cnty = cnty_df.iloc[:-1]
sw_comm = (
    1000 * (cnty["tot_dist_tax"] - cnty["tax_usd_general"]).sum()
    / cnty["tot_taxable_val"].sum() + USD_GEN_MILLS
)
sw_all = 1000 * cnty["tot_dist_tax"].sum() / cnty["tot_taxable_val"].sum()
print(f"Statewide all-property mills (value-weighted): {sw_all:.2f}")
print(f"Statewide commercial mills (value-weighted): {sw_comm:.2f}")
print(f"Median county commercial mills: {cnty['comm_mills'].median():.2f}")
print(
    "Median county data center rate: "
    f"{cnty['avg_eff_prop_tax_rate'].median():.4%}"
)
print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.describe())

# %%
# Save this DataFrame as a csv file in the data/KS directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/KS/{OUT_FILE}")
# Then run the cross-state check from the repo root and explain any flags:
#   uv run python code/all/cross_state_stats.py --state KS

# %%
