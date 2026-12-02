"""
Extract the taxes payable 2026 county rows from the Minnesota Department of
Revenue (DOR) Property Tax History Data portal workbook for DataCenterAtlas.org

Source: Minnesota Department of Revenue, Property Tax Division, "Property Tax
History Data," "Download All Data" link,
https://www.revenue.state.mn.us/property-tax-history-data/All-PTX-Data-History-Excel
(redirects to
https://www.revenue.state.mn.us/sites/default/files/2026-07/data-portal-excel.xlsx),
accessed Dec. 2, 2026, saved unmodified as data/MN/data-portal-excel.xlsx.

The workbook is 79 MB because it holds every payable year 2005-2026 for the
state, the 87 counties, every city and town, and every school district. The
analysis script (code/MN/mn_analyses.py) needs only the 87 county rows for
taxes payable 2026, so this script copies those rows, with every column and
the original column headers, unchanged, into
data/MN/data-portal-excel_county_2026.csv. It checks the extraction against
the "State" sheet: every numeric column that is a sum (market values, tax
capacities, levies, credits, net taxes) must add up across the 87 counties
to the statewide payable 2026 value.

Run from the repo root:
    uv run python code/MN/mn_extract_xlsx.py
"""
# %%
import os
from pathlib import Path
import numpy as np
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "MN")
SRC_FILE = os.path.join(data_dir, "data-portal-excel.xlsx")
OUT_FILE = os.path.join(data_dir, "data-portal-excel_county_2026.csv")
PAY_YEAR = "2026"  # taxes payable 2026 (assessment of Jan. 2, 2025)
N_COUNTIES = 87

# %%
# Row 1 of each sheet holds column-group labels; row 2 holds the column
# names, so header=1. Keep Year and the county code (CO) as strings.
cnty = pd.read_excel(
    SRC_FILE, sheet_name="County", header=1,
    dtype={"Jurisdiction": str, "Year": str, "CO": str, "County": str},
)
state = pd.read_excel(
    SRC_FILE, sheet_name="State", header=1,
    dtype={"Jurisdiction": str, "Year": str},
)
cnty = cnty[cnty["Year"] == PAY_YEAR].reset_index(drop=True)
state = state[state["Year"] == PAY_YEAR].reset_index(drop=True)
assert len(cnty) == N_COUNTIES and cnty["CO"].is_unique
assert cnty["County"].is_unique
assert len(state) == 1
print(cnty.iloc[:, :6].head())
print(cnty.iloc[:, :6].tail())

# %%
# Check: county sums equal the statewide values for every additive column.
# Rates, averages, and counts per homestead are not additive and are skipped.
skip = ("Rate", "Average")
checked = 0
for c in state.columns:
    if c in ("Jurisdiction", "Year") or any(s in c for s in skip):
        continue
    if c not in cnty.columns or not pd.api.types.is_numeric_dtype(cnty[c]):
        continue
    sv = float(state[c].iloc[0])
    cs = float(cnty[c].sum())
    assert np.isclose(cs, sv, rtol=1e-9, atol=2.0), (
        f"{c}: county sum {cs:,.0f} != state {sv:,.0f}"
    )
    checked += 1
print(f"{checked} additive columns match the State sheet totals")
assert checked > 150

# %%
cnty.to_csv(OUT_FILE, index=False)
print(f"Wrote {OUT_FILE}: {cnty.shape}")
