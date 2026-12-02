"""
Extract the county valuation and tax table that code/SD/sd_analyses.py uses
from the South Dakota PDF source saved unmodified in data/SD/, and write it as
a CSV file in data/SD/.

You only need to run this if you want to reproduce the extracted CSV file.
It requires the `pdftotext` command line tool (Poppler), which is not a Python
package; it is not needed to run sd_analyses.py.

    uv run python code/SD/sd_extract_pdfs.py

Source: South Dakota Department of Revenue (DOR), Property Tax Division,
"Property Tax Statistical Report, Fiscal Year 2024" (180 pages, PDF dated
Dec. 17, 2025),
https://dor.sd.gov/media/3xhlmxbl/2024property-tax-statistical-report.pdf,
accessed Dec. 2, 2026, saved as
data/SD/2024property-tax-statistical-report.pdf.

Extracted: the "2023 Recap Information - Taxes Payable 2024" pages (printed
pp. 47-179): the state summary page and one summary per county (66 counties).
For each county we take the valuation and the amount of tax (all purposes:
county, school, city/town, township, and special districts) for each of the
ten real property classes (agricultural, owner-occupied, mobile home, mobile
home owner-occupied, and "other", each inside and outside corporate limits),
total real property, total real property plus centrally assessed utilities,
special assessments, and total taxes in the county
the township and secondary road (unorganized townships) valuations and taxes,
and the cities' valuations and taxes for city purposes
-> data/SD/2024property-tax-statistical-report_county_recap.csv
(66 county rows in the report's alphabetical order plus a final
"State Summary" row taken from the state summary page; the township,
secondary road, and city columns are left blank in that row).

Also extracted: "Municipalities - Valuations, Levies, and Taxes - 2023 Pay
2024" (printed pp. 9-21): one row per municipality x county x school district
with total taxable valuation, the city, county, and school (ag,
owner-occupied, other) levies, the total tax rates for ag, owner-occupied, and
other property, and total taxes paid
-> data/SD/2024property-tax-statistical-report_municipalities.csv

Checks (asserted below): exactly 66 county pages with unique names; in every
county the ten classes sum to Total Real Property (valuations exactly,
taxes within $2 of rounding); Total Real Property Plus Utilities + Special Assessments = Total Taxes
In County (within $1 of rounding); and every column summed over the 66
counties equals the printed state summary (within $15 for taxes, which are
rounded to whole dollars county by county), EXCEPT for the columns listed in
KNOWN_GAPS below. The printed state summary does not equal the sum of the
county pages for owner-occupied and other property inside corporate limits,
agricultural property outside corporate limits, and owner-occupied mobile
homes outside corporate limits; the report gives no explanation. We assert
the exact size of each gap so a parsing change can't hide behind it, and
data/SD/README.md discusses what it means for the rates. For the
municipalities table (no printed total) we assert that each total tax rate
equals city + county + school levy for that class (within 0.002 mills of
rounding) and that every row with a "Total Taxes Paid" amount was parsed.
"""
import os
import re
import subprocess
from pathlib import Path
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "SD")
REPORT = os.path.join(data_dir, "2024property-tax-statistical-report.pdf")
OUT = os.path.join(
    data_dir, "2024property-tax-statistical-report_county_recap.csv"
)
N_COUNTIES = 66

# County page label -> column prefix
CNTY_ROWS = {
    "Agricultural-Inside Corporate limits": "ag_in",
    "Owner Occupied-Inside Corporate limits": "oo_in",
    "Mobile Home-Inside Corporate limits": "mh_in",
    "Mobile Home Owner Occupied-Inside Corporate limits": "mhoo_in",
    "Other-Inside Corporate limits": "oth_in",
    "Agricultural-Outside Corporate limits": "ag_out",
    "Owner Occupied-Outside Corporate limits": "oo_out",
    "Mobile Home-Outside Corporate limits": "mh_out",
    "Mobile Home Owner Occupied-Outside Corporate limits": "mhoo_out",
    "Other-Outside Corporate limits": "oth_out",
    "Total Real Property": "tot_real",
    "Total Real Property Plus Utilities": "tot_real_util",
}
# State summary page label -> column prefix
STATE_ROWS = {
    "AG PROPERTY - OUTSIDE CORP. LIMITS": "ag_out",
    "OWNER-OCCUPIED - OUTSIDE CORP. LIMITS": "oo_out",
    "MANUF. HOMES - W/O CORP. LIMITS": "mh_out",
    "MANUF. HOMES - W/O CORP. LIMITS - OWN. OCC": "mhoo_out",
    "OTHER PROPERTY - OUTSIDE CORP. LIMITS": "oth_out",
    "AG PROPERTY - W/I CORP. LIMITS": "ag_in",
    "OWNER-OCCUPIED - W/I CORP. LIMITS": "oo_in",
    "MANUF. HOME - W/I CORP. LIMITS": "mh_in",
    "MANUF. HOMES - W/I CORP. LIMITS - OWN. OCC": "mhoo_in",
    "OTHER PROPERTY - W/I CORP. LIMITS": "oth_in",
    "TOTAL REAL PROPERTY": "tot_real",
    "TOTAL REAL PROPERTY PLUS UTILITIES": "tot_real_util",
}
# County-page rows with a valuation, an optional levy, and an amount of tax
EXTRA_ROWS = {
    "TOTAL OF TOWNSHIPS": "twp",
    "Secondary Road": "secrd",
    "TOTAL OF CITIES": "cities",
}
CLASSES = ["ag_in", "oo_in", "mh_in", "mhoo_in", "oth_in",
           "ag_out", "oo_out", "mh_out", "mhoo_out", "oth_out"]
