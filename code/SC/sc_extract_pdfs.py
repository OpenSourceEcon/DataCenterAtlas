"""
Extract the tables that code/SC/sc_analyses.py uses from the South Carolina
PDF sources saved unmodified in data/SC/, and write them as CSV files in
data/SC/.

You only need to run this if you want to reproduce the extracted CSV files.
It requires the `pdftotext` command line tool (Poppler), which is not a Python
package; it is not needed to run sc_analyses.py.

    uv run python code/SC/sc_extract_pdfs.py

Sources:
1. South Carolina Association of Counties (SCAC), "2025 South Carolina
   Property Tax Rates by County" (revised Feb. 2026 to add Dorchester County,
   36 pages), https://www.sccounties.org/sites/default/files/uploads/publications/property-tax-rates-by-county-2025.pdf,
   accessed Dec. 1, 2026, saved as
   data/SC/property-tax-rates-by-county-2025.pdf. Every millage line (county
   base, municipal, school, and other/special tax district millages; tax year
   2025, in dollars per dollar of assessed value) ->
   property-tax-rates-by-county-2025_millages.csv. The printed "<County>
   County Total" lines are written with section "county_total" so the
   analysis script can check that the county base components add up. Fee,
   value-of-one-mill, and tax credit factor lines are not extracted.
2. S.C. Revenue and Fiscal Affairs Office (RFA), "Estimated Value of One Mill
   for Tax Year 2024" (school districts), source: S.C. Department of Revenue,
   Index of Taxpaying Ability 2026, dated Oct. 5, 2026,
   https://rfa.sc.gov/sites/rfa/files/2026-10/2024%20School%20Value%20of%20One%20Mill.pdf,
   accessed Dec. 1, 2026, saved as data/SC/2024 School Value of One Mill.pdf
   -> 2024 School Value of One Mill.csv (72 school districts: assessed value
   excluding owner-occupied property, which is the school operating tax base,
   and total assessed value, which is the school debt tax base).

Checks (asserted below): 46 counties in the SCAC file, each with a county
total line; 72 school districts whose columns sum to the printed Total row.
"""
import os
import re
import subprocess
from pathlib import Path
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "SC")
SCAC_PDF = os.path.join(data_dir, "property-tax-rates-by-county-2025.pdf")
MILL_PDF = os.path.join(data_dir, "2024 School Value of One Mill.pdf")


def pdf_lines(path):
    txt = subprocess.run(["pdftotext", "-layout", path, "-"], check=True,
                         capture_output=True, text=True).stdout
    return txt.split("\n")


# %%
# SCAC millage report. Each county starts with a centered "<Name> County"
# line. Section headers sit at the left margin of the first line of each
# section (several spellings occur in the PDF). A millage line ends with a
# decimal number; wrapped description text sits on lines with no number,
# either just above (most often) or just below the number line, and is kept
# in `note` for documentation only.
SECTIONS = [
    ("County Base Millages", "county"), ("County Millages", "county"),
    ("Muncipal Millages", "muni"), ("Municipal Millages", "muni"),
    ("School Millages", "school"), ("Schools", "school"),
    ("Other Millages", "other"), ("OtherMillages", "other"),
    ("Fees", "skip"), ("Value of", "skip"), ("Tax Credit", "skip"),
]
county_re = re.compile(r"^\s{10,}([A-Z][A-Za-z\.]+(?: [A-Z][A-Za-z\.]+)?) "
                       r"County\s*$")
num_re = re.compile(r"^(.*?)\s+(-?\d?\.\d{3,5})\s*$")
total_re = re.compile(r"^\s{20,}([A-Za-z\. ]+?) County Total\s+(\d?\.\d{3,5})"
                      r"\s*$")

rows = []
cnty = sec = None
pending = []
for ln_no, ln in enumerate(pdf_lines(SCAC_PDF), start=1):
    m = county_re.match(ln)
    if m:
        cnty, sec, pending = m.group(1), None, []
        continue
    if (cnty is None or not ln.strip() or ln.startswith("Source:")
            or "Property Tax Rates by County" in ln
            or re.match(r"^\s+Name\s+Purpose", ln)):
        continue
    m = total_re.match(ln)
    if m:
        # The PDF misspells two total lines ("Richand", "Williamburg").
        name = m.group(1).replace("Richand", "Richland").replace(
            "Williamburg", "Williamsburg")
        assert name == cnty, (ln_no, ln)
        rows.append(dict(county=cnty, section="county_total", desc="Total",
                         mills_per_dollar=float(m.group(2)), note="",
                         pdf_line=ln_no))
        pending = []
        continue
    s = ln.strip()
    for head, code in SECTIONS:
        if s.startswith(head):
            sec, s, pending = code, s[len(head):].strip(), []
            break
    if sec in (None, "skip"):
        continue
    m = num_re.match(s)
    if m:
        desc = " | ".join(p for p in re.split(r"\s{2,}", m.group(1).strip())
                          if p)
        rows.append(dict(county=cnty, section=sec, desc=desc,
                         mills_per_dollar=float(m.group(2)),
                         note=" ".join(pending), pdf_line=ln_no))
        pending = []
    elif s:
        pending.append(re.sub(r"\s{2,}", " | ", s))

scac_df = pd.DataFrame(rows)
# The 2025 PDF prints York County's "Other Millages" block twice (pages 35
# and 36, identical lines). Drop exact repeats within a county.
dup = scac_df.duplicated(["county", "section", "desc", "mills_per_dollar"])
print("Dropping exact duplicate lines:")
print(scac_df[dup])
assert set(scac_df.loc[dup, "county"]) <= {"York"}
scac_df = scac_df[~dup].reset_index(drop=True)
assert scac_df["county"].nunique() == 46, scac_df["county"].nunique()
assert (scac_df.groupby("county")["section"]
        .apply(lambda s: (s == "county_total").sum()) == 1).all()
out = os.path.join(data_dir, "property-tax-rates-by-county-2025_millages.csv")
scac_df.to_csv(out, index=False)
print(f"Wrote {out}: {len(scac_df)} rows")

# %%
# RFA estimated value of one mill by school district, tax year 2024
rows = []
for ln in pdf_lines(MILL_PDF):
    m = re.match(r"^\s+([A-Z][A-Za-z]+(?: \d+)?)\s+([\d,]+)\s+([\d,]+)\s+"
                 r"([\d,]+)\s+([\d,]+)\s*$", ln)
    if m:
        rows.append([m.group(1)] + [int(m.group(i).replace(",", ""))
                                    for i in range(2, 6)])
mill_df = pd.DataFrame(rows, columns=[
    "school_district", "av_excl_owner_occ", "value_one_mill_oper",
    "tot_assess_val", "value_one_mill_debt"])
tot = mill_df[mill_df["school_district"] == "Total"]
mill_df = mill_df[mill_df["school_district"] != "Total"]
assert len(tot) == 1 and len(mill_df) == 72, len(mill_df)
assert mill_df["school_district"].is_unique
for c in ["av_excl_owner_occ", "tot_assess_val"]:
    assert mill_df[c].sum() == tot[c].iloc[0], c
for c in ["value_one_mill_oper", "value_one_mill_debt"]:
    assert abs(mill_df[c].sum() - tot[c].iloc[0]) <= 72, c
out = os.path.join(data_dir, "2024 School Value of One Mill.csv")
mill_df.to_csv(out, index=False)
print(f"Wrote {out}: {len(mill_df)} rows")
