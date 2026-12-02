"""
Code for replicating analyses for Hawaii (HI) in DataCenterAtlas.org

Calculates average effective property tax rates by county for the tax
(fiscal) year July 1, 2026 to June 30, 2027 (labeled 2027, the year it ends)
from the statewide reports compiled by the Technical Branch, Real Property
Assessment Division, Department of Budget and Fiscal Services, City and
County of Honolulu, "2026-27 Statewide Reports,"
https://realproperty.honolulu.gov/statewide-reports/2026-27/, July 2026,
accessed Dec. 1, 2026:
- "Real Property Tax Rates for Tax Year July 1, 2026 to June 30, 2027,"
  state-report-fy27-final_tax-rates.pdf (rates per $1,000 of net taxable
  value by county and land use class).
- "Real Property Tax Valuation for Tax Year July 1, 2026 to June 30, 2027"
  for the State (state-report-fy27-state.pdf) and for each county
  (state-report-fy27-final_honolulu.pdf, state-report-fy27_final_maui.pdf,
  state-report-fy27-final_hawaii.pdf, state-report-fy27-final_kauai.pdf):
  gross valuation, exemptions, net valuation, valuation for tax rate, tax
  rate, and amounts raised by land use class, in thousands of dollars.

Inputs extracted from the PDFs by code/HI/hi_extract_pdfs.py (`pdftotext
-layout` plus a regex parser) into CSVs of the same names in data/HI/. This script checks
the extraction against the PDFs' printed totals and rates.

Method: Tier C-like (statutory rate, assessment at 100% of market value).
Hawaii's four county governments (Honolulu, Maui, Hawaii, Kauai) are the only
property taxing jurisdictions: no state, school district, or special
district property tax. Each county council sets a rate per $1,000 of net
taxable value for each land use class, and real property is assessed at 100%
of market value. A data center is valued in the Industrial class, whose rate
equals the Commercial rate in Honolulu, Hawaii, and Kauai counties; in Maui
County Industrial is $7.05 and Commercial $6.05 (kept as a comparison
column). No commercial or industrial rate is tiered in FY 2026-27.

Kalawao County (FIPS 15005, the Kalaupapa Settlement) has no county
government and levies no property tax; it is in Maui's taxation district
(HRS 4-1(2)), so it gets the Maui County rates.

20/80 data center rule, case 3: Hawaii taxes only real property (no tax on
business tangible personal property), so eff_rate_pers = 0 and
    avg_eff_prop_tax_rate = 0.2 * 1.0 * industrial rate / 1000.
See data/HI/README.md.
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
data_dir = os.path.join(proj_dir, "data", "HI")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    REAL_SHARE, add_20_80_rates, add_pop_and_statewide, order_columns,
    validate_cnty_df
)

DATA_YEAR = 2027  # tax year July 1, 2026 - June 30, 2027 (ends in 2027)
STATE_FIPS = 15
N_COUNTIES = 5  # Hawaii, Honolulu, Kalawao, Kauai, Maui
OUT_FILE = f"cnty_prop_tax_rates_hi_{DATA_YEAR}.csv"
RATE_FILE = "state-report-fy27-final_tax-rates.csv"
VAL_FILES = {
    "Honolulu": "state-report-fy27-final_honolulu.csv",
    "Maui": "state-report-fy27_final_maui.csv",
    "Hawaii": "state-report-fy27-final_hawaii.csv",
    "Kauai": "state-report-fy27-final_kauai.csv",
}
STATE_VAL_FILE = "state-report-fy27-state.csv"
# Census county FIPS codes of the four taxing counties
CNTY_FIPS = {"Hawaii": "15001", "Honolulu": "15003", "Kauai": "15007",
             "Maui": "15009"}
KALAWAO_FIPS = "15005"
# Assessment ratio: real property is assessed at 100% of market value
AR_REAL = 1.0
# Amounts in the valuation reports are in thousands of dollars, rounded;
# tolerance (thousands) for sums of rounded figures.
TOL = 5
VAL_COLS = ["gross_val", "exemptions", "net_val", "half_appeal_val",
            "n_appeals", "val_for_tax_rate", "amount_raised"]

# %%
# Tax rates per $1,000 of net taxable value, by county and land use class.
# 61 class rows (Honolulu 13, Maui 22, Kauai 14, Hawaii 12); Honolulu's
# Public Service class is printed as "-" (fully exempt) and read as NaN.
rates = pd.read_csv(
    os.path.join(data_dir, RATE_FILE),
    dtype={"county": str, "land_use_class": str,
           "tax_rate_per_1000_net_taxable": np.float64},
)
assert len(rates) == 61
assert rates["county"].value_counts().to_dict() == {
    "Maui": 22, "Kauai": 14, "Honolulu": 13, "Hawaii": 12}
print("DETAILS FOR rates")
print(rates.dtypes)
print(rates.to_string())

# Commercial and Industrial class rates (one, untiered, rate per county)
ci = rates[rates["land_use_class"].isin(["Commercial", "Industrial"])]
assert len(ci) == 8 and not ci.duplicated(["county", "land_use_class"]).any()
ci = ci.pivot(index="county", columns="land_use_class",
              values="tax_rate_per_1000_net_taxable")
# No commercial or industrial tier rows exist in FY 2026-27
assert not rates["land_use_class"].str.contains(
    "Commercial Tier|Industrial Tier|Commercial .*Tier 1", regex=True).any()
print(ci)

# %%
# County valuation reports: check the extraction against printed totals
val = {}
for cnty, fn in VAL_FILES.items():
    df = pd.read_csv(os.path.join(data_dir, fn), dtype={"tier": str})
    assert (df["county"] == cnty).all()
    main = df[df["tier"].isna() & (df["land_use_class"] != "TOTAL")]
    tot = df[df["land_use_class"] == "TOTAL"]
    assert len(tot) == 1
    for c in VAL_COLS:
        assert abs(main[c].sum() - tot[c].iloc[0]) <= TOL, (cnty, c)
    # Tier rows sum to their class row
    tiers = df[df["tier"].notna()]
    for cls, g in tiers.groupby("land_use_class"):
        row = main[main["land_use_class"] == cls].iloc[0]
        for c in ["val_for_tax_rate", "amount_raised"]:
            assert abs(g[c].sum() - row[c]) <= TOL, (cnty, cls, c)
    # Rate x valuation for tax rate = amount raised (within rounding)
    rated = df[df["tax_rate_per_1000"].notna()]
    calc = rated["val_for_tax_rate"] * rated["tax_rate_per_1000"] / 1_000
    assert (abs(calc - rated["amount_raised"]) <= 1).all(), cnty
    # Commercial and Industrial rates agree with the tax rate report
    for cls in ["Commercial", "Industrial"]:
        r = main.loc[main["land_use_class"] == cls, "tax_rate_per_1000"]
        assert len(r) == 1 and np.isclose(r.iloc[0], ci.at[cnty, cls])
    val[cnty] = main.set_index("land_use_class")

# Statewide report: Commercial, Industrial, and TOTAL rows equal the sum of
# the four county reports
st = pd.read_csv(os.path.join(data_dir, STATE_VAL_FILE),
                 dtype={"tier": str}).set_index("land_use_class")
tot_cnty = sum(pd.read_csv(os.path.join(data_dir, fn)).set_index(
    "land_use_class").loc["TOTAL", VAL_COLS] for fn in VAL_FILES.values())
for c in VAL_COLS:
    assert abs(st.at["TOTAL", c] - tot_cnty[c]) <= TOL, c
    for cls in ["Commercial", "Industrial"]:
        s = sum(val[k].at[cls, c] for k in val)
        assert abs(st.at[cls, c] - s) <= TOL, (cls, c)
print("Valuation extraction checks passed.")

# %%
# County DataFrame: statutory industrial and commercial rates, plus the
# commercial and industrial amounts raised and valuations for comparison
cnty_df = pd.DataFrame({"county_name": list(CNTY_FIPS)})
cnty_df["county_fips"] = cnty_df["county_name"].map(CNTY_FIPS)
cnty_df["rate_county"] = cnty_df["county_name"]
cnty_df["ind_rate_per_1000"] = cnty_df["county_name"].map(ci["Industrial"])
cnty_df["comm_rate_per_1000"] = cnty_df["county_name"].map(ci["Commercial"])
for cls, p in [("Commercial", "comm"), ("Industrial", "ind")]:
    for c, nm in [("gross_val", "gross_val_thous"),
                  ("net_val", "net_val_thous"),
                  ("amount_raised", "amount_raised_thous")]:
        cnty_df[f"{p}_{nm}"] = cnty_df["county_name"].map(
            {k: float(v.at[cls, c]) for k, v in val.items()})
# Comparison: commercial + industrial taxes raised per dollar of gross
# (pre-exemption) valuation, which reflects exemptions and appeals
cnty_df["ci_tax_per_gross_val"] = (
    (cnty_df["comm_amount_raised_thous"] + cnty_df["ind_amount_raised_thous"])
    / (cnty_df["comm_gross_val_thous"] + cnty_df["ind_gross_val_thous"])
)

# Kalawao County: no county government or property tax of its own; it is in
# Maui's taxation district (HRS 4-1(2)), so it gets the Maui County rates.
# Its valuation columns are set to 0 (not in any report).
kal = cnty_df[cnty_df["county_name"] == "Maui"].copy()
kal["county_name"] = "Kalawao"
kal["county_fips"] = KALAWAO_FIPS
kal["rate_county"] = "Maui"
for c in [c for c in kal.columns if c.endswith("_thous")]:
    kal[c] = 0.0
cnty_df = pd.concat([cnty_df, kal], ignore_index=True)

cnty_df["ind_tax_rate"] = cnty_df["ind_rate_per_1000"] / 1_000
cnty_df["comm_tax_rate"] = cnty_df["comm_rate_per_1000"] / 1_000
# Comparison: data center rate if valued in the Commercial class
cnty_df["comm_class_dc_rate"] = (
    REAL_SHARE * AR_REAL * cnty_df["comm_tax_rate"])
print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.to_string())

# %%
# 20/80 rule, case 3: real property taxed at the Industrial class rate on
# 100% of market value; Hawaii does not tax personal property.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=AR_REAL, tax_rate_real="ind_tax_rate",
    assess_ratio_pers=0.0, tax_rate_pers="ind_tax_rate",
)

# %%
# Populations, Statewide row, standard column order, validation
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df, inputs=[
    "rate_county", "ind_rate_per_1000", "comm_rate_per_1000",
    "comm_gross_val_thous", "comm_net_val_thous", "comm_amount_raised_thous",
    "ind_gross_val_thous", "ind_net_val_thous", "ind_amount_raised_thous",
    "ind_tax_rate", "comm_tax_rate", "ci_tax_per_gross_val",
    "comm_class_dc_rate",
])
validate_cnty_df(cnty_df, N_COUNTIES)
cnty = cnty_df[cnty_df["county_name"] != "Statewide"]
print(cnty.sort_values("avg_eff_prop_tax_rate", ascending=False)[
    ["county_name", "pop_county", "eff_rate_real", "avg_eff_prop_tax_pct"]
].to_string())
print("Median county rate (pct):", cnty["avg_eff_prop_tax_pct"].median())
print("Statewide pop-weighted rate (pct):",
      cnty_df["avg_eff_prop_tax_pct"].iloc[-1])

# %%
# Save this DataFrame as a csv file in the data/HI directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/HI/{OUT_FILE}")

# %%
