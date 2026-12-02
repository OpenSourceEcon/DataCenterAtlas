"""
Extract the tables used for Tennessee (TN) in DataCenterAtlas.org from the
PDFs saved in data/TN/:

1. Tennessee Comptroller of the Treasury, Division of Property Assessments,
   for the State Board of Equalization, "2025 Tax Aggregate Report of
   Tennessee" (2025TaxAggregateReport.pdf),
   https://comptroller.tn.gov/content/dam/cot/pa/documents/tax-aggregate-reports/2025TaxAggregateReport.pdf,
   accessed Dec. 2, 2026. Four tables -> four CSVs, one row per county and
   per taxing municipality, special school district (SSD), or other taxing
   district in a county:
   - 2025TaxAggregateReport_table1.csv: Table I, "Summary of 2025
     Assessments" (estimated current value, county appraisal ratio, real,
     personal, local, public utility, and total assessments)
   - 2025TaxAggregateReport_table2.csv: Table II, "2025 Assessments by
     Counties and Municipalities for Classes and Subclasses" (industrial and
     commercial real at 40%, residential, farm, industrial and commercial
     personal at 30%, intangible, state and local utility assessments)
   - 2025TaxAggregateReport_table3.csv: Table III, "2025 Estimated Current
     Property Value ... for Classes and Subclasses" (same columns, values)
   - 2025TaxAggregateReport_table6.csv: Table VI, "Actual Tax Rates and
     Weighted Average Effective Tax Rates in 2024 and 2025" (county rate,
     city or SSD rate, total rate, WAETR; per $100 of assessed value)
2. State Board of Equalization, "Notice of Action of State Board of
   Equalization Adopting 2025 Appraisal Ratios" (Apr. 14, 2025)
   (2025AppraisalRatios.v3.pdf),
   https://comptroller.tn.gov/content/dam/cot/sboe/documents/appraisal-ratios/2025AppraisalRatios.v3.pdf,
   accessed Dec. 2, 2026. Used only to check the Table I appraisal ratios.

Method: `pdftotext -layout` (poppler) plus regular expressions; no PDF
Python library. Checks: 95 county rows and the same 321 sub-county rows, in
the same order, in every table; every value column of Tables I-III sums to
the printed STATE TOTALS row; Table I local + utility = total; Table VI
county + city/SSD rate = total rate; Table I appraisal ratios equal the SBOE
notice. Run from the repo root:
    uv run python code/TN/tn_extract_pdfs.py
The output CSVs are committed, so code/TN/tn_analyses.py does not need
poppler.
"""
# %%
import os
import re
import subprocess
from pathlib import Path
import numpy as np
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "TN")
AGG_PDF = os.path.join(data_dir, "2025TaxAggregateReport.pdf")
SBOE_PDF = os.path.join(data_dir, "2025AppraisalRatios.v3.pdf")
OUT_STEM = "2025TaxAggregateReport"
N_COUNTIES = 95
N_SUB = 321


def pdf_lines(path):
    """Return the lines of `pdftotext -layout path -`."""
    out = subprocess.run(["pdftotext", "-layout", path, "-"],
                         capture_output=True, check=True, text=True)
    return out.stdout.splitlines()


def to_num(tok):
    return float(tok.replace(",", ""))


# A data row: optional indentation (sub-county rows are indented), an
# optional "*" (municipality in more than one county), the name, two or more
# spaces, then only numbers.
ROW = re.compile(
    r"^(\s*)(\*\s+)?([A-Z0-9][A-Za-z0-9 .#'()&/\-]*?)\s{2,}([\d,.\s]+?)\s*$"
)

