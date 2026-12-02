"""
Extract the Rhode Island (RI) source tables for DataCenterAtlas.org

All sources are one-page PDFs exported from Excel by the Rhode Island
Department of Revenue, Division of Municipal Finance (municipalfinance.ri.gov),
accessed Dec. 2, 2026 and saved unmodified in data/RI/. The Division's web
pages return HTTP 403 to scripted requests, so the file URLs were read from
the Internet Archive's May 11, 2026 captures of the "Tax Rates" and "Assessed
Values & Levies" pages; the files themselves download directly:
- "FY 2026 Rhode Island Tax Rates by Class of Property" (assessment date Dec.
  31, 2024, tax roll year 2025), 2025-Tax-Rates-12-31-24 Final.pdf,
  https://municipalfinance.ri.gov/sites/g/files/xkgbur546/files/2025-11/2025-Tax-Rates-12-31-24%20Final.pdf
- "FY 2026 Statewide Net Assessed Value by Class of Property",
  Statewide-Net-Assessed-Value-by-Class-of-Property-12-31-24.pdf,
  https://municipalfinance.ri.gov/sites/g/files/xkgbur546/files/2025-11/Statewide-Net-Assessed-Value-by-Class-of-Property-12-31-24.pdf
- "FY 2026 Statewide Tax Levy by Class of Property" (updated 12/02/2025),
  Statewide-Tax-Levy-by-Class-of-Property-12-31-24A.pdf,
  https://municipalfinance.ri.gov/sites/g/files/xkgbur546/files/2025-12/Statewide-Tax-Levy-by-Class-of-Property-12-31-24A.pdf
- "Breakdown of RI Fire Districts by City/Town, Tax Rates for 2025"
  (updated 5/27/2026), 2025-Fire-District-Tax-Rates-by-Municipality
  (updated)_0.pdf,
  https://municipalfinance.ri.gov/sites/g/files/xkgbur546/files/2026-05/2025-Fire-District-Tax-Rates-by-Municipality%20%28updated%29_0.pdf
- "2023 Adjusted Equalized Weighted Assessed Valuations of Rhode Island
  Municipalities" (assessed and full value at Dec. 31, 2022),
  2023-AEWAV-as-of-2025.pdf,
  https://municipalfinance.ri.gov/sites/g/files/xkgbur546/files/2026-02/2023-AEWAV-as-of-2025.pdf

Each PDF is parsed with `pdftotext -layout` (poppler) and regular
expressions. The script asserts 39 municipalities in each municipal table
and that every value column sums to the printed "Statewide Total(s)" row (the
tax rate and fire district tables have no totals; the script asserts row
counts and spot values instead).

Writes, in data/RI/:
- 2025-Tax-Rates-12-31-24 Final.csv
- Statewide-Net-Assessed-Value-by-Class-of-Property-12-31-24.csv
- Statewide-Tax-Levy-by-Class-of-Property-12-31-24A.csv
- 2025-Fire-District-Tax-Rates-by-Municipality (updated)_0.csv
- 2023-AEWAV-as-of-2025.csv

Run from the repo root:
    uv run python code/RI/ri_extract_pdfs.py
"""
# %%
import os
import re
import subprocess
from pathlib import Path
import numpy as np
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "RI")
N_MUNI = 39
RATES_PDF = "2025-Tax-Rates-12-31-24 Final.pdf"
NAV_PDF = "Statewide-Net-Assessed-Value-by-Class-of-Property-12-31-24.pdf"
LEVY_PDF = "Statewide-Tax-Levy-by-Class-of-Property-12-31-24A.pdf"
FIRE_PDF = "2025-Fire-District-Tax-Rates-by-Municipality (updated)_0.pdf"
AEWAV_PDF = "2023-AEWAV-as-of-2025.pdf"


def pdf_text(fname):
    return subprocess.run(
        ["pdftotext", "-layout", os.path.join(data_dir, fname), "-"],
        check=True, capture_output=True, text=True,
    ).stdout


def num(s):
    return float(s.replace("$", "").replace(",", "").replace("%", ""))


