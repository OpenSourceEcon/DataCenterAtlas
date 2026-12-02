"""
Extract the 2025 municipal tax rate table for New Hampshire (NH) in
DataCenterAtlas.org

Source: NH Department of Revenue Administration (DRA), Municipal and Property
Division, "2025 Municipal Tax Rates" (2025-municipal-tax-rates.pdf, "Municipal
Tax Rates Completed as of January 23, 2026", 9 pages exported from Excel),
https://www.revenue.nh.gov/sites/g/files/ehbemt736/files/documents/2025-municipal-tax-rates.pdf,
saved unmodified as data/NH/2025-municipal-tax-rates.pdf. The DRA web site
returns HTTP 403 to scripted downloads, so the file was retrieved from the
Internet Archive's May 9, 2026 capture of that URL (accessed Dec. 2, 2026):
https://web.archive.org/web/20260509214526/https://www.revenue.nh.gov/sites/g/files/ehbemt736/files/documents/2025-municipal-tax-rates.pdf

The DRA posts an Excel version of this table
(2025-municipal-and-village-district-tax-rates.xlsx), but it could not be
downloaded (HTTP 403, no archived copy), so we parse the PDF with
`pdftotext -layout` (poppler) and a regular expression. Each data line is:

    Municipality  MM/DD/YY  Valuation  Valuation-incl-utilities
    Municipal  County  State-Ed  Local-Ed  Total  Total-Commitment

Rates are $ per $1,000 of local assessed value. Pages 7-9 print rates with a
"$" sign and negative rates in parentheses, e.g. "($4.15)"; pages 1-6 print
negative rates with a minus sign. The PDF has no printed totals row, so the
script asserts (1) one row per date-stamped line (260: 259 municipalities and
unincorporated places plus the Penacook school set-off district of Concord),
(2) the four component rates sum to the total rate on every row (within
$0.02), and (3) for every row with a commitment above $1 million, the rates
times the valuations (state education tax on valuation without utilities, the
rest on valuation with utilities) are between 85% and 103% of the printed
commitment, with a median gap under 1%. The printed commitment is not exactly
rates x valuation: it is net of rounding and tax credits, and in some towns
(e.g., Tilton, Northfield, Ossipee, Conway, Hanover) it evidently also
includes village district taxes, so implied/commitment falls to 0.86-0.93.

Writes data/NH/2025-municipal-tax-rates.csv. Run from the repo root:
    uv run python code/NH/nh_extract_pdfs.py
"""
# %%
import os
import re
import subprocess
from pathlib import Path
import numpy as np
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "NH")
PDF_FILE = os.path.join(data_dir, "2025-municipal-tax-rates.pdf")
OUT_FILE = os.path.join(data_dir, "2025-municipal-tax-rates.csv")
N_ROWS = 260

# %%
text = subprocess.run(
    ["pdftotext", "-layout", PDF_FILE, "-"], check=True, capture_output=True,
    text=True,
).stdout

NUM = r"[\d,]+"
RATE = r"\(?-?\$?\(?-?[\d.]+\)?"
LINE_RE = re.compile(
    rf"^(?P<municipality>\S.*?)\s+(?P<date>\d{{2}}/\d{{2}}/\d{{2}})\s+"
    rf"(?P<valuation>{NUM})\s+(?P<valuation_incl_util>{NUM})\s+"
    rf"(?P<municipal_rate>{RATE})\s+(?P<county_rate>{RATE})\s+"
    rf"(?P<state_ed_rate>{RATE})\s+(?P<local_ed_rate>{RATE})\s+"
    rf"(?P<total_rate>{RATE})\s+(?P<total_commitment>-?{NUM})\s*$"
)
DATE_RE = re.compile(r"\s\d{2}/\d{2}/\d{2}\s")


def to_num(s):
    """Parse '1,234', '-3.84', '$1.06', or '($4.15)' to a float."""
    neg = s.startswith("(") or s.startswith("-")
    v = float(re.sub(r"[^\d.]", "", s))
    return -v if neg else v


rows = []
n_dated = 0
for line in text.splitlines():
    if DATE_RE.search(line):
        n_dated += 1
        m = LINE_RE.match(line)
        assert m, f"Could not parse line: {line!r}"
        rows.append(m.groupdict())
