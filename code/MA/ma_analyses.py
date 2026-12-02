"""
Code for replicating analyses for Massachusetts (MA) in DataCenterAtlas.org

Calculates average effective property tax rates by county for fiscal year
2026 (FY2026, July 1, 2025 - June 30, 2026; assessed values as of Jan. 1,
2025) from the Massachusetts Department of Revenue, Division of Local
Services (DLS), Municipal Databank reports on the DLS Gateway, accessed
Dec. 2, 2026, and saved unmodified in data/MA/:
- taxratesbyclass_FY2026.xlsx: "Tax Rates by Class", the certified FY2026
  tax rates ($ per $1,000 of assessed value) for the residential, open
  space, commercial, industrial, and personal property classes of each of
  the 351 cities and towns plus Devens,
  https://dls-gw.dor.state.ma.us/reports/rdPage.aspx?rdReport=PropertyTaxInformation.taxratesbyclass.taxratesbyclass_main
- assessedvalues_FY2026.xlsx: "Assessed Values by Class", FY2026 assessed
  values by class for the same jurisdictions,
  https://dls-gw.dor.state.ma.us/reports/rdPage.aspx?rdReport=PropertyTaxInformation.AssessedValuesbyClass.assessedvaluesbyclass
Both were exported with the report's "Export to Excel"/"Export Table"
button with all municipalities and only fiscal year 2026 selected; the
export is named taxratesbyclass.xlsx / assessedvalues.xlsx and we added the
_FY2026 suffix. The municipality-to-county map comes from U.S. Census
Bureau, "City and Town Population Totals: 2020-2025" county subdivision file
sub-est2025_25.csv,
https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/cities/totals/sub-est2025_25.csv
(every Massachusetts city and town lies in exactly one county).

Method: Tier B/D hybrid built from published municipal class rates. The
whole property tax bill is the city or town rate: county assessments,
regional school assessments, and special districts are paid out of the
municipal levy, so the class rate is the all-jurisdiction rate. All
property is assessed at 100% of full and fair cash value (G.L. c. 59,
s. 38), so AR = 1 for both classes. For town t,
    eff_real_t = commercial/industrial tax rate_t / 1000
    eff_pers_t = personal property tax rate_t / 1000
(the commercial and industrial rates are equal in every town). County
rates are averages over towns weighted by each town's commercial +
industrial + personal property (CIP) assessed value. 20/80 rule: case 2 in
form (the personal property rate is a few cents lower than the commercial
rate in the 12 towns that grant the small commercial exemption) but
effectively case 1. Data center equipment is taxable personal property:
machinery used in the conduct of business of a business corporation, and
all personal property of an LLC or partnership (G.L. c. 59, s. 5, cl. 16).
Devens (DOR code 840), a MassDevelopment-run enterprise zone spanning parts
of Ayer, Shirley (Middlesex), and Harvard (Worcester), is not a city or
town and taxes no personal property; it is left out of the county averages
(a sensitivity check is printed). See data/MA/README.md.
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
data_dir = os.path.join(proj_dir, "data", "MA")
sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
from cnty_tools import (  # noqa: E402
    REAL_SHARE, PERS_SHARE, add_20_80_rates, add_pop_and_statewide,
    order_columns, validate_cnty_df
)

DATA_YEAR = 2026  # FY2026 (Jan. 1, 2025 assessment date); FY end-year label
STATE_FIPS = 25
N_COUNTIES = 14  # Massachusetts has 14 counties
N_MUNIS = 351  # cities and towns
N_ROWS = 352  # 351 cities and towns + Devens in the DLS reports
DEVENS_CODE = 840  # DLS DOR code for Devens
OUT_FILE = f"cnty_prop_tax_rates_ma_{DATA_YEAR}.csv"
RATES_FILE = "taxratesbyclass_FY2026.xlsx"
AV_FILE = "assessedvalues_FY2026.xlsx"
SUB_FILE = "sub-est2025_25.csv"
# The 20/80 real/personal data center shares (REAL_SHARE, PERS_SHARE) are
# defined once in code/all/cnty_tools.py (imported above, used only for the
# Devens sensitivity check).

# %%
# DLS Tax Rates by Class. Row 1 holds the column names; one row per
# jurisdiction (351 cities and towns + Devens). Rates are $ per $1,000.
rates = pd.read_excel(
    os.path.join(data_dir, RATES_FILE),
    sheet_name=0,
    header=0,
    nrows=N_ROWS,
    names=["dor_code", "muni", "fiscal_year", "rate_res", "rate_os",
           "rate_com", "rate_ind", "rate_pp"],
    dtype={"dor_code": np.int64, "muni": str, "fiscal_year": np.int64},
)
assert (rates["fiscal_year"] == DATA_YEAR).all()
assert len(rates) == N_ROWS and rates["dor_code"].is_unique
assert not rates.isna().any().any(), "Missing FY2026 tax rates"

# DLS Assessed Values by Class (dollars). The two percentage columns at the
# end (RO% and CIP% of total) are not needed.
av = pd.read_excel(
    os.path.join(data_dir, AV_FILE),
    sheet_name=0,
    header=0,
    nrows=N_ROWS,
    usecols="A,C:I",
    names=["dor_code", "fiscal_year_av", "av_res", "av_os", "av_com",
           "av_ind", "av_pp", "av_tot"],
    dtype={"dor_code": np.int64},
)
assert (av["fiscal_year_av"] == DATA_YEAR).all()
assert np.allclose(
    av[["av_res", "av_os", "av_com", "av_ind", "av_pp"]].sum(axis=1),
    av["av_tot"],
)
muni = rates.merge(av.drop(columns="fiscal_year_av"), on="dor_code",
                   how="inner", validate="1:1")
assert len(muni) == N_ROWS

print("DETAILS FOR muni (DLS rates and values)")
print(muni.dtypes)
print(muni.head(10).to_string())
print(muni.tail(5).to_string())
print(muni.describe().to_string())

# %%
# Map cities and towns to counties with the Census county subdivision file.
# SUMLEV 061 rows are the 351 minor civil divisions (cities and towns); their
# names end in " town", " city", or " Town city" (towns with a city form of
# government, e.g., "Agawam Town city"). SUMLEV 050 rows give county names.
sub = pd.read_csv(
    os.path.join(data_dir, SUB_FILE),
    usecols=["SUMLEV", "STATE", "COUNTY", "NAME"],
    dtype=str,
    encoding="latin-1",
)
cnty_names = sub[sub["SUMLEV"] == "050"].copy()
cnty_names["county_fips"] = cnty_names["STATE"] + cnty_names["COUNTY"]
cnty_names["county_name"] = cnty_names["NAME"].str.replace(
    " County$", "", regex=True
)
assert len(cnty_names) == N_COUNTIES
mcd = sub[sub["SUMLEV"] == "061"].copy()
assert len(mcd) == N_MUNIS
mcd["county_fips"] = mcd["STATE"] + mcd["COUNTY"]
mcd["muni_census"] = mcd["NAME"].str.replace(
    r" (Town city|city|town)$", "", regex=True
)


def key(s):
    """Match key: lower case, letters only ("Manchester-by-the-Sea" ==
    "Manchester By The Sea")."""
    return s.str.lower().str.replace(r"[^a-z]", "", regex=True)


mcd["key"] = key(mcd["muni_census"])
assert mcd["key"].is_unique
muni["key"] = key(muni["muni"])
muni = muni.merge(mcd[["key", "county_fips"]], on="key", how="left",
                  validate="1:1")
# Only Devens is not a Census county subdivision
assert muni.loc[muni["county_fips"].isna(), "dor_code"].tolist() == [
    DEVENS_CODE
]
devens = muni[muni["dor_code"] == DEVENS_CODE].copy()
muni = muni[muni["dor_code"] != DEVENS_CODE].copy()
assert len(muni) == N_MUNIS
muni = muni.merge(cnty_names[["county_fips", "county_name"]],
                  on="county_fips", how="left", validate="m:1")
assert muni["county_name"].notna().all()

# %%
# Town effective rates per dollar of market value. Commercial and industrial
# rates are equal in every town; a data center's land and buildings are
# commercial or industrial real property. Assessment ratio = 1 (full and fair
# cash value, G.L. c. 59, s. 38).
assert (muni["rate_com"] == muni["rate_ind"]).all()
assert (muni["rate_pp"] <= muni["rate_com"]).all()
muni["av_cip"] = muni["av_com"] + muni["av_ind"] + muni["av_pp"]
assert (muni["av_cip"] > 0).all()
muni["eff_real_town"] = muni["rate_com"] / 1000
muni["eff_pers_town"] = muni["rate_pp"] / 1000
muni["split_rate"] = (muni["rate_com"] > muni["rate_res"]).astype(np.int64)
print("Towns with a personal property rate below the C/I rate "
      "(small commercial exemption):")
print(muni.loc[muni["rate_pp"] < muni["rate_com"],
               ["muni", "county_name", "rate_com", "rate_pp"]].to_string())
print(f"Towns with a split (classified) tax rate: {muni['split_rate'].sum()}")


# %%
# Aggregate towns to counties
def wavg(g, col, wcol):
    return float(np.average(g[col], weights=g[wcol]))


rows = []
for (cfips, cname), g in muni.groupby(["county_fips", "county_name"],
                                      sort=True):
    cip_levy = (
        (g["av_com"] * g["rate_com"] + g["av_ind"] * g["rate_ind"]
         + g["av_pp"] * g["rate_pp"]).sum() / 1000
    )
    tot_levy = (
        (g["av_res"] * g["rate_res"] + g["av_os"] * g["rate_os"]
         + g["av_com"] * g["rate_com"] + g["av_ind"] * g["rate_ind"]
         + g["av_pp"] * g["rate_pp"]).sum() / 1000
    )
    rows.append({
        "county_name": cname,
        "county_fips": cfips,
        "n_munis": len(g),
        "n_munis_split_rate": int(g["split_rate"].sum()),
        "av_com_ind": (g["av_com"] + g["av_ind"]).sum(),
        "av_pers_prop": g["av_pp"].sum(),
        "av_cip": g["av_cip"].sum(),
        "av_total": g["av_tot"].sum(),
        "cip_levy": cip_levy,
        "tot_levy": tot_levy,
        "wtd_res_rate_mills": wavg(g, "rate_res", "av_cip"),
        "wtd_ci_rate_mills": wavg(g, "rate_com", "av_cip"),
        "wtd_pp_rate_mills": wavg(g, "rate_pp", "av_cip"),
        # Comparison weightings
        "eff_rate_real_totval_wtd": wavg(g, "eff_real_town", "av_tot"),
        "eff_rate_pers_totval_wtd": wavg(g, "eff_pers_town", "av_tot"),
        "eff_rate_real_unwtd": float(g["eff_real_town"].mean()),
        "eff_rate_pers_unwtd": float(g["eff_pers_town"].mean()),
    })
cnty_df = pd.DataFrame(rows)
assert len(cnty_df) == N_COUNTIES
assert cnty_df["n_munis"].sum() == N_MUNIS
# Levy-based check: total CIP levy / CIP value equals the CIP-weighted mean
# of the town CIP rates up to the small commercial exemption differences
cnty_df["cip_levy_rate"] = cnty_df["cip_levy"] / cnty_df["av_cip"]
cnty_df["all_prop_levy_rate"] = cnty_df["tot_levy"] / cnty_df["av_total"]
assert np.allclose(cnty_df["cip_levy_rate"],
                   cnty_df["wtd_ci_rate_mills"] / 1000, rtol=0.01)

# 20/80 rule: real property at the commercial/industrial rate, personal
# property at the personal property rate, both at 100% of market value.
cnty_df["tax_rate_real_cip_wtd"] = cnty_df["wtd_ci_rate_mills"] / 1000
cnty_df["tax_rate_pers_cip_wtd"] = cnty_df["wtd_pp_rate_mills"] / 1000
cnty_df = add_20_80_rates(
    cnty_df,
    assess_ratio_real=1.0, tax_rate_real="tax_rate_real_cip_wtd",
    assess_ratio_pers=1.0, tax_rate_pers="tax_rate_pers_cip_wtd",
)
# Comparison only: towns weighted by total assessed value, and unweighted
cnty_df["avg_eff_rate_totval_wtd"] = (
    cnty_df["real_share"] * cnty_df["eff_rate_real_totval_wtd"]
    + cnty_df["pers_share"] * cnty_df["eff_rate_pers_totval_wtd"]
)
cnty_df["avg_eff_rate_unwtd"] = (
    cnty_df["real_share"] * cnty_df["eff_rate_real_unwtd"]
    + cnty_df["pers_share"] * cnty_df["eff_rate_pers_unwtd"]
)
cnty_df = cnty_df.drop(columns=["tax_rate_real_cip_wtd",
                                "tax_rate_pers_cip_wtd"])

print("DETAILS FOR cnty_df")
print(cnty_df.dtypes)
print(cnty_df.to_string())

# Sensitivity: Devens added to Middlesex (it taxes no personal property)
mid = muni[muni["county_name"] == "Middlesex"]
mid_dev = pd.concat([mid, devens.assign(
    av_cip=devens["av_com"] + devens["av_ind"] + devens["av_pp"],
    eff_real_town=devens["rate_com"] / 1000,
    eff_pers_town=devens["rate_pp"] / 1000,
)])
r_mid = (REAL_SHARE * wavg(mid, "eff_real_town", "av_cip")
         + PERS_SHARE * wavg(mid, "eff_pers_town", "av_cip"))
r_dev = (REAL_SHARE * wavg(mid_dev, "eff_real_town", "av_cip")
         + PERS_SHARE * wavg(mid_dev, "eff_pers_town", "av_cip"))
print(f"Middlesex rate without Devens {r_mid:.4%}, with Devens {r_dev:.4%}")
print("Devens:")
print(devens[["muni", "rate_res", "rate_com", "rate_pp", "av_com", "av_ind",
              "av_pp", "av_tot"]].to_string())

# %%
# Attach Census county populations (pop_county), put the columns in the
# standard order, and append the population-weighted "Statewide" row.
cnty_df = add_pop_and_statewide(cnty_df, STATE_FIPS, DATA_YEAR)
cnty_df = order_columns(
    cnty_df,
    inputs=[
        "n_munis", "n_munis_split_rate", "av_com_ind", "av_pers_prop",
        "av_cip", "av_total", "cip_levy", "tot_levy", "wtd_res_rate_mills",
        "wtd_ci_rate_mills", "wtd_pp_rate_mills", "cip_levy_rate",
        "all_prop_levy_rate", "eff_rate_real_totval_wtd",
        "eff_rate_pers_totval_wtd", "eff_rate_real_unwtd",
        "eff_rate_pers_unwtd", "avg_eff_rate_totval_wtd",
        "avg_eff_rate_unwtd",
    ],
)

# %%
# Validation checks
validate_cnty_df(cnty_df, N_COUNTIES)
assert not cnty_df["county_fips"].duplicated().any(), "Duplicate FIPS"
cnty_only = cnty_df.iloc[:-1]
print(
    "Median county data center rate: "
    f"{cnty_only['avg_eff_prop_tax_rate'].median():.4%}"
)
# Statewide totals for comparison with published figures
sw_cip = cnty_only["cip_levy"].sum() / cnty_only["av_cip"].sum()
sw_all = cnty_only["tot_levy"].sum() / cnty_only["av_total"].sum()
print(f"Statewide CIP levy / CIP value (351 munis): {sw_cip:.4%}")
print(f"Statewide total levy / total value (351 munis): {sw_all:.4%}")
print(f"Total levy, 351 munis: ${cnty_only['tot_levy'].sum() / 1e9:.2f}B; "
      f"total AV ${cnty_only['av_total'].sum() / 1e12:.3f}T")

# %%
# Save this DataFrame as a csv file in the data/MA directory
cnty_df.to_csv(os.path.join(data_dir, OUT_FILE), index=False)
print(f"Wrote data/MA/{OUT_FILE}")
