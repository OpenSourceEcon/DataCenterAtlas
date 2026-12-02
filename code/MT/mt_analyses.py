"""
Code for replicating analyses for Montana (MT) in DataCenterAtlas.org

Calculates average effective property tax rates by county for tax year 2024
from Montana Department of Revenue (DOR), "Biennial Report, July 1, 2022 -
June 30, 2024," Appendix: County Summaries,
https://revenue.mt.gov/files/DOR-Publications/Biennial-Reports/July-1-2022-June-30-2024-Biennial-Report/Biennial-Report-7-1-2022-6-30-2024-Appendix-County-Summaries.pdf,
accessed Dec. 1, 2026, saved as
data/MT/Biennial-Report-7-1-2022-6-30-2024-Appendix-County-Summaries.pdf.
This is the newest Biennial Report (the July 2024 - June 2026 edition was not
yet published as of Dec. 1, 2026), and TY 2024 is its newest tax year.

Method: Tier B with the 20/80 rule, case 1 under class 17. For each county
and property
class the appendix gives market ("Assessed") value, taxable value, average
mills, and taxes for TY 2023 and TY 2024. Montana taxes property on taxable
value = market value x a statutory class "tax rate" (an assessment ratio in
other states' terms), and every levy in a levy district (state school
equalization 95 mills, university 6 mills, vo-tech 1.5 mills in five
counties, county, city/town, elementary and high school districts,
countywide school levies, and special districts) applies to the taxable value
of every class. So:
- tau_i = TY 2024 average mills on class 4 commercial property in county i
  (commercial taxes / commercial taxable value), / 1000. This is the combined
  rate of all overlapping jurisdictions, weighted by where commercial
  property sits in the county. It applies to both classes.
- AR_real = AR_pers = 0.9%: a qualified data center's land, improvements,
  and personal property are all class 17 property, taxed at 0.9% of market
  value (MCA 15-6-162). At the user's direction (Dec. 2026), this statutory
  data center classification is built into the rate, because any large data
  center qualifies automatically (no local approval). So the 20/80 weights
  don't change the rate: avg_eff_prop_tax_rate = 0.009 x tau_i.
- For comparison, the rate on a data center taxed under the standard classes
  is kept as std_class_eff_rate = (0.2 x 1.89% + 0.8 x 3%) x tau_i:
  class 4 commercial real property at 1.89% (MCA 15-6-134) and class 8
  equipment above $7 million at 3% (MCA 15-6-138(3)).
Local new or expanding industry abatements (MCA 15-24-1402) are NOT applied.
See data/MT/README.md.

Input extracted from the PDF (pdftotext -layout plus a regex parser) and
checked against the PDF's printed State Total page:
- Biennial-Report-7-1-2022-6-30-2024-Appendix-County-Summaries.csv: every
  class row of every county page (and the State Total page), TY 2023 and TY
  2024, in long format.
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
data_dir = os.path.join(proj_dir, "data", "MT")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    PERS_SHARE, REAL_SHARE, add_20_80_rates, add_pop_and_statewide,
    order_columns, validate_cnty_df
)

DATA_YEAR = 2024  # tax year 2024, the newest year in the Biennial Report
STATE_FIPS = 30
N_COUNTIES = 56  # Montana has 56 counties
N_ROWS_PER_PAGE = 45  # class rows on each county page, including "Total"
OUT_FILE = f"cnty_prop_tax_rates_mt_{DATA_YEAR}.csv"
# Statutory TY 2024 class "tax rates" (taxable value / market value)
AR_REAL = 0.0189  # class 4 commercial and industrial, MCA 15-6-134 (2023)
AR_PERS = 0.03  # class 8 value above $7 million, MCA 15-6-138(3)(b)
AR_CLASS17 = 0.009  # class 17 qualified data centers, MCA 15-6-162(8)
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# %%
# Read the extracted appendix. The file has one row per county page row
# (56 counties plus the "State Total" page, 45 rows each).
num_cols = [f"{v}_{y}" for y in ("ty2023", "ty2024")
            for v in ("acres", "assessed", "taxable", "avg_mills", "taxes")]
app_df = pd.read_csv(
    os.path.join(
        data_dir, "Biennial-Report-7-1-2022-6-30-2024-Appendix-County-Summaries.csv"
    ),
    header=0,
    dtype={"county_name": str, "row_order": int, "tax_class": str,
           "description": str} | {c: np.float64 for c in num_cols},
)
assert app_df["county_name"].nunique() == N_COUNTIES + 1
assert (app_df.groupby("county_name").size() == N_ROWS_PER_PAGE).all()

print("DETAILS FOR app_df")
print(app_df.dtypes)
print(app_df.head(10))
print(app_df.describe())

# %%
# Check the extraction: for TY 2024, every row summed over the 56 county
# pages equals the printed State Total page (within $10 of rounding), and the
# printed State Total row matches the Biennial Report's headline figures.
st_df = app_df[app_df["county_name"] == "State Total"].set_index("description")
cn_df = app_df[app_df["county_name"] != "State Total"]
val24 = ["assessed_ty2024", "taxable_ty2024", "taxes_ty2024"]
sums = cn_df.groupby("description")[val24].sum()
assert ((sums - st_df.loc[sums.index, val24]).abs() <= 10).all().all(), (
    "County pages do not add up to the State Total page"
)
assert st_df.loc["Total", "assessed_ty2024"] == 273_120_877_133
assert st_df.loc["Total", "taxable_ty2024"] == 4_718_548_263
assert st_df.loc["Total", "taxes_ty2024"] == 2_353_866_277
assert st_df.loc["Commercial", "taxes_ty2024"] == 486_428_561
# Note: the printed TY 2023 State Total page does not equal the sum of the
# county pages for classes 14 and 15 (wind generation and CO2 pipelines). We
# use only TY 2024, which matches exactly.

# %%
# Build the county table from the TY 2024 columns of three rows per county:
# "Commercial" (class 4), "Class 8 Subtotal", and "Total".
def pick(desc, prefix):
    out = cn_df.loc[cn_df["description"] == desc,
                    ["county_name"] + val24 + ["avg_mills_ty2024"]]
    return out.rename(columns={
        "assessed_ty2024": f"{prefix}_mkt_val",
        "taxable_ty2024": f"{prefix}_taxable_val",
        "taxes_ty2024": f"{prefix}_taxes",
        "avg_mills_ty2024": f"{prefix}_avg_mills_printed",
    })


cnty_df = pick("Commercial", "comm").merge(
    pick("Class 8 Subtotal", "class8"), on="county_name", how="inner",
    validate="1:1",
).merge(
    pick("Total", "all"), on="county_name", how="inner", validate="1:1"
)
assert len(cnty_df) == N_COUNTIES
assert (cnty_df["comm_taxable_val"] > 0).all()
assert (cnty_df["class8_taxable_val"] > 0).all()

# Average mills = 1000 x taxes / taxable value. These reproduce the printed
# "Avg. Mills" to within 0.02 mill (the largest gap, 0.016 mill, is Garfield
# County's small class 8 base, where taxes are rounded to whole dollars).
for p in ["comm", "class8", "all"]:
    cnty_df[f"{p}_avg_mills"] = (
        1000 * cnty_df[f"{p}_taxes"] / cnty_df[f"{p}_taxable_val"]
    )
    assert np.allclose(cnty_df[f"{p}_avg_mills"],
                       cnty_df[f"{p}_avg_mills_printed"], rtol=0, atol=0.02)

# The county "Total" rows leave out class 17 (qualified data centers). Only
# Silver Bow County has class 17 property in TY 2024, and its printed total
# is exactly the sum of its other rows.
dc = cn_df[(cn_df["description"] == "Data Centers") &
           (cn_df["assessed_ty2024"] > 0)]
assert dc["county_name"].tolist() == ["Silver Bow"]

# Observed commercial ratios, for comparison only: commercial taxable value /
# market value is 1.39%-1.75%, below the statutory 1.89%, because the DOR's
# "Commercial" category includes some property taxed at lower rates (the
# Biennial Report's Table 6.9 shows 1.88% for commercial land and
# improvements alone).
cnty_df["comm_obs_taxable_ratio"] = (
    cnty_df["comm_taxable_val"] / cnty_df["comm_mkt_val"]
)
cnty_df["comm_obs_eff_rate"] = cnty_df["comm_taxes"] / cnty_df["comm_mkt_val"]

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.keys())
print(cnty_df.head(10))
print(cnty_df.tail(10))
print(cnty_df.describe())

# %%
# 20/80 rule with class 17 (case 1): a qualified data center's real and
# personal property are both class 17, taxed at 0.9% of market value, and the
# same county commercial average mills apply to both.
cnty_df["comm_tax_rate"] = cnty_df["comm_avg_mills"] / 1000
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=AR_CLASS17, tax_rate_real="comm_tax_rate",
    assess_ratio_pers=AR_CLASS17, tax_rate_pers="comm_tax_rate",
)
# Comparison only (not used by the web tool): the rate on a data center taxed
# under the standard classes, 20% class 4 commercial (1.89%) and 80% class 8
# equipment (3%).
cnty_df["std_class_eff_rate"] = (
    REAL_SHARE * AR_REAL + PERS_SHARE * AR_PERS) * cnty_df["comm_tax_rate"]

# %%
# Attach Census county populations (pop_county), append the
# population-weighted "Statewide" row, and order the columns.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df, inputs=[
    "comm_mkt_val", "comm_taxable_val", "comm_taxes", "comm_avg_mills",
    "class8_mkt_val", "class8_taxable_val", "class8_taxes",
    "class8_avg_mills", "all_mkt_val", "all_taxable_val", "all_taxes",
    "all_avg_mills", "comm_obs_taxable_ratio", "comm_obs_eff_rate",
    "std_class_eff_rate",
])

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
cnty = cnty_df.iloc[:-1]
print(
    "Median county data center rate: "
    f"{cnty['avg_eff_prop_tax_rate'].median():.4%}"
)
print(f"Median county commercial mills: {cnty['comm_avg_mills'].median():.2f}")
print(f"Median county all-property mills: {cnty['all_avg_mills'].median():.2f}")
print("DETAILS FOR final cnty_df")
print(cnty_df.dtypes)
print(cnty_df.describe())

# %%
# Save this DataFrame as a csv file in the data/MT directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/MT/{OUT_FILE}")
# Then run the cross-state check from the repo root:
#   uv run python code/all/cross_state_stats.py --state MT

# %%
