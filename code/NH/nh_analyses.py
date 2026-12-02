"""
Code for replicating analyses for New Hampshire (NH) in DataCenterAtlas.org

Calculates average effective property tax rates by county for 2025 from the
NH Department of Revenue Administration (DRA), Municipal and Property
Division, "2025 Equalization Survey Including Utilities" (PDF),
https://www.revenue.nh.gov/sites/g/files/ehbemt736/files/documents/2025-equalization-survey-including-utilities.pdf,
from the DRA's "2025 Equalization Reports" page (downloaded by hand Dec. 2,
2026, because the DRA site returns HTTP 403 to scripted downloads), and
"2025 Municipal Tax Rates" (PDF), from an Internet Archive capture. Both
PDFs are extracted to CSVs by code/NH/nh_extract_pdfs.py. See
data/NH/README.md.

Method: Tier A. The DRA "Full Value Tax Rate" of each municipality is its
gross property taxes (municipal, county, state education, and local
education) divided by its total equalized valuation including utilities and
railroad, i.e., tax per $1,000 of market value. The county rate is the mean
of its municipalities' full value tax rates weighted by total equalized
valuation (= county gross taxes / county equalized valuation). New Hampshire
does not tax business personal property (case 3 of the 20/80 rule), so
    avg_eff_prop_tax_rate = 0.2 * full value tax rate.

Comparison columns (not used in the rate): the 2025 full value rate split
into its municipal, county, state education, and local education parts,
rebuilt from the 2025 tax rates (rates x local valuations / equalized
valuation).
"""
# %%
# Import packages
import os
import sys
import warnings
from pathlib import Path
import numpy as np
import pandas as pd

# %%
# Set up some directory paths
proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "NH")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2025
STATE_FIPS = 33
N_COUNTIES = 10  # New Hampshire has 10 counties
N_PLACES = 259  # 234 towns and cities + 25 unincorporated places in the survey
OUT_FILE = f"cnty_prop_tax_rates_nh_{DATA_YEAR}.csv"
EQ_FILE = os.path.join(data_dir,
                       "2025-equalization-survey-including-utilities.csv")
RATES25_FILE = os.path.join(data_dir, "2025-municipal-tax-rates.csv")
COUNTIES = ["Belknap", "Carroll", "Cheshire", "Coos", "Grafton",
            "Hillsborough", "Merrimack", "Rockingham", "Strafford",
            "Sullivan"]
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# %%
# Read the equalization survey extract: one row per municipality or
# unincorporated place with its county. nh_extract_pdfs.py has already
# asserted the rows against the printed State Totals and county totals.
eq_df = pd.read_csv(EQ_FILE, dtype={"county_name": str, "municipality": str})
assert len(eq_df) == N_PLACES and eq_df["municipality"].is_unique
assert sorted(eq_df["county_name"].unique()) == COUNTIES
# The State Totals row of the survey PDF (total equalized valuation).
assert eq_df["tot_eq_val"].sum() == 388_950_786_547

print("DETAILS FOR eq_df")
print(eq_df.dtypes)
print(eq_df.head(10))
print(eq_df.tail(10))
print(eq_df.describe())

# %%
# Read the 2025 municipal tax rates (rates per $1,000 of local assessed
# value), extracted from the PDF: the 259 places plus Penacook (the Merrimack
# Valley school set-off district inside Concord, with zero valuation;
# Concord's survey row covers it).
def clean_place(s):
    """Drop the '(U)' unincorporated-place tag and trailing notes."""
    return (s.str.replace(r"\s*\(U\)", "", regex=True)
            .str.replace(r"\s*\(\*Revised\)", "", regex=True).str.strip())


# Name differences between the tax rate table and the equalization survey,
# which drops apostrophes and abbreviates two names. One fix per name.
PLACE_FIXES = {
    "Atkinson & Gilmanton Academy Grant": "Atkinson & Gilmanton",
    "Bean's Grant": "Beans Grant",
    "Bean's Purchase": "Beans Purchase",
    "Chandler's Purchase": "Chandlers Purchase",
    "Crawford's Purchase": "Crawfords Purchase",
    "Cutt's Grant": "Cutts Grant",
    "Dix's Grant": "Dix Grant",
    "Erving's Grant": "Ervings Grant",
    "Green's Grant": "Greens Grant",
    "Hadley's Purchase": "Hadleys Purchase",
    "Hale's Location": "Hales Location",
    "Hart's Location": "Harts Location",
    "Low & Burbank's Grant": "Low & Burbanks Grant",
    "Martin's Location": "Martins Location",
    "Pinkham's Grant": "Pinkhams Grant",
    "Sargent's Purchase": "Sargents Purchase",
    "Thompson & Meserve's Purchase": "Thom. & Mes. Purchase",
    "Wentworth's Location": "Wentworth Location",
}
r25 = pd.read_csv(RATES25_FILE, dtype={"municipality": str, "date": str})
r25["municipality"] = clean_place(r25["municipality"]).replace(PLACE_FIXES)
r25 = r25[r25["municipality"] != "Penacook"].copy()


def levies(df):
    """Tax levies by component from rates per $1,000 of assessed value. The
    state education tax is levied on valuation without utilities; the other
    taxes on valuation including utilities."""
    out = pd.DataFrame({"municipality": df["municipality"]})
    for c in ["municipal", "county", "local_ed"]:
        out[f"{c}_levy"] = df[f"{c}_rate"] * df["valuation_incl_util"] / 1e3
    out["state_ed_levy"] = df["state_ed_rate"] * df["valuation"] / 1e3
    out["tot_levy"] = out[["municipal_levy", "county_levy", "state_ed_levy",
                           "local_ed_levy"]].sum(axis=1)
    return out