assert n_dated == N_ROWS and len(rows) == N_ROWS, (n_dated, len(rows))

df = pd.DataFrame(rows)
df["municipality"] = df["municipality"].str.strip()
for c in df.columns:
    if c not in ("municipality", "date"):
        df[c] = df[c].map(to_num)
for c in ["valuation", "valuation_incl_util", "total_commitment"]:
    df[c] = df[c].astype(np.int64)
assert df["municipality"].is_unique

# %%
# Checks: components add up to the total rate, and the commitment equals the
# rates times the valuations.
comp = df[["municipal_rate", "county_rate", "state_ed_rate",
           "local_ed_rate"]].sum(axis=1)
assert np.allclose(comp, df["total_rate"], atol=0.02), (
    df.loc[(comp - df["total_rate"]).abs() > 0.02]
)
implied = (
    (df["municipal_rate"] + df["county_rate"] + df["local_ed_rate"])
    * df["valuation_incl_util"] + df["state_ed_rate"] * df["valuation"]
) / 1_000
big = df["total_commitment"] > 1e6
rel = (implied[big] / df.loc[big, "total_commitment"] - 1).abs()
ratio = implied[big] / df.loc[big, "total_commitment"]
assert ratio.between(0.85, 1.03).all(), df.loc[big][~ratio.between(0.85, 1.03)]
assert rel.median() < 0.01
print(f"Parsed {len(df)} rows; max |implied/commitment - 1| for commitments "
      f"> $1M: {rel.max():.4%}")
print(df.head())
print(df.tail())
print(df.describe())

# %%
df.to_csv(OUT_FILE, index=False)
print(f"Wrote {OUT_FILE}")

# %%
# Part 2: the 2025 equalization survey.
# Source: DRA, Municipal and Property Division, Property Bureau, "2025
# Equalization Reports" page,
# https://www.revenue.nh.gov/about-dra/municipal-and-property-division/property-bureau/equalization/2025-equalization-reports,
# "Equalization Survey Including Utilities" (PDF, 41 pages),
# https://www.revenue.nh.gov/sites/g/files/ehbemt736/files/documents/2025-equalization-survey-including-utilities.pdf,
# downloaded by hand by the user on Dec. 2, 2026 (the site returns HTTP 403
# to scripted downloads) and saved unmodified as
# data/NH/2025-equalization-survey-including-utilities.pdf.
#
# The PDF has (1) an alphabetical table of all 259 municipalities and
# unincorporated places with 12 columns, ending in a "State Totals" row,
# (2) a county summary table (total equalized valuation by county), and
# (3) a section for each county, headed "<NAME> COUNTY", that repeats its
# places in two or three tables whose layouts differ from county to county.
# We take every column from the alphabetical table, assign each place to the
# county whose section lists it (Belknap, which has no section, gets the
# places no section lists), and assert that (a) the place rows sum to
# the State Totals row, (b) every place is listed in exactly one county, and
# (c) the places' total equalized valuation sums to the county summary table
# for every county.
# Writes data/NH/2025-equalization-survey-including-utilities.csv.
EQ_PDF = os.path.join(data_dir,
                      "2025-equalization-survey-including-utilities.pdf")
EQ_OUT = os.path.join(data_dir,
                      "2025-equalization-survey-including-utilities.csv")
EQ_COLS = [
    "municipality", "mod_local_assess_val", "dra_inventory_adj",
    "eq_assess_val", "eq_pilot", "eq_railroad_tax", "tot_eq_val",
    "local_tax_rate", "eq_ratio_pct", "full_val_tax_rate_mills",
    "pct_county_tax", "pct_state_tax",
]
N_PLACES = 259
eq_text = subprocess.run(
    ["pdftotext", "-layout", EQ_PDF, "-"], check=True, capture_output=True,
    text=True,
).stdout.splitlines()