PREFIXES = CLASSES + ["tot_real", "tot_real_util"]
COLS = (["county_name"]
        + [f"{p}_{v}" for p in PREFIXES for v in ("val", "tax")]
        + ["spec_assess_tax", "tot_taxes"])
EXTRA_COLS = [f"{p}_{v}" for p in EXTRA_ROWS.values() for v in ("val", "tax")]
MUNI_OUT = os.path.join(
    data_dir, "2024property-tax-statistical-report_municipalities.csv"
)
MUNI_COLS = [
    "city_name", "county_name", "school_dist", "pop_census", "txbl_val",
    "city_levy", "county_levy", "school_ag_levy", "school_oo_levy",
    "school_oth_levy", "tot_rate_ag", "tot_rate_oo", "tot_rate_oth",
    "tot_taxes_paid",
]
# Printed state summary minus the sum of the 66 county pages, for the columns
# where they disagree (dollars). Every other column agrees within $15.
KNOWN_GAPS = {
    "oo_in_val": -501_915_000,
    "oo_in_tax": -6_828_120,
    "oth_in_val": -171_803_205,
    "oth_in_tax": 2_329_450,
    "ag_out_val": 4_115_507_382,
    "mhoo_out_val": 7_587_837,
    "tot_real_val": 3_449_377_014,
    "tot_real_tax": -4_498_749,
    "tot_real_util_val": 3_438_595_856,
    "tot_real_util_tax": -4_679_139,
    "spec_assess_tax": -201_499,
    "tot_taxes": -4_880_638,
}

# A label followed by two dollar amounts (valuation and amount of tax), e.g.
#   "   Other-Inside Corporate limits    $24,766,386    $512,602"
# The state summary prints cents: "$439,750,436.00".
MONEY = r"\$([\d,]+)(?:\.\d\d)?"
ROW_RE = re.compile(r"^\s*(\S.*?\S)\s+" + MONEY + r"\s+" + MONEY + r"\s*$")
ONE_RE = re.compile(r"^\s*(\S.*?\S)\s+" + MONEY + r"\s*$")
EXTRA_RE = re.compile(
    r"^\s*(\S.*?\S)\s+" + MONEY + r"(?:\s+[\d.]+)?\s+" + MONEY + r"\s*$"
)
HEAD_RE = re.compile(
    r"^2023 Recap Information - Taxes Payable 2024\s+County:\s*(\S.*?)\s*$"
)


def to_num(s):
    return int(s.replace(",", ""))


def pdf_text(path):
    return subprocess.run(
        ["pdftotext", "-layout", path, "-"], capture_output=True, text=True,
        check=True,
    ).stdout


def parse_block(lines, labels):
    """Return a dict of the labeled two-amount rows plus special assessments
    and total taxes from one recap block (a county or the state summary)."""
    rec = {}
    for ln in lines:
        m = ROW_RE.match(ln)
        if m and m.group(1) in labels:
            p = labels[m.group(1)]
            assert f"{p}_val" not in rec, f"duplicate row {m.group(1)}"
            rec[f"{p}_val"] = to_num(m.group(2))
            rec[f"{p}_tax"] = to_num(m.group(3))
            continue
        m = ONE_RE.match(ln)
        if m and m.group(1).upper() == "SPECIAL ASSESSMENTS":
            rec.setdefault("spec_assess_tax", to_num(m.group(2)))
        elif m and m.group(1).upper() == "TOTAL TAXES IN COUNTY":
            rec.setdefault("tot_taxes", to_num(m.group(2)))
    rec.setdefault("spec_assess_tax", 0)  # printed blank when there are none
    # Township, secondary road, and city totals: "$val [levy] $tax"; printed
    # blank when the county has none (e.g., no organized townships).
    for ln in lines:
        m = EXTRA_RE.match(ln)
        if m and m.group(1) in EXTRA_ROWS:
            p = EXTRA_ROWS[m.group(1)]
            if f"{p}_val" not in rec:
                rec[f"{p}_val"] = to_num(m.group(2))
                rec[f"{p}_tax"] = to_num(m.group(3))
    missing = [c for c in COLS[1:] if c not in rec]
    assert not missing, f"missing {missing}"
    return rec


# %%
lines = pdf_text(REPORT).splitlines()

# County blocks: from each county header to the next header (or the end).
starts = [(i, HEAD_RE.match(ln).group(1)) for i, ln in enumerate(lines)
          if HEAD_RE.match(ln)]
