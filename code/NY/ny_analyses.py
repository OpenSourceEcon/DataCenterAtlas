"""
Code for replicating analyses for New York (NY) in DataCenterAtlas.org

Calculates average effective property tax rates by county for 2025 from all
local levies: county, city, town (including town special and fire protection
districts), fire districts, other independent special districts, village, and
school district levies, divided by county taxable full (market) value.

Sources (all saved in data/NY/):
- NY Office of the State Comptroller (OSC), "Real Property Tax Levies, Taxable
  Full Value and Full Value Tax Rates," 2025-local-governments.xlsx
  (calendar year 2025; LG snapshot Nov. 28, 2025), County, City, Town, and
  Village tabs. County taxable full value is the denominator.
  https://www.osc.ny.gov/local-government/data
- NYS Department of Taxation and Finance, "Real Property Tax Rates Levy Data
  By Municipality: Beginning 2004," data.ny.gov dataset iq85-sdzs,
  https://data.ny.gov/d/iq85-sdzs, rows with roll year 2021-2024, downloaded
  Dec. 1, 2026 as
  Real_Property_Tax_Rates_Levy_Data_By_Municipality_roll2021-2024.csv.
  Used for school district levies (by school district segment of each city
  and town, so they can be summed by county), fiscal years ending 2025, and
  for the City of Ithaca's levy, which is missing from the OSC City tab.

New York City: the five borough counties (Bronx, Kings, New York, Queens,
Richmond) all get the City of New York rate from the OSC City tab, whose levy
includes city and school purposes.

20/80 data center rule, case 3: New York does not tax personal property
(RPTL Sec. 300), so eff_rate_pers = 0 and
    avg_eff_prop_tax_rate = 0.2 * full value tax rate on real property.
See data/NY/README.md.
"""
# %%
# Import packages
import os
import sys
from pathlib import Path
import numpy as np
import pandas as pd

# %%
# Set up some directory paths
proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "NY")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2025
STATE_FIPS = 36
N_COUNTIES = 62  # New York has 62 counties, including the 5 NYC boroughs
SCHOOL_FYE = 2025  # school fiscal year 2024-25
OUT_FILE = f"cnty_prop_tax_rates_ny_{DATA_YEAR}.csv"
OSC_FILE = os.path.join(data_dir, "2025-local-governments.xlsx")
DTF_FILE = os.path.join(
    data_dir, "Real_Property_Tax_Rates_Levy_Data_By_Municipality_roll2021-2024.csv"
)
NYC_BOROUGHS = ["Bronx", "Kings", "New York", "Queens", "Richmond"]


def read_osc_tab(sheet, prefix):
    """Read one OSC tab. Rows start after 3 title rows; keep only entity
    rows (company names starting with `prefix`), which drops blank and
    footer rows."""
    df = pd.read_excel(OSC_FILE, sheet_name=sheet, header=3,
                       dtype={"Municipal Code": str})
    df.columns = [str(c).strip() for c in df.columns]
    df = df[df["Company Name"].astype(str).str.startswith(prefix)].copy()
    if "County" in df.columns:
        df["County"] = df["County"].astype(str).str.strip()
    return df.reset_index(drop=True)


# %%
# OSC County tab: county levy (county-wide plus county district levies and
# adjustments) and county taxable full value, the denominator. 57 counties
# outside New York City.
cty = read_osc_tab("County", "County of ")
cty["county_name"] = cty["Company Name"].str.replace(
    "County of ", "", regex=False).str.strip()
assert len(cty) == 57
cnty_df = pd.DataFrame({
    "county_name": cty["county_name"],
    "cnty_levy": cty["Total County Tax Levy"].astype(np.float64),
    "cnty_txbl_full_val": cty["County Taxable Full Value"].astype(np.float64),
})
# The county-only full value tax rate that this file used before Dec. 2026
cnty_df["cnty_only_full_val_tax_rate"] = (
    cnty_df["cnty_levy"] / cnty_df["cnty_txbl_full_val"]
)

# %%
# OSC City tab. The City of Ithaca did not file (Delinquent List), so its
# levy is blank; use its latest municipal levy in the DTF data instead.
city = read_osc_tab("City", "City of ")
dtf = pd.read_csv(DTF_FILE, dtype={"swis_code": str, "school_code": str})
missing_city = city["City Levy"].isna()
print("Cities with no OSC levy:", city.loc[missing_city, "Company Name"]
      .tolist())
# SWIS (municipality) codes of cities missing from the OSC City tab. The DTF
# file's fiscal year 2025 levy for the City of Ithaca is also blank, so this
# uses its latest available year (fiscal year ending 2024).
MISSING_CITY_SWIS = {"City of Ithaca": "500700"}
assert set(city.loc[missing_city, "Company Name"]) == set(MISSING_CITY_SWIS)
for i in city.index[missing_city]:
    name = city.at[i, "Company Name"]
    rows = dtf[(dtf["swis_code"] == MISSING_CITY_SWIS[name]) &
               dtf["municipality_tax_levy"].notna()]
    latest = rows.sort_values("fiscal_year_ending").iloc[-1]
    city.at[i, "City Levy"] = latest["municipality_tax_levy"]
    print(f"  {name}: using DTF municipal levy for fiscal year ending "
          f"{latest['fiscal_year_ending']}: "
          f"{latest['municipality_tax_levy']:,.0f}")
assert city["City Levy"].notna().all()
nyc = city[city["Company Name"] == "City of New York City"]
assert len(nyc) == 1
upstate_city = city[city["Company Name"] != "City of New York City"]
city_levy = upstate_city.groupby("County")["City Levy"].sum()

