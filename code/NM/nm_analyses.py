"""
Code for replicating analyses for New Mexico (NM) in DataCenterAtlas.org

Calculates average effective property tax rates by county for tax year 2026
from New Mexico Department of Finance and Administration (DFA), Local
Government Division, Budget and Finance Bureau, "Certificates of Property Tax
Rates," Tax Year 2026 (one Excel certificate per county, issued Sept. 2026;
Grant and Guadalupe updated Nov. 2026),
https://www.nmdfa.state.nm.us/local-government/budget-finance-bureau/property-taxes/certificates-of-property-tax-rates/,
accessed Dec. 1, 2026, saved unmodified in data/NM/certificates_TY2026/.

Method: Tier B with the 20/80 rule, case 1.
- Each certificate lists every tax district in the county, separately for
  residential and nonresidential property, with the district's net taxable
  value and its mill rates: the "Grand Total State, County, Municipal,
  Public School, College, Hospital" ("core") rate, the "Total Other" rate of
  other taxing entities (conservancy, flood control, soil and water
  conservation, and watershed districts), and their sum, the "Grand Total."
- tau_i = the net-taxable-value-weighted average of the nonresidential core
  rates across county i's tax districts, / 1000. A data center's land,
  buildings, and business personal property are all nonresidential.
- Other-entity levies are left out of tau_i: they apply only to the part of
  a tax district inside the entity (e.g., the Middle Rio Grande Conservancy
  District covers the river valley, not all of Albuquerque), but the
  certificate shows them for the whole district. Applying them to every
  district implies $316 million of other-entity obligations, versus about
  $102 million in DFA's Property Tax Facts 2025, Table 3. The weighted Grand
  Total is kept as an upper bound (nonres_grand_rate_mills).
- AR = 1/3 for real and personal property alike: taxable value is 33 1/3% of
  value (NMSA 1978, 7-37-3), and business personal property is valued at
  depreciated cost and taxed at the same nonresidential rates. So the 20/80
  weights do not change the rate: avg_eff_prop_tax_rate_i = tau_i / 3.

Comparison columns (not used in the rate):
- nonres_grand_rate_mills: the weighted average of the nonresidential
  Grand Total rates (core plus every other-entity levy listed for the
  district): an upper bound.
- nonres_eqwt_rate_mills: the equal-weighted (Tier D) average of the
  nonresidential core rates across tax districts.
- ptf2025_nonres_wavg_mills: DFA, "Property Tax Facts For Tax Year 2025,"
  Table 6, "Weighted Average Property Tax Rates by County in Mills,"
  Nonresidential column, from Property-Tax-Facts-2025-Data-Tables.xlsx,
  https://www.nmdfa.state.nm.us/wp-content/uploads/2026/08/Property-Tax-Facts-2025-Data-Tables.xlsx,
  accessed Dec. 1, 2026.

Output: data/NM/cnty_prop_tax_rates_nm_2026.csv. See data/NM/README.md.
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
data_dir = os.path.join(proj_dir, "data", "NM")
cert_dir = os.path.join(data_dir, "certificates_TY2026")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    add_20_80_rates, add_pop_and_statewide, order_columns, validate_cnty_df
)

DATA_YEAR = 2026  # tax year 2026 (calendar year, NMSA 1978, 7-35-2)
STATE_FIPS = 35
N_COUNTIES = 33  # New Mexico has 33 counties
ASSESS_RATIO = 1 / 3  # NMSA 1978, 7-37-3: taxable value = 33 1/3% of value
OUT_FILE = f"cnty_prop_tax_rates_nm_{DATA_YEAR}.csv"
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# Tax year 2026 certificate files, as posted by DFA (original filenames).
CERT_FILES = {
    "Bernalillo": "certificate_TY2026_Bernalillo.xlsx",
    "Catron": "certificate_TY2026_Catron.xlsx",
    "Chaves": "certificate_TY2026_Chaves.xlsx",
    "Cibola": "certificate_TY2026_Cibola.xlsx",
    "Colfax": "certificate_TY2026_Colfax.xlsx",
    "Curry": "certificate_TY2026_Curry.xlsx",
    "De Baca": "certificate_TY2026_De-Baca.xlsx",
    "Dona Ana": "certificate_TY2026_Dona-Ana.xlsx",
    "Eddy": "certificate_TY2026_Eddy.xlsx",
    "Grant": "Grant_County_TY2026_Certificate_updated.xlsx",
    "Guadalupe": "Guadalupe_County_TY2026_Certificate_updated.xlsx",
    "Harding": "certificate_TY2026_Harding.xlsx",
    "Hidalgo": "certificate_TY2026_Hidalgo.xlsx",
    "Lea": "certificate_TY2026_Lea.xlsx",
    "Lincoln": "certificate_TY2026_Lincoln.xlsx",
    "Los Alamos": "certificate_TY2026_Los-Alamos.xlsx",
    "Luna": "certificate_TY2026_Luna.xlsx",
    "McKinley": "certificate_TY2026_McKinley.xlsx",
    "Mora": "certificate_TY2026_Mora.xlsx",
    "Otero": "certificate_TY2026_Otero.xlsx",
    "Quay": "certificate_TY2026_Quay.xlsx",
    "Rio Arriba": "certificate_TY2026_Rio-Arriba.xlsx",
    "Roosevelt": "certificate_TY2026_Roosevelt.xlsx",
    "San Juan": "certificate_TY2026_San-Juan.xlsx",
    "San Miguel": "certificate_TY2026_San-Miguel.xlsx",
    "Sandoval": "certificate_TY2026_Sandoval.xlsx",
    "Santa Fe": "certificate_TY2026_Santa-Fe.xlsx",
    "Sierra": "certificate_TY2026_Sierra.xlsx",
    "Socorro": "certificate_TY2026_Socorro.xlsx",
    "Taos": "certificate_TY2026_Taos.xlsx",
    "Torrance": "certificate_TY2026_Torrance.xlsx",
    "Union": "certificate_TY2026_Union.xlsx",
    "Valencia": "certificate_TY2026_Valencia.xlsx",
}
assert len(CERT_FILES) == N_COUNTIES

# Fixed row positions (0-based) in every certificate's single sheet
ROW_COUNTY, ROW_YEAR, ROW_TOT_NTV = 1, 2, 4
ROW_CLASS, ROW_DIST, ROW_NTV = 6, 7, 11
CORE_LABEL = (
    "Grand Total State, County, Municipal, Public School, College, Hospital"
)


def to_num(s):
    """Certificate cells hold numbers as text with commas and "$", and "-"
    for no levy. Convert to float, with "-" as 0."""
    s = s.astype(str).str.strip().str.replace(r"[,$]", "", regex=True)
    return pd.to_numeric(s.replace("-", "0"), errors="raise")


def read_certificate(county, fname):
    """Return one row per tax district column: class, district, net taxable
    value, core rate, other-entity rate, and Grand Total rate (mills)."""
    d = pd.read_excel(os.path.join(cert_dir, fname), sheet_name=0,
                      header=None, dtype=object)
    lab = d[0].astype(str).str.strip()
    # Check the layout before reading by position
    assert lab.iloc[0] == "Certificate of Property Tax Rates in Mills"
    assert lab.iloc[ROW_COUNTY] == f"{county} County", (fname, lab.iloc[1])
    assert lab.iloc[ROW_YEAR] == f"Tax Year {DATA_YEAR}"
    assert lab.iloc[ROW_TOT_NTV] == "OVERALL COUNTY NET TAXABLE VALUE:"
    assert lab.iloc[ROW_CLASS] == "Property Classification"
    assert lab.iloc[ROW_DIST] == "Tax District"
    assert lab.iloc[ROW_NTV] == "Taxable Value"
    assert lab.iloc[-1] == "Grand Total", (fname, lab.iloc[-1])
    core_row = lab[lab == CORE_LABEL].index
    oth_row = lab[lab == "Total Other"].index
    assert len(core_row) == 1 and len(oth_row) == 1, fname

    cls = d.iloc[ROW_CLASS, 1:].astype(str).str.strip()
    keep = cls != "nan"
    out = pd.DataFrame({
        "county_name": county,
        "prop_class": cls[keep].values,
        "tax_district": d.iloc[ROW_DIST, 1:][keep].astype(str).str.strip()
        .values,
        "ntv": to_num(d.iloc[ROW_NTV, 1:][keep]).values,
        "core_mills": to_num(d.iloc[core_row[0], 1:][keep]).values,
        "other_mills": to_num(d.iloc[oth_row[0], 1:][keep]).values,
        "grand_mills": to_num(d.iloc[len(d) - 1, 1:][keep]).values,
    })
    # Printed checks: the district taxable values (all classes) sum to the
    # certificate's overall county net taxable value, and Grand Total =
    # core levies + other taxing entities in every district.
    tot_ntv = float(to_num(d.iloc[[ROW_TOT_NTV], 1]).iloc[0])
    assert abs(out["ntv"].sum() - tot_ntv) <= 5, (fname, out["ntv"].sum(),
                                                  tot_ntv)
    assert np.allclose(out["core_mills"] + out["other_mills"],
                       out["grand_mills"], atol=1e-9), fname
    return out


# %%
# Read every county's certificate
dist_df = pd.concat(
    [read_certificate(c, f) for c, f in CERT_FILES.items()],
    ignore_index=True,
)
assert set(dist_df["prop_class"]) <= {
    "Residential", "Non-Residential", "Oil & Gas Production",
    "Oil & Gas Equipment", "Copper Production",
}, set(dist_df["prop_class"])
assert dist_df[["ntv", "grand_mills"]].notna().all().all()
assert (dist_df["ntv"] >= 0).all() and (dist_df["grand_mills"] >= 0).all()

print("DETAILS FOR dist_df (all tax district columns)")
print(dist_df.dtypes)
print(dist_df["prop_class"].value_counts())
print(dist_df.head(10))
print(dist_df.tail(10))
print(dist_df.describe())

# Why other-entity levies are left out of the rate: applying each "Total
# Other" rate to the whole district's net taxable value (all classes) implies
# far more other-entity revenue than DFA's Property Tax Facts 2025, Table 3
# reports for conservancy districts ($85.9 million) plus all county and
# municipal "other" levies ($9.5 and $6.6 million).
implied_other = (dist_df["other_mills"] * dist_df["ntv"]).sum() / 1_000
print(f"Implied other-entity obligations: ${implied_other / 1e6:,.1f} million")
assert implied_other > 2 * (85.9e6 + 9.5e6 + 6.6e6)

# %%
# Nonresidential tax districts only. Weight each district's rate by its
# nonresidential net taxable value.
nr = dist_df[dist_df["prop_class"] == "Non-Residential"].copy()
nr["grand_x_ntv"] = nr["grand_mills"] * nr["ntv"]
nr["core_x_ntv"] = nr["core_mills"] * nr["ntv"]
cnty_df = nr.groupby("county_name", as_index=False).agg(
    n_nonres_districts=("tax_district", "size"),
    nonres_ntv=("ntv", "sum"),
    grand_x_ntv=("grand_x_ntv", "sum"),
    core_x_ntv=("core_x_ntv", "sum"),
    nonres_eqwt_rate_mills=("core_mills", "mean"),
    nonres_min_rate_mills=("core_mills", "min"),
    nonres_max_rate_mills=("core_mills", "max"),
)
assert len(cnty_df) == N_COUNTIES
assert (cnty_df["nonres_ntv"] > 0).all()
cnty_df["nonres_rate_mills"] = cnty_df["core_x_ntv"] / cnty_df["nonres_ntv"]
cnty_df["nonres_grand_rate_mills"] = (
    cnty_df["grand_x_ntv"] / cnty_df["nonres_ntv"]
)
cnty_df = cnty_df.drop(columns=["grand_x_ntv", "core_x_ntv"])
cnty_df["nonres_tax_rate"] = cnty_df["nonres_rate_mills"] / 1_000

# %%
# Comparison: DFA Property Tax Facts 2025, Table 6, nonresidential weighted
# average rate (sheet "Tables 6 & 7", county rows 10-42 of column D; the Mean
# and Median rows below them are dropped by nrows).
ptf_df = pd.read_excel(
    os.path.join(data_dir, "Property-Tax-Facts-2025-Data-Tables.xlsx"),
    sheet_name="Tables 6 & 7",
    header=None,
    skiprows=9,
    nrows=N_COUNTIES,
    usecols="B,D",
    names=["county_name", "ptf2025_nonres_wavg_mills"],
    dtype={"county_name": str, "ptf2025_nonres_wavg_mills": np.float64},
)
ptf_df["county_name"] = ptf_df["county_name"].str.strip()
cnty_df = cnty_df.merge(ptf_df, on="county_name", how="left",
                        validate="1:1")
assert cnty_df["ptf2025_nonres_wavg_mills"].notna().all()

# The certificates and DFA write "Dona Ana"; the Census name is "Doña Ana".
cnty_df["county_name"] = cnty_df["county_name"].replace(
    {"Dona Ana": "Doña Ana"}
)

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.keys())
print(cnty_df.head(10))
print(cnty_df.tail(10))
print(cnty_df.describe())

# %%
# 20/80 rule, case 1: land, buildings, and business personal property are
# all nonresidential property, taxed on 1/3 of value at the same
# nonresidential district rates, so the weights do not change the rate.
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=ASSESS_RATIO, tax_rate_real="nonres_tax_rate",
    assess_ratio_pers=ASSESS_RATIO, tax_rate_pers="nonres_tax_rate",
)

# %%
# Attach Census county populations (pop_county and county_fips), append the
# population-weighted "Statewide" row, and put the columns in the standard
# order.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(cnty_df, inputs=[
    "n_nonres_districts", "nonres_ntv", "nonres_rate_mills",
    "nonres_tax_rate", "nonres_grand_rate_mills", "nonres_eqwt_rate_mills",
    "nonres_min_rate_mills", "nonres_max_rate_mills",
    "ptf2025_nonres_wavg_mills",
])

# %%
# Validation checks (county rows plus the Statewide row)
validate_cnty_df(cnty_df, N_COUNTIES)
cnty = cnty_df.iloc[:-1]
assert not cnty["county_fips"].duplicated().any(), "Duplicate FIPS"
assert "Doña Ana" in set(cnty["county_name"])
# Every county's rate must lie between its lowest and highest district rate
assert (cnty["nonres_rate_mills"] >=
        cnty["nonres_min_rate_mills"] - 1e-9).all()
assert (cnty["nonres_rate_mills"] <=
        cnty["nonres_max_rate_mills"] + 1e-9).all()
print(
    "Median county data center rate: "
    f"{cnty['avg_eff_prop_tax_rate'].median():.4%}"
)
print("2026 certificate rate vs. Property Tax Facts 2025 Table 6 (mills):")
cmp_df = cnty[["county_name", "nonres_rate_mills", "nonres_grand_rate_mills",
               "ptf2025_nonres_wavg_mills"]].copy()
cmp_df["diff_vs_ptf2025"] = (
    cmp_df["nonres_rate_mills"] - cmp_df["ptf2025_nonres_wavg_mills"]
)
print(cmp_df.to_string())

# %%
# Save this DataFrame as a csv file in the data/NM directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/NM/{OUT_FILE}")
# Then run the cross-state check from the repo root:
#   uv run python code/all/cross_state_stats.py --state NM

# %%