def out_csv(df, pdf_name):
    path = os.path.join(data_dir, pdf_name.replace(".pdf", ".csv"))
    df.to_csv(path, index=False)
    print(f"Wrote data/RI/{os.path.basename(path)} ({len(df)} rows)")


# %%
# 1. Tax rates by class (per $1,000 of assessed value). Data lines are
#    "MUNICIPALITY  [notes]  RRE  COMM  PP  MV" with names in capitals.
text = pdf_text(RATES_PDF)
RATE_RE = re.compile(
    r"^\s+(?P<municipality>[A-Z][A-Z .]+?)\s{2,}(?:(?P<notes>[\d, ]+?)\s+)?"
    r"\$?(?P<rre_rate>[\d.]+)\s+\$?(?P<comm_rate>[\d.]+)\s+"
    r"\$?(?P<pp_rate>[\d.]+)\s+\$?(?P<mv_rate>[\d.]+)\s*$"
)
rows = []
for line in text.splitlines():
    m = RATE_RE.match(line)
    if m:
        d = m.groupdict()
        d["notes"] = (d["notes"] or "").replace(" ", "")
        rows.append(d)
rates = pd.DataFrame(rows)
for c in ["rre_rate", "comm_rate", "pp_rate", "mv_rate"]:
    rates[c] = rates[c].astype(np.float64)
rates["municipality"] = rates["municipality"].str.title()
assert len(rates) == N_MUNI and rates["municipality"].is_unique
# Spot checks against the PDF
chk = rates.set_index("municipality")
assert chk.loc["Barrington", "comm_rate"] == 15.34
assert chk.loc["Providence", ["rre_rate", "comm_rate", "pp_rate"]].tolist() \
    == [8.40, 29.20, 53.40]
assert chk.loc["Woonsocket", "pp_rate"] == 46.58
assert chk.loc["East Providence", "notes"] == "1,2,6"
assert (rates["mv_rate"] == 0).all()  # motor vehicle tax repealed
out_csv(rates, RATES_PDF)


# %%
# 2-3. Net assessed value and tax levy by class. Data lines are
#    "Municipality[footnote]  Residential  Comm/Ind  Tangible  MV  Total".
def parse_class_table(fname, total_label):
    text = pdf_text(fname)
    line_re = re.compile(
        r"^\s*(?P<municipality>[A-Z][A-Za-z .]+?)\d?\s+"
        r"(?P<res>\$?[\d,]+)\s+(?P<ci>\$?[\d,]+)\s+(?P<tpp>\$?[\d,]+)\s+"
        r"(?P<mv>\$?[\d,]+)\s+(?P<total>\$?[\d,]+)\s*$"
    )
    rows = []
    for line in text.splitlines():
        m = line_re.match(line)
        if m:
            d = m.groupdict()
            rows.append({k: (v.strip() if k == "municipality" else num(v))
                         for k, v in d.items()})
    df = pd.DataFrame(rows)
    tot = df[df["municipality"] == total_label]
    df = df[df["municipality"] != total_label].reset_index(drop=True)
    assert len(tot) == 1 and len(df) == N_MUNI and df["municipality"].is_unique
    for c in ["res", "ci", "tpp", "mv", "total"]:
        assert np.isclose(df[c].sum(), tot[c].iloc[0], atol=2), (fname, c)
    assert np.allclose(df[["res", "ci", "tpp", "mv"]].sum(axis=1),
                       df["total"], atol=2)
    return df


nav = parse_class_table(NAV_PDF, "Statewide Total").rename(columns={
    "res": "res_nav", "ci": "comm_ind_nav", "tpp": "tpp_nav", "mv": "mv_nav",
    "total": "tot_nav"})
assert nav.loc[nav["municipality"] == "Providence", "comm_ind_nav"].iloc[0] \
    == 5_172_561_414
out_csv(nav, NAV_PDF)

levy = parse_class_table(LEVY_PDF, "Statewide Total").rename(columns={
    "res": "res_levy", "ci": "comm_ind_levy", "tpp": "tpp_levy",
    "mv": "mv_levy", "total": "tot_levy"})
