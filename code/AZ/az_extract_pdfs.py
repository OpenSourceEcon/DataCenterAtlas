"""
Extract the tables that code/AZ/az_analyses.py uses from the two Arizona PDF
sources saved unmodified in data/AZ/, and write them as CSV files in data/AZ/.

You only need to run this if you want to reproduce the extracted CSV files.
It requires the `pdftotext` command line tool (Poppler), which is not a Python
package; it is not needed to run az_analyses.py.

    uv run python code/AZ/az_extract_pdfs.py

Sources:
1. Arizona Department of Revenue (ADOR), Local Jurisdictions District,
   Central Information Services, "2026 State and County Abstract of the
   Assessment Roll," PROPERTY_AbstractAssessmentRoll.pdf (560 pages, created
   Apr. 13, 2026), https://azdor.gov/sites/default/files/document/PROPERTY_AbstractAssessmentRoll.pdf,
   accessed Dec. 1, 2026. Tables extracted:
   - page VII, "2025 Average Primary and Secondary Tax Rates" by county (per
     $100 of net assessed value) -> PROPERTY_AbstractAssessmentRoll_2025_avg_tax_rates.csv
   - pages VIII and X, "Abstract by County for the State of Arizona," tax
     year 2026 limited property value (LPV) and full cash value (FCV):
     parcel count, total value, assessed value, exempt amount, net assessed
     value -> PROPERTY_AbstractAssessmentRoll_2026_cnty_summary.csv
   - each county's "Abstract by Legal Class" pages (LPV and FCV), tax year
     2026, legal classes 01.12 (commercial property - general, real) and
     01.13 (commercial personal property): total value, assessed value, and
     net assessed value -> PROPERTY_AbstractAssessmentRoll_2026_class_01.12_01.13.csv
2. Maricopa County, "Adopted Property Tax Levies and Rates per $100 of
   Valuation Pursuant to A.R.S. § 42-17151, Fiscal Year 2027 (2026 Tax Levy)"
   (with FY 2026 / 2025 tax levy comparison columns), 53 pages,
   https://www.maricopa.gov/DocumentCenter/View/122845/Tax-Levy-2026-PDF,
   accessed Dec. 1, 2026, saved under its served filename. Every levy line's
   2025 tax levy (the second-to-last number on the line) ->
   maricopa_levies_2025.csv. Used only to cross-check the ADOR Maricopa
   average rates.

Checks (asserted below): 15 counties in every table; county summary columns
sum to the printed TOTALS rows (within $2 of rounding); class 01.12 and 01.13
values sum (within $1) to the state summary-by-legal-class pages; primary +
secondary equals the printed total rate within 1 cent in every county except
Yavapai (5.79 + 2.60 = 8.39 vs. a printed 8.58; see data/AZ/README.md).
"""
import os
import re
import subprocess
from pathlib import Path
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "AZ")
ABSTRACT = os.path.join(data_dir, "PROPERTY_AbstractAssessmentRoll.pdf")
MARICOPA = os.path.join(
    data_dir, "Tax Year 2026 Maricopa County Property Tax Levy - ADOR "
    "Amended (1)_202610121636306218.pdf"
)
COUNTIES = [  # ADOR order (La Paz, created in 1983, is listed last)
    "APACHE", "COCHISE", "COCONINO", "GILA", "GRAHAM", "GREENLEE",
    "MARICOPA", "MOHAVE", "NAVAJO", "PIMA", "PINAL", "SANTA CRUZ",
    "YAVAPAI", "YUMA", "LA PAZ",
]


def pdf_lines(path):
    txt = subprocess.run(["pdftotext", "-layout", path, "-"], check=True,
                         capture_output=True, text=True).stdout
    return txt.split("\n")


def num(s):
    return int(s.replace(",", ""))


lines = pdf_lines(ABSTRACT)

# %%
# Page VII: average primary and secondary tax rates by county
i0 = next(i for i, ln in enumerate(lines)
          if "AVERAGE PRIMARY AND SECONDARY TAX RATES" in ln)
rate_year = int(re.search(r"(\d{4}) AVERAGE", lines[i0]).group(1))
assert rate_year == 2025
rows = []
for ln in lines[i0:i0 + 40]:
    m = re.match(r"^([A-Z][A-Z ]+?)\s+\$(\d+\.\d\d)\s+\$(\d+\.\d\d)\s+"
                 r"\$(\d+\.\d\d)\s*$", ln.strip())
    if m:
        rows.append({"county_name": m.group(1).strip(),
                     "primary_rate_per100": float(m.group(2)),
                     "secondary_rate_per100": float(m.group(3)),
                     "total_rate_per100": float(m.group(4))})
rates = pd.DataFrame(rows)
assert rates["county_name"].tolist() == COUNTIES + ["STATEWIDE AVERAGE"]
assert ((rates["primary_rate_per100"] + rates["secondary_rate_per100"] -
         rates["total_rate_per100"]).abs() <= 0.0101)[rates["county_name"] != "YAVAPAI"].all()
rates.to_csv(os.path.join(
    data_dir, "PROPERTY_AbstractAssessmentRoll_2025_avg_tax_rates.csv"),
    index=False)

