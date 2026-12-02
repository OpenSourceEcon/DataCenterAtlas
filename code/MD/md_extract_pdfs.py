"""
Extract the Maryland (MD) source tables from PDF to CSV for DataCenterAtlas.org

Run from the repo root (needs the poppler `pdftotext` command line tool, which
is not a Python dependency):
    uv run python code/MD/md_extract_pdfs.py

Inputs (saved unmodified in data/MD/):
1. Maryland State Department of Assessments and Taxation (SDAT), "2026-2027
   Tax Rates & Homestead Credit Caps" (Nov. 2026 revision, file suffix
   1126-A),
   https://dat.maryland.gov/SiteAssets/Pages/Tax-Rates/Tax%20Rates%202026-2027%20-%20Tax%20Table%20%26%20Homestead%20Credit%20Caps_July%202026_1126-A.pdf,
   linked from https://dat.maryland.gov/Pages/Tax-Rates.aspx, accessed Dec.
   2, 2026. One row per county (or Baltimore City) and per municipality (some
   municipalities have one row per property class), with the municipal,
   county, and State real property rates, personal property rates, and
   utility rates per $100 of assessed value. Rates in effect for July 1, 2026
   tax bills (fiscal 2027).
2. Maryland Department of Legislative Services (DLS), "County and Municipal
   Real Property Tax Rates - Fiscal 2026"
   (https://dls.maryland.gov/pubs/prod/NoPblTabPDF/2026CountyMunicipalPropTaxRate.pdf,
   accessed Dec. 2, 2026): county, municipal, and county special district
   real property rates by municipality. Used only to tell which county
   special district taxes apply inside each municipality (see
   md_analyses.py).

Outputs (data/MD/):
- sdat_tax_rates_2026_2027.csv: one row per SDAT table row
- dls_cnty_muni_real_rates_fy2026.csv: one row per DLS table row

Every SDAT row has exactly 9 rates; the script asserts the row count, the
county count (24), and spot-checks values against the PDF. For DLS rows the
script asserts county + municipal + special = total for every row.
"""
# %%
import os
import re
import subprocess
from pathlib import Path
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "MD")
SDAT_PDF = ("Tax Rates 2026-2027 - Tax Table & Homestead Credit Caps_July "
            "2026_1126-A.pdf")
DLS_PDF = "2026CountyMunicipalPropTaxRate.pdf"


def pdf_text(fname):
    return subprocess.run(
        ["pdftotext", "-layout", os.path.join(data_dir, fname), "-"],
        check=True, capture_output=True, text=True,
    ).stdout


# %%
# SDAT 2026-2027 tax rate table. County rows are named "<Name> County"
# (plus "Baltimore City" and "Worcester", which lacks "County"); every row
# after a county row up to the next county row is a municipality in it.
NUM = r"(\d+\.\d+)"
row_re = re.compile(
    r"^(?P<name>\S.*?)\s{2,}(?P<cap>\d+%|N/A)\s+" + r"\s+".join([NUM] * 9)
    + r"\s*$"
)
cols = ["muni_real", "cnty_real", "state_real", "muni_pers", "cnty_pers",
        "state_pers", "muni_util", "cnty_util", "state_util"]
rows = []
county = None
for line in pdf_text(SDAT_PDF).splitlines():
    m = row_re.match(line.strip())
    if not m:
        continue
    name = m.group("name").strip()
    vals = [float(m.group(i)) for i in range(3, 12)]
    is_cnty = (name.endswith(" County") or name in ("Baltimore City",
                                                     "Worcester"))
    if is_cnty:
        county = name.replace(" County", "")
    rows.append([county, name, is_cnty, m.group("cap")] + vals)
sdat = pd.DataFrame(rows, columns=["county", "jurisdiction", "is_county_row",
                                   "homestead_cap"] + cols)
