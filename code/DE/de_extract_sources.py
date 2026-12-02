"""
Extract the source tables for Delaware (DE) in DataCenterAtlas.org

Run from the repo root (requires the poppler `pdftotext` command):
    uv run python code/DE/de_extract_sources.py

It reads three raw files saved unmodified in data/DE/ (accessed Dec. 2, 2026)
and writes four CSV files next to them:

1. Delaware Department of Education (DDOE), "Assessment and Tax Rates -
   Delaware Public Schools 2025-26" (Sept. 19, 2025),
   FY26-assessment-tax-rates-without-ncc-pool-split-rates9-19-25.pdf,
   https://education.delaware.gov/wp-content/uploads/2025/10/FY26-assessment-tax-rates-without-ncc-pool-split-rates9-19-25.pdf
   (the DDOE site sits behind a Cloudflare challenge, so the file was
   downloaded from the Internet Archive capture of that URL dated
   Nov. 16, 2025: https://web.archive.org/web/20251116193323id_/<url>).
   -> FY26-assessment-tax-rates-without-ncc-pool-split-rates9-19-25_tab1.csv
   One row per school district or vocational district part with the
   residential and non-residential taxable assessed value (page 1,
   "Property Taxable Assessment Data") and the total residential and
   non-residential tax rates per $100 of assessed value (page 2, Table 1,
   "Total Levies" columns; debt service + current expense + tuition +
   match). Asserts the printed county and state totals, and that the NCC
   districts' rates times assessed values reproduce the "Total Amount"
   column of Table 2 (page 3).

2. New Castle County, "2025-2026 Tax Year (Residential and Commercial
   Rates)", Tax-Rates-2025-2026.pdf, from
   https://www.newcastlede.gov/DocumentCenter/View/61028/Tax-Rates-2025-2026-
   (newcastlede.gov returns 403 to scripted requests; downloaded from the
   Internet Archive capture dated Sept. 26, 2025). It is the September 2025
   revision with the split residential/non-residential school rates.
   -> Tax-Rates-2025-2026_county_rates.csv: the "Selected Rates" county
      real property tax rate by tax district (parcel code), RES and COMM.
   -> Tax-Rates-2025-2026_school_rates.csv: school district, vo-tech, and
      crossing guard rates by school tax district (TRS1-TRS6).

3. U.S. Census Bureau, 2022 Census of Governments: Finance, "2022
   Individual Unit File",
   https://www2.census.gov/programs-surveys/gov-finances/tables/2022/2022_Individual_Unit_File.zip
   (9.7 MB; *.zip files are excluded by .gitignore, as for LA and MS).
   -> census_cog2022_de_property_tax_by_unit.csv: item T01 (property tax,
      thousands of dollars, FY 2022) for every Delaware unit, with names
      from Fin_PID_2022.txt.
"""
# %%
import io
import os
import re
import subprocess
import zipfile
from pathlib import Path
import numpy as np
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "DE")
DOE_PDF = "FY26-assessment-tax-rates-without-ncc-pool-split-rates9-19-25.pdf"
NCC_PDF = "Tax-Rates-2025-2026.pdf"
COG_ZIP = "2022_Individual_Unit_File.zip"


def pdf_page(fname, page):
    """Return the `pdftotext -layout` text of one page."""
    return subprocess.run(
        ["pdftotext", "-layout", "-f", str(page), "-l", str(page),
         os.path.join(data_dir, fname), "-"],
        capture_output=True, text=True, check=True,
    ).stdout


def num(s):
    return float(s.replace(",", ""))


# %%
# 1. DDOE FY26 assessment and tax rate table.
# Row labels in the order they appear in each table. "VT_" rows are the
# vocational-technical districts, which overlay the regular districts:
# NCCVT covers the five New Castle County districts, Polytech covers all of
# Kent County plus the New Castle County part of Smyrna, and Sussex Tech
# covers all of Sussex County plus the Sussex part of Milford.
ROWS = [
    ("Appoquinimink", "Appoquinimink"),
    ("Brandywine", "Brandywine"),
    ("Christina", "Christina"),
    ("Colonial", "Colonial"),
    ("Red Clay", "Red Clay"),
    ("Caesar Rodney", "Caesar Rodney"),
    ("Capital", "Capital"),
    ("Lake Forest", "Lake Forest"),
    ("Milford(KC)", "Milford (KC)"),
    ("Milford(SC)", "Milford (SC)"),
    ("Smyrna(NCC)", "Smyrna (NCC)"),
    ("Smyrna(KC)", "Smyrna (KC)"),
    ("Cape Henlopen", "Cape Henlopen"),
    ("Delmar", "Delmar"),
    ("Indian River", "Indian River"),
    ("Laurel", "Laurel"),
    ("Seaford", "Seaford"),
    ("Woodbridge(KC)", "Woodbridge (KC)"),
    ("Woodbridge(SC)", "Woodbridge (SC)"),
    ("New Castle", "VT New Castle County"),
    ("Polytech(KC)", "VT Polytech (KC)"),
    ("Polytech(NCC)", "VT Polytech (NCC)"),
    ("Sussex", "VT Sussex County"),
]