# %%
# OSC Town tab: town levy, fire protection district levy, dependent district
# levies, and adjustments (together "Total Tax Levy"), plus independent fire
# district levies and other independent special district levies.
town = read_osc_tab("Town", "Town of ")
town_parts = ["Town Levy", "Fire Protection District Levy",
              "Dependent District Levies", "Town Adjustments"]
assert np.allclose(town[town_parts].sum(axis=1), town["Total Tax Levy"])
town_levy = town.groupby("County")["Total Tax Levy"].sum()
fire_levy = town.groupby("County")["Tax Levy for Fire District"].sum()
oth_spec_levy = town.groupby("County")[
    "Other Independent Special Districts"].sum()

# %%
# OSC Village tab. Six villages did not file (Delinquent List); their levies
# are blank and treated as 0 (a small understatement in those counties).
vil = read_osc_tab("Village", "Village of ")
print("Villages with no OSC levy:", vil.loc[vil["Village Levy"].isna(),
                                            "Company Name"].tolist())
village_levy = vil.groupby("County")["Village Levy"].sum()

# %%
# School district levies from the DTF data. Each row is one school district
# segment of one city or town, with that segment's share of the school levy,
# so segment levies sum to county totals. (The county and municipal levy
# columns repeat the whole town's levy on every segment, so we don't use
# them.) Use fiscal year ending 2025; a few segments in towns on a different
# roll-year schedule lack it, so for those use the latest available year.
seg_key = ["swis_code", "school_code"]
seg = dtf.sort_values(["fiscal_year_ending", "roll_year"]).groupby(
    seg_key).tail(1)
seg = seg[seg["county"] != "New York City"]
print("School segments by fiscal year ending used:")
print(seg["fiscal_year_ending"].value_counts().sort_index())
print(seg.loc[seg["fiscal_year_ending"] < SCHOOL_FYE,
              ["county", "municipality", "school_name", "fiscal_year_ending",
               "school_district_tax_levy"]].to_string())
assert (seg["fiscal_year_ending"] == SCHOOL_FYE).mean() > 0.99
school_levy = seg.groupby("county")["school_district_tax_levy"].sum()
# Check: segment full values implied by the school levies and full-value
# rates should sum to about the OSC county taxable full value.
rate = seg["school_district_tax_rate_per_1000_assessed_value"]
seg_fv = (seg["school_district_tax_levy"] / rate * 1_000).where(rate > 0)
fv_ratio = (seg_fv.groupby(seg["county"]).sum() /
            cnty_df.set_index("county_name")["cnty_txbl_full_val"])
print("School segment full value / OSC county full value:")
print(fv_ratio.describe())
assert fv_ratio.between(0.95, 1.06).all()

# %%
# Combine all levies by county (outside New York City)
cnty_df = cnty_df.set_index("county_name")
for col, s in [("city_levy", city_levy), ("town_levy", town_levy),
               ("fire_dist_levy", fire_levy),
               ("oth_spec_dist_levy", oth_spec_levy),
               ("village_levy", village_levy),
               ("school_levy", school_levy)]:
    assert s.index.isin(cnty_df.index).all(), s.index[~s.index.isin(
        cnty_df.index)]
    cnty_df[col] = s.reindex(cnty_df.index).fillna(0).astype(np.float64)
cnty_df = cnty_df.reset_index()

# New York City's five counties: the City of New York's levy (city and school
# purposes) over its taxable full value, the same for all five boroughs.
nyc_rows = pd.DataFrame({
    "county_name": NYC_BOROUGHS,
    "cnty_levy": 0.0,
    "cnty_txbl_full_val": float(nyc["City Taxable Full Value"].iloc[0]),
    "cnty_only_full_val_tax_rate": np.nan,
    "city_levy": float(nyc["City Levy"].iloc[0]),
    "town_levy": 0.0, "fire_dist_levy": 0.0, "oth_spec_dist_levy": 0.0,
    "village_levy": 0.0, "school_levy": 0.0,
})
cnty_df = pd.concat([cnty_df, nyc_rows], ignore_index=True)

levy_cols = ["cnty_levy", "city_levy", "town_levy", "fire_dist_levy",
             "oth_spec_dist_levy", "village_levy", "school_levy"]
cnty_df["tot_levy"] = cnty_df[levy_cols].sum(axis=1)
cnty_df["full_val_tax_rate"] = cnty_df["tot_levy"] / cnty_df[
    "cnty_txbl_full_val"]
cnty_df["full_val_tax_rate_mills"] = cnty_df["full_val_tax_rate"] * 1_000
# For NYC, the county-only rate isn't defined; keep the all-purpose rate.
cnty_df["cnty_only_full_val_tax_rate"] = cnty_df[
    "cnty_only_full_val_tax_rate"].fillna(cnty_df["full_val_tax_rate"])

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.describe())

# %%
# 20/80 rule, case 3: real property is taxed at the full value tax rate per
# dollar of full (market) value; personal property is not taxed in New York.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=1.0, tax_rate_real="full_val_tax_rate",
    assess_ratio_pers=0.0, tax_rate_pers="full_val_tax_rate",
)

# %%
# Populations, Statewide row, standard column order, validation
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df, inputs=levy_cols + [
    "tot_levy", "cnty_txbl_full_val", "full_val_tax_rate_mills",
    "full_val_tax_rate", "cnty_only_full_val_tax_rate",
])
validate_cnty_df(cnty_df, N_COUNTIES)

# %%
# Save this DataFrame as a csv file in the data/NY directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/NY/{OUT_FILE}")

# %%