# %%
# Split the report into tables using the page headers ("TABLE II" alone on a
# line; the introductory pages have "TABLE II    <title>").
lines = pdf_lines(AGG_PDF)
rows = {}
totals = {}
cur = None
for ln in lines:
    m = re.match(r"^\s+TABLE ([IVX]+)\s*$", ln)
    if m:
        cur = m.group(1)
        continue
    if cur not in ("I", "II", "III", "VI"):
        continue
    r = ROW.match(ln)
    if not r:
        continue
    name = r.group(3).strip()
    nums = r.group(4).split()
    if name == "STATE TOTALS":
        totals[cur] = nums
        continue
    level = "county" if r.group(1) == "" and not r.group(2) else "sub"
    rows.setdefault(cur, []).append(
        {"level": level, "multi_county": r.group(2) is not None,
         "name": name, "nums": nums})


def keyed(tab):
    """Attach the county name and a within-county sequence number."""
    out = []
    county = None
    seq = 0
    for rec in rows[tab]:
        if rec["level"] == "county":
            county = rec["name"]
            seq = 0
        else:
            seq += 1
        out.append({"county": county, "jurisdiction": rec["name"],
                    "level": rec["level"],
                    "multi_county": rec["multi_county"], "seq": seq,
                    "nums": rec["nums"]})
    return out


tabs = {t: keyed(t) for t in ("I", "II", "III", "VI")}
keys = {t: [(r["county"], r["jurisdiction"], r["level"]) for r in v]
        for t, v in tabs.items()}
for t in tabs:
    assert keys[t] == keys["I"], f"Table {t} rows differ from Table I"
    lv = [k[2] for k in keys[t]]
    assert lv.count("county") == N_COUNTIES, (t, lv.count("county"))
    assert lv.count("sub") == N_SUB, (t, lv.count("sub"))

ID_COLS = ["county", "jurisdiction", "level", "multi_county", "seq"]


def frame(tab, cols, parse):
    recs = []
    for r in tabs[tab]:
        vals = parse(r)
        assert len(vals) == len(cols), (tab, r)
        recs.append([r[c] for c in ID_COLS] + vals)
    return pd.DataFrame(recs, columns=ID_COLS + cols)


# %%
# Table I. County rows: est. value, appraisal ratio, real, personal, total
# local, public utility, total (7 numbers). Sub rows have no ratio (6
# numbers), and three multi-county cities (Morristown, Sweetwater, Watauga
# parts) have a blank public utility cell (5 numbers).
T1_COLS = ["est_curr_val", "appraisal_ratio", "real_av", "pers_av",
           "local_av", "util_av", "total_av"]


def parse_t1(r):
    v = r["nums"]
    if r["level"] == "county":
        assert len(v) == 7, r
        return [to_num(x) for x in v]
    if len(v) == 6:
        return [to_num(v[0]), np.nan] + [to_num(x) for x in v[1:]]
    assert len(v) == 5, r
    return ([to_num(v[0]), np.nan] + [to_num(x) for x in v[1:4]] + [0.0,
                                                                     to_num(v[4])])


t1 = frame("I", T1_COLS, parse_t1)
assert np.allclose(t1["local_av"], t1["real_av"] + t1["pers_av"])
assert np.allclose(t1["total_av"], t1["local_av"] + t1["util_av"])
cn1 = t1[t1["level"] == "county"]
tot1 = [to_num(x) for x in totals["I"]]
for c, tot in zip(["est_curr_val", "real_av", "pers_av", "local_av",
                   "util_av", "total_av"], tot1):
    assert np.isclose(cn1[c].sum(), tot, rtol=0, atol=0.5), (c, cn1[c].sum(),
                                                            tot)

# %%
# Tables II and III: seven class columns for every row.
CLASS_COLS = ["ic_real", "res_real", "farm_real", "ic_pers", "intang",
              "util_state", "util_local"]


def parse_7(r):
    assert len(r["nums"]) == 7, r
    return [to_num(x) for x in r["nums"]]


t2 = frame("II", [c + "_av" for c in CLASS_COLS], parse_7)
t3 = frame("III", [c + "_val" for c in CLASS_COLS], parse_7)
for t, df, suf in (("II", t2, "_av"), ("III", t3, "_val")):
    cn = df[df["level"] == "county"]
    for c, tot in zip(CLASS_COLS, totals[t]):
        assert np.isclose(cn[c + suf].sum(), to_num(tot), rtol=0, atol=0.5), (
            t, c, cn[c + suf].sum(), tot)
