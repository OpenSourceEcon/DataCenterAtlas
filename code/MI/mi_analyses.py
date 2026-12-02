"""
Code for replicating analyses for Michigan (MI) in DataCenterAtlas.org

Calculates average effective property tax rates by county for tax year 2025
(summer and winter 2025 levies) from Michigan Department of Treasury, "2025
Commercial, Industrial and Utility Property Tax Report" (Form 2825, the "CIU
Tax Levy Report"), "Average Property Tax Rate Data" and the county levy
tables, report pages 1-12,
https://www.michigan.gov/taxes/-/media/Project/Websites/taxes/Tax-Levy-Reports/2025-CIU-Tax-Levy-Report.pdf,
accessed Dec. 2, 2026, saved unmodified as
data/MI/2025-CIU-Tax-Levy-Report.pdf. The comparison all-class rate comes
from Treasury's "2025 Ad Valorem Property Tax Report" (Form 625),
https://www.michigan.gov/taxes/-/media/Project/Websites/taxes/Tax-Levy-Reports/2025-Ad-Valorem-Tax-Levy-Report.pdf,
saved as data/MI/2025-Ad-Valorem-Tax-Levy-Report.pdf. Both tables were
extracted to CSV by code/MI/mi_extract_pdfs.py (pdftotext -layout + regex,
asserted against the printed totals).

Method: Tier B. For county j, the CIU report gives the total tax levied by
every jurisdiction (State Education Tax, county, township, city, village,
authorities, local school, ISD, and community college) on commercial,
industrial, and utility (CIU) real and personal property, L_j, and that
property's taxable value TV_j. L_j / TV_j is the average CIU rate in mills.
It is diluted by industrial personal property (IPP), which is exempt from the
6-mill State Education Tax (SET) and the 18 school operating mills (MCL
211.903, MCL 380.1211(1)), and by Renaissance Zone property. Because every
other CIU dollar pays exactly 6 SET mills, the share of CIU taxable value that
pays the SET is s_j = SET_j / (0.006 * TV_j), and the average rate on CIU
property that pays the full non-homestead millage is

    tau_full_j = L_j / TV_j + 24 mills * (1 - s_j).

A data center sits on a commercial parcel (MCL 211.34c(2)(b)), so its real
property pays tau_full_j and its equipment is commercial personal property
(CPP, MCL 211.34c(3)(b)(i)), which is exempt from 12 of the 18 school
operating mills (MCL 380.1211(4)): tau_pers_j = tau_full_j - 12 mills.
Taxable value of new property = state equalized value = 50% of true cash
value (Mich. Const. art. IX, sec. 3; MCL 211.27a), so AR = 0.5 for both
classes, and (20/80 rule, case 2: same ratio, different rates)

    avg_eff_prop_tax_rate_j = 0.2 * 0.5 * tau_full_j
                              + 0.8 * 0.5 * (tau_full_j - 12 mills).

See data/MI/README.md.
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
data_dir = os.path.join(proj_dir, "data", "MI")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2025
STATE_FIPS = 26
N_COUNTIES = 83  # Michigan has 83 counties
OUT_FILE = f"cnty_prop_tax_rates_mi_{DATA_YEAR}.csv"
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.
ASSESS_RATIO = 0.5  # SEV = 50% of true cash value; new property TV = SEV
SET_MILLS = 6.0  # State Education Tax (MCL 211.903)
SCH_OPER_MILLS = 18.0  # school operating mills on non-homestead property
CPP_EXEMPT_MILLS = 12.0  # CPP exempt from 12 school operating mills
CIU_FILE = os.path.join(data_dir, "2025-CIU-Tax-Levy-Report_cnty_summary.csv")
AV_FILE = os.path.join(
    data_dir, "2025-Ad-Valorem-Tax-Levy-Report_cnty_avg_rate.csv"
)

# %%
# Read the extracted CIU county table. The first 83 rows are the counties in
# alphabetical order; nrows=N_COUNTIES drops the printed "STATE TOTALS" row.
ciu_cols = [
    "county_name", "ciu_txbl_val", "ciu_set_levy", "ciu_other_levy",
    "ciu_tot_levy", "ciu_avg_rate_mills", "cnty_tot_levy_incl_set",
    "twp_tot_levy", "city_tot_levy", "vil_tot_levy", "sch_tot_levy",
]
ciu_df = pd.read_csv(
    CIU_FILE, header=0, usecols=ciu_cols, nrows=N_COUNTIES,
    dtype={c: (str if c == "county_name" else np.float64) for c in ciu_cols},
)
ciu_tot = pd.read_csv(
    CIU_FILE, header=0, usecols=ciu_cols,
    skiprows=range(1, N_COUNTIES + 1),
)
assert len(ciu_df) == N_COUNTIES and ciu_df["county_name"].is_unique
assert ciu_tot["county_name"].iloc[0] == "STATE TOTALS"

av_df = pd.read_csv(
    AV_FILE, header=0, usecols=["county_name", "all_avg_rate_mills"],
    nrows=N_COUNTIES, dtype={"county_name": str,
                             "all_avg_rate_mills": np.float64},
)
assert len(av_df) == N_COUNTIES

print("DETAILS FOR ciu_df")
print(ciu_df.dtypes)
print(ciu_df.keys())
print(ciu_df.head(10))
print(ciu_df.tail(10))
print(ciu_df.describe())

# %%
# Merge and fix the two county names Treasury spells out ("Saint Clair",
# "Saint Joseph"); the Census names are "St. Clair" and "St. Joseph".
cnty_df = ciu_df.merge(av_df, on="county_name", how="inner", validate="1:1")
assert len(cnty_df) == N_COUNTIES and not cnty_df.isna().any().any()
cnty_df["county_name"] = cnty_df["county_name"].replace(
    {"Saint Clair": "St. Clair", "Saint Joseph": "St. Joseph"}
)

# %%
# Full non-homestead rate on CIU property that pays the SET and school
# operating mills (see the module docstring):
#   s_j = SET_j / (0.006 * TV_j)
#   tau_full_j = L_j / TV_j + 24 * (1 - s_j)   [mills]
cnty_df["set_paying_share"] = (
    cnty_df["ciu_set_levy"] / (SET_MILLS / 1000 * cnty_df["ciu_txbl_val"])
)
assert (cnty_df["set_paying_share"] > 0.4).all()
assert (cnty_df["set_paying_share"] <= 1.0 + 1e-6).all()
cnty_df["set_paying_share"] = cnty_df["set_paying_share"].clip(upper=1.0)
cnty_df["ciu_exempt_share"] = 1 - cnty_df["set_paying_share"]
cnty_df["full_nonhmstd_rate_mills"] = (
    cnty_df["ciu_avg_rate_mills"]
    + (SET_MILLS + SCH_OPER_MILLS) * cnty_df["ciu_exempt_share"]
)
cnty_df["cpp_rate_mills"] = (
    cnty_df["full_nonhmstd_rate_mills"] - CPP_EXEMPT_MILLS
)
cnty_df["tax_rate_full"] = cnty_df["full_nonhmstd_rate_mills"] / 1000
cnty_df["tax_rate_cpp"] = cnty_df["cpp_rate_mills"] / 1000

# Statewide check: the same adjustment on the printed STATE TOTALS row
s_sw = ciu_tot["ciu_set_levy"].iloc[0] / (
    SET_MILLS / 1000 * ciu_tot["ciu_txbl_val"].iloc[0]
)
print(
    f"Statewide: CIU avg rate {ciu_tot['ciu_avg_rate_mills'].iloc[0]:.2f} "
    f"mills, SET-paying share {s_sw:.4f}, full non-homestead rate "
    f"{ciu_tot['ciu_avg_rate_mills'].iloc[0] + 24 * (1 - s_sw):.2f} mills"
)

# %%
# 20/80 rule (code/all/cnty_tools.py), case 2: AR = 0.5 for both classes;
# real property pays the full non-homestead rate, data center equipment
# (commercial personal property) pays 12 fewer school operating mills.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=ASSESS_RATIO,
    tax_rate_real="tax_rate_full",
    assess_ratio_pers=ASSESS_RATIO,
    tax_rate_pers="tax_rate_cpp",
)

# Comparison columns (not used by the web tool):
# - unadj_ciu_avg_eff_rate: 0.5 x the published CIU average rate for both
#   classes (no IPP/Renaissance Zone add-back, no CPP exemption).
# - ipp_avg_eff_rate: the 20/80 rate if the equipment were industrial
#   personal property (exempt from the SET and all 18 school operating
#   mills), e.g., if an assessor classified the parcel as industrial.
# - all_class_avg_rate_mills: Treasury's all-class average rate (levies on
#   all property / all taxable value), which includes homesteads.
cnty_df["unadj_ciu_avg_eff_rate"] = (
    ASSESS_RATIO * cnty_df["ciu_avg_rate_mills"] / 1000
)
cnty_df["ipp_avg_eff_rate"] = ASSESS_RATIO * (
    0.2 * cnty_df["tax_rate_full"]
    + 0.8 * (cnty_df["tax_rate_full"]
             - (SET_MILLS + SCH_OPER_MILLS) / 1000)
)
cnty_df = cnty_df.rename(
    columns={"all_avg_rate_mills": "all_class_avg_rate_mills"}
)

# %%
# Attach Census county populations (pop_county) and county_fips, put the
# columns in the standard order, and append the population-weighted
# "Statewide" row.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=[
        "ciu_txbl_val", "ciu_set_levy", "ciu_other_levy", "ciu_tot_levy",
        "cnty_tot_levy_incl_set", "twp_tot_levy", "city_tot_levy",
        "vil_tot_levy", "sch_tot_levy", "ciu_avg_rate_mills",
        "set_paying_share", "ciu_exempt_share", "full_nonhmstd_rate_mills",
        "cpp_rate_mills", "all_class_avg_rate_mills",
        "unadj_ciu_avg_eff_rate", "ipp_avg_eff_rate",
    ],
)

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
cnty = cnty_df.iloc[:-1]
# The formula reduces to 0.5 * tau_full - 0.8 * 0.5 * 0.012 = 0.5 tau - 0.0048
assert np.allclose(
    cnty["avg_eff_prop_tax_rate"],
    ASSESS_RATIO * cnty["tax_rate_real"]
    - 0.8 * ASSESS_RATIO * CPP_EXEMPT_MILLS / 1000,
)
print(
    "Median county data center rate: "
    f"{cnty['avg_eff_prop_tax_rate'].median():.4%}"
)

# %%
# Save this DataFrame as a csv file in the data/MI directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/MI/{OUT_FILE}")
