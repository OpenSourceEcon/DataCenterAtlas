"""
Code for replicating analyses for Indiana (IN) in DataCenterAtlas.org

Calculates average effective property tax rates by county for taxes payable
in 2026 (Jan. 1, 2025 assessment date) from Indiana Department of Local
Government Finance (DLGF) data, accessed Dec. 2, 2026:
- "2026 Certified Tax Rates by District" (2026_Certifed_Tax_Rates_By_District
  .xlsx): the certified gross tax rate per $100 of assessed value in each of
  Indiana's ~2,100 taxing districts, which already sums every overlapping
  unit (county, township, city/town, school, library, special districts).
- "2026 Certified Tax Rates by District and Unit" (2026_Certifed_Tax_Rates_
  by_District_Unit.xlsx): the same rates by unit and fund, used to split out
  voter-approved referendum levies, which the circuit breaker caps do not
  limit (IC 6-1.1-20.6-7.5(b)).
- "2026 Certified Budget, Levy, CNAV, and Rate by Fund" (2026_Certifed_
  Budget_Levy_CNAV_Rate_by_Fund.xlsx): certified levies and certified net
  assessed value (NAV) by unit, used for a levies / NAV cross-check.
All three are linked from https://www.in.gov/dlgf/reports-and-data/reports/.
- Indiana Gateway (DLGF data), "Certification of Net Assessed Values by
  District," budget year 2026, one CSV export per county saved unmodified in
  data/IN/CNav_2026/ by code/IN/in_download_cnav.py: NAV by taxing district
  and circuit breaker class, used as weights.

Method: Tier B/D hybrid (district gross rates, capped at the 3% circuit
breaker, weighted by each district's nonresidential assessed value):
    tau_d     = min(gross_d - ref_d, 3%) + ref_d
    tau_real  = sum_d NAV3_d tau_d / sum_d NAV3_d   (nonresidential real)
    tau_pers  = sum_d BPP_d  tau_d / sum_d BPP_d    (business personal)
    rate      = 0.2 * 1 * tau_real + 0.8 * 1 * tau_pers
Real and personal property are both assessed at 100% of true tax value
(assessment ratio 1). See data/IN/README.md.
"""
# %%
# Import packages
import glob
import io
import os
import re
import sys
from pathlib import Path
import numpy as np
import pandas as pd

# %%
# Set up some directory paths
proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "IN")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2026  # taxes payable in 2026 (Jan. 1, 2025 assessment date)
STATE_FIPS = 18
N_COUNTIES = 92  # Indiana has 92 counties
OUT_FILE = f"cnty_prop_tax_rates_in_{DATA_YEAR}.csv"
# Circuit breaker cap on nonresidential real property and personal property:
# 3% of gross assessed value (IC 6-1.1-20.6-7.5), in $ per $100 of AV.
CAP_PER_100 = 3.0
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# %%
# District gross tax rates (per $100 of assessed value). 2,102 rows: one per
# taxing district, no total rows.
rate_df = pd.read_excel(
    os.path.join(data_dir, "2026_Certifed_Tax_Rates_By_District.xlsx"),
    sheet_name="Sheet3",
    header=0,
    names=["cnty_cd", "county_name", "dist_cd", "dist_name", "gross_rate"],
    dtype={"cnty_cd": str, "county_name": str, "dist_cd": str,
           "dist_name": str, "gross_rate": np.float64},
)
rate_df["dist_name"] = rate_df["dist_name"].str.strip()
assert rate_df["cnty_cd"].nunique() == N_COUNTIES
assert not rate_df.duplicated(["cnty_cd", "dist_cd"]).any()
print("DETAILS FOR rate_df")
print(rate_df.dtypes)
print(rate_df.head(10))
print(rate_df.tail(10))
print(rate_df.describe())

