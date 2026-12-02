"""
Extract the tax rate listings that code/MO/mo_analyses.py uses from the
Missouri State Auditor's 2025 property tax rate report saved unmodified in
data/MO/, and write them as CSV files in data/MO/.

You only need to run this if you want to reproduce the extracted CSV files.
It requires the `pdftotext` command line tool (Poppler), which is not a Python
package; it is not needed to run mo_analyses.py.

    uv run python code/MO/mo_extract_pdfs.py

Source:
Missouri State Auditor, "2025 Property Tax Rates," Report No. 2026-006
(January 2026), https://auditor.mo.gov/AuditReport/ViewReport?report=2026006,
accessed Dec. 2, 2026, saved as
data/MO/2025_Property_Tax_Rates_Report_2026-006.pdf (95 pages).
- Appendix VII (printed pages 12-83), "Listing of 2025 Tax Rates for Local
  Governments Levying a Single Tax Rate on All Property": one row per levy
  (taxing authority x purpose) with the primary county, assessed value,
  ceiling, levied rate (per $100 of assessed value), and revenue
  -> 2025_Property_Tax_Rates_App_VII.csv
- Appendix VIII (printed pages 84-91), "Listing of 2025 Tax Rates for Local
  Governments Levying a Separate Tax Rate for Each Subclass of Property"
  (authorities wholly in St. Louis County, plus the City of Gladstone): the
  same fields for residential, agricultural, and commercial real estate and
  personal property, plus revenue
  -> 2025_Property_Tax_Rates_App_VIII.csv

Checks (asserted below): every levy row's revenue equals assessed value / 100
x levied rate (summed over subclasses in Appendix VIII) to within $1 per
subclass; the revenue column sums exactly to the printed "Total Revenue"
($8,418,565,195 in Appendix VII; $1,981,229,321 in Appendix VIII); 114
counties plus St. Louis City appear in Appendix VII.
"""
import os
import re
import subprocess
from pathlib import Path
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "MO")
REPORT = os.path.join(data_dir, "2025_Property_Tax_Rates_Report_2026-006.pdf")
OUT7 = os.path.join(data_dir, "2025_Property_Tax_Rates_App_VII.csv")
OUT8 = os.path.join(data_dir, "2025_Property_Tax_Rates_App_VIII.csv")
TOT7 = 8_418_565_195
TOT8 = 1_981_229_321

NUM = r"([\d,]+)"
R4 = r"(\d+\.\d{4})"
# Appendix VII levy row: <left text> AV ceiling levied revenue [codes/year]
ROW7 = re.compile(
    rf"^(?P<left>.*?)\s+{NUM}\s+{R4}\s+{R4}\s+{NUM}(?P<tail>(?:\s+[A-F]+)?"
    r"(?:\s+\d{4})?)\s*$"
)
# Appendix VIII: four (AV ceiling levied [code]) groups, then revenue [year]
GRP = rf"\s+{NUM}\s+{R4}\s+{R4}(?:\s+[A-F]+)?"
ROW8 = re.compile(
    rf"^(?P<left>.*?){GRP}{GRP}{GRP}{GRP}\s+{NUM}(?:\s+\d{{4}})?\s*$"
)


# Primary county names as printed (Census names, plus the report's
# "St. Louis City" and its one-time typo "NewMadrid").
COUNTY_NAMES = [
    "Adair", "Andrew", "Atchison", "Audrain", "Barry", "Barton", "Bates",
    "Benton", "Bollinger", "Boone", "Buchanan", "Butler", "Caldwell",
    "Callaway", "Camden", "Cape Girardeau", "Carroll", "Carter", "Cass",
    "Cedar", "Chariton", "Christian", "Clark", "Clay", "Clinton", "Cole",
    "Cooper", "Crawford", "Dade", "Dallas", "Daviess", "DeKalb", "Dent",
    "Douglas", "Dunklin", "Franklin", "Gasconade", "Gentry", "Greene",
    "Grundy", "Harrison", "Henry", "Hickory", "Holt", "Howard", "Howell",
    "Iron", "Jackson", "Jasper", "Jefferson", "Johnson", "Knox", "Laclede",
    "Lafayette", "Lawrence", "Lewis", "Lincoln", "Linn", "Livingston",
    "McDonald", "Macon", "Madison", "Maries", "Marion", "Mercer", "Miller",
    "Mississippi", "Moniteau", "Monroe", "Montgomery", "Morgan",
    "New Madrid", "NewMadrid", "Newton", "Nodaway", "Oregon", "Osage",
    "Ozark", "Pemiscot", "Perry", "Pettis", "Phelps", "Pike", "Platte",
    "Polk", "Pulaski", "Putnam", "Ralls", "Randolph", "Ray", "Reynolds",
    "Ripley", "St. Charles", "St. Clair", "Ste. Genevieve", "St. Francois",
    "St. Louis", "St. Louis City", "Saline", "Schuyler", "Scotland", "Scott",
    "Shannon", "Shelby", "Stoddard", "Stone", "Sullivan", "Taney", "Texas",
    "Vernon", "Warren", "Washington", "Wayne", "Webster", "Worth", "Wright",
]


