"""
Code for replicating analyses for Ohio (OH) in DataCenterAtlas.org

Calculates average effective property tax rates by county for tax year 2024
(taxes charged in 2024, collected in calendar year 2025) from Ohio Department
of Taxation, "Fiscal Year 2025 Annual Report," Data Appendix Table 45, "Real
Property Tax: Tax Year 2024 Taxable Values, Effective Tax Rates, Taxes
Charged and Property Tax Relief, by County" (pp. 180-181 of the report; PDF
pages 181-182),
https://dam.assets.ohio.gov/image/upload/tax.ohio.gov/communications/publications/annual_reports/2025annualreport.pdf,
accessed Dec. 1, 2026, saved unmodified as data/OH/2025annualreport.pdf.

Table 45 was extracted with `pdftotext -f 181 -l 182 -layout` and a regex
parser (not in the repo) into data/OH/2025annualreport_table45.csv: 88 county
rows plus the printed "Statewide Total/Average" row. Dollar amounts are in
thousands of dollars, as printed; rates are in mills.

Method: Tier A (published county effective rate). The Class II effective
rate is the county's taxes charged on Class II (commercial, industrial,
mineral, and public utility) real property at rates after HB 920 tax
reduction factors, divided by Class II taxable value, in mills. It covers
every overlapping levy (county, school district, joint vocational school
district, township, municipality, special districts) and is computed before
the non-business and owner-occupancy credits and the homestead exemption,
which don't apply to commercial property. Taxable value is 35% of true
(market) value (R.C. 5715.01; Ohio Adm. Code 5703-25-10), so the real
property tax per dollar of market value is 0.35 * Class II mills / 1000.

20/80 data center rule, case 3: Ohio's tax on general business tangible
personal property was phased out by 2005 H.B. 66; the listing percentage is
zero for tax year 2009 and thereafter (R.C. 5711.22(G)(5)). A data center is
not a public utility, so eff_rate_pers = 0 and
    avg_eff_prop_tax_rate = 0.2 * 0.35 * Class II effective mills / 1000.
See data/OH/README.md.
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
data_dir = os.path.join(proj_dir, "data", "OH")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2024  # tax year 2024, taxes collected in calendar year 2025
STATE_FIPS = 39
N_COUNTIES = 88
ASSESS_RATIO_REAL = 0.35  # taxable value = 35% of true value (R.C. 5715.01)
OUT_FILE = f"cnty_prop_tax_rates_oh_{DATA_YEAR}.csv"
SRC_FILE = os.path.join(data_dir, "2025annualreport_table45.csv")
SRC_COLS = [
    "county_name", "class1_txbl_val_thous", "class2_txbl_val_thous",
    "tot_txbl_val_thous", "class1_eff_rate_mills", "class2_eff_rate_mills",
    "taxes_charged_thous", "nonbus_credit_thous", "owner_occ_credit_thous",
    "homestead_reduct_thous", "net_taxes_charged_thous",
    "net_eff_tax_rate_mills",
]
SRC_DTYPES = {c: np.float64 for c in SRC_COLS[1:]}
SRC_DTYPES["county_name"] = str

# %%
# Read Table 45. The first 88 rows are the counties in alphabetical order;
# nrows=N_COUNTIES drops the last row, the printed "Statewide Total/Average"
# row, which we read separately to check the extraction.
src_df = pd.read_csv(
    SRC_FILE, header=0, usecols=SRC_COLS, nrows=N_COUNTIES, dtype=SRC_DTYPES
)
src_df["county_name"] = src_df["county_name"].str.strip()
tot_row = pd.read_csv(
    SRC_FILE, header=0, usecols=SRC_COLS, skiprows=range(1, N_COUNTIES + 1),
    dtype=SRC_DTYPES
)
assert len(tot_row) == 1
assert tot_row["county_name"].iloc[0] == "Statewide Total/Average"
assert len(src_df) == N_COUNTIES and src_df["county_name"].is_unique

print("DETAILS FOR src_df")
print(src_df.dtypes)
print(src_df.keys())
print(src_df.head(10))
print(src_df.tail(10))
print(src_df.describe())

# %%
# Check the extraction against the printed statewide totals. The county
# amounts are rounded to thousands of dollars, so the sums can differ from
# the printed totals by a few thousand.
for c in [
    "class1_txbl_val_thous", "class2_txbl_val_thous", "tot_txbl_val_thous",
    "taxes_charged_thous", "nonbus_credit_thous", "owner_occ_credit_thous",
    "homestead_reduct_thous", "net_taxes_charged_thous",
]:
    diff = src_df[c].sum() - tot_row[c].iloc[0]
    assert abs(diff) <= 5, f"{c} sums to {src_df[c].sum()}, off by {diff}"
# Class I + Class II taxable value = total taxable value in every county.
assert (
    (src_df["class1_txbl_val_thous"] + src_df["class2_txbl_val_thous"]
     - src_df["tot_txbl_val_thous"]).abs() <= 2
).all()
# Taxes charged = Class I value x Class I rate + Class II value x Class II
# rate in every county (within 0.1%), which confirms that each class rate is
# that class's taxes charged per dollar of taxable value.
implied_tax = (
    src_df["class1_txbl_val_thous"] * src_df["class1_eff_rate_mills"]
    + src_df["class2_txbl_val_thous"] * src_df["class2_eff_rate_mills"]
) / 1000
assert np.allclose(implied_tax, src_df["taxes_charged_thous"], rtol=1e-3)
# The Class II-value-weighted mean of the county Class II rates equals the
# printed statewide Class II rate (66.69 mills).
sw_class2 = np.average(
    src_df["class2_eff_rate_mills"], weights=src_df["class2_txbl_val_thous"]
)
assert abs(sw_class2 - tot_row["class2_eff_rate_mills"].iloc[0]) < 0.01, (
    sw_class2
)
print(f"Statewide Class II effective rate (value-weighted): {sw_class2:.2f}")

# %%
# Compute the tax per dollar of market value on real property and apply the
# 20/80 rule (code/all/cnty_tools.py), case 3:
#   eff_rate_real_i = 0.35 * class2_eff_rate_mills_i / 1000
#   eff_rate_pers_i = 0 (general business TPP is not taxed after 2008)
#   avg_eff_prop_tax_rate_i = REAL_SHARE * eff_rate_real_i
cnty_df = src_df.copy()
cnty_df["class2_eff_tax_rate"] = cnty_df["class2_eff_rate_mills"] / 1000
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=ASSESS_RATIO_REAL,
    tax_rate_real="class2_eff_tax_rate",
    assess_ratio_pers=0.0,
    tax_rate_pers="class2_eff_tax_rate",
)

# %%
# Attach Census county populations (pop_county) and county_fips, put the
# columns in the standard order, and append the population-weighted
# "Statewide" row. Every Table 45 county name matches its Census name.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=[
        "class1_txbl_val_thous", "class2_txbl_val_thous",
        "class1_eff_rate_mills", "class2_eff_rate_mills",
        "class2_eff_tax_rate", "net_eff_tax_rate_mills",
    ],
)

# %%
# Validation checks (county rows only, plus the Statewide row)
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
assert (cnty_df["eff_rate_pers"] == 0).all()
print(
    "Median county data center rate: "
    f"{cnty_df['avg_eff_prop_tax_rate'].iloc[:-1].median():.4%}"
)
print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.describe())

# %%
# Save this DataFrame as a csv file in the data/OH directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/OH/{OUT_FILE}")
# Then run the cross-state check from the repo root and explain any flags:
#   uv run python code/all/cross_state_stats.py --state OH

# %%