# %%
# District x unit x fund rates. The header row in the DLGF file is shifted:
# the columns labeled FUND_CD and FUND_LONG_NAME hold the tax district code
# and name, and TAX_DIST_CD and TAX_DIST_NAME hold the fund code and name
# (e.g., fund 0101 GENERAL). We rename them by position.
fund_df = pd.read_excel(
    os.path.join(data_dir, "2026_Certifed_Tax_Rates_by_District_Unit.xlsx"),
    sheet_name="Sheet1",
    header=0,
    names=["yr", "cnty_cd", "unit_type_cd", "unit_cd", "unit_name",
           "dist_cd", "dist_name", "fund_cd", "fund_name", "fund_rate"],
    dtype=str,
)
fund_df["fund_rate"] = fund_df["fund_rate"].astype(np.float64)
fund_df["fund_name"] = fund_df["fund_name"].str.strip()
assert (fund_df["yr"] == "2026").all()
# Voter-approved referendum levies (school operating, school safety, and
# capital referenda) are outside the circuit breaker caps. Their fund names
# all begin "REFERENDUM".
fund_df["is_ref"] = fund_df["fund_name"].str.startswith("REFERENDUM")
print("Referendum funds:")
print(fund_df.loc[fund_df["is_ref"], "fund_name"].value_counts())
dist_fund = fund_df.groupby(["cnty_cd", "dist_cd"], as_index=False).agg(
    sum_fund_rate=("fund_rate", "sum"),
)
dist_ref = (
    fund_df[fund_df["is_ref"]]
    .groupby(["cnty_cd", "dist_cd"], as_index=False)["fund_rate"].sum()
    .rename(columns={"fund_rate": "ref_rate"})
)
rate_df = rate_df.merge(dist_fund, on=["cnty_cd", "dist_cd"], how="left",
                        validate="1:1")
rate_df = rate_df.merge(dist_ref, on=["cnty_cd", "dist_cd"], how="left",
                        validate="1:1")
rate_df["ref_rate"] = rate_df["ref_rate"].fillna(0.0)
rate_df["sum_fund_rate"] = rate_df["sum_fund_rate"].fillna(0.0)
# Check: the fund rates add up to each district's certified gross rate.
diff = (rate_df["sum_fund_rate"] - rate_df["gross_rate"]).abs()
print("Max |sum of fund rates - district gross rate|:", diff.max())
assert diff.max() < 1e-3, rate_df[diff >= 1e-3]

# Circuit-breaker-capped rate on nonresidential property in each district.
rate_df["capped_rate"] = (
    np.minimum(rate_df["gross_rate"] - rate_df["ref_rate"], CAP_PER_100)
    + rate_df["ref_rate"]
)
print("Districts with gross rate above the 3% cap:",
      (rate_df["gross_rate"] - rate_df["ref_rate"] > CAP_PER_100).sum())

# %%
# District net assessed values by circuit breaker class (Gateway CNAV report,
# one CSV per county). Each file has a short header block, then a table that
# starts at the "Tax_District_Code," line. Columns used (all net of
# deductions, before TIF and abatement withholding adjustments):
#   Net_AV_3_      : real property in the 3% cap class (nonresidential)
#   Bus__PP_Net_AV : business personal property
#   Adjusting_Net_AV : certified NAV (after TIF and withholding), the base
#                      the rates are levied on
#   Textbox44      : county total certified NAV (repeated on every row)
NAV_COLS = {
    "Net_AV_1_": "nav_1pct", "Net_AV_2_": "nav_2pct",
    "Net_AV_3_": "nav_3pct", "Bus__PP_Net_AV": "nav_bus_pp",
    "tb_PP_NAV": "nav_all_pp", "Adjusting_Net_AV": "cert_nav",
    "Textbox44": "cnty_cert_nav",
}


def money(s):
    """Convert '$1,234' strings (or blanks) to floats."""
    return pd.to_numeric(
        s.astype(str).str.replace(r"[$,]", "", regex=True)
        .replace({"nan": "0", "": "0"}),
        errors="raise",
    )