def to_num(s):
    return float(s.replace(",", ""))


def pdf_pages(path):
    txt = subprocess.run(
        ["pdftotext", "-layout", path, "-"], capture_output=True, text=True,
        check=True,
    ).stdout
    return txt.split("\f")


def parse(pages, app):
    rows = []
    county = subdiv = ""
    for page in pages:
        lines = page.splitlines()
        head = "\n".join(lines[:6])
        if app == 7 and not ("Appendix VII" in head and
                             "Appendix VIII" not in head and
                             "Single Tax Rate" in head):
            continue
        if app == 8 and not ("Appendix VIII" in head and
                             "Separate Tax Rate" in head):
            continue
        for ln in lines:
            m = (ROW7 if app == 7 else ROW8).match(ln)
            if not m:
                continue
            left = m.group("left")
            # Column positions are not consistent within a page, so the
            # county is recognized by name at the start of the line, and
            # the subdivision and purpose are separated by 2+ spaces.
            c = ""
            if not left[:1].isspace():
                c = max((n for n in COUNTY_NAMES if left.startswith(n + " ")),
                        key=len)
                left = left[len(c):]
            parts = re.split(r"\s{2,}", left.strip())
            s = " ".join(parts[:-1])
            p = parts[-1]
            if c:
                county = c
            if s:
                subdiv = s
            g = m.groups()
            if app == 7:
                rows.append({
                    "county": county, "subdivision": subdiv, "purpose": p,
                    "assessed_value": to_num(g[1]), "ceiling": float(g[2]),
                    "levied": float(g[3]), "revenue": to_num(g[4]),
                })
            else:
                rec = {"county": county, "subdivision": subdiv, "purpose": p}
                for i, cls in enumerate(["res", "ag", "com", "pers"]):
                    rec[f"av_{cls}"] = to_num(g[1 + 3 * i])
                    rec[f"ceiling_{cls}"] = float(g[2 + 3 * i])
                    rec[f"levied_{cls}"] = float(g[3 + 3 * i])
                rec["revenue"] = to_num(g[13])
                rows.append(rec)
    df = pd.DataFrame(rows)
    df["county"] = df["county"].replace({"NewMadrid": "New Madrid"})
    return df


pages = pdf_pages(REPORT)
app7 = parse(pages, 7)
app8 = parse(pages, 8)

# Checks: revenue = AV / 100 x levied, row by row (rounding to whole $)
calc7 = app7["assessed_value"] / 100 * app7["levied"]
bad7 = app7[(calc7 - app7["revenue"]).abs() > 1.0]
assert bad7.empty, bad7
calc8 = sum(app8[f"av_{c}"] / 100 * app8[f"levied_{c}"]
            for c in ["res", "ag", "com", "pers"])
bad8 = app8[(calc8 - app8["revenue"]).abs() > 4.0]
assert bad8.empty, bad8
assert app7["revenue"].sum() == TOT7, app7["revenue"].sum()
assert app8["revenue"].sum() == TOT8, app8["revenue"].sum()
assert app7["county"].nunique() == 115, app7["county"].nunique()
assert (app7["subdivision"] != "").all() and (app8["subdivision"] != "").all()
print(f"Appendix VII: {len(app7)} levy rows, "
      f"{app7['subdivision'].nunique()} names, revenue {app7['revenue'].sum():,.0f}")
print(f"Appendix VIII: {len(app8)} levy rows, "
      f"{app8['subdivision'].nunique()} names, revenue {app8['revenue'].sum():,.0f}")

app7.to_csv(OUT7, index=False)
app8.to_csv(OUT8, index=False)
print(f"Wrote {OUT7}\nWrote {OUT8}")