# Census-style county names: Baltimore County is "Baltimore", Baltimore City
# is "Baltimore city".
sdat["county"] = sdat["county"].replace({"Baltimore City": "Baltimore city"})
print(sdat.to_string())
assert sdat["is_county_row"].sum() == 24, sdat[sdat["is_county_row"]]
assert sdat["county"].nunique() == 24
assert len(sdat) == 208, len(sdat)  # every rate line in the PDF
assert (sdat["state_real"] == 0.112).all()
assert (sdat["state_pers"] == 0).all()
s = sdat.set_index("jurisdiction")
# Spot checks against the PDF
assert s.loc["Baltimore City", "cnty_pers"] == 5.62
assert s.loc["Highland Beach", "muni_pers"] == 0.95375
assert s.loc["Montgomery County", "cnty_real"] == 0.6706
assert s.loc["Frederick County", "cnty_pers"] == 0.0
assert s.loc["Seat Pleasant", "muni_pers"] == 10.0
assert s.loc["Snow Hill", "muni_real"] == 0.9375
sdat.to_csv(os.path.join(data_dir, "sdat_tax_rates_2026_2027.csv"),
            index=False)

# %%
# DLS fiscal 2026 county and municipal real property rates. Rows: county
# header (population, $county rate, [$special], $total), "Non-Incorporated"
# (population, county rate, [special], total), municipalities (population,
# county rate, municipal rate, special or "-", total). Continuation pages
# repeat the county name alone on a line. The City of Frederick's row is
# named "Frederick", like its county, so county rows are told apart by the
# "$" printed before their rates.
DLS_COUNTIES = [
    "Allegany", "Anne Arundel", "Baltimore City", "Baltimore", "Calvert",
    "Caroline", "Carroll", "Cecil", "Charles", "Dorchester", "Frederick",
    "Garrett", "Harford", "Howard", "Kent", "Montgomery", "Prince George's",
    "Queen Anne's", "St. Mary's", "Somerset", "Talbot", "Washington",
    "Wicomico", "Worcester",
]
tok_re = re.compile(r"^(?P<name>\S.*?)\s{2,}(?P<rest>[\d,]+\s+.*)$")
drows = []
county = None
for line in pdf_text(DLS_PDF).splitlines():
    ln = line.strip()
    if ln in DLS_COUNTIES:
        county = ln
        continue
    m = tok_re.match(ln)
    if not m:
        continue
    name = m.group("name").rstrip("*").strip()
    is_cnty = "$" in m.group("rest")  # county rows print rates with "$"
    toks = m.group("rest").replace("$", "").split()
    pop = int(toks[0].replace(",", ""))
    nums = [None if t == "-" else float(t) for t in toks[1:]]
    if is_cnty:
        assert name in DLS_COUNTIES, line
        county = name
        kind = "county"
    elif name == "Non-Incorporated":
        kind = "uninc"
    else:
        kind = "muni"
    if kind == "muni":
        assert len(nums) == 4, line
        c, mu, sp, tot = nums
    else:
        assert len(nums) in (2, 3), line
        c, tot = nums[0], nums[-1]
        sp = nums[1] if len(nums) == 3 else None
        mu = None
    drows.append([county, name, kind, pop, c, mu, sp, tot])
dls = pd.DataFrame(drows, columns=[
    "county", "jurisdiction", "kind", "pop_july2024", "cnty_rate",
    "muni_rate", "cnty_special_rate", "total_rate"])
dls[["muni_rate", "cnty_special_rate"]] = dls[
    ["muni_rate", "cnty_special_rate"]].fillna(0.0)
dls["county"] = dls["county"].replace({"Baltimore City": "Baltimore city"})
print(dls.to_string())
assert (dls["kind"] == "county").sum() == 24
assert ((dls["cnty_rate"] + dls["muni_rate"] + dls["cnty_special_rate"]
         - dls["total_rate"]).abs() < 1e-4).all()
d = dls.set_index(["county", "jurisdiction"])
assert d.loc[("Montgomery", "Rockville"), "cnty_special_rate"] == 0.2056
assert d.loc[("Prince George's", "Laurel"), "cnty_special_rate"] == 0.158
assert d.loc[("Howard", "Howard"), "cnty_special_rate"] == 0.206
dls.to_csv(os.path.join(data_dir, "dls_cnty_muni_real_rates_fy2026.csv"),
           index=False)
print(f"SDAT rows: {len(sdat)}; DLS rows: {len(dls)}")

# %%
