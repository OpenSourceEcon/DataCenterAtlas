"""
Extract county tables from Michigan Department of Treasury property tax levy
reports (PDFs exported from Excel) for DataCenterAtlas.org (MI).

Sources (saved unmodified in data/MI/, accessed Dec. 2, 2026):
1. "2025 Commercial, Industrial and Utility Property Tax Report" (Form 2825),
   https://www.michigan.gov/taxes/-/media/Project/Websites/taxes/Tax-Levy-Reports/2025-CIU-Tax-Levy-Report.pdf
   -> data/MI/2025-CIU-Tax-Levy-Report_cnty_summary.csv
   County summary tables on PDF pages 5-16 (report pages 1-12):
   "Average Property Tax Rate Data" (pp. 5-6), "County Property Taxes
   Levied" (7-8), "Township ..." (9-10), "City ..." (11-12), "Village ..."
   (13-14), and "School Property Taxes Levied" (15-16).
2. "2025 Ad Valorem Property Tax Report, All Classes of Property" (Form 625),
   https://www.michigan.gov/taxes/-/media/Project/Websites/taxes/Tax-Levy-Reports/2025-Ad-Valorem-Tax-Levy-Report.pdf
   -> data/MI/2025-Ad-Valorem-Tax-Levy-Report_cnty_avg_rate.csv
   "Average Property Tax Rate Data" on PDF pages 5-6 (comparison only).

Method: `pdftotext -f <p> -l <p> -layout` and a regular expression for each
county row. Each output CSV has the 83 county rows (alphabetical, as printed)
and the printed "STATE TOTALS" row last. Every value column is asserted
against the printed totals, and each county's levy components are asserted
to add up to its printed total levy.

Run from the repo root: uv run python code/MI/mi_extract_pdfs.py
"""
# %%
import os
import re
import subprocess
from pathlib import Path
import numpy as np
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "MI")
CIU_PDF = os.path.join(data_dir, "2025-CIU-Tax-Levy-Report.pdf")
AV_PDF = os.path.join(data_dir, "2025-Ad-Valorem-Tax-Levy-Report.pdf")
N_COUNTIES = 83
NUM = r"-?[\d,]+(?:\.\d+)?"
ROW_RE = re.compile(
    r"^\s*([A-Z][A-Za-z.' ]*?[A-Za-z])\s{2,}((?:" + NUM + r"\s+)*" + NUM
    + r")\s*$"
)


def pdf_rows(pdf, pages, n_vals):
    """Return [name, v1, ..., vn] rows with exactly n_vals numbers from the
    given PDF pages (1-based), in page order."""
    rows = []
    for p in pages:
        txt = subprocess.run(
            ["pdftotext", "-f", str(p), "-l", str(p), "-layout", pdf, "-"],
            capture_output=True, text=True, check=True,
        ).stdout
        for line in txt.splitlines():
            m = ROW_RE.match(line)
            if not m:
                continue
            vals = m.group(2).split()
            if len(vals) != n_vals:
                continue
            rows.append(
                [m.group(1).strip()]
                + [float(v.replace(",", "")) for v in vals]
            )
    return rows


def table(pdf, pages, cols, n_rows=N_COUNTIES):
    """Parse a two-page county table into a DataFrame with n_rows counties
    plus the STATE TOTALS row."""
    df = pd.DataFrame(pdf_rows(pdf, pages, len(cols)),
                      columns=["county_name"] + cols)
    assert len(df) == n_rows + 1, (pages, len(df))
    assert df["county_name"].iloc[-1] == "STATE TOTALS", df.tail()
    assert df["county_name"].iloc[:-1].is_unique
    return df


def check_sums(df, cols, tol):
    cnty, tot = df.iloc[:-1], df.iloc[-1]
    for c in cols:
        diff = cnty[c].sum() - tot[c]
        assert abs(diff) <= tol, f"{c}: county sum off by {diff:,.2f}"


# %%
# CIU report county tables
avg = table(CIU_PDF, [5, 6], [
    "ciu_txbl_val", "ciu_set_levy", "ciu_other_levy", "ciu_tot_levy",
    "ciu_avg_rate_mills",
])
cty = table(CIU_PDF, [7, 8], [
    "cnty_alloc_levy", "cnty_extra_voted_levy", "cnty_set_levy",
    "cnty_tot_levy_incl_set",
])
twp = table(CIU_PDF, [9, 10], [
    "twp_txbl_val", "twp_general_levy", "twp_extra_voted_levy",
    "twp_tot_levy",
])
city = table(CIU_PDF, [11, 12], [
    "city_txbl_val", "city_general_levy", "city_extra_voted_levy",
    "city_tot_levy",
])
# The village table prints 82 counties: Presque Isle (which has the villages
# of Millersburg and Posen) has no row, although the printed STATE TOTALS
# include it. We fill Presque Isle's village columns with STATE TOTALS minus
# the sum of the 82 printed counties ($2,105,522 taxable value; $10,578.47
# levy). With that fill, Presque Isle's county + township + city + village +
# school levies equal its printed total levy to the cent (checked below).
vil = table(CIU_PDF, [13, 14], [
    "vil_txbl_val", "vil_general_levy", "vil_extra_voted_levy",
    "vil_tot_levy",
], n_rows=N_COUNTIES - 1)
assert "Presque Isle" not in vil["county_name"].values
vil = (
    vil.set_index("county_name")
    .reindex(avg["county_name"], fill_value=0.0)
    .reset_index()
)
pi = vil["county_name"] == "Presque Isle"
for c in ["vil_txbl_val", "vil_general_levy", "vil_extra_voted_levy",
          "vil_tot_levy"]:
    vil.loc[pi, c] = round(vil[c].iloc[-1] - vil[c].iloc[:-1].sum(), 2)
