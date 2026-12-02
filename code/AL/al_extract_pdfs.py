"""
Extract the tables that code/AL/al_analyses.py uses from the two Alabama PDF
sources saved unmodified in data/AL/, and write them as CSV files in data/AL/.

You only need to run this if you want to reproduce the extracted CSV files.
It requires the `pdftotext` command line tool (Poppler), which is not a Python
package; it is not needed to run al_analyses.py.

    uv run python code/AL/al_extract_pdfs.py

Sources:
1. Alabama Department of Revenue (ALDOR), "2025 Annual Report" (fiscal year
   ended Sept. 30, 2025; 42 pages),
   https://www.revenue.alabama.gov/wp-content/uploads/2025/12/2025-ALDOR-Annual-Report.pdf,
   accessed Dec. 1, 2026, saved as data/AL/2025-ALDOR-Annual-Report.pdf.
   Property Tax Division tables for the October 1, 2023 lien date / October
   1, 2024 collection date (tax year 2024), printed pages 24-31:
   - "State Assessed Values by Class (Before exemptions and abatements)":
     Class I-IV assessed value by county
     -> 2025-ALDOR-Annual-Report_assessed_val_by_class.csv
   - "Net Assessed Values After All Exemptions (Real, business personal, and
     motor vehicle)": State, County, School, Municipal net assessed value
     -> 2025-ALDOR-Annual-Report_net_assessed_val.csv
   - "Net Collections After All Exemptions (Real, business personal, and
     motor vehicle)": State, County, School, Municipal, Total collections
     -> 2025-ALDOR-Annual-Report_net_collections.csv
   - "Assessed Value of Abatements (Ad Valorem)": State, County, Schools,
     Municipal abated assessed value
     -> 2025-ALDOR-Annual-Report_abatements.csv
2. ALDOR Property Tax Division, "Millage Rates" (October 2026, 68 pages, one
   page per county; file dated Nov. 16, 2026),
   https://www.revenue.alabama.gov/wp-content/uploads/2026/11/MILLS26-Final-11.16.26.pdf,
   accessed Dec. 1, 2026, saved as data/AL/MILLS26-Final-11.16.26.pdf.
   Extracted: county name and "TOTAL STATE" millage for each county page
   -> MILLS26-Final-11.16.26_state_mills.csv (cross-check only).

Checks (asserted below): exactly 67 counties in every table, in the same
alphabetical order; every column sums to the printed Total row (exactly for
the value tables; within $5 for the collections table, whose printed note
says county figures may not add to the totals because of rounding); the
collections Total column equals the sum of the four levels within $5 in every
county; the millage file has 67 county pages (plus a Jefferson continuation page), each with TOTAL STATE = 6.5.
"""
import os
import re
import subprocess
from pathlib import Path
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "AL")
REPORT = os.path.join(data_dir, "2025-ALDOR-Annual-Report.pdf")
MILLS = os.path.join(data_dir, "MILLS26-Final-11.16.26.pdf")
N_COUNTIES = 67

NUM = r"\$?([\d,]+)"
ROW_RE = {
    k: re.compile(r"^\s*([A-Z][A-Za-z. ]+?\*?)\s+" + r"\s+".join([NUM] * n)
                  + r"\s*$")
    for k, n in [(4, 4), (5, 5)]
}

# Table header -> (output file suffix, column names)
TABLES = {
    "STATE ASSESSED VALUES BY CLASS": (
        "assessed_val_by_class",
        ["class_i_av", "class_ii_av", "class_iii_av", "class_iv_av"],
    ),
    "NET ASSESSED VALUES AFTER ALL EXEMPTIONS": (
        "net_assessed_val",
        ["state_net_av", "county_net_av", "school_net_av", "muni_net_av"],
    ),
    "NET COLLECTIONS AFTER ALL EXEMPTIONS": (
        "net_collections",
        ["state_coll", "county_coll", "school_coll", "muni_coll",
         "total_coll"],
    ),
    "ASSESSED VALUE OF ABATEMENTS (AD VALOREM)": (
        "abatements",
        ["state_abated_av", "county_abated_av", "school_abated_av",
         "muni_abated_av"],
    ),
}


