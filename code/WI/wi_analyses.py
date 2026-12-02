"""
Code for replicating analyses for Wisconsin (WI) in DataCenterAtlas.org

Calculates average effective property tax rates by county for 2025 (taxes
levied in 2025, collected in 2026) from Wisconsin Department of Revenue,
Division of State and Local Finance, "2025 Town, Village and City Taxes"
bulletin, Excel release
https://www.revenue.wi.gov/SLFReportscotvc/tvc25.xlsx (sheet "Municipal
Data"), with the explanatory notes in the PDF release
https://www.revenue.wi.gov/SLFReportscotvc/tvc25.PDF, both accessed Dec. 2,
2026 and saved unmodified as data/WI/tvc25.xlsx and data/WI/tvc25.PDF.

Method: Tier A (published full value rates). For each of the 1,913 taxation
districts (towns, villages, and cities, split by county), DOR reports the
total general property tax of every overlapping jurisdiction (school
district, technical college district, county, municipality, special
districts, and TIF increments) and the full (equalized, market) value. The
county "TOTAL ... COUNTY" rows print the county's gross and effective full
value rates. We recompute them to full precision from the county sums of
the municipal rows (and assert they match the printed totals):
    net_eff_rate_j = (sum_i tax_ij - sum_i SLTC_ij) / sum_i FV_ij,
where SLTC is the School Levy Tax Credit, a statutory credit (Wis. Stat.
79.10(4)) applied automatically to all taxable real estate in proportion to
value, so a data center receives it. The gross rate (before the credit) is
kept as a comparison column.

20/80 data center rule, case 3: 2023 Wisconsin Act 12 exempted all personal
property from property tax starting with the Jan. 1, 2024 assessment (Wis.
Stat. 70.111(28)); servers and computer equipment were already exempt under
Wis. Stat. 70.11(39). Full value is market value, so AR_real = 1 and
    avg_eff_prop_tax_rate = 0.2 * net_eff_rate_j.
See data/WI/README.md.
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
data_dir = os.path.join(proj_dir, "data", "WI")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2025  # assessment year 2025: taxes levied 2025, collected 2026
STATE_FIPS = 55
N_COUNTIES = 72
N_TAX_DISTRICTS = 1913  # taxation districts (municipalities split by county)
OUT_FILE = f"cnty_prop_tax_rates_wi_{DATA_YEAR}.csv"
SRC_FILE = os.path.join(data_dir, "tvc25.xlsx")
SRC_COLS = [
    "county_label", "split", "dist_code", "type_name", "doa_pop",
    "full_val", "assess_level", "full_val_excl_tif", "n_tif_dist",
    "split_tid", "tot_prop_tax", "sltc", "gross_rate_print",
    "eff_rate_print", "school_tax", "tech_coll_tax", "county_tax",
    "local_tax", "other_tax",
]
NUM_COLS = [
    "full_val", "full_val_excl_tif", "tot_prop_tax", "sltc", "school_tax",
    "tech_coll_tax", "county_tax", "local_tax", "other_tax",
]

# %%
# Read the "Municipal Data" sheet. Rows 0-4 are the title and the four
# header rows; the data start at row 5. Column T (school district codes) is
# not needed. The sheet holds municipal rows (county label in column A and a
# quoted district code in column C), one "   TOTAL <NAME> COUNTY" row after
# each county's municipalities, blank spacer rows, and the TOTAL TOWNS /
# VILLAGES / CITIES / STATE rows at the bottom. We split them by label below
# rather than by row position.
raw = pd.read_excel(
    SRC_FILE, sheet_name="Municipal Data", header=None, skiprows=5,
    usecols="A:S", names=SRC_COLS, dtype=object,
)
raw["county_label"] = raw["county_label"].astype("string").str.strip()
raw = raw[raw["county_label"].notna()].copy()
for c in NUM_COLS + ["gross_rate_print", "eff_rate_print"]:
    raw[c] = pd.to_numeric(raw[c], errors="raise").astype(np.float64)

is_tot = raw["county_label"].str.startswith("TOTAL ")
muni_df = raw[~is_tot].copy()
tot_df = raw[is_tot].copy()
muni_df["dist_code"] = muni_df["dist_code"].str.replace('"', "").str.strip()
muni_df["county_label"] = muni_df["county_label"].str.replace(
    " COUNTY$", "", regex=True
)
assert len(muni_df) == N_TAX_DISTRICTS, len(muni_df)
assert muni_df["dist_code"].str.fullmatch(r"\d{5}").all()
assert muni_df["dist_code"].is_unique
assert muni_df["county_label"].nunique() == N_COUNTIES
assert muni_df[NUM_COLS].notna().all().all()
# Total property tax = school + technical college + county + local + other
# taxes in every taxation district (to the dollar).
comp = muni_df[
    ["school_tax", "tech_coll_tax", "county_tax", "local_tax", "other_tax"]
].sum(axis=1)
assert (comp - muni_df["tot_prop_tax"]).abs().max() <= 2

print("DETAILS FOR muni_df")
print(muni_df.dtypes)
print(muni_df.keys())
print(muni_df.head(10))
print(muni_df.tail(10))
print(muni_df.describe())

# %%
# Aggregate the taxation districts to counties. Multi-county villages and
# cities are already split into one taxation district per county.
cnty_df = muni_df.groupby("county_label", as_index=False)[NUM_COLS].sum()
cnty_df["n_tax_dist"] = (
    muni_df.groupby("county_label")["dist_code"].count().values
)
cnty_df["tot_prop_tax_net_sltc"] = cnty_df["tot_prop_tax"] - cnty_df["sltc"]
# Full value rates per dollar of full (market) value, including TIF value
# increments: the tax on TIF increments is in "other taxes", so the
# denominator must include the increment value too (as in DOR's rates).
cnty_df["gross_full_val_rate"] = cnty_df["tot_prop_tax"] / cnty_df["full_val"]
cnty_df["net_eff_full_val_rate"] = (
    cnty_df["tot_prop_tax_net_sltc"] / cnty_df["full_val"]
)
cnty_df["school_share_of_tax"] = (
    cnty_df["school_tax"] + cnty_df["tech_coll_tax"]
) / cnty_df["tot_prop_tax"]

# %%
# Check the aggregation against DOR's printed county totals and state total.
tot_df["county_label"] = tot_df["county_label"].str.replace(
    "^TOTAL ", "", regex=True
)
cty_tot = tot_df[tot_df["county_label"].str.endswith(" COUNTY")].copy()
cty_tot["county_label"] = cty_tot["county_label"].str.replace(
    " COUNTY$", "", regex=True
)
assert len(cty_tot) == N_COUNTIES
chk = cnty_df.merge(cty_tot, on="county_label", how="outer",
                    suffixes=("", "_print"), validate="1:1", indicator=True)
assert (chk["_merge"] == "both").all()
for c in NUM_COLS:
    assert (chk[c] - chk[c + "_print"]).abs().max() <= 5, c
# Printed rates are rounded to 5 decimals.
assert (chk["gross_full_val_rate"] - chk["gross_rate_print"]).abs().max() \
    <= 5.01e-6
assert (chk["net_eff_full_val_rate"] - chk["eff_rate_print"]).abs().max() \
    <= 5.01e-6
st = tot_df[tot_df["county_label"] == "STATE"].iloc[0]
for c in NUM_COLS:
    assert abs(cnty_df[c].sum() - st[c]) <= 5, c
print(
    f"State full value {st['full_val']:,.0f}; total tax "
    f"{st['tot_prop_tax']:,.0f}; SLTC {st['sltc']:,.0f}; printed gross "
    f"rate {st['gross_rate_print']}; effective rate {st['eff_rate_print']}"
)

# %%
# County names in Census capitalization ("ST CROIX" -> "St. Croix",
# "FOND DU LAC" -> "Fond du Lac").
cnty_df["county_name"] = cnty_df["county_label"].str.title()
cnty_df["county_name"] = cnty_df["county_name"].replace(
    {"Fond Du Lac": "Fond du Lac", "St Croix": "St. Croix"}
)

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.head(10))
print(cnty_df.describe())

# %%
# 20/80 data center rule (code/all/cnty_tools.py), case 3: personal
# property has been exempt since the Jan. 1, 2024 assessment (2023 Act 12),
# so assess_ratio_pers = 0. Full value is DOR's estimate of market value, so
# assess_ratio_real = 1 and the real rate is the net effective full value
# rate (after the School Levy Tax Credit, which every taxable parcel gets).
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=1.0,
    tax_rate_real="net_eff_full_val_rate",
    assess_ratio_pers=0.0,
    tax_rate_pers="net_eff_full_val_rate",
)
# Comparison only: the data center rate before the School Levy Tax Credit.
cnty_df["gross_dc_rate_comparison"] = 0.2 * cnty_df["gross_full_val_rate"]

# %%
# Attach Census county populations (pop_county) and county_fips, append the
# population-weighted "Statewide" row, and put the columns in order.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=[
        "n_tax_dist", "full_val", "full_val_excl_tif", "tot_prop_tax",
        "school_tax", "tech_coll_tax", "county_tax", "local_tax",
        "other_tax", "sltc", "tot_prop_tax_net_sltc", "school_share_of_tax",
        "gross_full_val_rate", "net_eff_full_val_rate",
        "gross_dc_rate_comparison",
    ],
)

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
assert (cnty_df["eff_rate_pers"] == 0).all()
print(
    "Median county data center rate: "
    f"{cnty_df['avg_eff_prop_tax_rate'].iloc[:-1].median():.4%}"
)
print(cnty_df.iloc[:-1].sort_values("avg_eff_prop_tax_rate")[
    ["county_name", "net_eff_full_val_rate", "avg_eff_prop_tax_pct"]
].to_string())

# %%
# Save this DataFrame as a csv file in the data/WI directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/WI/{OUT_FILE}")
# Then run the cross-state check from the repo root and explain any flags:
#   uv run python code/all/cross_state_stats.py --state WI

# %%
