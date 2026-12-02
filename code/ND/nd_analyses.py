"""
Code for replicating analyses for North Dakota (ND) in DataCenterAtlas.org

Calculates average effective property tax rates by county for taxes levied
in 2025 (payable in 2026) from North Dakota Office of State Tax Commissioner,
"2025 Property Tax Statistical Report" (published June 2026),
https://www.tax.nd.gov/sites/default/files/documents/property-tax/2025-property-tax-statistical-report.pdf,
and its companion Excel file,
https://www.tax.nd.gov/sites/default/files/documents/property-tax/2025-property-tax-statistical-report-data.xlsx,
both accessed Dec. 2, 2026 and saved unmodified in data/ND/. The script reads
only the Excel file (the PDF is kept as the printed reference; the Excel
values match the printed tables, which the checks below confirm against the
printed statewide totals).

Tables used:
- Table 1, "Taxable Valuation of Property Subject to the General Property
  Tax - 2025": commercial property taxable value by county (the
  denominator), and the grand total taxable value (cross-check).
- Table 5, "Taxes Levied on Classes of Property - 2025": ad valorem taxes
  levied on rural commercial and city commercial property (the numerator),
  plus tax increments (TIF) and the other ad valorem classes.
- Table 8, "Average Mill by County - 2025": all-property average mill rate
  (comparison column only).

Method: Tier B (levies / value). Every ad valorem levy in North Dakota (state
medical center, county, city, township, school district, park district, fire,
ambulance, hospital, soil conservation, and other districts) is a mill rate
applied to taxable value, so taxes levied on commercial property divided by
commercial taxable value is the average all-jurisdiction mill rate paid by
commercial property in the county. Taxes levied are before the state-paid
Primary Residence Credit and the homestead and disabled veterans credits,
which apply only to homes in any case, so the measure carries no residential
relief. Tax increments (TIF) are reported in their own column; we allocate
them to commercial property in proportion to city commercial taxes' share of
city taxes (TIF districts are in cities), because the increment value is in
commercial taxable value and its owners pay the full mill rate.

    comm_mills_i = 1000 * (rural_comm_tax_i + city_comm_tax_i
                           + tif_comm_alloc_i) / comm_txbl_val_i

Commercial taxable value = 10% of assessed value (N.D.C.C. 57-02-27(1)(c)),
and assessed value = 50% of true and full value (N.D.C.C. 57-02-01(3)), so
the assessment ratio on market value is AR_real = 0.05.

20/80 data center rule, case 3: all personal property is exempt from
property tax except that of centrally assessed utilities (other than
railroads), property taxed in lieu of ad valorem taxes, and mobile homes
(N.D.C.C. 57-02-08(25)). A data center's servers, networking, cooling, and
electrical equipment that are not part of the building are personal property
(N.D.C.C. 57-02-04(2), 57-02-05.1), so eff_rate_pers = 0 and
    avg_eff_prop_tax_rate_i = 0.2 * 0.05 * comm_mills_i / 1000.
See data/ND/README.md.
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
data_dir = os.path.join(proj_dir, "data", "ND")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2025  # taxes levied for 2025, payable in 2026
STATE_FIPS = 38
N_COUNTIES = 53  # North Dakota has 53 counties
# Commercial taxable value = 10% of assessed value (N.D.C.C. 57-02-27) and
# assessed value = 50% of true and full value (N.D.C.C. 57-02-01(3)).
TXBL_PCT_COMM = 0.10
ASSESS_PCT = 0.50
ASSESS_RATIO_REAL = TXBL_PCT_COMM * ASSESS_PCT  # 0.05
OUT_FILE = f"cnty_prop_tax_rates_nd_{DATA_YEAR}.csv"
SRC_FILE = os.path.join(
    data_dir, "2025-property-tax-statistical-report-data.xlsx"
)

# %%
# Table 1: taxable valuation. Row 1 is the header, rows 2-54 are the 53
# counties in alphabetical order, and row 55 is the printed "Totals" row,
# which nrows=N_COUNTIES leaves out (read separately below as a check).
T1_COLS = [
    "county_src", "ag_acres", "ag_land_txbl_val", "res_txbl_val",
    "comm_txbl_val", "local_txbl_val", "central_txbl_val", "tot_txbl_val",
]
t1_kw = dict(sheet_name="Table 1", usecols="A:H", names=T1_COLS,
             dtype={c: np.float64 for c in T1_COLS[1:]} | {"county_src": str})
t1 = pd.read_excel(SRC_FILE, header=0, nrows=N_COUNTIES, **t1_kw)
t1_tot = pd.read_excel(SRC_FILE, header=None, skiprows=N_COUNTIES + 1,
                       nrows=1, **t1_kw)
assert t1_tot["county_src"].iloc[0] == "Totals"

# Table 5: taxes levied on classes of property. Columns A-M are the ad
# valorem taxes (special taxes and special assessments, columns N onward,
# are not mill levies on taxable value and are left out). Same row layout
# as Table 1.
T5_COLS = [
    "county_src", "rural_ag_tax", "rural_res_tax", "rural_comm_tax",
    "city_ag_tax", "city_res_tax", "city_comm_tax", "tif_tax",
    "fire_exempt_tax", "railroad_tax", "elec_gas_tax", "pipeline_tax",
    "tot_adval_tax",
]
t5_kw = dict(sheet_name="Table 5", usecols="A:M", names=T5_COLS,
             dtype={c: np.float64 for c in T5_COLS[1:]} | {"county_src": str})
t5 = pd.read_excel(SRC_FILE, header=0, nrows=N_COUNTIES, **t5_kw)
t5_tot = pd.read_excel(SRC_FILE, header=None, skiprows=N_COUNTIES + 1,
                       nrows=1, **t5_kw)
assert t5_tot["county_src"].iloc[0] == "Totals"

# Table 8: average mill by county (comparison only). No totals row in the
# Excel sheet beyond the 53 counties is used.
T8_COLS = ["county_src", "t8_adval_tax", "t8_txbl_val", "avg_mill_all_prop"]
t8 = pd.read_excel(
    SRC_FILE, sheet_name="Table 8", header=0, usecols="A:D", names=T8_COLS,
    nrows=N_COUNTIES,
    dtype={c: np.float64 for c in T8_COLS[1:]} | {"county_src": str},
)

for df in (t1, t5, t8):
    df["county_src"] = df["county_src"].str.strip()
    assert len(df) == N_COUNTIES and df["county_src"].is_unique

print("DETAILS FOR t1 (Table 1)")
print(t1.dtypes)
print(t1.head(10))
print(t1.tail(5))
print("DETAILS FOR t5 (Table 5)")
print(t5.dtypes)
print(t5.head(10))
print(t5.tail(5))
print(t5.describe())

# %%
# Check the data against the printed statewide totals (2025 Property Tax
# Statistical Report, pp. 3 and 9) and the internal identities.
# Printed Table 1 totals: commercial 1,828,593,309; grand total 6,375,693,648.
assert abs(t1["comm_txbl_val"].sum() - 1_828_593_309) < 1
assert abs(t1["tot_txbl_val"].sum() - 6_375_693_648) < 2
# Printed Table 5 totals: rural commercial 66,540,226.23; city commercial
# 396,096,480.18; tax increments 10,203,713.63; subtotal ad valorem
# 1,519,435,382.94.
assert abs(t5["rural_comm_tax"].sum() - 66_540_226.23) < 0.05
assert abs(t5["city_comm_tax"].sum() - 396_096_480.18) < 0.05
assert abs(t5["tif_tax"].sum() - 10_203_713.63) < 0.05
assert abs(t5["tot_adval_tax"].sum() - 1_519_435_382.94) < 0.05
for c in T1_COLS[1:]:
    assert abs(t1[c].sum() - t1_tot[c].iloc[0]) < 2, c
for c in T5_COLS[1:]:
    assert abs(t5[c].sum() - t5_tot[c].iloc[0]) < 0.05, c
# The Table 5 class columns add to the ad valorem subtotal in every county.
assert np.allclose(t5[T5_COLS[1:-1]].sum(axis=1), t5["tot_adval_tax"],
                   atol=0.05)
# Residential + commercial + agricultural land + centrally assessed =
# grand total taxable value in every county.
assert np.allclose(
    t1[["ag_land_txbl_val", "res_txbl_val", "comm_txbl_val",
        "central_txbl_val"]].sum(axis=1), t1["tot_txbl_val"], atol=1
)

# %%
# Merge the tables on the report's county names (uppercase, identical in
# all three tables).
cnty_df = t1.merge(t5, on="county_src", how="inner", validate="1:1")
cnty_df = cnty_df.merge(t8, on="county_src", how="inner", validate="1:1")
assert len(cnty_df) == N_COUNTIES
# Table 8 = Table 5 ad valorem subtotal / Table 1 grand total taxable value.
assert np.allclose(cnty_df["t8_adval_tax"], cnty_df["tot_adval_tax"])
assert np.allclose(cnty_df["t8_txbl_val"], cnty_df["tot_txbl_val"], atol=5)
assert np.allclose(
    1000 * cnty_df["tot_adval_tax"] / cnty_df["tot_txbl_val"],
    cnty_df["avg_mill_all_prop"], atol=0.1,  # printed to 0.1 mill
)

# County names: title case, then the Census spellings.
cnty_df["county_name"] = cnty_df["county_src"].str.title()
cnty_df["county_name"] = cnty_df["county_name"].replace(
    {"Lamoure": "LaMoure"}
)
cnty_df["county_name"] = cnty_df["county_name"].replace(
    {"Mchenry": "McHenry"}
)
cnty_df["county_name"] = cnty_df["county_name"].replace(
    {"Mcintosh": "McIntosh"}
)
cnty_df["county_name"] = cnty_df["county_name"].replace(
    {"Mckenzie": "McKenzie"}
)
cnty_df["county_name"] = cnty_df["county_name"].replace(
    {"Mclean": "McLean"}
)

# %%
# Commercial mill rate. TIF taxes are allocated to commercial property in
# proportion to city commercial taxes' share of all city real estate taxes.
city_tax = cnty_df[["city_ag_tax", "city_res_tax", "city_comm_tax"]].sum(
    axis=1
)
cnty_df["tif_comm_share"] = np.where(
    city_tax > 0, cnty_df["city_comm_tax"] / city_tax, 0.0
)
cnty_df["tif_comm_alloc"] = cnty_df["tif_tax"] * cnty_df["tif_comm_share"]
cnty_df["comm_tax"] = (
    cnty_df["rural_comm_tax"] + cnty_df["city_comm_tax"]
    + cnty_df["tif_comm_alloc"]
)
cnty_df["comm_mills"] = 1000 * cnty_df["comm_tax"] / cnty_df["comm_txbl_val"]
cnty_df["comm_mills_no_tif"] = 1000 * (
    cnty_df["rural_comm_tax"] + cnty_df["city_comm_tax"]
) / cnty_df["comm_txbl_val"]
cnty_df["res_mills"] = 1000 * (
    cnty_df["rural_res_tax"] + cnty_df["city_res_tax"]
) / cnty_df["res_txbl_val"]
cnty_df["comm_tax_rate"] = cnty_df["comm_mills"] / 1000
# Implied market value of commercial property (taxable value / 0.05)
cnty_df["comm_fmv"] = cnty_df["comm_txbl_val"] / ASSESS_RATIO_REAL
# Comparison: all-property average mill rate on market value of commercial
# property (Table 8 mills x 0.05), before the 20/80 rule.
cnty_df["all_prop_eff_rate_real"] = (
    ASSESS_RATIO_REAL * cnty_df["avg_mill_all_prop"] / 1000
)
assert (cnty_df["comm_mills"] > 50).all() and (
    cnty_df["comm_mills"] < 500
).all()

# %%
# 20/80 rule (code/all/cnty_tools.py), case 3:
#   eff_rate_real_i = 0.05 * comm_mills_i / 1000
#   eff_rate_pers_i = 0 (business personal property exempt, 57-02-08(25))
#   avg_eff_prop_tax_rate_i = REAL_SHARE * eff_rate_real_i
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=ASSESS_RATIO_REAL,
    tax_rate_real="comm_tax_rate",
    assess_ratio_pers=0.0,
    tax_rate_pers="comm_tax_rate",
)

# %%
# Attach Census county populations (pop_county) and county_fips, append the
# population-weighted "Statewide" row, and put the columns in order.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=[
        "comm_txbl_val", "rural_comm_tax", "city_comm_tax", "tif_tax",
        "tif_comm_alloc", "comm_tax", "comm_fmv", "comm_mills",
        "comm_mills_no_tif", "res_mills", "avg_mill_all_prop",
        "comm_tax_rate", "all_prop_eff_rate_real",
    ],
)

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
assert (cnty_df["eff_rate_pers"] == 0).all()
cnty = cnty_df.iloc[:-1]
sw_comm_mills = 1000 * cnty["comm_tax"].sum() / cnty["comm_txbl_val"].sum()
print(f"Statewide commercial mills (value-weighted): {sw_comm_mills:.2f}")
print(f"Median county commercial mills: {cnty['comm_mills'].median():.2f}")
print(
    "Median county data center rate: "
    f"{cnty['avg_eff_prop_tax_rate'].median():.4%}"
)
print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.describe())

# %%
# Save this DataFrame as a csv file in the data/ND directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/ND/{OUT_FILE}")
# Then run the cross-state check from the repo root and explain any flags:
#   uv run python code/all/cross_state_stats.py --state ND

# %%