cnav_list = []
for path in sorted(glob.glob(os.path.join(data_dir, "CNav_2026",
                                          "CNav_2026_*.csv"))):
    with open(path, encoding="utf-8-sig") as fh:
        txt = fh.read()
    cnty_cd = re.search(r"County_number\s*\n(\d{2})", txt).group(1)
    assert re.search(r"--\s+2026", txt), f"{path} is not budget year 2026"
    table = txt[txt.index("Tax_District_Code,"):]
    df = pd.read_csv(io.StringIO(table), dtype=str)
    df = df.dropna(subset=["Tax_District_Code"])
    df = df[list(NAV_COLS) + ["Tax_District_Code", "Tax_District_Name"]]
    for c in NAV_COLS:
        df[c] = money(df[c])
    df = df.rename(columns=NAV_COLS).rename(
        columns={"Tax_District_Code": "dist_cd",
                 "Tax_District_Name": "cnav_dist_name"}
    )
    df["cnty_cd"] = cnty_cd
    # Check: district certified NAVs add up to the county total.
    assert df["cnty_cert_nav"].nunique() == 1
    assert abs(df["cert_nav"].sum() - df["cnty_cert_nav"].iloc[0]) < 1, path
    cnav_list.append(df)
cnav_df = pd.concat(cnav_list, ignore_index=True)
assert cnav_df["cnty_cd"].nunique() == N_COUNTIES
assert not cnav_df.duplicated(["cnty_cd", "dist_cd"]).any()
print("DETAILS FOR cnav_df")
print(cnav_df.dtypes)
print(cnav_df.head(10))
print(cnav_df.describe())

# %%
# Merge rates and values by county and district code.
dist_df = rate_df.merge(cnav_df, on=["cnty_cd", "dist_cd"], how="outer",
                        validate="1:1", indicator=True)
no_val = dist_df[dist_df["_merge"] == "left_only"]
no_rate = dist_df[dist_df["_merge"] == "right_only"]
print("Districts with a rate but no CNAV row:")
print(no_val[["county_name", "dist_cd", "dist_name", "gross_rate"]])
print("Districts with a CNAV row but no rate:")
print(no_rate[["cnty_cd", "dist_cd", "cnav_dist_name", "cert_nav"]])
# Districts with no CNAV row (e.g., ditch billing districts) have no value
# and get no weight. Every district with value must have a rate.
assert (no_rate[["nav_3pct", "nav_bus_pp", "cert_nav"]].abs().sum().sum()
        == 0), "Valued districts without a rate"
dist_df = dist_df[dist_df["_merge"] == "both"].drop(columns="_merge")

# %%
# County averages, weighting each district's capped rate by its
# nonresidential real NAV (for real property) and business personal property
# NAV (for personal property). Rates are per $100 of AV, so divide by 100.


def wavg(g, val, wt):
    return np.average(g[val], weights=g[wt])


rows = []
for cnty_cd, g in dist_df.groupby("cnty_cd"):
    cert = g["cert_nav"].sum()
    nonres = g["nav_3pct"] + g["nav_bus_pp"]
    over = (g["gross_rate"] - g["ref_rate"]) > CAP_PER_100
    rows.append({
        "cnty_cd": cnty_cd,
        "county_name": g["county_name"].iloc[0],
        "n_districts": len(g),
        "tot_cert_nav": cert,
        "tot_nav_3pct": g["nav_3pct"].sum(),
        "tot_nav_bus_pp": g["nav_bus_pp"].sum(),
        "capped_rate_real": wavg(g, "capped_rate", "nav_3pct") / 100,
        "capped_rate_pers": wavg(g, "capped_rate", "nav_bus_pp") / 100,
        "gross_rate_nonres": np.average(g["gross_rate"], weights=nonres)
        / 100,
        "gross_rate_all_nav": wavg(g, "gross_rate", "cert_nav") / 100,
        "cap_binding_nonres_share": nonres[over].sum() / nonres.sum(),
        "ref_rate_nonres": np.average(g["ref_rate"], weights=nonres) / 100,
    })
cnty_df = pd.DataFrame(rows)
assert len(cnty_df) == N_COUNTIES

