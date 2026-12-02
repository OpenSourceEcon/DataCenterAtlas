"""
Extract Exhibit S-2C "Major Tax Rates, Last Ten Fiscal Years" (property tax
rates per $100 of assessed value) from the District of Columbia FY 2025
Annual Comprehensive Financial Report (ACFR), Statistical Section, Revenue
Capacity schedules, saved unmodified as
data/DC/FY 2025 ACFR 021826_ADA Compliant_Revenue Capacity.pdf from
https://cfo.dc.gov/sites/default/files/dc/sites/ocfo/page_content/attachments/FY%202025%20ACFR%20021826_ADA%20Compliant_Revenue%20Capacity.pdf
(Office of the Chief Financial Officer, accessed Dec. 2, 2026), to
data/DC/FY 2025 ACFR 021826_ADA Compliant_Revenue Capacity_S-2C.csv, which
code/DC/dc_analyses.py reads as an official check on the statutory rates.

You only need to run this to reproduce the extracted CSV file. It requires
the `pdftotext` command line tool (Poppler), which is not needed to run
dc_analyses.py.

    uv run python code/DC/dc_extract_pdfs.py

Each row of the property block of Exhibit S-2C is a fiscal year followed by
seven rate fields: residential owner occupied, residential tenant occupied,
residential unimproved, commercial hotels, commercial improved, commercial
unimproved, and personal property. Multi-rate fields are slash-separated
(e.g., "1.65/1.77/1.89/5.00/10.00": the three Class 2 tiers, then the Class 3
vacant and Class 4 blighted rates). They are kept as printed.
"""
import csv
import re
import subprocess
import tempfile
from pathlib import Path

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = proj_dir / "data" / "DC"
PDF = data_dir / "FY 2025 ACFR 021826_ADA Compliant_Revenue Capacity.pdf"
OUT = data_dir / (PDF.stem + "_S-2C.csv")

txt = Path(tempfile.mkdtemp()) / (PDF.stem + ".txt")
subprocess.run(["pdftotext", "-layout", str(PDF), str(txt)], check=True)
lines = txt.read_text().splitlines()

# The property block of S-2C starts after the "Exhibit S-2C" title and ends
# at the "Sales and Use" header of the second block.
start = next(i for i, ln in enumerate(lines) if "Exhibit S-2C" in ln)
end = next(i for i, ln in enumerate(lines) if i > start and
           "Sales and Use" in ln)
row_re = re.compile(r"^\s*(20\d\d)\s+" + r"\s+".join([r"([\d./]+)"] * 7)
                    + r"\s*$")
cols = ["fiscal_year", "res_owner_occupied", "res_tenant_occupied",
        "res_unimproved", "comm_hotels", "comm_improved",
        "comm_unimproved", "personal"]
rows = [m.groups() for ln in lines[start:end] if (m := row_re.match(ln))]
assert len(rows) == 10, f"Expected 10 fiscal years (2016-2025), got {len(rows)}"
assert rows[-1][0] == "2025"
assert rows[-1][5] == "1.65/1.77/1.89/5.00/10.00" and rows[-1][7] == "3.40"

with open(OUT, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(cols)
    w.writerows(rows)
print(f"Wrote {OUT.relative_to(proj_dir)} ({len(rows)} rows)")
