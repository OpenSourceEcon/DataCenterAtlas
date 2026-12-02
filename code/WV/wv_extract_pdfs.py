"""
Extract the tables used for West Virginia (WV) in DataCenterAtlas.org from the
West Virginia Tax Division PDF saved in data/WV/:

West Virginia Department of Revenue, Tax Division, Property Tax Division,
"Classified Assessed Valuations, Taxes Levied, 2025 Tax Year, Fiscal Year
Ending June 30, 2026" (ClassifiedAssessedValuations.TaxesLevied.2025.pdf,
dated 9/17/2025),
https://tax.wv.gov/Documents/PropertyTax/2025/ClassifiedAssessedValuations.TaxesLevied.2025.pdf,
accessed Dec. 2, 2026.

Two tables are extracted, one row per county (55) plus the printed TOTALS row:
- printed pp. 13-16 (PDF pp. 19-22), "Classified Assessed Valuations, All
  Property": assessed value by class (I, II district/municipality, III
  district, IV municipality), total district, total municipality, total
  taxable, homestead exempt, and total assessed valuations
  -> ClassifiedAssessedValuations.TaxesLevied.2025_av_all_property.csv
- printed pp. 23-24 (PDF pp. 30-31), "Taxes Levied, Distribution by Type of
  Property, All Property": taxes levied on Class I, II, III, IV, and total
  -> ClassifiedAssessedValuations.TaxesLevied.2025_taxes_all_property.csv

The PDF is a scan with an OCR text layer. `pdftotext -layout` (poppler)
returns numbers with stray spaces around commas ("487, 138,650",
"241 ,145,400") and county names with stray spaces ("SU MMERS"). The parser
removes spaces around commas and checks every row and column:
- every row has the expected number of values;
- each row satisfies the table's accounting identities (district +
  municipality = total; class columns sum to the totals);
- every column sums to the printed TOTALS row.
No PDF Python library is used. Run from the repo root:
    uv run python code/WV/wv_extract_pdfs.py
The output CSVs are committed, so code/WV/wv_analyses.py does not need
poppler.

The script also parses the West Virginia State Auditor's Office (SAO),
Local Government Services, "Levy Rates" page for tax year 2025, all
counties (https://www.wvsao.gov/CountyCollections/PublicUtilities/LevyRates,
choose 2025 and "All Counties"), saved unmodified as
data/WV/wvsao_LevyRates_2025_AllCounties.html on Dec. 2, 2026, to a long CSV
with one row per county x levying body x levy (Class I and Class III & IV
rates in cents per $100 of assessed value):
  -> wvsao_LevyRates_2025_AllCounties.csv
It is used only to cross-check the Class III rates implied by the Tax
Division's taxes levied.
"""
# %%
import html
import os
import re
import subprocess
from pathlib import Path
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "WV")
PDF_NAME = "ClassifiedAssessedValuations.TaxesLevied.2025"
PDF = os.path.join(data_dir, PDF_NAME + ".pdf")
N_COUNTIES = 55
# Page header lines that look like "<WORDS>   <number>" (e.g., "TAX
# DEPARTMENT   2025-26 FISCAL YEAR"); not county rows.
PAGE_HEADERS = {"TAXDEPARTMENT", "PROPERTYTAXDIVISION"}


def pdf_pages(first, last):
    """Return the lines of `pdftotext -layout -f first -l last PDF -`."""
    out = subprocess.run(
        ["pdftotext", "-layout", "-f", str(first), "-l", str(last), PDF, "-"],
        capture_output=True, check=True, text=True,
    )
    return out.stdout.splitlines()


def parse_rows(lines, n_vals):
    """Parse lines that start with an upper-case county name (or TOTALS)
    followed by n_vals integers. Returns {name: [values]}."""
    rows = {}
    for ln in lines:
        # County names are one word; allow one stray OCR space ("SU MMERS").
        m = re.match(r"^\s*([A-Z]+(?: [A-Z]+)?)\s{2,}(\d.*)$", ln)
        if not m:
            continue
        name = m.group(1).replace(" ", "")  # "SU MMERS" -> "SUMMERS"
        if name in PAGE_HEADERS:
            continue
        rest = re.sub(r"\s*,\s*", ",", m.group(2))
        vals = [int(v.replace(",", "")) for v in re.findall(r"\d[\d,]*", rest)]
        assert len(vals) == n_vals, f"{name}: {len(vals)} values: {ln}"
        assert name not in rows, f"Duplicate row {name}"
        rows[name] = vals
    return rows


def to_df(rows, cols, tol=0):
    """DataFrame of the county rows; assert 55 counties and that every column
    sums to the printed TOTALS row within tol dollars."""
    df = pd.DataFrame.from_dict(rows, orient="index", columns=cols)
    df.index.name = "county_name"
    df = df.reset_index()
    tot = df[df["county_name"] == "TOTALS"]
    df = df[df["county_name"] != "TOTALS"].reset_index(drop=True)
    assert len(df) == N_COUNTIES, f"{len(df)} counties"
    assert len(tot) == 1
    for c in cols:
        assert abs(df[c].sum() - tot[c].iloc[0]) <= tol, (
            f"{c}: counties sum {df[c].sum()} != TOTALS {tot[c].iloc[0]}"
        )
    return df