# %%
# Cross-check with certified levies / certified NAV (unit level). The sum of
# all units' certified levies in a county divided by the county unit's
# certified NAV equals the NAV-weighted average gross rate, up to units that
# cross county lines and rounding.
bud_df = pd.read_excel(
    os.path.join(data_dir, "2026_Certifed_Budget_Levy_CNAV_Rate_by_Fund.xlsx"),
    sheet_name="Sheet5",
    header=0,
    names=["cnty_cd", "county_name", "unit_type_cd", "unit_type",
           "unit_cd", "unit_name", "fund_cd", "fund_name", "cert_budget",
           "cert_levy", "cert_nav", "cert_rate"],
    dtype={"cnty_cd": str, "county_name": str, "unit_type_cd": str,
           "unit_type": str, "unit_cd": str, "unit_name": str,
           "fund_cd": str, "fund_name": str, "cert_budget": np.float64,
           "cert_levy": np.float64, "cert_nav": np.float64,
           "cert_rate": np.float64},
)
levy = bud_df.groupby("cnty_cd")["cert_levy"].sum().rename("tot_cert_levy")
cty_nav = (
    bud_df[bud_df["unit_type"] == "County"].groupby("cnty_cd")["cert_nav"]
    .max().rename("cnty_unit_cert_nav")
)
cnty_df = cnty_df.merge(levy, left_on="cnty_cd", right_index=True,
                        how="left", validate="1:1")
cnty_df = cnty_df.merge(cty_nav, left_on="cnty_cd", right_index=True,
                        how="left", validate="1:1")
assert not cnty_df.isna().any().any(), "NaNs after merge"
# The county unit's certified NAV equals the sum of district certified NAVs
# in 88 counties. In Boone, Delaware, Tipton, and Vanderburgh the Gateway
# district CNAV report totals are 0.05%-4.2% above the county unit's NAV in
# the DLGF budget file (certification timing; e.g., later NAV amendments).
nav_gap = cnty_df["cnty_unit_cert_nav"] / cnty_df["tot_cert_nav"] - 1
print("Counties where district NAV differs from the county unit NAV:")
print(cnty_df.loc[nav_gap.abs() > 1e-6,
                  ["county_name", "cnty_unit_cert_nav", "tot_cert_nav"]]
      .assign(rel_gap=nav_gap))
assert (nav_gap.abs() <= 1e-6).sum() >= 88
assert nav_gap.abs().max() < 0.05
cnty_df["levy_per_cert_nav"] = (
    cnty_df["tot_cert_levy"] / cnty_df["cnty_unit_cert_nav"]
)
rel = cnty_df["levy_per_cert_nav"] / cnty_df["gross_rate_all_nav"] - 1
print("levy/NAV vs NAV-weighted district rate, relative difference:")
print(rel.describe())
print(cnty_df.loc[rel.abs() > 0.02, ["county_name", "levy_per_cert_nav",
                                     "gross_rate_all_nav"]])
assert rel.abs().median() < 0.005

# County FIPS: DLGF county numbers 01-92 are alphabetical, as are the Census
# county FIPS codes, so FIPS = 18000 + 2 * county number - 1.
cnty_df["county_fips"] = (
    18000 + 2 * cnty_df["cnty_cd"].astype(int) - 1
).astype(str)

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.head(10))
print(cnty_df.describe())

# %%
# 20/80 rule: real and personal property are both assessed at 100% of true
# tax value (assessment ratio 1). The class tax rates differ only because
# they are weighted by where each class of nonresidential property sits.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=1.0,
    tax_rate_real="capped_rate_real",
    assess_ratio_pers=1.0,
    tax_rate_pers="capped_rate_pers",
)

# %%
# Attach Census county populations, append the population-weighted
# Statewide row, and order the columns.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=["n_districts", "tot_cert_nav", "tot_nav_3pct", "tot_nav_bus_pp",
            "tot_cert_levy", "cap_binding_nonres_share", "ref_rate_nonres",
            "gross_rate_nonres", "gross_rate_all_nav", "levy_per_cert_nav"],
)

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
cnty = cnty_df.iloc[:-1]
assert not cnty["county_fips"].duplicated().any(), "Duplicate FIPS"
# No county's capped rate can exceed 3% plus its referendum rate.
assert (cnty["eff_rate_real"] <= 0.03 + cnty["ref_rate_nonres"] + 0.01).all()
print(
    "Median county data center rate: "
    f"{cnty['avg_eff_prop_tax_rate'].median():.4%}"
)

# %%
# Save this DataFrame as a csv file in the data/IN directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/IN/{OUT_FILE}")

# %%
