"""
Extract the county value and tax tables that code/KS/ks_analyses.py uses from
the Kansas PDF sources saved unmodified in data/KS/, and write them as CSV
files in data/KS/.

You only need to run this if you want to reproduce the extracted CSV files.
It requires the `pdftotext` command line tool (Poppler), which is not a Python
package; it is not needed to run ks_analyses.py.

    uv run python code/KS/ks_extract_pdfs.py

Sources (all accessed Dec. 2, 2026):

1. Kansas Department of Revenue (KDOR), Property Valuation Division (PVD),
   "2025 Real and Personal Property Value and Tax Summary," one two-page PDF
   per county plus a statewide PDF, linked from the "Data by County" map at
   https://www.ksrevenue.gov/PVDMap.html as
   https://www.ksrevenue.gov/PVDMAPS/<County>.pdf (created May 15, 2026).
   Saved unmodified as data/KS/PVDMAPS/<County>.pdf (106 files; the PVD
   names the Gove County file "gove.pdf").
   Extracted for each county: county number, total taxable (assessed) value,
   total ad valorem tax, the printed average mill levy, 2024 population, the
   assessed value of each of the 12 property classes, and the tax levied by
   each type of taxing district (State, County, City, Township, UNFD General,
   UNFD Other, Community College, Fire, Library, Tax Increment Financing,
   and so on).
   -> data/KS/PVDMAPS_2025_cnty_value_tax.csv (105 county rows in
      alphabetical order plus a final "Statewide" row from Statewide.pdf)

2. KDOR PVD, "Average County Levies on Tangible Property Valuation" (Table
   IV), 2023-2025, https://www.ksrevenue.gov/pdf/23-25tableivavglevies.pdf
   (modified May 11, 2026), linked from
   https://www.ksrevenue.gov/pvdstatistics.html, saved as
   data/KS/23-25tableivavglevies.pdf. Rural, urban, and countywide average
   rates (dollars per $1,000 of assessed value) for 2023, 2024, and 2025.
   -> data/KS/23-25tableivavglevies.csv (105 rows)

Checks (asserted below): 105 county files plus Statewide with unique county
numbers 001-105; in every county the 12 class values sum to total taxable
value (exactly except Sumner and Harper, within 0.001%) and the district taxes
sum to the printed total ad valorem tax within 1% (the printed total is the
clerk-certified tax, which differs slightly from the calculated tax; largest
gap Kingman, -0.6%); every class value and district tax summed over the 105
counties equals the Statewide PDF; and Table IV has 105 counties whose 2025
county average rate equals the county PDF's average mill levy x 1000 (within
0.03 mills).
"""
import os
import re
import subprocess
from pathlib import Path
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "KS")
maps_dir = os.path.join(data_dir, "PVDMAPS")
OUT_CNTY = os.path.join(data_dir, "PVDMAPS_2025_cnty_value_tax.csv")
TAB4 = os.path.join(data_dir, "23-25tableivavglevies.pdf")
OUT_TAB4 = os.path.join(data_dir, "23-25tableivavglevies.csv")
N_COUNTIES = 105