# Table II class totals reconcile with Table I (real = IC + res + farm + local
# utility real, personal = IC + intangible; small local utility differences
# are allowed because Table I puts local utility personal property in the
# personal column).
cn2 = t2[t2["level"] == "county"].reset_index(drop=True)
cls_tot = cn2[[c + "_av" for c in CLASS_COLS]].sum(axis=1)
assert np.allclose(cls_tot, cn1["total_av"].reset_index(drop=True), atol=1)

# %%
# Table VI. County rows: 2025 county rate, total, WAETR, 2024 county rate,
# total, WAETR (6 numbers; no city/SSD rate). Sub rows: 2025 county, city or
# SSD, total, WAETR, and the same for 2024 (8 numbers). Lynchburg (Moore) and
# Hartsville (Trousdale) are metropolitan governments with no separate city
# rate (6 numbers): city rate = 0.
T6_COLS = ["cnty_rate_2025", "city_ssd_rate_2025", "total_rate_2025",
           "waetr_2025", "cnty_rate_2024", "city_ssd_rate_2024",
           "total_rate_2024", "waetr_2024"]


def parse_t6(r):
    v = [to_num(x) for x in r["nums"]]
    if len(v) == 6:
        assert r["level"] == "county" or r["jurisdiction"] in (
            "LYNCHBURG", "HARTSVILLE"), r
        return [v[0], 0.0, v[1], v[2], v[3], 0.0, v[4], v[5]]
    assert len(v) == 8 and r["level"] == "sub", r
    return v


t6 = frame("VI", T6_COLS, parse_t6)
for y in ("2025", "2024"):
    assert np.allclose(t6[f"cnty_rate_{y}"] + t6[f"city_ssd_rate_{y}"],
                       t6[f"total_rate_{y}"], atol=1e-4), y

# %%
# SBOE notice: appraisal ratios by county. Lines hold up to three
# "Name  ratio" pairs; Chester, Crockett, and Wayne carry a "*" (current
# value update counties; ratio 1.0000 once update factors are applied).
sboe = {}
for ln in pdf_lines(SBOE_PDF):
    if ln.startswith("*"):  # footnote with the CVU counties' calculated ratios
        continue
    for m in re.finditer(r"([A-Z][A-Za-z .]+?)\s+([01]\.\d{4})\*?", ln):
        sboe[m.group(1).strip().upper()] = float(m.group(2))
assert len(sboe) == N_COUNTIES, len(sboe)
chk = cn1.set_index("county")["appraisal_ratio"]
assert set(chk.index) == set(sboe), set(chk.index) ^ set(sboe)
assert all(np.isclose(chk[k], sboe[k]) for k in sboe)

# %%
# Spot checks against the PDF
s = t6.set_index(["county", "jurisdiction"])
assert s.loc[("DAVIDSON", "NASHVILLE"), "total_rate_2025"] == 2.8140
assert s.loc[("SHELBY", "MEMPHIS"), "city_ssd_rate_2025"] == 2.5808
assert s.loc[("WILLIAMSON", "FRANKLIN (Inside SSD)"),
             "cnty_rate_2025"] == 1.18
s2 = t2.set_index(["county", "jurisdiction"])
assert s2.loc[("BRADLEY", "CLEVELAND"), "ic_real_av"] == 1_070_386_750
assert s2.loc[("SHELBY", "SHELBY"), "ic_pers_av"] == 2_504_099_410

# %%
for tab, df in (("table1", t1), ("table2", t2), ("table3", t3),
                ("table6", t6)):
    path = os.path.join(data_dir, f"{OUT_STEM}_{tab}.csv")
    df.to_csv(path, index=False)
    print(f"Wrote data/TN/{OUT_STEM}_{tab}.csv ({len(df)} rows)")