assert levy.loc[levy["municipality"] == "Warwick", "comm_ind_levy"].iloc[0] \
    == 71_585_387
out_csv(levy, LEVY_PDF)

# %%
# 4. AEWAV: assessed value, ratio of assessment, and full value at 12/31/22.
text = pdf_text(AEWAV_PDF)
AEWAV_RE = re.compile(
    r"^\s*(?P<municipality>[A-Z][A-Za-z .]+?)\s+(?P<assessed_val_2022>\$?[\d,]+)"
    r"\s+(?P<assess_ratio_pct_2022>[\d.]+)%\s+(?P<full_val_2022>\$?[\d,]+)\s+"
    r"(?P<ewav>\$?[\d,]+)\s+"
)
rows = []
for line in text.splitlines():
    m = AEWAV_RE.match(line)
    if m:
        rows.append({k: (v.strip() if k == "municipality" else num(v))
                     for k, v in m.groupdict().items() if k != "ewav"})
aewav = pd.DataFrame(rows)
tot = aewav[aewav["municipality"] == "Statewide Totals"]
aewav = aewav[aewav["municipality"] != "Statewide Totals"].reset_index(
    drop=True)
assert len(tot) == 1 and len(aewav) == N_MUNI
for c in ["assessed_val_2022", "full_val_2022"]:
    assert np.isclose(aewav[c].sum(), tot[c].iloc[0], atol=2), c
assert tot["assess_ratio_pct_2022"].iloc[0] == 78.95
# The printed ratio is assessed / full value (to 2 decimals of a percent)
assert np.allclose(
    100 * aewav["assessed_val_2022"] / aewav["full_val_2022"],
    aewav["assess_ratio_pct_2022"], atol=0.006)
out_csv(aewav, AEWAV_PDF)

# %%
# 5. Fire district rates (per $1,000 of assessed value). The municipality is
#    printed only on a town's first district line. "N/R" = not reported
#    (written as blank). A "*" marks districts that do not provide fire
#    service (water, recreation, or road districts in towns with a municipal
#    fire department); "**" marks merged districts; "***" West Glocester,
#    which has an additional large-commercial real property rate ($2.33).
text = pdf_text(FIRE_PDF)
VAL = r"(?:[\d.]+|N/R)"
FIRE_RE = re.compile(
    rf"^(?P<municipality>[A-Z][A-Z ]+?)?\s{{2,}}(?P<district>[A-Z][A-Za-z' /&-]+?)"
    rf"(?P<stars>\**)\s{{2,}}(?P<res_rate>{VAL})\s+(?P<comm_rate>{VAL})\s+"
    rf"(?P<pp_rate>{VAL})\s*$"
)
rows = []
cur = None
for line in text.splitlines():
    m = FIRE_RE.match(line)
    if not m:
        continue
    d = m.groupdict()
    if d["municipality"]:
        cur = d["municipality"].strip().title()
    rows.append({
        "municipality": cur, "fire_district": d["district"].strip(),
        "non_fire_service": int(d["stars"] == "*"),
        **{k: (np.nan if d[k] == "N/R" else float(d[k]))
           for k in ["res_rate", "comm_rate", "pp_rate"]},
    })
fire = pd.DataFrame(rows)
assert len(fire) == 39, len(fire)
assert fire["municipality"].nunique() == 16
assert fire["non_fire_service"].sum() == 6
fchk = fire.set_index(["municipality", "fire_district"])
assert fchk.loc[("Coventry", "Coventry"), "pp_rate"] == 2.82
assert fchk.loc[("Lincoln", "Lincoln Fire District"), "comm_rate"] == 2.12
assert fchk.loc[("Richmond", "Hope Valley/Wyoming"), "comm_rate"] == 0.895
assert np.isnan(fchk.loc[("Burrillville", "East Burrillville"), "comm_rate"])
# West Glocester's additional "Real Property - LG Comm" rate (footnote ***)
assert "LG Comm\" $2.33" in text
out_csv(fire, FIRE_PDF)

# %%