# %%
# Pages VIII (LPV) and X (FCV): county summary, tax year 2026
summ = []
for basis, title in [("lpv", "LIMITED PROPERTY VALUE"),
                     ("fcv", "FULL CASH VALUE")]:
    i0 = next(i for i, ln in enumerate(lines)
              if "ABSTRACT BY COUNTY FOR THE STATE OF ARIZONA" in ln
              and title in lines[i + 1])
    assert "TAX YEAR 2026" in lines[i0 + 2]
    tab = {}
    for ln in lines[i0:i0 + 45]:
        m = re.match(r"^([A-Z][A-Z ]+?)\s+([0-9,]+)\s+([0-9,]+)\s+([0-9,]+)"
                     r"\s+([0-9,]+)\s+([0-9,]+)\s*$", ln.strip())
        if m:
            tab[m.group(1).strip()] = [num(m.group(k)) for k in range(2, 7)]
    tot = tab.pop("TOTALS")
    assert list(tab) == COUNTIES
    for k in range(5):
        diff = sum(v[k] for v in tab.values()) - tot[k]
        print(f"{basis} col {k}: county sum - printed total = {diff}")
        assert abs(diff) <= 2, (basis, k)
    cols = ["parcel_count", "total_val", "assess_val", "exempt_amt",
            "net_assess_val"]
    df = pd.DataFrame.from_dict(tab, orient="index", columns=[
        f"{basis}_{c}" if c != "parcel_count" else c for c in cols])
    summ.append(df)
summ = summ[0].join(summ[1].drop(columns="parcel_count"))
summ.index.name = "county_name"
summ.reset_index().to_csv(os.path.join(
    data_dir, "PROPERTY_AbstractAssessmentRoll_2026_cnty_summary.csv"),
    index=False)

# %%
# County "Abstract by Legal Class" pages: classes 01.12 and 01.13, tax year
# 2026. Each county's LPV section starts with a "<NAME> COUNTY" totals line;
# the 15 LPV sections come first, then the 15 FCV sections.
hdr = [(i, re.match(r"^\s+([A-Z ]+?) COUNTY\s", ln).group(1))
       for i, ln in enumerate(lines)
       if re.match(r"^\s+[A-Z ]+ COUNTY\s+[0-9,]+\s+[0-9,]+\s+[0-9,]+", ln)]
assert [c for _, c in hdr] == COUNTIES * 2
recs = {}
for k, (i, cnty) in enumerate(hdr):
    j = hdr[k + 1][0] if k + 1 < len(hdr) else len(lines)
    basis = "lpv" if k < 15 else "fcv"
    for t in range(i, j):
        for cls, kind in [("01.12", "REAL"), ("01.13", "PERSONAL")]:
            if re.match(rf"^\s*{re.escape(cls)}\s", lines[t]):
                nxt = lines[t + 1]
                assert f"{kind} PROPERTY" in nxt, (cnty, cls, nxt)
                toks = re.findall(r"[0-9][0-9,]*", nxt)
                if kind == "REAL":
                    toks = toks[1:]  # drop the parcel count
                tag = cls.replace(".", "")
                r = recs.setdefault(cnty, {"county_name": cnty})
                r[f"{basis}_{tag}_total_val"] = num(toks[0])
                r[f"{basis}_{tag}_assess_val"] = num(toks[1])
                r[f"{basis}_{tag}_net_assess_val"] = num(toks[-1])
cls_df = pd.DataFrame(list(recs.values()))
assert len(cls_df) == 15 and not cls_df.isna().any().any()
# State summary by legal class (pages XIV and XX), total value / assessed
# value / net assessed value, printed in the PDF
state_tot = {
    "lpv_0112": (109_368_941_639, 16_952_314_688, 16_055_810_936),
    "lpv_0113": (8_715_484_150, 1_350_883_166, 1_251_098_533),
    "fcv_0112": (189_874_102_015, 29_430_678_905, 28_214_111_145),
    "fcv_0113": (9_296_099_865, 1_440_895_790, 1_340_270_286),
}
for key, vals in state_tot.items():
    for suf, v in zip(["total_val", "assess_val", "net_assess_val"], vals):
        assert abs(cls_df[f"{key}_{suf}"].sum() - v) <= 1, (key, suf)
cls_df.to_csv(os.path.join(
    data_dir, "PROPERTY_AbstractAssessmentRoll_2026_class_01.12_01.13.csv"),
    index=False)

# %%
# Maricopa County adopted levies: tax year 2025 levy on every levy line. The
# last two numbers on a line are the 2025 levy ("-" = 0) and 2025 rate.
mrows = []
for pg, page in enumerate("\n".join(pdf_lines(MARICOPA)).split("\f"), 1):
    for ln in page.split("\n"):
        m = re.search(r"(\S+)\s+(\d+\.\d{4})\s*$", ln)
        if not m:
            continue
        lv = m.group(1)
        if lv != "-" and not re.fullmatch(r"[0-9][0-9,]*", lv):
            continue
        desc = re.split(r"\s{2,}", ln.strip())
        desc = " ".join(d for d in desc if not re.search(r"\d", d) or
                        re.match(r"^\d{5}\s", d))[:80]
        mrows.append({"page": pg, "line_text": desc,
                      "levy_2025": 0 if lv == "-" else num(lv),
                      "rate_2025": float(m.group(2))})
mdf = pd.DataFrame(mrows)
mdf.to_csv(os.path.join(data_dir, "maricopa_levies_2025.csv"), index=False)
print(f"Maricopa levy lines: {len(mdf)}, total 2025 levy "
      f"${mdf['levy_2025'].sum():,.0f}")
print("Wrote the extracted CSV files to data/AZ/")