# %%
# Assessed valuations, all property. PDF pp. 19-20 (printed 13-14): Class I
# district, municipality, total; Class II district, municipality, total.
# PDF pp. 21-22 (printed 15-16): Class III district, Class IV municipality,
# total district, total municipality, total taxable, homestead exempt, total
# assessed valuations.
av12 = to_df(
    parse_rows(pdf_pages(19, 20), 6),
    ["c1_dist", "c1_muni", "c1_tot", "c2_dist", "c2_muni", "c2_tot"],
)
av34 = to_df(
    parse_rows(pdf_pages(21, 22), 7),
    ["c3_dist_av", "c4_muni_av", "tot_dist_av", "tot_muni_av",
     "tot_taxable_av", "homestead_exempt_av", "tot_assessed_av"],
)
av = av12.merge(av34, on="county_name", how="inner", validate="1:1")
assert len(av) == N_COUNTIES
assert (av["c1_dist"] + av["c1_muni"] == av["c1_tot"]).all()
assert (av["c2_dist"] + av["c2_muni"] == av["c2_tot"]).all()
assert (av["c1_dist"] + av["c2_dist"] + av["c3_dist_av"]
        == av["tot_dist_av"]).all()
assert (av["c1_muni"] + av["c2_muni"] + av["c4_muni_av"]
        == av["tot_muni_av"]).all()
assert (av["tot_dist_av"] + av["tot_muni_av"] == av["tot_taxable_av"]).all()
assert (av["tot_taxable_av"] + av["homestead_exempt_av"]
        == av["tot_assessed_av"]).all()
av = av.rename(columns={
    "c1_dist": "c1_dist_av", "c1_muni": "c1_muni_av", "c1_tot": "c1_tot_av",
    "c2_dist": "c2_dist_av", "c2_muni": "c2_muni_av", "c2_tot": "c2_tot_av",
})
print(av.describe().T)

# %%
# Taxes levied, distribution by type of property, all property. PDF pp.
# 30-31 (printed 23-24): Class I, II, III, IV, total all property.
tx = to_df(
    parse_rows(pdf_pages(30, 31), 5),
    ["c1_tax", "c2_tax", "c3_tax", "c4_tax", "tot_tax"],
    tol=2,  # the printed Class II and total sums differ by $1 (rounding)
)
# The printed class taxes sum to the printed total within $1 (rounding of
# cents in the source: 8 counties differ by exactly $1).
assert ((tx["c1_tax"] + tx["c2_tax"] + tx["c3_tax"] + tx["c4_tax"]
         - tx["tot_tax"]).abs() <= 1).all()
print(tx.describe().T)

# Both tables list the same 55 counties in the same (alphabetical) order.
assert (av["county_name"] == tx["county_name"]).all()

# %%
av.to_csv(os.path.join(data_dir, PDF_NAME + "_av_all_property.csv"),
          index=False)
tx.to_csv(os.path.join(data_dir, PDF_NAME + "_taxes_all_property.csv"),
          index=False)
print("Wrote the two extracted CSVs to data/WV/")

# %%
# WV State Auditor levy rates, tax year 2025, all counties (HTML). Each
# county is an <h3> block with one table; <th colspan="4"> rows name the
# levying body (the county itself, e.g. "BARBOUR COUNTY", or a
# municipality), followed by <td> rows: levy name, Class I rate, Class III &
# IV rate (cents per $100).
SAO_NAME = "wvsao_LevyRates_2025_AllCounties"
with open(os.path.join(data_dir, SAO_NAME + ".html"), encoding="utf-8") as f:
    page = f.read()


def clean(x):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))
                  ).strip()


ROW = re.compile(
    r'<th colspan="4"[^>]*>(.*?)</th>'
    r'|<tr>\s*<td>(.*?)</td>\s*<td>(.*?)</td>\s*<td class="text-end">(.*?)'
    r'</td>\s*<td class="text-end">(.*?)</td>', flags=re.S)
sao_rows = []
for blk in re.split(r"<h3[^>]*>", page)[1:]:
    cname = clean(blk[:blk.find("</h3>")])
    if not cname.endswith(" COUNTY"):
        continue
    body = blk[:blk.find("</table>")]
    body_name = None
    for m in ROW.finditer(body):
        if m.group(1) is not None:
            body_name = clean(m.group(1))
            continue
        sao_rows.append({
            "county_name": cname[:-len(" COUNTY")],
            "levying_body": body_name,
            "is_county_body": body_name == cname,
            "levy": clean(m.group(3)),
            "class1_cents": float(clean(m.group(4))),
            "class34_cents": float(clean(m.group(5))),
        })
sao = pd.DataFrame(sao_rows)
assert sao["county_name"].nunique() == N_COUNTIES
assert set(sao["county_name"]) == set(av["county_name"])
# Class III & IV rates are four times Class I rates (W. Va. Const. art. X,
# sec. 1).
assert ((sao["class34_cents"] - 4 * sao["class1_cents"]).abs() < 0.011).all()
# Every county lists the state levy (1 cent on Class III & IV) and the school
# regular levy.
st = sao[sao["levy"] == "STATE GENERAL"]
assert len(st) == N_COUNTIES and (st["class34_cents"] == 1.0).all()
assert (sao["levy"] == "SCHOOL CURRENT").sum() == N_COUNTIES
print(sao.groupby("is_county_body")["levy"].count())
sao.to_csv(os.path.join(data_dir, SAO_NAME + ".csv"), index=False)
print(f"Wrote data/WV/{SAO_NAME}.csv ({len(sao)} rows)")