def match_rows(txt):
    """Map each district label to its text line (first match, in order).
    A row starts with optional spaces, the label, then a space and a digit
    or a footnote mark, so "New Castle" doesn't match "New Castle County"."""
    lines = txt.splitlines()
    out, start = {}, 0
    for lab, key in ROWS:
        pat = re.compile(r"^\s*" + re.escape(lab) + r"(\([a-z]\))?\s+[\d(]")
        i = next(j for j in range(start, len(lines)) if pat.match(lines[j]))
        out[key] = lines[i]
        start = i + 1
    return out


# Page 1: Property Taxable Assessment Data (residential, non-res, total)
p1 = pdf_page(DOE_PDF, 1)
av_lines = match_rows(p1)
av = []
for key, ln in av_lines.items():
    vals = re.findall(r"\d{1,3}(?:,\d{3})+", ln)
    assert len(vals) == 3, (key, ln)
    r, n, t = (num(v) for v in vals)
    assert r + n == t, key
    av.append((key, r, n, t))
av = pd.DataFrame(av, columns=["district", "av_res", "av_nonres", "av_tot"])

# Printed totals (page 1). The DDOE groups Milford (SC) under Kent and
# Woodbridge (KC) under Sussex (by district office), so the "Total Kent
# County" and "Total Sussex County" rows are district groupings.
tot_pat = {
    "Total New Castle County": ["Appoquinimink", "Brandywine", "Christina",
                                "Colonial", "Red Clay"],
    "Total Kent County": ["Caesar Rodney", "Capital", "Lake Forest",
                          "Milford (KC)", "Milford (SC)", "Smyrna (NCC)",
                          "Smyrna (KC)"],
    "Total Sussex County": ["Cape Henlopen", "Delmar", "Indian River",
                            "Laurel", "Seaford", "Woodbridge (KC)",
                            "Woodbridge (SC)"],
}
for lab, members in tot_pat.items():
    ln = next(x for x in p1.splitlines() if x.strip().startswith(lab))
    printed = [num(v) for v in re.findall(r"\d{1,3}(?:,\d{3})+", ln)]
    sub = av[av["district"].isin(members)]
    assert np.allclose(
        [sub["av_res"].sum(), sub["av_nonres"].sum(), sub["av_tot"].sum()],
        printed, rtol=0, atol=1.0,
    ), (lab, printed)
reg = av[~av["district"].str.startswith("VT ")]
voc = av[av["district"].str.startswith("VT ")]
state_tot = [175_541_224_268, 41_709_854_000, 217_251_078_268]
for part in (reg, voc):
    assert np.allclose(
        [part["av_res"].sum(), part["av_nonres"].sum(), part["av_tot"].sum()],
        state_tot, rtol=0, atol=1.0,
    )

# Page 2: Table 1. Every tax rate in the table is printed as one digit, a
# period, and four or five decimals; the last two on each row are the Total
# Levies residential and non-residential rates (Kent and Sussex districts
# print the same single rate in both). Capitation counts (with commas) and
# per-capita levies (two decimals, e.g. 12.00) don't match, so they are
# skipped.
RATE_RE = r"(?<![\d,.])\d\.\d{4,5}(?!\d)"
p2 = pdf_page(DOE_PDF, 2)
t1_lines = match_rows(p2)
rates = []
for key, ln in t1_lines.items():
    r = [float(x) for x in re.findall(RATE_RE, ln)]
    assert len(r) >= 6, (key, ln)
    av_printed = num(re.findall(r"\d{1,3}(?:,\d{3})+", ln)[0])
    assert av_printed == av.loc[av["district"] == key, "av_tot"].item(), key
    rates.append((key, r[-2], r[-1], len(r)))
rates = pd.DataFrame(
    rates, columns=["district", "rate_res_per100", "rate_nonres_per100",
                    "n_rates"],
)
# Component check for the NCC split-rate rows (10 rates: debt service,
# current expense, tuition, match, total, each residential then
# non-residential).
for key, ln in t1_lines.items():
    r = [float(x) for x in re.findall(RATE_RE, ln)]
    if len(r) == 10:
        assert abs(sum(r[0:8:2]) - r[8]) < 2e-5, key
        assert abs(sum(r[1:8:2]) - r[9]) < 2e-5, key
rates = rates.drop(columns="n_rates")
tab1 = av.merge(rates, on="district", how="inner", validate="1:1")
assert len(tab1) == len(ROWS)

# Page 3: Table 2 total amount collectible for the five NCC districts. Their
# rates times assessed values should reproduce it (to within rounding).
p3 = pdf_page(DOE_PDF, 3)
for key in ["Appoquinimink", "Brandywine", "Christina", "Colonial",
            "Red Clay"]:
    ln = next(x for x in p3.splitlines()
              if re.match(r"^\s*" + key + r"\s+\d", x))
    printed = num(re.findall(r"\d{1,3}(?:,\d{3})+", ln)[-1])
    row = tab1[tab1["district"] == key].iloc[0]
    calc = (row["rate_res_per100"] * row["av_res"] +
            row["rate_nonres_per100"] * row["av_nonres"]) / 100
    assert abs(calc / printed - 1) < 1e-4, (key, calc, printed)