def pdf_pages(path):
    txt = subprocess.run(
        ["pdftotext", "-layout", path, "-"], capture_output=True, text=True,
        check=True,
    ).stdout
    return txt.split("\f")


def to_num(s):
    return int(s.replace(",", ""))


def parse_table(pages, header, cols):
    """Parse every page whose text contains the table header. Returns the
    county rows and the printed Total row."""
    rows, total = [], None
    rx = ROW_RE[len(cols)]
    # Table pages have the header alone on a line (the table of contents
    # lists it with dot leaders and a page number).
    hits = [p for p in pages
            if any(ln.strip().upper() == header for ln in p.splitlines())]
    assert len(hits) == 2, f"{header}: expected 2 pages, found {len(hits)}"
    for page in hits:
        for line in page.splitlines():
            m = rx.match(line)
            if not m:
                continue
            name = m.group(1).strip().rstrip("*").strip()
            vals = [to_num(g) for g in m.groups()[1:]]
            if name.startswith("Total"):
                total = vals
            else:
                rows.append([name] + vals)
    df = pd.DataFrame(rows, columns=["county_name"] + cols)
    assert total is not None, f"{header}: no Total row"
    return df, total


# %%
pages = pdf_pages(REPORT)
order = None
for header, (suffix, cols) in TABLES.items():
    df, total = parse_table(pages, header, cols)
    assert len(df) == N_COUNTIES, f"{header}: {len(df)} rows"
    # Same alphabetical county order in every table (names differ only in
    # "St Clair"/"St. Clair" and "Dekalb"/"DeKalb").
    key = df["county_name"].str.replace(".", "", regex=False).str.lower()
    if order is None:
        order = key.tolist()
    assert key.tolist() == order, f"{header}: county order differs"
    sums = df[cols].sum().tolist()
    tol = 5 if suffix == "net_collections" else 0
    for c, s, t in zip(cols, sums, total):
        assert abs(s - t) <= tol, f"{header} {c}: sum {s} != Total {t}"
    if suffix == "net_collections":
        diff = (df[cols[:4]].sum(axis=1) - df["total_coll"]).abs()
        assert (diff <= 5).all(), diff.max()
    out = os.path.join(data_dir, f"2025-ALDOR-Annual-Report_{suffix}.csv")
    df.to_csv(out, index=False)
    print(f"Wrote {out}: {len(df)} rows; column sums match printed Total")

# %%
# Millage Rates file: one page per county, headed "<COUNTY> - OCTOBER 2026",
# with a "TOTAL STATE" line; Jefferson runs onto a second page headed
# "JEFFERSON (CONTD) - OCTOBER 2026" (68 pages in all).
mpages = [p for p in pdf_pages(MILLS) if p.strip()]
head_re = re.compile(r"^\s*([A-Z][A-Z. ]+?)\s+-\s+OCTOBER 2026\s*$", re.M)
state_re = re.compile(r"^\s*TOTAL STATE\s+([\d.]+)\s*$", re.M)
mrows = []
for p in mpages:
    if "(CONTD) - OCTOBER 2026" in p:  # Jefferson's second page
        continue
    h = head_re.findall(p)
    s = state_re.findall(p)
    assert len(h) == 1 and len(s) == 1, (h, s)
    mrows.append([h[0].strip(), float(s[0])])
mdf = pd.DataFrame(mrows, columns=["county_name", "total_state_mills"])
assert len(mdf) == N_COUNTIES and mdf["county_name"].is_unique
assert (mdf["total_state_mills"] == 6.5).all()
out = os.path.join(data_dir, "MILLS26-Final-11.16.26_state_mills.csv")
mdf.to_csv(out, index=False)
print(f"Wrote {out}: {len(mdf)} county pages, all TOTAL STATE = 6.5 mills")