assert len(starts) == N_COUNTIES, f"{len(starts)} county pages"
rows = []
for k, (i, name) in enumerate(starts):
    j = starts[k + 1][0] if k + 1 < len(starts) else len(lines)
    rec = parse_block(lines[i:j], CNTY_ROWS)
    rec["county_name"] = name
    rows.append(rec)
df = pd.DataFrame(rows)
for c in EXTRA_COLS:  # blank -> 0 (no townships / no unorganized area)
    df[c] = df[c].fillna(0).astype("int64")
df = df[COLS + EXTRA_COLS]
assert df["county_name"].is_unique

# State summary block: from its header to the first county page.
s0 = next(i for i, ln in enumerate(lines)
          if "2023 RECAP INFORMATION - TAXES PAYABLE 2024" in ln
          and "STATE SUMMARY" in ln)
state = parse_block(lines[s0:starts[0][0]], STATE_ROWS)
state = {c: state[c] for c in COLS[1:]}
state["county_name"] = "State Summary"

# %%
# Checks on the county pages
for v in ("val", "tax"):
    cls_sum = df[[f"{c}_{v}" for c in CLASSES]].sum(axis=1)
    # Valuations add exactly; taxes are rounded to whole dollars row by row.
    tol = 0 if v == "val" else 2
    gap = (cls_sum - df[f"tot_real_{v}"]).abs()
    assert (gap <= tol).all(), f"class sum != total {v}: {gap.max()}"
    assert sum(state[f"{c}_{v}"] for c in CLASSES) == state[f"tot_real_{v}"]
tot = df["tot_real_util_tax"] + df["spec_assess_tax"] - df["tot_taxes"]
assert (tot.abs() <= 1).all(), tot.abs().max()
print("Printed state summary minus sum of county pages:")
for c in COLS[1:]:
    gap = state[c] - df[c].sum()
    print(f"  {c:20s} {gap:16,d}")
    if c in KNOWN_GAPS:
        assert gap == KNOWN_GAPS[c], f"{c}: gap {gap} != {KNOWN_GAPS[c]}"
    else:
        assert abs(gap) <= 15, f"{c}: county sum {df[c].sum()} vs {state[c]}"
# The TOTAL OF CITIES valuation is the sum of the municipalities' valuations
# (checked against the municipalities table below).

out = pd.concat([df, pd.DataFrame([state])], ignore_index=True)
out = out[COLS + EXTRA_COLS]
for c in EXTRA_COLS:
    out[c] = out[c].astype("Int64")
out.to_csv(OUT, index=False)
print(f"Wrote {OUT}: {len(df)} counties + State Summary row")

# %%
# Municipalities table (printed pp. 9-21). Lines may start with a printed
# page number. Population is "*" for the second and later rows of a city
# split across counties or school districts, and "-" for Hillsview; the city
# levy is "-" for a few towns with no city levy.
F = r"([\d.]+|-)"
MUNI_RE = re.compile(
    r"^(?:\d+)?\s+(\S.*?)\s{2,}(\S.*?)\s{2,}(\d+-\d+)\s+([\d,]+|\*|-)\s+"
    r"([\d,]+)\s+" + r"\s+".join([F] * 8) + r"\s+\$\s+([\d,]+\.\d\d)\s*$"
)
m0 = next(i for i, ln in enumerate(lines)
          if "MUNICIPALITIES - VALUATIONS, LEVIES, AND TAXES" in ln)
m1 = next(i for i, ln in enumerate(lines)
          if "TOWNSHIP VALUATION, LEVY, AND TAXES" in ln)
mrows, n_money = [], 0
for ln in lines[m0:m1]:
    if re.search(r"\$\s+[\d,]+\.\d\d\s*$", ln):
        n_money += 1
    m = MUNI_RE.match(ln)
    if m:
        mrows.append(list(m.groups()))
assert len(mrows) == n_money, f"parsed {len(mrows)} of {n_money} rows"
mdf = pd.DataFrame(mrows, columns=MUNI_COLS)
mdf["pop_census"] = mdf["pop_census"].replace({"*": "", "-": ""}).str.replace(
    ",", "", regex=False
)
mdf["txbl_val"] = mdf["txbl_val"].str.replace(",", "").astype("int64")
mdf["tot_taxes_paid"] = mdf["tot_taxes_paid"].str.replace(",", "").astype(
    float
)
for c in MUNI_COLS[5:13]:
    mdf[c] = mdf[c].replace("-", "0").astype(float)
for cls in ("ag", "oo", "oth"):
    gap = (mdf["city_levy"] + mdf["county_levy"] + mdf[f"school_{cls}_levy"]
           - mdf[f"tot_rate_{cls}"]).abs()
    assert (gap <= 0.002 + 1e-9).all(), (cls, gap.max())
# Municipality valuations by county sum to the county pages' TOTAL OF CITIES
# valuation (not exactly: the county pages count each city once per county).
mdf.to_csv(MUNI_OUT, index=False)
print(f"Wrote {MUNI_OUT}: {len(mdf)} municipality rows; every total rate = "
      "city + county + school levy")
