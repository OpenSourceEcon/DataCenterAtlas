"""
Code for replicating analyses for California (CA) in DataCenterAtlas.org

Calculates average effective property tax rates by county for 2025 (the
2024-25 assessment year) from California State Board of Equalization,
"Property Tax Allocations (Table 14, 15)" (PropTaxGenPropTaxLevies.csv),
https://www.boe.ca.gov/dataportal/dataset.htm?url=PropTaxGenPropTaxLevies.
Method: Tier A, the published "Average Tax Rate (%)" (all levies / net
taxable assessed value), combined with the 20/80 data center rule (case 1:
business personal property is taxed at the same rate as real property). See
data/CA/README.md.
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
data_dir = os.path.join(proj_dir, "data", "CA")
images_dir = os.path.join(proj_dir, "images", "CA")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2025
STATE_FIPS = 6
N_COUNTIES = 58  # California has 58 counties
OUT_FILE = f"cnty_prop_tax_rates_ca_{DATA_YEAR}.csv"

# %%
# Import csv file as Pandas DataFrame. Only the first 58 rows are used
# because the rows after that are for previous assessment years.
county_df = pd.read_csv(
    os.path.join(data_dir, "PropTaxGenPropTaxLevies.csv"),
    header=0, names=[
        "county_name", "net_txbl_assessed_val", "tot_prop_tax_alloc_levies",
        "avg_tax_rate_pct"
    ],
    usecols=[2, 3, 8, 9], nrows=N_COUNTIES,
    dtype={
        "county_name": str, "net_txbl_assessed_val": np.float64,
        "tot_prop_tax_alloc_levies": np.float64,
        "avg_tax_rate_pct": np.float64
    }
)
county_df["county_name"] = county_df["county_name"].str.strip()

print("DETAILS FOR county_df")
print(county_df.dtypes)
print(county_df.keys())
print(county_df.head(10))
print(county_df.tail(10))
print(county_df.describe())

# %%
# 20/80 data center rule (code/all/cnty_tools.py). The published Average Tax
# Rate is the tax per dollar of net taxable assessed value. New construction
# and business personal property are assessed at full market value, so the
# assessment ratio is 1 for both classes. Personal property on the unsecured
# roll is taxed at the rate fixed for the secured roll in the prior year
# (Cal. Const. art. XIII, § 12), so the same rate applies to both classes
# (case 1).
county_df["avg_tax_rate"] = county_df["avg_tax_rate_pct"] / 100
county_df = add_20_80_rates(
    county_df,
    assess_ratio_real=1.0, tax_rate_real="avg_tax_rate",
    assess_ratio_pers=1.0, tax_rate_pers="avg_tax_rate",
)

# %%
# Attach Census county populations (pop_county), put the columns in the
# standard order, and append the population-weighted "Statewide" row.
county_df = add_pop_and_statewide(county_df, STATE_FIPS, DATA_YEAR)
county_df = order_columns(
    county_df, inputs=["net_txbl_assessed_val", "tot_prop_tax_alloc_levies",
                       "avg_tax_rate_pct"]
)

# %%
# Validation checks
validate_cnty_df(county_df, N_COUNTIES)

# Save this DataFrame as a csv file cnty_prop_tax_rates_ca_2025.csv in the
# data/CA directory
county_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/CA/{OUT_FILE}")

# %%
# Create dynamic data viz of California county average effective property tax
# rates. (Commented out: data/CA/CA_Counties.geojson is not in the repo.)

# import geopandas as gpd
# import matplotlib.pyplot as plt
# cnty_only = county_df.iloc[:-1]  # drop the Statewide row
# rate_by_fips = dict(
#     zip(cnty_only["county_fips"], cnty_only["avg_eff_prop_tax_pct"])
# )
# counties = gpd.read_file(os.path.join(data_dir, "CA_Counties.geojson"))
# counties["rate_pct"] = counties["FIPS"].map(rate_by_fips)

# ax = counties.plot(
#     column="rate_pct",
#     cmap="YlOrRd",
#     edgecolor="white",
#     linewidth=0.3,
#     legend=True,
#     legend_kwds={"label": "Effective property tax rate (%)", "shrink": 0.6},
#     figsize=(12, 11),
# )
# ax.set_axis_off()
# ax.set_title("California county property tax rates, 2025")
# plt.savefig(
#     os.path.join(images_dir, "ca_county_rates.png"),
#     dpi=150, bbox_inches="tight"
# )

# %%