print(tab1.to_string())
tab1.to_csv(os.path.join(data_dir, DOE_PDF.replace(".pdf", "_tab1.csv")),
            index=False)
print("Wrote the DDOE Table 1 extract")

# %%
# 2. New Castle County comprehensive rate sheet (one page)
ncc = pdf_page(NCC_PDF, 1)
# "Selected rates": code, tax district, RES, COMM (per $100)
cty = re.findall(
    r"(\d{2}(?:-\d{2})?)\s+([A-Z][A-Z .]+?)\s+(0\.\d{4})\s+(0\.\d{4})", ncc
)
cty = pd.DataFrame(cty, columns=["parcel_code", "tax_district", "county_res",
                                 "county_comm"])
cty["tax_district"] = cty["tax_district"].str.strip()
cty[["county_res", "county_comm"]] = cty[
    ["county_res", "county_comm"]].astype(float)
assert len(cty) == 16 and cty["parcel_code"].is_unique, cty
assert cty.loc[cty["parcel_code"] == "06-15", "county_comm"].item() == 0.2380
assert cty.loc[cty["tax_district"] == "WILMINGTON", "county_comm"].item() \
    == 0.0653
# School tax districts: school RES, COMM, crossing guard RES, COMM
sch = re.findall(
    r"(TRS\d) - ([A-Z][A-Z ]*?)\s+(0\.\d+)\s+(\d\.\d+)(?:\s+(0\.\d+)\s+(0\.\d+))?",
    ncc,
)
sch = pd.DataFrame(sch, columns=["trs", "school_district", "school_res",
                                 "school_comm", "xguard_res", "xguard_comm"])
sch = sch.replace("", "0").astype(
    {"school_res": float, "school_comm": float, "xguard_res": float,
     "xguard_comm": float}
)
assert len(sch) == 6
votech = re.search(
    r"NEW CASTLE COUNTY \(VOTECHNC\)\s+(0\.\d+)\s+(0\.\d+)", ncc
)
polyt = re.search(r"POLYTECH \(VOTECHKT\)\s+(0\.\d+)\s+(0\.\d+)", ncc)
sch["votech_res"] = np.where(sch["trs"] == "TRS6", float(polyt.group(1)),
                             float(votech.group(1)))
sch["votech_comm"] = np.where(sch["trs"] == "TRS6", float(polyt.group(2)),
                              float(votech.group(2)))
# Check: unincorporated comprehensive COMM rate = county + school + vo-tech
# + crossing guard, for each school tax district.
comp = dict(re.findall(r"(TRS\d)\.{5,}\s+0\.\d+\s+(\d\.\d+)",
                       re.split(r"^INCORPORATED AREAS", ncc,
                                flags=re.M)[0]))
assert len(comp) == 6, comp
for _, r in sch.iterrows():
    calc = 0.2380 + r["school_comm"] + r["votech_comm"] + r["xguard_comm"]
    assert abs(calc - float(comp[r["trs"]])) < 1e-5, (r["trs"], calc)
print(cty.to_string())
print(sch.to_string())
cty.to_csv(os.path.join(data_dir, "Tax-Rates-2025-2026_county_rates.csv"),
           index=False)
sch.to_csv(os.path.join(data_dir, "Tax-Rates-2025-2026_school_rates.csv"),
           index=False)
print("Wrote the New Castle County rate extracts")

# %%
# 3. Census of Governments 2022, property tax (T01) for every Delaware unit.
# Gov ID: state (2) + type (1: 0 state, 1 county, 2 municipality,
# 3 township, 4 special district, 5 school district) + county (3) + unit.
zf = zipfile.ZipFile(os.path.join(data_dir, COG_ZIP))
pid = {}
with zf.open("2022_Individual_Unit_files/Fin_PID_2022.txt") as f:
    for ln in io.TextIOWrapper(f, encoding="latin-1"):
        if ln.startswith("10"):
            pid[ln[:12]] = (ln[12:76].strip(), ln[76:111].strip(),
                            ln[140:144])
recs = []
with zf.open("2022_Individual_Unit_files/2022FinEstDAT_07152026modp.txt") as f:
    for ln in io.TextIOWrapper(f, encoding="latin-1"):
        if ln.startswith("10") and ln[12:15] == "T01":
            g = ln[:12]
            recs.append((g, g[2], "10" + g[3:6], pid[g][1], pid[g][0],
                         pid[g][2], int(ln[15:27]), ln[27:31], ln[31]))
cog = pd.DataFrame(recs, columns=[
    "gov_id", "gov_type", "county_fips", "census_county_name", "unit_name",
    "fy_end_mmyy", "prop_tax_thous", "data_year", "imput_flag",
]).sort_values("gov_id").reset_index(drop=True)
print(cog.groupby(["gov_type", "census_county_name"])["prop_tax_thous"]
      .agg(["count", "sum"]))
cog.to_csv(os.path.join(data_dir, "census_cog2022_de_property_tax_by_unit.csv"),
           index=False)
print("Wrote census_cog2022_de_property_tax_by_unit.csv")

# %%