print("Presque Isle village row (derived from STATE TOTALS):")
print(vil.loc[pi].to_string())
sch = table(CIU_PDF, [15, 16], [
    "sch_alloc_levy", "sch_general_levy", "sch_extra_voted_levy",
    "sch_tot_levy",
])
ciu = avg
for df in [cty, twp, city, vil, sch]:
    assert (df["county_name"].values == ciu["county_name"].values).all()
    ciu = ciu.merge(df, on="county_name", how="inner", validate="1:1")
assert len(ciu) == N_COUNTIES + 1

val_cols = [c for c in ciu.columns
            if c.endswith("_txbl_val")]
levy_cols = [c for c in ciu.columns if c.endswith("_levy")
             or c.endswith("_levy_incl_set")]
check_sums(ciu, val_cols, tol=2)
check_sums(ciu, levy_cols, tol=20)  # cents rounded on each county row

# Consistency checks on every row (counties and STATE TOTALS)
assert np.allclose(ciu["ciu_set_levy"], ciu["cnty_set_levy"], atol=0.01)
assert np.allclose(
    ciu["ciu_set_levy"] + ciu["ciu_other_levy"], ciu["ciu_tot_levy"],
    atol=0.02,
)
components = (
    ciu["cnty_tot_levy_incl_set"] + ciu["twp_tot_levy"]
    + ciu["city_tot_levy"] + ciu["vil_tot_levy"] + ciu["sch_tot_levy"]
)
# Huron's total levy in the "Average Property Tax Rate Data" table is
# $14,910.66 more than the sum of its county, township, city, village, and
# school levies (0.05% of its total; 0.017 mills). The same gap appears
# between that table's STATE TOTALS ($7,126,065,115.20) and the report's
# recap total ($7,126,050,205, p. ii), so it is a Treasury inconsistency in
# Huron's row, not an extraction error. We keep the printed total.
gap = ciu["ciu_tot_levy"] - components
huron_tot = ciu["county_name"].isin(["Huron", "STATE TOTALS"])
assert (gap[~huron_tot].abs() <= 0.1).all(), gap[~huron_tot].abs().max()
assert np.allclose(gap[huron_tot], 14_910.7, atol=0.2), gap[huron_tot]
implied_rate = ciu["ciu_tot_levy"] / ciu["ciu_txbl_val"] * 1000
assert np.allclose(implied_rate, ciu["ciu_avg_rate_mills"], atol=0.005)
# Township + city taxable value = county taxable value (every parcel is in
# exactly one township or city; villages lie inside townships).
assert np.allclose(
    ciu["twp_txbl_val"] + ciu["city_txbl_val"], ciu["ciu_txbl_val"], atol=1
)
# Printed statewide figures (report p. ii): $131,619,362,112 taxable value
# and a 54.14 mill average rate.
assert ciu["ciu_txbl_val"].iloc[-1] == 131_619_362_112
assert ciu["ciu_avg_rate_mills"].iloc[-1] == 54.14

out = os.path.join(data_dir, "2025-CIU-Tax-Levy-Report_cnty_summary.csv")
ciu.to_csv(out, index=False, float_format="%.2f")
print(f"Wrote {out}")
print(ciu.head())

# %%
# Ad Valorem (all classes) report, average rate table (comparison only)
av = table(AV_PDF, [5, 6], [
    "all_txbl_val", "all_set_levy", "all_other_levy", "all_tot_levy",
    "all_avg_rate_mills",
])
check_sums(av, ["all_txbl_val"], tol=2)
check_sums(av, ["all_set_levy", "all_other_levy", "all_tot_levy"], tol=20)
assert np.allclose(
    av["all_tot_levy"] / av["all_txbl_val"] * 1000, av["all_avg_rate_mills"],
    atol=0.005,
)
assert av["all_txbl_val"].iloc[-1] == 511_103_221_296
assert (av["county_name"].values == ciu["county_name"].values).all()
out = os.path.join(data_dir, "2025-Ad-Valorem-Tax-Levy-Report_cnty_avg_rate.csv")
av.to_csv(out, index=False, float_format="%.2f")
print(f"Wrote {out}")
print(av.tail())