# Property class label in the PDF -> column name (assessed value)
CLASSES = {
    "Residential": "av_residential",
    "Residential Mobile Home": "av_res_mobile_home",
    "Ag Land": "av_ag_land",
    "Vacant": "av_vacant",
    "Not For Profit": "av_not_for_profit",
    "Public Utility": "av_public_utility",
    "Commercial Real": "av_commercial_real",
    "Ag Improvement": "av_ag_improvement",
    "All Other Real": "av_all_other_real",
    "C/I Machine Equipment": "av_ci_mach_equip",
    "Personal Property": "av_personal_prop",
    "Oil and Gas": "av_oil_gas",
}
# Taxing district type in the PDF -> column name (tax levied)
DISTRICTS = {
    "State": "tax_state",
    "County": "tax_county",
    "City": "tax_city",
    "Township": "tax_township",
    "UNFD General": "tax_usd_general",
    "UNFD Other": "tax_usd_other",
    "Community College": "tax_comm_college",
    "Airport": "tax_airport",
    "Ambulance": "tax_ambulance",
    "Cemetery": "tax_cemetery",
    "Community Building": "tax_comm_building",
    "Drainage": "tax_drainage",
    "Extension District": "tax_extension",
    "Fire": "tax_fire",
    "Hospital": "tax_hospital",
    "Improvement": "tax_improvement",
    "Industrial": "tax_industrial",
    "Irrigation": "tax_irrigation",
    "Library": "tax_library",
    "Lighting": "tax_lighting",
    "Metro Transit": "tax_metro_transit",
    "Parks & Recreation": "tax_parks_rec",
    "Rural Highway": "tax_rural_highway",
    "Sewer": "tax_sewer",
    "Sewer Maintenance": "tax_sewer_maint",
    "Tax Increment Financing": "tax_tif",
    "Water": "tax_water",
    "Watershed": "tax_watershed",
    "Recreation Commission": "tax_rec_commission",
}
MONEY = r"\$([\d,]+(?:\.\d+)?)"


def money(s):
    return float(s.replace(",", ""))


def pdf_text(path):
    return subprocess.run(
        ["pdftotext", "-layout", path, "-"], check=True,
        capture_output=True, text=True,
    ).stdout


def parse_county_pdf(path):
    txt = pdf_text(path)
    lines = txt.splitlines()
    rec = {}
    # Title line: "001 Allen County Value and Tax" or "Statewide Value"
    m = re.search(r"^\s*(\d{3}) (.+?) County Value and Tax\s*$", txt, re.M)
    if m:
        rec["co_num"] = m.group(1)
        rec["county_src"] = m.group(2).strip()
    else:
        assert re.search(r"^\s*Statewide Value\s*$", txt, re.M), path
        rec["co_num"] = "000"
        rec["county_src"] = "Statewide"
    # Header values: total taxable value, value per capita, total ad valorem
    # tax, tax per capita, avg. mill levy, 2024 population
    i = next(k for k, ln in enumerate(lines) if "Total Taxable Value" in ln)
    vals = lines[i + 1].split()
    assert len(vals) == 6, (path, vals)
    rec["tot_taxable_val"] = money(vals[0].lstrip("$"))
    rec["tot_adval_tax"] = money(vals[2].lstrip("$"))
    rec["avg_mill_levy_pub"] = float(vals[4])
    rec["pop_2024_pvd"] = money(vals[5])
    # Property value by class (first page)
    for lab, col in CLASSES.items():
        pat = re.compile(r"^\s*" + re.escape(lab) + r"\s+" + MONEY + r"\s",
                         re.M)
        hits = pat.findall(txt)
        assert len(hits) == 1, (path, lab, hits)
        rec[col] = money(hits[0])
    # Tax by taxing district (second page), between "Taxing Districts" and
    # "How the Tax Dollars are Distributed"
    j = next(k for k, ln in enumerate(lines) if "Taxing Districts" in ln)
    k_end = next(k for k, ln in enumerate(lines)
                 if "How the Tax Dollars" in ln)
    for col in DISTRICTS.values():
        rec[col] = 0.0
    n_rows = 0
    for ln in lines[j + 1:k_end]:
        if not ln.strip():
            continue
        m = re.match(r"^\s*(.+?)\s+" + MONEY + r"\s+[\d.]+%\s*$", ln)
        assert m, (path, ln)
        lab = m.group(1).strip()
        assert lab in DISTRICTS, (path, lab)
        rec[DISTRICTS[lab]] = money(m.group(2))
        n_rows += 1
    assert n_rows >= 6, path
    return rec