VAL = r"\(?[\d,]+\)?"
DEC = r"[\d.]+"
ALPHA_RE = re.compile(
    rf"^(?P<municipality>[A-Z][A-Za-z.'&\- ]*?)\s+" +
    r"\s+".join(rf"(?P<{c}>{VAL})" for c in EQ_COLS[1:7]) +
    rf"\s+(?P<local_tax_rate>{DEC})\s+(?P<eq_ratio_pct>{DEC})\s+"
    rf"(?P<full_val_tax_rate_mills>{DEC})\s+(?P<pct_county_tax>{DEC})%\s+"
    rf"(?P<pct_state_tax>{DEC})%\s*$"
)
HEAD_RE = re.compile(r"^\s+([A-Z]+) COUNTY\s*$")

state_i = next(i for i, ln in enumerate(eq_text) if "State Totals" in ln)
alpha_rows = [m.groupdict() for ln in eq_text[:state_i]
              if (m := ALPHA_RE.match(ln))]
eq = pd.DataFrame(alpha_rows)
for c in EQ_COLS[1:]:
    eq[c] = eq[c].map(to_num)
assert len(eq) == N_PLACES and eq["municipality"].is_unique, len(eq)
st_tot = [to_num(x) for x in re.findall(VAL, eq_text[state_i].split(
    "State Totals")[1])[:6]]
for c, v in zip(EQ_COLS[1:7], st_tot):
    assert eq[c].sum() == v, (c, eq[c].sum(), v)

COUNTIES = ["Belknap", "Carroll", "Cheshire", "Coos", "Grafton",
            "Hillsborough", "Merrimack", "Rockingham", "Strafford",
            "Sullivan"]
# County summary table: the second table of county rows after State Totals,
# "<County>  <total equalized valuation>  100.0000%  <share of state>%".
SUMM_RE = re.compile(rf"^({'|'.join(COUNTIES)})\s+(?P<tot_eq_val>{VAL})\s+"
                     rf"100\.0+%\s+{DEC}%\s*$")
summ = {}
for ln in eq_text[state_i + 1:]:
    if (m := SUMM_RE.match(ln)):
        summ[m.group(1)] = to_num(m.group("tot_eq_val"))
assert sorted(summ) == COUNTIES, summ
names = sorted(eq["municipality"], key=len, reverse=True)
PLACE_RE = re.compile(r"^\s*(" + "|".join(re.escape(n) for n in names) +
                      r")\s{2,}")
member, county = set(), None
for ln in eq_text[state_i + 1:]:
    if (h := HEAD_RE.match(ln)):
        county = h.group(1).title()
    elif county and (m := PLACE_RE.match(ln)):
        member.add((m.group(1), county))
cn = pd.DataFrame(sorted(member), columns=["municipality", "county_name"])
# The 2025 PDF has no Belknap County section (it goes from the county summary
# straight to Carroll County). The places not listed in any county section
# must be exactly Belknap's 11 towns and cities (NH Secretary of State,
# Manual for the General Court), and their equalized valuation must equal
# Belknap's line in the county summary table (asserted below).
BELKNAP = ["Alton", "Barnstead", "Belmont", "Center Harbor", "Gilford",
           "Gilmanton", "Laconia", "Meredith", "New Hampton", "Sanbornton",
           "Tilton"]
unlisted = sorted(set(eq["municipality"]) - set(cn["municipality"]))
assert unlisted == BELKNAP, unlisted
cn = pd.concat([cn, pd.DataFrame({"municipality": unlisted,
                                  "county_name": "Belknap"})],
               ignore_index=True)
assert cn["municipality"].is_unique and len(cn) == N_PLACES, (
    cn[cn["municipality"].duplicated(keep=False)], len(cn))
eq = eq.merge(cn, on="municipality", how="inner", validate="1:1")
assert len(eq) == N_PLACES
for k, v in eq.groupby("county_name")["tot_eq_val"].sum().items():
    assert v == summ[k], (k, v, summ[k])
eq = eq[["county_name"] + EQ_COLS]
print(f"Parsed {len(eq)} places in {eq['county_name'].nunique()} counties; "
      f"state total equalized valuation {eq['tot_eq_val'].sum():,.0f}")
print(eq.groupby("county_name")["municipality"].size())
eq.to_csv(EQ_OUT, index=False)
print(f"Wrote {EQ_OUT}")
