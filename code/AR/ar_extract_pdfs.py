"""
Extract the county average millage table that code/AR/ar_analyses.py uses
from the Arkansas millage report saved unmodified in data/AR/, and write it
as a CSV file in data/AR/.

You only need to run this if you want to reproduce the extracted CSV file.
It requires the `pdftotext` command line tool (Poppler), which is not a Python
package; it is not needed to run ar_analyses.py.

    uv run python code/AR/ar_extract_pdfs.py

Source: Arkansas Department of Finance and Administration (DFA), Assessment
Coordination Division (AACD), "State of Arkansas 2025 Millage Report (2026
Collections)," 2025-millage-2026-collections1.pdf (169 pages, cover says
"Published March 2026"; this revised file was created Oct. 21, 2026),
https://www.dfa.arkansas.gov/wp-content/uploads/2025-millage-2026-collections1.pdf,
accessed Dec. 1, 2026.

Table extracted: Section I, "Average Millage by County" (pages 2-3): for each
of the 75 counties, the average school district millage, average city total,
average county total, and average overall total (school + city + county)
-> 2025-millage-2026-collections1_avg_millage_by_cnty.csv

Checks (asserted below):
- exactly 75 counties, no duplicates;
- each column's mean equals the printed "State Averages" row ("Average of per
  County average") within rounding (0.006 mills);
- every county's four averages equal the "County Avgs:" line at the end of
  that county's "Total Millage Rates" table in Section II;
- each county's average overall total equals the simple average of the
  "Overall Total" column of the rows of that Section II table (within 0.006
  mills), so it is an equal-weighted average over every school district x
  city (or rural area) combination in the county.
"""
import os
import re
import subprocess
from pathlib import Path
import numpy as np
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "AR")
PDF = os.path.join(data_dir, "2025-millage-2026-collections1.pdf")
OUT = os.path.join(
    data_dir, "2025-millage-2026-collections1_avg_millage_by_cnty.csv"
)
N_COUNTIES = 75
COLS = ["avg_school_mills", "avg_city_mills", "avg_cnty_mills",
        "avg_overall_mills"]

txt = subprocess.run(["pdftotext", "-layout", PDF, "-"], check=True,
                     capture_output=True, text=True).stdout

# %%
# Section I: "Average Millage by County" table, which ends at the printed
# "State Averages" row.
sec1, rest = txt.split("State Averages", 1)
sec1 = sec1.split("AVERAGE MILLAGE BY COUNTY", 1)[1]
num = r"(\d+\.\d\d)"
row_re = re.compile(
    r"^\s*([A-Z][A-Za-z .]+?)\s{2,}" + r"\s+".join([num] * 4) + r"\s*$",
    re.M,
)
avg_df = pd.DataFrame(row_re.findall(sec1), columns=["county_name"] + COLS)
for c in COLS:
    avg_df[c] = avg_df[c].astype(np.float64)
assert len(avg_df) == N_COUNTIES, len(avg_df)
assert avg_df["county_name"].is_unique

state_avg = [float(x) for x in re.match(r"\s+" + r"\s+".join([num] * 4),
                                        rest).groups()]
assert state_avg == [38.50, 4.16, 7.91, 48.77], state_avg
for c, v in zip(COLS, state_avg):
    assert abs(avg_df[c].mean() - v) < 0.006, (c, avg_df[c].mean(), v)

# %%
# Section II: each county's "TOTAL MILLAGE RATES" table ends with a
# "<County> County Avgs:" line. Check it against Section I, and check that
# the overall average is the simple mean of the table's "Overall Total"
# column (the last number on each row).
sec2 = rest.split("\n", 1)[1]
blocks = re.split(r"\n\s*([A-Z][A-Za-z .]+?) County(?: \(Continued\))?\n"
                  r"TOTAL MILLAGE RATES\n", sec2)
assert len(blocks) == 2 * N_COUNTIES + 1, len(blocks)
for name, body in zip(blocks[1::2], blocks[2::2]):
    tbl, avgs = body.split("County Avgs:", 1)
    # Boone's line prints unrounded values (37.255 ... 45.115), so compare
    # within rounding.
    gnum = r"(\d+(?:\.\d+)?)"
    avgs = [float(x) for x in re.match(r"\s+" + r"\s+".join([gnum] * 4),
                                       avgs).groups()]
    row = avg_df.loc[avg_df["county_name"] == name, COLS]
    assert len(row) == 1, name
    assert np.allclose(row.to_numpy()[0], avgs, rtol=0, atol=0.0051), (
        name, avgs)
    # Rows of the table: lines ending in a number, after the column header
    # line ("School District ... Total"). Drop page footers ("<page>  ...
    # disclaimer on pages 1 and 169").
    tbl = tbl.split("Total\n", 2)[-1]
    overall = []
    for ln in tbl.split("\n"):
        if "disclaimer" in ln or not ln.strip():
            continue
        m = re.search(r"(\d+(?:\.\d+)?)\s*$", ln)
        if m:
            overall.append(float(m.group(1)))
    assert abs(np.mean(overall) - avgs[3]) < 0.006, (name, np.mean(overall),
                                                     avgs[3])

# %%
avg_df = avg_df.sort_values("county_name").reset_index(drop=True)
avg_df.to_csv(OUT, index=False)
print(avg_df.describe())
print(f"Wrote {OUT}")
