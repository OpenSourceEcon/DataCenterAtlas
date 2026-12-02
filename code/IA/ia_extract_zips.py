"""
Extract script for Iowa (IA) in DataCenterAtlas.org

Iowa Department of Management (DOM), Local Budget and Finance, publishes the
two tax-district tables we use on the Iowa Data Hub (data.iowa.gov). Each
"rows.csv" download is a zip archive holding one CSV with every year since
FY 2002 / valuation year 2013:

- "Tax District Property Valuation Data" (dataset 909),
  https://data.iowa.gov/catalog/dataset/909, downloaded from
  https://idh-be.iowa.gov/api/v1/datasets/909/rows.csv on Dec. 2, 2026
  (dataset last updated Sept. 15, 2026), saved unmodified as
  data/IA/tax_district_property_valuation_data_909_rows.zip (51.3 MB).
- "Consolidated Property Tax Rates in Iowa by Tax District And Fiscal Year"
  (dataset 934), https://data.iowa.gov/catalog/dataset/934, downloaded from
  https://idh-be.iowa.gov/api/v1/datasets/934/rows.csv on Dec. 2, 2026
  (dataset last updated Aug. 10, 2026), saved unmodified as
  data/IA/consolidated_property_tax_rates_in_iowa_by_tax_district_and_fiscal_year_934_rows.zip
  (60.4 MB).

Both zips are over GitHub's 50 MB warning size and are already covered by
the repository's "*.zip" .gitignore rule, so they are kept locally only. This
script saves the rows the analysis uses as CSVs in data/IA/, with every
column and every value exactly as in the source (read and written as text):

- valuation year 2025 rows of dataset 909 (January 1, 2025 valuations, the
  base for FY 2026-27 levies):
  data/IA/tax_district_property_valuation_data_909_rows_val_year_2025.csv
- fiscal year 2027 rows of dataset 934 (FY July 1, 2026 - June 30, 2027):
  data/IA/consolidated_property_tax_rates_in_iowa_by_tax_district_and_fiscal_year_934_rows_fy_2027.csv

Run from the repo root:
    uv run python code/IA/ia_extract_zips.py
"""
# %%
import os
import zipfile
from pathlib import Path
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "IA")

VAL_YEAR = "2025"
FISCAL_YEAR = "2027"
VAL_ZIP = "tax_district_property_valuation_data_909_rows.zip"
VAL_CSV = "tax_district_property_valuation_data_909_rows.csv"
RATE_ZIP = (
    "consolidated_property_tax_rates_in_iowa_by_tax_district_and_fiscal_year"
    "_934_rows.zip"
)
RATE_CSV = RATE_ZIP.replace(".zip", ".csv")


def read_zip_csv(zip_name, csv_name):
    """Read the one CSV inside a Data Hub zip, every column as text."""
    with zipfile.ZipFile(os.path.join(data_dir, zip_name)) as zf:
        assert zf.namelist() == [csv_name], zf.namelist()
        with zf.open(csv_name) as f:
            return pd.read_csv(f, dtype=str, keep_default_na=False)


# %%
# Dataset 909: tax district valuations by class. Keep valuation year 2025.
val_all = read_zip_csv(VAL_ZIP, VAL_CSV)
print("Dataset 909 rows by val_year:")
print(val_all["val_year"].value_counts().sort_index())
val = val_all[val_all["val_year"] == VAL_YEAR]
assert len(val) == 16_130, len(val)
assert val["county_fips_code"].nunique() == 99
assert val["dist_num"].is_unique

# Dataset 934: consolidated rates by tax district. Keep fiscal year 2027.
rate_all = read_zip_csv(RATE_ZIP, RATE_CSV)
print("Dataset 934 rows by fiscal_year (last 5):")
print(rate_all["fiscal_year"].value_counts().sort_index().tail(5))
rate = rate_all[rate_all["fiscal_year"] == FISCAL_YEAR]
assert len(rate) == 16_130, len(rate)
assert rate["tax_district_code"].is_unique

# Both tables cover the same 16,130 tax districts (934 drops the leading
# zero of the six-digit district number).
assert set(val["dist_num"].str.lstrip("0")) == set(
    rate["tax_district_code"].str.lstrip("0")
)

# %%
val.to_csv(
    os.path.join(data_dir, VAL_CSV.replace(".csv", f"_val_year_{VAL_YEAR}.csv")),
    index=False,
)
rate.to_csv(
    os.path.join(data_dir, RATE_CSV.replace(".csv", f"_fy_{FISCAL_YEAR}.csv")),
    index=False,
)
print("Wrote the valuation year 2025 and FY 2027 extracts to data/IA/")
