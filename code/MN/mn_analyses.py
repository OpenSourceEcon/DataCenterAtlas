"""
Code for replicating analyses for Minnesota (MN) in DataCenterAtlas.org

Calculates average effective property tax rates by county for taxes payable
2026 (assessment of Jan. 2, 2025) from two Minnesota Department of Revenue
(DOR) files, accessed Dec. 2, 2026:
1. "Property Tax History Data," "Download All Data" workbook,
   https://www.revenue.state.mn.us/property-tax-history-data/All-PTX-Data-History-Excel
   (redirects to .../sites/default/files/2026-07/data-portal-excel.xlsx),
   saved unmodified as data/MN/data-portal-excel.xlsx. Its 87 county rows for
   payable 2026 were copied, unchanged, to
   data/MN/data-portal-excel_county_2026.csv by code/MN/mn_extract_xlsx.py
   (checked against the workbook's statewide totals). This script reads the
   CSV.
2. "State General Property Tax History," payable 2002-2026,
   https://www.revenue.state.mn.us/sites/default/files/2026-11/levies-state.xlsx,
   saved unmodified as data/MN/levies-state.xlsx (state general levy rate on
   commercial-industrial tax capacity).

Method: Tier A/B. DOR publishes each county's commercial and industrial
effective tax rate: net tax payable on the class (every county, city, town,
school district, special taxing district, fiscal disparities, tax increment,
and state general levy, after credits) divided by its estimated market value.
We recompute it unrounded for commercial + industrial (class 3a) combined,
then convert it from the AVERAGE class 3a property, part of whose value is
taxed at the 1.5% first-tier class rate and is excluded from the state general
levy, to the MARGINAL dollar of a large data center, which is taxed at the
2.0% class rate and fully subject to the state levy:

    tau_real = 0.02 * t_loc + 0.02 * t_state + t_rmv

t_state = state commercial-industrial tax rate (28.313% of tax capacity,
payable 2026); t_rmv = county average local referendum market value rate;
t_loc = the effective local tax rate on class 3a tax capacity implied by DOR's
net tax (local tax ÷ class 3a net tax capacity, including the fiscal
disparities areawide tax). See data/MN/README.md.

20/80 data center rule, case 3: Minnesota exempts all personal property except
utility and pipeline property and a few other listed types (Minn. Stat.
272.02, subd. 9), and business machinery and equipment is personal property
even when attached (Minn. Stat. 272.03, subd. 1(c)), so
    avg_eff_prop_tax_rate = 0.2 * tau_real.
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
data_dir = os.path.join(proj_dir, "data", "MN")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, load_cnty_pop, norm_name,
    order_columns, validate_cnty_df
)

DATA_YEAR = 2026  # taxes payable 2026
STATE_FIPS = 27
N_COUNTIES = 87
CLASS_RATE_3A_MARGINAL = 0.02  # class 3a above $150,000 (Minn. Stat.
# 273.13, subd. 24); the first $150,000 is at 1.5%
OUT_FILE = f"cnty_prop_tax_rates_mn_{DATA_YEAR}.csv"
CNTY_FILE = os.path.join(data_dir, "data-portal-excel_county_2026.csv")
STATE_LEVY_FILE = os.path.join(data_dir, "levies-state.xlsx")

# %%
# Read the state general levy history. Header is on row 4 (index 3); data
# rows are separated by blank rows, so drop rows without a numeric year.
# Columns used: payable year, C/I levy, C/I NTC base, C/I rate.
st = pd.read_excel(
    STATE_LEVY_FILE, header=None, skiprows=5, usecols=[0, 5, 7, 11],
    names=["pay_year", "ci_levy", "ci_ntc_base", "ci_rate"],
)
st = st[pd.to_numeric(st["pay_year"], errors="coerce").notna()].copy()
st["pay_year"] = st["pay_year"].astype(int)
st = st[st["pay_year"] == DATA_YEAR]
assert len(st) == 1
STATE_CI_RATE = float(st["ci_rate"].iloc[0])
assert np.isclose(
    STATE_CI_RATE, st["ci_levy"].iloc[0] / st["ci_ntc_base"].iloc[0],
    rtol=1e-5,
)
print(f"State general levy rate on C/I tax capacity, payable {DATA_YEAR}: "
      f"{STATE_CI_RATE:.6f}")

# %%
# Read the county rows (one per county, payable 2026).
COLS = {
    "CO": "dor_co_num",
    "County": "dor_county",
    "Commercial EMV": "comm_emv",
    "Industrial EMV": "ind_emv",
    "Commercial TMV": "comm_tmv",
    "Industrial TMV": "ind_tmv",
    "Commercial NTC": "comm_ntc",
    "Industrial NTC": "ind_ntc",
    "Public Utility NTC": "pu_ntc",
    "Railroad NTC": "rr_ntc",
    "Personal Property NTC": "pp_ntc",
    "State Comm/Ind NTC": "state_ci_ntc",
    "State Comm/Ind Levy": "state_ci_levy",
    "Commercial Net Tax": "comm_net_tax",
    "Industrial Net Tax": "ind_net_tax",
    "Total Avg Local NTC Tax Rate": "avg_local_ntc_rate",
    "Total Avg Local RMV Tax Rate": "avg_local_rmv_rate",
    "Commercial Effective Tax Rate": "dor_comm_eff_rate",
    "Industrial Effective Tax Rate": "dor_ind_eff_rate",
    "Average Effective Tax Rate for All Property": "dor_all_eff_rate",
}
src = pd.read_csv(
    CNTY_FILE, usecols=list(COLS), dtype={"CO": str, "County": str}
).rename(columns=COLS)
assert len(src) == N_COUNTIES and src["dor_co_num"].is_unique
assert not src.isna().any().any(), "NaNs in county data"

print("DETAILS FOR src")
print(src.dtypes)
print(src.head(10))
print(src.tail(10))
print(src.describe().T)

# %%
# County names and FIPS. DOR numbers counties 01-87 alphabetically with
# "McLeod" before "Mahnomen", the same order as Census FIPS, so
# FIPS = 27000 + 2 * CO - 1. DOR names are upper case without periods.
src["county_fips"] = (
    STATE_FIPS * 1000 + 2 * src["dor_co_num"].astype(int) - 1
).astype(str)
src["county_name"] = src["dor_county"].str.strip().str.title().replace({
    "Lac Qui Parle": "Lac qui Parle",
    "Lake Of The Woods": "Lake of the Woods",
    "Mcleod": "McLeod",
    "St Louis": "St. Louis",
})
pop = load_cnty_pop(STATE_FIPS, DATA_YEAR)
chk = src.merge(pop, on="county_fips", how="left", validate="1:1")
assert (chk["county_name"] == chk["census_name"]).all(), (
    chk.loc[chk["county_name"] != chk["census_name"],
            ["county_name", "census_name"]]
)

# %%
# Class 3a (commercial + industrial) aggregates.
df = src.copy()
df["ci_emv"] = df["comm_emv"] + df["ind_emv"]
df["ci_tmv"] = df["comm_tmv"] + df["ind_tmv"]
df["ci_ntc"] = df["comm_ntc"] + df["ind_ntc"]
df["ci_net_tax"] = df["comm_net_tax"] + df["ind_net_tax"]
# DOR effective rate on C/I property: net tax / estimated market value.
df["ci_avg_eff_rate"] = df["ci_net_tax"] / df["ci_emv"]
# Check: our unrounded class rates round to DOR's published 4-decimal rates.
assert np.allclose(df["comm_net_tax"] / df["comm_emv"],
                   df["dor_comm_eff_rate"], atol=5.01e-5)
assert np.allclose(df["ind_net_tax"] / df["ind_emv"],
                   df["dor_ind_eff_rate"], atol=5.01e-5)
# Average class rate actually applied to C/I market value (between 1.5% and
# 2.0%; the gap from 2.0% is the first-tier $150,000 at 1.5%).
df["ci_avg_class_rate"] = df["ci_ntc"] / df["ci_tmv"]
assert df["ci_avg_class_rate"].between(0.015, 0.02).all()
# Check: the county state levy / state C/I NTC is within 2% of the state
# rate (small county differences reflect corrections and abatements).
assert np.allclose(df["state_ci_levy"] / df["state_ci_ntc"], STATE_CI_RATE,
                   rtol=0.02)

# Share of class 3a tax capacity subject to the state general levy. The
# first $150,000 of each C/I parcel's market value is excluded (Minn. Stat.
# 275.025, subd. 2). DOR's state C/I NTC also covers public utility,
# railroad, and utility personal property, which is not reported separately,
# so we estimate the class 3a share statewide (utility NTC is assumed fully
# subject to the state levy): it is more robust than county shares, which
# are negative in a few counties with exempt generating plants (Goodhue).
STATE_SUBJ_SHARE = (
    (df["state_ci_ntc"].sum()
     - (df["pu_ntc"] + df["rr_ntc"] + df["pp_ntc"]).sum())
    / df["ci_ntc"].sum()
)
print(f"Share of class 3a NTC subject to the state levy: "
      f"{STATE_SUBJ_SHARE:.4f}")
assert 0.8 < STATE_SUBJ_SHARE < 0.95

# Decompose C/I net tax per county into (i) referendum market value tax
# (county average RMV rate x C/I market value; C/I property is in referendum
# market value at full value), (ii) state general tax, and (iii) local tax on
# tax capacity, which includes the fiscal disparities areawide tax and is net
# of credits. t_loc is (iii) per dollar of C/I net tax capacity.
df["ci_rmv_tax_est"] = df["avg_local_rmv_rate"] * df["ci_tmv"]
df["ci_state_tax_est"] = STATE_CI_RATE * STATE_SUBJ_SHARE * df["ci_ntc"]
df["ci_local_ntc_rate"] = (
    (df["ci_net_tax"] - df["ci_rmv_tax_est"] - df["ci_state_tax_est"])
    / df["ci_ntc"]
)
assert (df["ci_local_ntc_rate"] > 0).all()

# Marginal tax per dollar of market value on a large class 3a property:
# all value above $150,000 at the 2.0% class rate, all of it subject to the
# state levy, plus referendum levies on market value.
df["state_ci_rate"] = STATE_CI_RATE
df["real_tax_rate_mv"] = (
    CLASS_RATE_3A_MARGINAL * df["ci_local_ntc_rate"]
    + CLASS_RATE_3A_MARGINAL * STATE_CI_RATE
    + df["avg_local_rmv_rate"]
)
print("Marginal / average C/I rate:")
print((df["real_tax_rate_mv"] / df["ci_avg_eff_rate"]).describe())

# %%
# 20/80 rule, case 3: business personal property is exempt (Minn. Stat.
# 272.02, subd. 9), so assess_ratio_pers = 0. The real property rate is
# already per dollar of market value, so assess_ratio_real = 1.
df = add_20_80_rates(
    df,
    assess_ratio_real=1.0,
    tax_rate_real="real_tax_rate_mv",
    assess_ratio_pers=0.0,
    tax_rate_pers=0.0,
)
# Comparison only: the DOR average C/I effective rate under the 20/80 rule.
df["avg_eff_rate_dor_ci_avg"] = 0.2 * df["ci_avg_eff_rate"]

# %%
# Attach Census populations and the Statewide row; standard column order.
df = add_pop_and_statewide(df, STATE_FIPS, DATA_YEAR)
df = order_columns(df, inputs=[
    "ci_emv", "ci_tmv", "ci_ntc", "ci_net_tax", "ci_avg_eff_rate",
    "dor_comm_eff_rate", "dor_ind_eff_rate", "dor_all_eff_rate",
    "ci_avg_class_rate", "avg_local_ntc_rate", "avg_local_rmv_rate",
    "state_ci_rate", "ci_state_tax_est", "ci_rmv_tax_est",
    "ci_local_ntc_rate", "avg_eff_rate_dor_ci_avg",
])

# %%
# Validation
validate_cnty_df(df, N_COUNTIES)
cn = df.iloc[:-1]
print(f"Median county data center rate: "
      f"{cn['avg_eff_prop_tax_rate'].median():.4%}")
print(f"Statewide (pop-weighted): {df['avg_eff_prop_tax_rate'].iloc[-1]:.4%}")
print(df.describe().T)

# %%
df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/MN/{OUT_FILE}")
# Then: uv run python code/all/cross_state_stats.py --state MN

# %%