lev25 = levies(r25)

place_df = eq_df.merge(r25[["municipality", "total_rate"]], on="municipality",
                       how="left", validate="1:1")
place_df = place_df.merge(lev25, on="municipality", how="left",
                          validate="1:1")
assert not place_df.isna().any().any(), place_df[place_df.isna().any(axis=1)]
# The survey's "2025 Local Tax Rate" is the total tax rate in the tax rate
# table, which includes the state education tax.
same = np.isclose(place_df["local_tax_rate"], place_df["total_rate"])
print("Places whose survey local rate differs from the tax rate table:")
print(place_df.loc[~same, ["municipality", "local_tax_rate", "total_rate"]])
assert same.all()

# %%
# Places with a zero full value tax rate: six unincorporated places in Coos,
# five with no taxable property and Kilkenny ($33,204 of equalized value).
# (Unlike the 2024 survey, the 2025 survey gives full value rates for the
# other unincorporated places, which the county taxes directly.) We leave the
# six out of both the numerator and the denominator; they hold under
# 0.0001% of the state's equalized value.
assert (~(place_df["full_val_tax_rate_mills"] > 0)).sum() == 6
place_df["taxed"] = place_df["full_val_tax_rate_mills"] > 0
untaxed = place_df.loc[~place_df["taxed"]]
print(f"Places with a zero full value tax rate: {len(untaxed)}")
print(untaxed[["municipality", "county_name", "tot_eq_val"]].to_string())
print("Share of state equalized value: "
      f"{untaxed['tot_eq_val'].sum() / place_df['tot_eq_val'].sum():.4%}")

tx = place_df[place_df["taxed"]].copy()
tx["fvtr_x_eqval"] = tx["full_val_tax_rate_mills"] * tx["tot_eq_val"]
sum_cols = ["tot_eq_val", "fvtr_x_eqval", "municipal_levy", "county_levy",
            "state_ed_levy", "local_ed_levy", "tot_levy"]
cnty_df = tx.groupby("county_name", as_index=False)[sum_cols].sum()
cnty_df = cnty_df.merge(
    place_df.groupby("county_name", as_index=False).agg(
        n_places=("municipality", "size"), n_places_taxed=("taxed", "sum")
    ), on="county_name", how="inner", validate="1:1",
)
assert len(cnty_df) == N_COUNTIES

# Main rate: equalized-value-weighted mean of the DRA full value tax rates.
cnty_df["full_val_tax_rate_mills"] = (
    cnty_df["fvtr_x_eqval"] / cnty_df["tot_eq_val"]
)
cnty_df["full_val_tax_rate"] = cnty_df["full_val_tax_rate_mills"] / 1_000
# Comparison: the same rate rebuilt from the 2025 tax rate table, split by
# component (mills per $1 of equalized value).
for c in ["municipal", "county", "state_ed", "local_ed"]:
    cnty_df[f"{c}_fv_mills"] = (
        cnty_df[f"{c}_levy"] / cnty_df["tot_eq_val"] * 1e3
    )
cnty_df["levy_fv_mills"] = cnty_df["tot_levy"] / cnty_df["tot_eq_val"] * 1e3
# The rebuilt rate must be close to the DRA's published full value rate.
gap = cnty_df["levy_fv_mills"] / cnty_df["full_val_tax_rate_mills"] - 1
print("Rebuilt 2025 levy rate / DRA full value rate - 1, by county:")
print(pd.concat([cnty_df["county_name"], gap], axis=1).to_string())
assert (gap.abs() < 0.03).all()

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.head(10))
print(cnty_df.describe())

# %%
# 20/80 rule, case 3: New Hampshire taxes real estate only (RSA 72:6);
# business personal property such as servers is not taxed, so
# assess_ratio_pers = 0. The full value tax rate is already per dollar of
# market (equalized) value, so assess_ratio_real = 1.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=1.0, tax_rate_real="full_val_tax_rate",
    assess_ratio_pers=0.0, tax_rate_pers="full_val_tax_rate",
)

# %%
# Attach Census county populations (pop_county), put the columns in the
# standard order, and append the population-weighted "Statewide" row.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
# As in every state file, the Statewide row holds population-weighted means,
# so its n_places, n_places_taxed, and tot_eq_val are not state totals (the
# state has 259 places, 242 taxed, and $367.5 billion of equalized value).
cnty_df = order_columns(
    cnty_df,
    inputs=["n_places", "n_places_taxed", "tot_eq_val",
            "full_val_tax_rate_mills", "full_val_tax_rate",
            "municipal_fv_mills", "county_fv_mills", "state_ed_fv_mills",
            "local_ed_fv_mills", "levy_fv_mills"],
)

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
print(
    "Median county data center rate: "
    f"{cnty_df['avg_eff_prop_tax_rate'].iloc[:-1].median():.4%}"
)
print("State equalized-value-weighted full value tax rate (mills): "
      f"{tx['fvtr_x_eqval'].sum() / tx['tot_eq_val'].sum():.3f}")
print(cnty_df[["county_name", "full_val_tax_rate_mills", "levy_fv_mills",
               "avg_eff_prop_tax_pct"]]
      .to_string())

# %%
# Save this DataFrame as a csv file in the data/NH directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/NH/{OUT_FILE}")

# %%