# %%
# County value and tax summaries
files = sorted(f for f in os.listdir(maps_dir) if f.lower().endswith(".pdf"))
assert len(files) == N_COUNTIES + 1, len(files)
recs = [parse_county_pdf(os.path.join(maps_dir, f)) for f in files]
df = pd.DataFrame(recs)
sw = df[df["county_src"] == "Statewide"].copy()
df = df[df["county_src"] != "Statewide"].copy()
assert len(df) == N_COUNTIES and len(sw) == 1
assert df["co_num"].is_unique and df["county_src"].is_unique
assert sorted(df["co_num"].astype(int)) == list(range(1, N_COUNTIES + 1))
df = df.sort_values("county_src").reset_index(drop=True)

cls_cols = list(CLASSES.values())
dist_cols = list(DISTRICTS.values())
# The 12 class values add to total taxable value in every county except
# Sumner (-$2,195) and Harper (-$528), where the printed classes fall short
# of the printed total by less than 0.001%.
cls_gap = df[cls_cols].sum(axis=1) - df["tot_taxable_val"]
print(df.loc[cls_gap.abs() > 2, ["county_src"]].assign(gap=cls_gap))
assert set(df.loc[cls_gap.abs() > 2, "county_src"]) == {"Sumner", "Harper"}
assert (cls_gap.abs() / df["tot_taxable_val"] < 1e-5).all()
# The district taxes add to the printed total ad valorem tax within 1% in
# every county. The PVD's total is the tax certified by the county clerk,
# which "differs slightly from the calculated amount of tax" (KDOR Annual
# Report FY 2025, p. 72); the largest gaps are Kingman (-$122,359, -0.6%),
# Gove (-$37,502, -0.3%), and Douglas (+$4,135).
dist_gap = df[dist_cols].sum(axis=1) - df["tot_adval_tax"]
print(df.assign(gap=dist_gap).loc[dist_gap.abs() > 1000,
                                  ["county_src", "tot_adval_tax", "gap"]])
assert (dist_gap.abs() / df["tot_adval_tax"] < 0.01).all()
# County sums equal the Statewide PDF.
for c in cls_cols + dist_cols + ["tot_taxable_val", "tot_adval_tax"]:
    gap = df[c].sum() - sw[c].iloc[0]
    assert abs(gap) <= 2 + 1e-6 * sw[c].iloc[0], (c, gap)
# Printed average mill levy = total tax / total taxable value (6 decimals)
dev = (df["tot_adval_tax"] / df["tot_taxable_val"] - df["avg_mill_levy_pub"])
print("Max |tax/value - printed avg mill levy|:", dev.abs().max())

out = pd.concat([df, sw], ignore_index=True)
out.to_csv(OUT_CNTY, index=False)
print(out.head())
print(f"Wrote {OUT_CNTY}")

# %%
# Table IV: average county levies, 2023-2025
txt = pdf_text(TAB4)
T4_COLS = [
    "county_src", "rural_2023", "urban_2023", "county_2023", "rural_2024",
    "urban_2024", "county_2024", "rural_2025", "urban_2025", "county_2025",
]
rows = []
for ln in txt.splitlines():
    m = re.match(r"^\s*([A-Z][A-Za-z]+(?: [A-Z][a-z]+)?)((?:\s+\d+\.?\d*){9})"
                 r"\s*$", ln)
    if m:
        rows.append([m.group(1)] + [float(x) for x in m.group(2).split()])
t4 = pd.DataFrame(rows, columns=T4_COLS)
t4 = t4[t4["county_src"] != "Statewide"]
assert len(t4) == N_COUNTIES and t4["county_src"].is_unique, len(t4)
chk = t4.merge(df[["county_src", "avg_mill_levy_pub"]], on="county_src",
               how="outer", validate="1:1", indicator=True)
assert (chk["_merge"] == "both").all(), chk[chk["_merge"] != "both"]
# Equal to 0.001 mill except Franklin (0.025), Sumner (0.009), Harper
# (0.005), and Rush (0.002): the two PVD products round differently.
assert ((chk["county_2025"] - 1000 * chk["avg_mill_levy_pub"]).abs()
        < 0.03).all()
t4.to_csv(OUT_TAB4, index=False)
print(t4.describe())
print(f"Wrote {OUT_TAB4}")
