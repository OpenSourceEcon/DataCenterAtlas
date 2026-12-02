"""
Extract the tables used for Virginia (VA) in DataCenterAtlas.org from the two
Virginia Department of Taxation (Virginia Tax) PDFs saved in data/VA/:

1. "Tax Rates for County, City, Town, and Districts. TY 2025"
   (2025-local-tax-rates.pdf),
   https://www.tax.virginia.gov/sites/default/files/inline-files/2025-local-tax-rates.pdf,
   accessed Dec. 1, 2026. Tables 1-5 -> four CSVs:
   - 2025-local-tax-rates_counties_cities.csv (Tables 1 and 2)
   - 2025-local-tax-rates_towns.csv (Table 3)
   - 2025-local-tax-rates_districts.csv (Tables 4 and 5)
2. "Virginia Tax's Assessment/Sales Ratio Study TY 2025" (Aug. 1, 2026)
   (2025 ASRS Report.pdf),
   https://www.tax.virginia.gov/sites/default/files/inline-files/2025%20ASRS%20Report.pdf,
   accessed Dec. 1, 2026. Table 1 (median ratio, all sales), Table 2 class 4
   (commercial/industrial median ratio), and Table 3 (nominal and effective
   true tax rates) -> 2025 ASRS Report_tables_1_2_3.csv

Method: `pdftotext -layout` (poppler) plus regular expressions; no PDF
Python library. Every table is checked with asserts (row counts, and the
Virginia Tax nominal real estate rates against the ASRS Table 3 nominal
rates). Run from the repo root:
    uv run python code/VA/va_extract_pdfs.py
The output CSVs are committed, so code/VA/va_analyses.py does not need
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
data_dir = os.path.join(proj_dir, "data", "VA")
LTR_PDF = os.path.join(data_dir, "2025-local-tax-rates.pdf")
ASRS_PDF = os.path.join(data_dir, "2025 ASRS Report.pdf")
N_COUNTIES, N_CITIES = 95, 38


def pdf_lines(path):
    """Return the lines of `pdftotext -layout path -`."""
    out = subprocess.run(["pdftotext", "-layout", path, "-"],
                         capture_output=True, check=True, text=True)
    return out.stdout.splitlines()


NUM = r"(\d+\.\d+)"
FOUR = rf"{NUM}\s+{NUM}\s+{NUM}\s+{NUM}\s*$"
RATE_COLS = ["real_estate", "tpp", "mach_tools", "merch_cap"]

# %%
# Virginia Tax local tax rates, TY 2025. Split the text into tables by their
# titles ("Table k. TY 2025 Rates of ..."); continuation pages repeat titles.
lines = pdf_lines(LTR_PDF)
table_of_line = []
cur = None
for ln in lines:
    m = re.match(r"^\s+Table (\d)\. TY 2025 Rates", ln)
    if m:
        cur = int(m.group(1))
    elif re.match(r"^\s+Table \d Notes", ln):
        cur = None
    table_of_line.append(cur)

# Tables 1 and 2: "<name>[*]   r1 r2 r3 r4"
rows = []
for ln, t in zip(lines, table_of_line):
    if t in (1, 2):
        m = re.match(rf"^\s+([A-Z][A-Za-z .'&]+?)(\*?)\s{{2,}}{FOUR}", ln)
        if m:
            rows.append([m.group(1).strip(), "county" if t == 1 else "city",
                         m.group(2) == "*"] +
                        [float(x) for x in m.groups()[2:]])
loc_df = pd.DataFrame(rows, columns=["locality", "loc_type", "two_rate_flag"]
                      + RATE_COLS)
assert (loc_df["loc_type"] == "county").sum() == N_COUNTIES
assert (loc_df["loc_type"] == "city").sum() == N_CITIES
assert not loc_df.duplicated(["locality", "loc_type"]).any()
assert set(loc_df.loc[loc_df["two_rate_flag"], "locality"]) == {
    "Accomack", "King William", "Westmoreland"}
# Spot checks against the PDF
chk = loc_df.set_index(["locality", "loc_type"])
assert chk.loc[("Loudoun", "county"), "real_estate"] == 0.805
assert chk.loc[("Loudoun", "county"), "tpp"] == 4.15
assert chk.loc[("Fairfax", "county"), "real_estate"] == 1.123
assert chk.loc[("Fairfax", "city"), "real_estate"] == 1.055
assert chk.loc[("Pittsylvania", "county"), "tpp"] == 9.0
assert chk.loc[("Winchester", "city"), "mach_tools"] == 1.3
assert chk.loc[("Dickenson", "county"), "merch_cap"] == 10.5

# %%
# Table 3 (towns): "<town>   <county>   r1 r2 r3 r4". One town (Painter,
# Accomack) is "Not Reported" on three lines; keep it with NaN rates.
rows = []
for i, (ln, t) in enumerate(zip(lines, table_of_line)):
    if t != 3:
        continue
    m = re.match(rf"^\s+(\S.*?)\s{{2,}}(\S.*?)\s{{2,}}{FOUR}", ln)
    if m:
        rows.append([m.group(1).strip(), m.group(2).strip()] +
                    [float(x) for x in m.groups()[2:]])
    elif re.match(r"^\s+Painter\s{2,}Accomack\s*$", ln):
        assert "Reported" in lines[i + 1] and "Not" in lines[i - 1]
        rows.append(["Painter", "Accomack"] + [np.nan] * 4)
town_df = pd.DataFrame(rows, columns=["town", "county"] + RATE_COLS)
assert len(town_df) == 190, len(town_df)
assert not town_df["town"].duplicated().any()
# Towns in two counties list both ("Smyth, Washington"); "P. Edward" is
# Prince Edward. Table 3's "Richmond" and "Roanoke" are Table 1's
# "Richmond County" and "Roanoke County" (Warsaw, Vinton). Every listed
# county must be a Table 1 county.
tcounties = set(
    town_df["county"].str.replace("P. Edward", "Prince Edward", regex=False)
    .str.split(", ").explode()
    .replace({"Richmond": "Richmond County", "Roanoke": "Roanoke County"})
)
assert tcounties <= set(
    loc_df.loc[loc_df["loc_type"] == "county", "locality"]
), tcounties - set(loc_df["locality"])
tchk = town_df.set_index("town")
assert tchk.loc["Abingdon", "real_estate"] == 0.19
assert tchk.loc["Wytheville", "mach_tools"] == 0.33
assert tchk.loc["Windsor", "merch_cap"] == 0.5

# %%
# Tables 4 and 5 (special district levies). Rows are
# "<locality>   <district>   r1 r2 r3 r4", but long district names wrap.
# pdftotext centres a wrapped row vertically, so a wrapped name has one text
# line above the numbers line and one below (e.g. Richmond City's overlays),
# or, when the locality also sits on its own line (Warren's "Shenandoah
# Shores", Williamsburg's "Quarterpath"), a text line, then the locality
# alone, then the numbers line with the end of the name. Rule: text-only
# lines before a numbers row are the start of its name (the last one is the
# locality if the numbers line has none); if a row whose numbers line holds
# the locality had a text line above it, the next text-only line is the end
# of its name.
def is_text_only(ln):
    s = ln.strip()
    return (s != "" and not re.search(FOUR, ln) and not s.startswith("©")
            and not s.startswith("All Rights") and "Tax Rates Per" not in s
            and not re.match(r"^(LOCALITY|Estate|Property|Real\b)", s)
            and not s.startswith("Table"))


LOCALITY_RE = (r"(Accomack|Alexandria|Arlington|Chesterfield|Fairfax City|"
               r"Fairfax|Fauquier|Franklin City|Gloucester|Goochland|Hampton|"
               r"Hanover|Henrico|Loudoun|Manassas|Norfolk|Petersburg|"
               r"Prince Edward|Prince William|Richmond City|Roanoke City|"
               r"Shenandoah|Spotsylvania|Stafford|Staunton|Suffolk|"
               r"Virginia Beach|Warren|Westmoreland|Williamsburg|Winchester|"
               r"Wythe)")
rows = []
pending = []  # text-only lines seen since the last row
expect_tail = False
for ln, t in zip(lines, table_of_line):
    if t not in (4, 5):
        continue
    if re.search(FOUR, ln):
        rates = [float(x) for x in re.search(FOUR, ln).groups()]
        head = re.sub(FOUR, "", ln).strip()
        m = re.match(rf"^{LOCALITY_RE}(?:\s{{2,}}(.*))?$", head)
        if m:
            locality, mid = m.group(1), (m.group(2) or "").strip()
            expect_tail = len(pending) > 0
        else:  # locality alone on the previous text line
            locality = pending.pop().strip()
            assert re.fullmatch(LOCALITY_RE, locality), locality
            mid = head
            expect_tail = False
        name = " ".join([p.strip() for p in pending] + [mid]).strip()
        pending = []
        rows.append([t, locality, " ".join(name.split())] + rates)
    elif is_text_only(ln):
        if expect_tail:
            rows[-1][2] = f"{rows[-1][2]} {ln.strip()}"
            expect_tail = False
        else:
            pending.append(ln)
assert not pending, pending
dist_df = pd.DataFrame(rows, columns=["table", "locality", "district"]
                       + RATE_COLS)
print(dist_df.to_string())
assert (dist_df["table"] == 4).sum() == 65, (dist_df["table"] == 4).sum()
assert (dist_df["table"] == 5).sum() == 36, (dist_df["table"] == 5).sum()
dchk = dist_df.set_index(["locality", "district"])
assert dchk.loc[("Fairfax", "Transportation"), "real_estate"] == 0.125
assert dchk.loc[("Fairfax", "Stormwater"), "real_estate"] == 0.033
assert dchk.loc[("Arlington", "Transportation"), "real_estate"] == 0.013
assert dchk.loc[("Prince Edward", "County Wide EMS Levy"), "tpp"] == 0.1
assert dchk.loc[("Manassas", "Fire and Rescue"), "real_estate"] == 0.19
assert dchk.loc[("Richmond City",
                 "Riverfront Predevelopment Special Service and Assessment "
                 "Overlay"), "real_estate"] == 1.9
assert dchk.loc[("Warren", "Shenandoah Shores Sanitary District "
                 "(improvements)"), "real_estate"] == 0.1
assert dchk.loc[("Accomack", "Tax District 20 - Captains Cove Greenbackville "
                 "Mosquito District"), "real_estate"] == 0.015

# %%
# ASRS TY 2025. Table 1: one line per locality with latest reassessment
# year, number of sales, median ratio, COD, total FMV, reporting year.
alines = pdf_lines(ASRS_PDF)


def section(start_pat, end_pat):
    s = next(i for i, ln in enumerate(alines) if re.search(start_pat, ln)
             and i > 100)
    e = next(i for i, ln in enumerate(alines) if i > s
             and re.search(end_pat, ln))
    return alines[s:e]


def tag_type(block):
    """Yield (loc_type, line) using the 'Counties:'/'Cities:' headers."""
    t = None
    for ln in block:
        if ln.strip().startswith("Counties:"):
            t = "county"
        elif ln.strip().startswith("Cities:"):
            t = "city"
        elif t:
            yield t, ln


PCT = r"(\d+\.\d+)%"
rows = []
for t, ln in tag_type(section(r"TABLE 1 - ", r"TABLE 2 - ")):
    m = re.match(rf"^\s*([A-Z][A-Za-z .&']+?)\s*\*?\s+(\d{{4}})\s+(\d+)\s+{PCT}"
                 rf"\s+{PCT}\s+\$([\d,]+)\s+(\S+)\s*$", ln)
    if m:
        rows.append([m.group(1).strip(), t, int(m.group(2)),
                     int(m.group(3)), float(m.group(4)) / 100,
                     float(m.group(5)) / 100,
                     float(m.group(6).replace(",", "")), m.group(7)])
t1 = pd.DataFrame(rows, columns=[
    "locality", "loc_type", "latest_reassess_yr", "n_sales",
    "median_ratio_all", "cod_all", "fmv_real_estate", "fmv_report_yr"])
assert (t1["loc_type"] == "county").sum() == N_COUNTIES, len(t1)
assert (t1["loc_type"] == "city").sum() == N_CITIES, len(t1)

# Table 2, class 4 (commercial/industrial) median ratios
rows = []
blk = section(r"^Class 4: Commercial/Industrial", r"^Class 5: ")
for t, ln in tag_type(blk):
    m = re.match(rf"^\s*([A-Z][A-Za-z .&']+?)\s+(\d+)\s+{PCT}\s+{PCT}\s+"
                 rf"(\d+\.\d+)\s*$", ln)
    if m:
        rows.append([m.group(1).strip(), t, int(m.group(2)),
                     float(m.group(3)) / 100])
t2 = pd.DataFrame(rows, columns=["locality", "loc_type", "n_sales_comm",
                                 "median_ratio_comm"])
assert len(t2) == N_COUNTIES + N_CITIES, len(t2)

# Table 3: median ratio 2024, 2025; nominal rate 2024, 2025; effective 2024,
# 2025 (dollars per $100)
rows = []
for t, ln in tag_type(section(r"TABLE 3 - ", r"TABLE 4 - ")):
    m = re.match(rf"^\s*([A-Z][A-Za-z .&']+?)\s+{PCT}\s+{PCT}\s+\$(\d+\.\d+)\s+"
                 rf"\$(\d+\.\d+)\s+\$(\d+\.\d+)\s+\$(\d+\.\d+)\s*$", ln)
    if m:
        rows.append([m.group(1).strip(), t] +
                    [float(m.group(k)) / 100 for k in (2, 3)] +
                    [float(m.group(k)) for k in (4, 5, 6, 7)])
t3 = pd.DataFrame(rows, columns=[
    "locality", "loc_type", "median_ratio_2024", "median_ratio_2025",
    "nominal_rate_2024", "nominal_rate_2025", "eff_true_rate_2024",
    "eff_true_rate_2025"])
assert len(t3) == N_COUNTIES + N_CITIES, len(t3)

asrs = t1.merge(t2, on=["locality", "loc_type"], how="outer",
                validate="1:1", indicator=True)
assert (asrs["_merge"] == "both").all(), asrs[asrs["_merge"] != "both"]
asrs = asrs.drop(columns="_merge").merge(
    t3, on=["locality", "loc_type"], how="outer", validate="1:1",
    indicator=True)
assert (asrs["_merge"] == "both").all(), asrs[asrs["_merge"] != "both"]
asrs = asrs.drop(columns="_merge")
# Percentages were printed with 2 decimals; round away float noise from /100
for c in ["median_ratio_all", "cod_all", "median_ratio_comm",
          "median_ratio_2024", "median_ratio_2025"]:
    asrs[c] = asrs[c].round(4)
assert (asrs["median_ratio_all"] == asrs["median_ratio_2025"]).all()

# %%
# Cross-check: Virginia Tax nominal real estate rates (3 decimals) vs. ASRS
# Table 3 nominal 2025 rates (rounded to cents). ASRS uses "King & Queen".
x = loc_df.assign(locality=loc_df["locality"].replace(
    {"Richmond County": "Richmond", "Roanoke County": "Roanoke",
     "King and Queen": "King & Queen"})
).merge(asrs, on=["locality", "loc_type"], how="outer", validate="1:1",
        indicator=True)
assert (x["_merge"] == "both").all(), x.loc[x["_merge"] != "both",
                                            ["locality", "loc_type"]]
gap = (x["real_estate"] - x["nominal_rate_2025"]).abs()
print("Localities where VA Tax and ASRS nominal rates differ by > 0.006:")
print(x.loc[gap > 0.006, ["locality", "loc_type", "real_estate",
                          "nominal_rate_2025"]].to_string())
assert (gap > 0.006).sum() <= 3

# %%
loc_df.to_csv(os.path.join(data_dir,
                           "2025-local-tax-rates_counties_cities.csv"),
              index=False)
town_df.to_csv(os.path.join(data_dir, "2025-local-tax-rates_towns.csv"),
               index=False)
dist_df.to_csv(os.path.join(data_dir, "2025-local-tax-rates_districts.csv"),
               index=False)
asrs.to_csv(os.path.join(data_dir, "2025 ASRS Report_tables_1_2_3.csv"),
            index=False)
print("Wrote the four extracted CSVs to data/VA/")
