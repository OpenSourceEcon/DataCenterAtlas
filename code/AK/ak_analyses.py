"""
Code for replicating analyses for Alaska (AK) in DataCenterAtlas.org

Calculates average effective property tax rates by county-equivalent
(borough or census area) for tax year 2025 from Alaska Department of
Commerce, Community, and Economic Development (DCCED), Division of Community
and Regional Affairs, Office of the State Assessor (OSA), "Alaska Taxable
2025," Volume LXV, January 2026,
https://www.commerce.alaska.gov/dcra/admin/Taxable/ViewFile/2de31798-e2aa-42c9-8a50-43e1c7c6ddb8,
accessed Dec. 1, 2026, saved as data/AK/Alaska Taxable 2025.pdf. This is the
newest edition; its values are as of Jan. 1, 2025 (tax year 2025).

Method: Tier B with the 20/80 rule, case 2 jurisdiction by jurisdiction
(business personal property is taxed in some municipalities and exempt in
others). See data/AK/README.md. Only cities and boroughs may levy property
tax in Alaska (no state, school district, or county levy on a data center),
so the levy on a property is its borough's levy (including borough service
areas) plus, inside a city, the city's levy.
- Borough (organized) county-equivalents: tau = OSA "effective mill rate"
  (Table 2: total borough taxes / total taxable value, a borough-wide
  average across its service areas) plus a city add-on = the property tax
  of the cities inside the borough (Table 1A) / the borough's total assessed
  value (Table 2). That is, Sum(levies) / Sum(assessed value), value-weighted.
- Census areas (in the Unorganized Borough): only a few cities levy a
  property tax. The census-area rate is the population-weighted average of
  the taxing cities' rates and 0 for the rest of the census area (OSA
  publishes no value for the untaxed areas, so value weights are not
  available). City populations are from Table 1A (Alaska Dept. of Labor, July
  2024); census-area populations are Census Vintage 2025 July 1, 2024
  estimates.
- Eight county-equivalents have no property tax at all (four boroughs that
  levy none and four census areas with no taxing city), so their rate is 0.
  The state's 20-mill oil and gas property tax (AS 43.56) applies only to oil
  and gas exploration, production, and pipeline property, not to a data
  center, so it is not included.
- AR_real = the municipality's reported real property A/V (sales) ratio
  (Table 2). AR_pers = 1 (full and true value, AS 29.45.110) where the
  municipality taxes business personal property (BPP) and 0 where it exempts
  it under AS 29.45.050(b)(2). BPP is taxed where Table 2 shows locally
  assessed personal property, except the Matanuska-Susitna Borough, whose
  80 million dollars of personal property is business inventory over $1
  million; all other personal property, including business equipment, is
  exempt (MSB 3.15.035(C)).

Inputs. The tables in the PDF are embedded images, so pdftotext returns no
table text and the project has no OCR tool. The three tables used were
transcribed by hand from page images (pdftoppm -r 200) into the CSVs below,
keeping the printed names and numbers; this script checks every column
against the printed totals and row identities:
- Alaska Taxable 2025 Table 2.csv: Table 2, "Summary of Assessed Values For
  Municipalities Levying a Property Tax" (PDF p. 38, printed p. 35), every
  row.
- Alaska Taxable 2025 Tables 4A-4B.csv: Tables 4A and 4B, "Local Assessments
  vs Full Values" for real and personal property (PDF pp. 41-42), every row.
- Alaska Taxable 2025 Table 1A.csv: Table 1A, "Per Capita Tax Revenues"
  (PDF pp. 19-21), the 32 rows with nonzero property tax.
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
data_dir = os.path.join(proj_dir, "data", "AK")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    CLASS_COLS, PERS_SHARE, RATE_COLS, REAL_SHARE, STATEWIDE,
    add_20_80_rates, add_pop_and_statewide, load_cnty_pop, order_columns,
    validate_cnty_df
)

DATA_YEAR = 2025  # Alaska Taxable 2025: values as of Jan. 1, 2025
STATE_FIPS = 2
N_COUNTIES = 30  # Census Vintage 2025 boroughs and census areas
CITY_POP_YEAR = 2024  # Table 1A populations are July 2024 (DOL) estimates
OUT_FILE = f"cnty_prop_tax_rates_ak_{DATA_YEAR}.csv"
SRC = "Alaska Taxable 2025"
AR_PERS_TAXED = 1.0  # BPP assessed at full and true value, AS 29.45.110
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py.

# %%
# Table 2: assessed values, A/V ratios, and effective mill rates for the 15
# boroughs and 9 cities outside boroughs that levy a property tax, then the
# "Unorganized Borough" (state-assessed oil and gas only) and "Statewide"
# total rows.
t2_df = pd.read_csv(
    os.path.join(data_dir, f"{SRC} Table 2.csv"),
    header=0,
    dtype={"municipality": str, "real_assessed": np.int64,
           "pers_assessed": np.int64, "oil_gas_assessed": np.int64,
           "total_assessed": np.int64, "av_ratio_pct": np.float64,
           "cod": np.float64, "effective_mill_rate": np.float64},
)
assert len(t2_df) == 24 + 2
t2_tot = t2_df.iloc[-1]
assert t2_tot["municipality"] == "Statewide Value of Assessed Property"
t2_body = t2_df.iloc[:-1]
val_cols = ["real_assessed", "pers_assessed", "oil_gas_assessed"]
for c in val_cols:
    assert t2_body[c].sum() == t2_tot[c], f"Table 2 {c} != printed total"
assert t2_tot["total_assessed"] == t2_tot[val_cols].sum()
# Each row's Total Assessed = real + personal + oil and gas, except Cordova,
# whose printed total leaves out its $13,148,000 of oil and gas property
# (which is why the printed Total column sums to the statewide total minus
# exactly that amount).
row_gap = t2_body[val_cols].sum(axis=1) - t2_body["total_assessed"]
assert row_gap[t2_body["municipality"] != "Cordova"].eq(0).all()
assert row_gap[t2_body["municipality"] == "Cordova"].item() == 13_148_000
assert t2_body["total_assessed"].sum() == (
    t2_tot["total_assessed"] - 13_148_000)
t2_df = t2_df.iloc[:24].copy()  # drop Unorganized Borough and Statewide rows

print("DETAILS FOR t2_df")
print(t2_df.dtypes)
print(t2_df.to_string())

# %%
# Tables 4A and 4B: locally assessed vs. full value, real and personal.
t4_df = pd.read_csv(
    os.path.join(data_dir, f"{SRC} Tables 4A-4B.csv"),
    header=0,
    dtype={"municipality": str, "real_locally_assessed": np.int64,
           "real_full_value": np.int64, "real_ratio_pct": np.float64,
           "pers_locally_assessed": np.int64, "pers_full_value": np.int64,
           "pers_pct_taxed": np.float64},
)
assert len(t4_df) == 24 + 1
t4_tot = t4_df.iloc[-1]
assert t4_tot["municipality"] == "Statewide"
t4_df = t4_df.iloc[:24].copy()
for c in ["real_locally_assessed", "pers_locally_assessed",
          "pers_full_value"]:
    assert t4_df[c].sum() == t4_tot[c], f"Table 4 {c} != printed total"
# The printed real full value total is $2 less than the sum of its rows
# (rounding in the source).
assert abs(t4_df["real_full_value"].sum() - t4_tot["real_full_value"]) <= 2
# Printed ratios = assessed / full value (to rounding)
assert np.allclose(
    100 * t4_df["real_locally_assessed"] / t4_df["real_full_value"],
    t4_df["real_ratio_pct"], atol=0.06)
assert np.allclose(
    100 * t4_df["pers_locally_assessed"] / t4_df["pers_full_value"],
    t4_df["pers_pct_taxed"], atol=0.06)
# Same municipalities and assessed values as Table 2
chk = t2_df.merge(t4_df, on="municipality", how="outer", validate="1:1",
                  indicator=True)
assert (chk["_merge"] == "both").all()
assert (chk["real_assessed"] == chk["real_locally_assessed"]).all()
assert (chk["pers_assessed"] == chk["pers_locally_assessed"]).all()

# %%
# Table 1A: property tax collected and population for the 32 municipalities
# with nonzero property tax. (Wrangell and Yakutat are missing from Table 1A
# in the source; their borough rate comes from Table 2 only.)
t1_df = pd.read_csv(
    os.path.join(data_dir, f"{SRC} Table 1A.csv"),
    header=0,
    dtype={"municipality": str, "property_tax": np.int64,
           "sales_tax": np.int64, "other_taxes": np.int64,
           "total_tax": np.int64, "population": np.int64,
           "tax_per_capita": np.int64},
)
assert len(t1_df) == 32
assert t1_df["municipality"].is_unique
# Property + sales + other = total (Sitka's printed total is $1 lower, a
# rounding difference in the source), and total / population = per capita.
gap = t1_df[["property_tax", "sales_tax", "other_taxes"]].sum(axis=1) - (
    t1_df["total_tax"])
assert gap.abs().le(1).all()
assert (gap != 0).sum() == 1
assert ((t1_df["total_tax"] / t1_df["population"]).round()
        - t1_df["tax_per_capita"]).abs().le(1).all()
t1 = t1_df.set_index("municipality")

print("DETAILS FOR t1_df")
print(t1_df.dtypes)
print(t1_df.to_string())

# %%
# Taxing municipalities: rate components from Table 2.
mun = t2_df[["municipality", "total_assessed", "pers_assessed",
             "av_ratio_pct", "effective_mill_rate"]].copy().set_index(
    "municipality")
# Business personal property taxed? Yes where the municipality assesses
# personal property, except Mat-Su (business inventory only, MSB 3.15.035).
mun["bpp_taxed"] = (mun["pers_assessed"] > 0).astype(np.float64)
mun.loc["Matanuska-Susitna Borough", "bpp_taxed"] = 0.0
mun["av_ratio"] = mun["av_ratio_pct"] / 100

# Map county-equivalents (Census FIPS) to taxing municipalities.
# Organized boroughs that levy: Table 2 borough name, the Table 1A name of
# its borough row (for the comparison check only), and the cities inside it
# that levy a property tax (Table 1A).
BOROUGHS = {
    "02020": ("Municipality of Anchorage", "Anchorage", []),
    "02060": ("Bristol Bay Borough", "Bristol Bay Borough", []),
    "02090": ("Fairbanks North Star Borough", "Fairbanks North Star Borough",
              ["Fairbanks", "North Pole"]),
    "02100": ("Haines Borough", "Haines Borough", []),
    "02110": ("City and Borough of Juneau", "Juneau", []),
    "02122": ("Kenai Peninsula Borough", "Kenai Peninsula Borough",
              ["Homer", "Kachemak", "Kenai", "Seldovia", "Seward"]),
    "02130": ("Ketchikan Gateway Borough", "Ketchikan Gateway Borough",
              ["Ketchikan"]),
    "02150": ("Kodiak Island Borough", "Kodiak Island Borough", ["Kodiak"]),
    "02170": ("Matanuska-Susitna Borough", "Matanuska-Susitna Borough",
              ["Palmer"]),
    "02185": ("North Slope Borough", "North Slope Borough", []),
    "02195": ("Petersburg Borough", "Petersburg Borough", []),
    "02220": ("City and Borough of Sitka", "Sitka", []),
    "02230": ("Skagway", "Skagway", []),
    "02275": ("City and Borough of Wrangell", None, []),
    "02282": ("City and Borough of Yakutat", None, []),
}
# Census areas (Unorganized Borough) with cities that levy a property tax.
CENSUS_AREA_CITIES = {
    "02016": ["Unalaska"],  # Aleutians West
    "02063": ["Cordova", "Valdez", "Whittier"],  # Chugach
    "02070": ["Dillingham"],  # Dillingham
    "02105": ["Pelican"],  # Hoonah-Angoon
    "02180": ["Nome"],  # Nome
    "02198": ["Craig"],  # Prince of Wales-Hyder
    "02290": ["Nenana"],  # Yukon-Koyukuk
}
# County-equivalents with no property tax: Aleutians East (02013), Denali
# (02068), Lake and Peninsula (02164), and Northwest Arctic (02188) boroughs
# levy none, and no city in the Bethel (02050), Copper River (02066),
# Kusilvak (02158), or Southeast Fairbanks (02240) census areas levies one.
NO_TAX = ["02013", "02068", "02164", "02188", "02050", "02066", "02158",
          "02240"]
assert not set(NO_TAX) & (set(BOROUGHS) | set(CENSUS_AREA_CITIES))
used = [b[0] for b in BOROUGHS.values()] + [
    c for v in CENSUS_AREA_CITIES.values() for c in v]
assert sorted(used) == sorted(mun.index), "Every Table 2 row used once"
city_used = [c for b in BOROUGHS.values() for c in b[2]]
assert set(city_used) <= set(t1.index)

# %%
# Build one row per county-equivalent. Each county j is a set of taxing
# jurisdictions k with weights w_k (1 for a borough; population shares for
# the taxing cities of a census area; the untaxed remainder has rate 0), and
#   tau_j          = Sum_k w_k * mills_k / 1000
#   eff_rate_real  = Sum_k w_k * AR_real_k * mills_k / 1000
#   eff_rate_pers  = Sum_k w_k * AR_pers_k * mills_k / 1000
# The class assessment ratios reported are the levy-weighted averages
# eff_rate / tau (1.0 where there is no tax).
pop24 = load_cnty_pop(STATE_FIPS, CITY_POP_YEAR).set_index("county_fips")
assert len(pop24) == N_COUNTIES
rows = []
for fips in pop24.index:
    r = {"county_fips": fips, "county_name": pop24.loc[fips, "census_name"]}
    juris, w, city_levy, city_addon = [], [], 0.0, 0.0
    if fips in BOROUGHS:
        bname, t1name, cities = BOROUGHS[fips]
        juris, w = [bname], [1.0]
        city_levy = float(t1.loc[cities, "property_tax"].sum())
        city_addon = 1000 * city_levy / mun.loc[bname, "total_assessed"]
        r["county_type"] = "taxing borough"
        r["taxing_jurisdictions"] = "; ".join([bname] + cities)
    elif fips in CENSUS_AREA_CITIES:
        juris = CENSUS_AREA_CITIES[fips]
        w = (t1.loc[juris, "population"] / pop24.loc[fips, "pop_county"]
             ).tolist()
        # Department of Labor city counts can exceed the Census area
        # estimate slightly; cap the taxed population share at 1.
        tot_w = sum(w)
        if tot_w > 1:
            w = [x / tot_w for x in w]
        r["county_type"] = "census area, taxing cities only"
        r["taxing_jurisdictions"] = "; ".join(juris)
    else:
        assert fips in NO_TAX
        r["county_type"] = "no property tax"
        r["taxing_jurisdictions"] = "none"
    w = np.array(w, dtype=np.float64)
    m = mun.loc[juris, "effective_mill_rate"].to_numpy() + city_addon
    ar_r = mun.loc[juris, "av_ratio"].to_numpy()
    ar_p = AR_PERS_TAXED * mun.loc[juris, "bpp_taxed"].to_numpy()
    r["taxed_pop_share"] = float(w.sum())
    r["eff_mill_rate"] = float((w * mun.loc[juris, "effective_mill_rate"]
                                ).sum())
    r["city_levies_in_borough"] = city_levy
    r["city_addon_mills"] = city_addon
    r["tot_mill_rate"] = float((w * m).sum())
    r["tax_rate"] = r["tot_mill_rate"] / 1000
    real = float((w * ar_r * m).sum()) / 1000
    pers = float((w * ar_p * m).sum()) / 1000
    r["assess_ratio_real_in"] = real / r["tax_rate"] if real > 0 else 1.0
    r["assess_ratio_pers_in"] = (pers / r["tax_rate"] if r["tax_rate"] > 0
                                 else 1.0)
    # Comparison: the data center rate inside the taxing area only (e.g.,
    # sited in Nome city rather than the Nome Census Area average).
    r["taxing_area_eff_rate"] = (
        (REAL_SHARE * real + PERS_SHARE * pers) / w.sum() if w.sum() > 0
        else 0.0)
    rows.append(r)
cnty_df = pd.DataFrame(rows)
assert len(cnty_df) == N_COUNTIES and cnty_df["county_fips"].is_unique

cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real="assess_ratio_real_in", tax_rate_real="tax_rate",
    assess_ratio_pers="assess_ratio_pers_in", tax_rate_pers="tax_rate",
)
# Check: the county rate = taxed population share x the taxing-area rate.
taxed = cnty_df["taxed_pop_share"] > 0
assert np.allclose(
    cnty_df.loc[taxed, "avg_eff_prop_tax_rate"],
    cnty_df.loc[taxed, "taxing_area_eff_rate"]
    * cnty_df.loc[taxed, "taxed_pop_share"])

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df[["county_name", "county_type", "taxed_pop_share",
               "tot_mill_rate", "assess_ratio_real", "assess_ratio_pers",
               "avg_eff_prop_tax_rate"]].to_string())

# %%
# Comparison check (printed only): Table 1A property tax collected by the
# borough and its cities / Table 2 total assessed value, in mills, vs. the
# rate used. They differ because Table 1A is tax collected (not levied) and
# the effective mill rate is per dollar of taxable (net of exemptions) value.
for fips, (bname, t1name, cities) in BOROUGHS.items():
    if t1name is None:
        continue
    lev = t1.loc[[t1name] + cities, "property_tax"].sum()
    print(f"{bname:32s} collected/assessed = "
          f"{1000 * lev / mun.loc[bname, 'total_assessed']:6.2f} mills; "
          f"used {cnty_df.set_index('county_fips').loc[fips, 'tot_mill_rate']:6.2f}")

# %%
# Flag the 11 census areas, which together make up the Unorganized Borough
# (no borough government). The Unorganized Borough has no FIPS code, so it
# can't be its own row. The flag lets users group the census areas. In the
# Statewide row, its population-weighted value is the Unorganized Borough's
# share of state population.
UNORGANIZED = ["02016", "02050", "02063", "02066", "02070", "02105", "02158",
               "02180", "02198", "02240", "02290"]
assert set(CENSUS_AREA_CITIES) <= set(UNORGANIZED)
assert not set(UNORGANIZED) & set(BOROUGHS)
cnty_df["unorganized_borough"] = (
    cnty_df["county_fips"].isin(UNORGANIZED).astype(np.float64)
)
assert cnty_df["unorganized_borough"].sum() == len(UNORGANIZED)

# %%
# Attach Census county populations (pop_county), append the
# population-weighted "Statewide" row, and order the columns.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
ub = cnty_df[cnty_df["unorganized_borough"] == 1]
print("Unorganized Borough (11 census areas), population-weighted rate: "
      f"{(ub['avg_eff_prop_tax_rate'] * ub['pop_county']).sum() / ub['pop_county'].sum():.4%}"
      f" (population {ub['pop_county'].sum():,.0f})")
cnty_df = order_columns(cnty_df, inputs=[
    "county_type", "unorganized_borough", "taxing_jurisdictions",
    "taxed_pop_share",
    "eff_mill_rate", "city_levies_in_borough", "city_addon_mills",
    "tot_mill_rate", "taxing_area_eff_rate",
])

# %%
# Validation checks. Eight Alaska county-equivalents have no property tax at
# all, so their rates are legitimately 0 (allow_zero).
validate_cnty_df(cnty_df, N_COUNTIES, allow_zero=NO_TAX)
cnty = cnty_df[cnty_df["county_name"] != STATEWIDE]
assert not cnty_df["county_fips"].duplicated().any()
zero = cnty.loc[cnty["avg_eff_prop_tax_rate"] == 0, "county_fips"]
assert sorted(zero) == sorted(NO_TAX)
assert (cnty["avg_eff_prop_tax_rate"] < 0.035).all()
show = ["county_name", "pop_county", "taxed_pop_share", "eff_rate_real",
        "eff_rate_pers", "avg_eff_prop_tax_pct"]
print("All county-equivalents:")
print(cnty[show].to_string())
print("Statewide (population-weighted) row:")
print(cnty_df.iloc[-1][show].to_string())
print("Median county-equivalent data center rate: "
      f"{cnty['avg_eff_prop_tax_rate'].median():.4%}")
print("Median among the 22 with a property tax: "
      f"{cnty.loc[cnty['avg_eff_prop_tax_rate'] > 0, 'avg_eff_prop_tax_rate'].median():.4%}")

# %%
# Save this DataFrame as a csv file in the data/AK directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/AK/{OUT_FILE}")
# Then run the cross-state check from the repo root:
#   uv run python code/all/cross_state_stats.py --state AK

# %%
