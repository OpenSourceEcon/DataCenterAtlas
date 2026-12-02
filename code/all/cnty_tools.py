"""
Shared helpers for the county property tax rate files in DataCenterAtlas.org.

Every state script (code/XX/xx_analyses.py) uses these functions to:
1. apply the 20/80 data center rule (20% real property, 80% tangible
   personal property) with add_20_80_rates(),
2. attach Census county populations (pop_county) and append a
   population-weighted "Statewide" row with add_pop_and_statewide(),
3. validate the result with validate_cnty_df().

County populations come from U.S. Census Bureau, "County Population Totals:
2020-2025" (Vintage 2025), co-est2025-alldata.csv,
https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv,
saved unmodified as data/all/co-est2025-alldata.csv.

Import from a state script with:
    sys.path.insert(0, os.path.join(proj_dir, "code", "all"))
    from cnty_tools import add_20_80_rates, add_pop_and_statewide, ...
"""
import os
import re
import unicodedata
from pathlib import Path
import numpy as np
import pandas as pd

PROJ_DIR = Path(__file__).resolve().parent.parent.parent
POP_FILE = os.path.join(PROJ_DIR, "data", "all", "co-est2025-alldata.csv")
POP_YEARS = range(2020, 2026)  # POPESTIMATE2020 ... POPESTIMATE2025

# Shares of a representative data center's market value. See
# .claude/skills/county-prop-tax-rates/SKILL.md. Never hard-code elsewhere.
REAL_SHARE = 0.2
PERS_SHARE = 0.8

STATEWIDE = "Statewide"
CLASS_COLS = [
    "assess_ratio_real", "tax_rate_real", "eff_rate_real", "real_share",
    "assess_ratio_pers", "tax_rate_pers", "eff_rate_pers", "pers_share",
]
RATE_COLS = ["avg_eff_prop_tax_rate", "avg_eff_prop_tax_pct"]
SUFFIXES = (
    " City and Borough", " Census Area", " Municipality", " Borough",
    " County", " Parish", " Planning Region",
)


def norm_name(name):
    """Normalize a county name for matching: drop accents, case, spaces,
    periods, apostrophes, and hyphens ("Le Flore" == "LeFlore",
    "St. Louis" == "Saint Louis" is NOT handled; fix those explicitly)."""
    s = unicodedata.normalize("NFKD", str(name))
    s = s.encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[\s.'\-]", "", s)


def load_cnty_pop(state_fips, year):
    """Return a DataFrame of county_fips, census_name, pop_county for one
    state from the Census Vintage 2025 county totals file.

    state_fips: int or str, e.g. 40 or "40" for Oklahoma.
    year: population estimate year (July 1), 2020-2025. Use the data year of
        the tax rate file, capped at 2025.
    """
    year = min(max(int(year), min(POP_YEARS)), max(POP_YEARS))
    pop = pd.read_csv(
        POP_FILE, encoding="latin-1",
        usecols=["SUMLEV", "STATE", "COUNTY", "CTYNAME",
                 f"POPESTIMATE{year}"],
        dtype={"SUMLEV": str, "STATE": str, "COUNTY": str},
    )
    pop = pop[
        (pop["SUMLEV"] == "050") & (pop["STATE"] == f"{int(state_fips):02d}")
    ].copy()
    pop["county_fips"] = pop["STATE"] + pop["COUNTY"]
    name = pop["CTYNAME"]
    for suf in SUFFIXES:
        name = name.str.replace(suf + "$", "", regex=True)
    pop["census_name"] = name
    pop["pop_county"] = pop[f"POPESTIMATE{year}"].astype(np.int64)
    return pop[["county_fips", "census_name", "pop_county"]].reset_index(
        drop=True
    )


def add_20_80_rates(df, assess_ratio_real, tax_rate_real, assess_ratio_pers,
                    tax_rate_pers):
    """Add the eight 20/80 class columns and avg_eff_prop_tax_rate/pct.

    Each argument is a column name in df or a scalar. The class effective
    rate is assess_ratio * tax_rate (tax per dollar of market value), and
        avg_eff_prop_tax_rate = REAL_SHARE * eff_rate_real
                                + PERS_SHARE * eff_rate_pers.
    Case 3 states (business TPP exempt statewide) pass assess_ratio_pers=0.
    """
    def col(v):
        return df[v].astype(np.float64) if isinstance(v, str) else float(v)

    df = df.copy()
    df["assess_ratio_real"] = col(assess_ratio_real)
    df["tax_rate_real"] = col(tax_rate_real)
    df["assess_ratio_pers"] = col(assess_ratio_pers)
    df["tax_rate_pers"] = col(tax_rate_pers)
    df["eff_rate_real"] = df["assess_ratio_real"] * df["tax_rate_real"]
    df["eff_rate_pers"] = df["assess_ratio_pers"] * df["tax_rate_pers"]
    df["real_share"] = REAL_SHARE
    df["pers_share"] = PERS_SHARE
    df["avg_eff_prop_tax_rate"] = (
        REAL_SHARE * df["eff_rate_real"] + PERS_SHARE * df["eff_rate_pers"]
    )
    df["avg_eff_prop_tax_pct"] = df["avg_eff_prop_tax_rate"] * 100
    return df


def order_columns(df, inputs):
    """Standard column order: county_name, [county_fips], pop_county,
    intermediate inputs, the eight class columns, comparison columns in
    `inputs` order, then avg_eff_prop_tax_rate and avg_eff_prop_tax_pct."""
    lead = ["county_name"] + (
        ["county_fips"] if "county_fips" in df.columns else []
    ) + ["pop_county"]
    inputs = [c for c in inputs if c not in lead + CLASS_COLS + RATE_COLS]
    return df[lead + inputs + CLASS_COLS + RATE_COLS]


def add_pop_and_statewide(df, state_fips, year, name_fixes=None):
    """Merge Census county populations into df (one row per county) and
    append a population-weighted "Statewide" row as the last row.

    Matching: on county_fips if df has it, otherwise on normalized
    county_name (name_fixes maps df names to Census names for anything
    norm_name() can't reconcile). Every county must match exactly once.
    Adds county_fips if df lacks it.

    Statewide row: county_name = "Statewide"; county_fips = state FIPS +
    "000"; pop_county = total state population (the sum, not a weighted
    mean); every other numeric column = population-weighted mean of the
    county values; other string columns are left blank.
    """
    pop = load_cnty_pop(state_fips, year)
    df = df[df["county_name"] != STATEWIDE].copy()
    df = df.drop(columns=["pop_county"], errors="ignore")
    if "county_fips" in df.columns:
        df["county_fips"] = df["county_fips"].astype(str).str.zfill(5)
        out = df.merge(pop[["county_fips", "pop_county"]], on="county_fips",
                       how="left", validate="1:1")
    else:
        names = df["county_name"].replace(name_fixes or {})
        df["_key"] = names.map(norm_name)
        pop["_key"] = pop["census_name"].map(norm_name)
        out = df.merge(pop[["_key", "county_fips", "pop_county"]], on="_key",
                       how="left", validate="1:1").drop(columns="_key")
    missing = out.loc[out["pop_county"].isna(), "county_name"].tolist()
    assert not missing, f"No Census population match for: {missing}"
    assert len(out) == len(pop), (
        f"{len(out)} counties in df but {len(pop)} in Census for state "
        f"{state_fips}"
    )
    out["pop_county"] = out["pop_county"].astype(np.int64)
    out = out.sort_values("county_name").reset_index(drop=True)

    w = out["pop_county"].astype(np.float64)
    sw = {}
    for c in out.columns:
        if c == "county_name":
            sw[c] = STATEWIDE
        elif c == "county_fips":
            sw[c] = f"{int(state_fips):02d}000"
        elif c == "pop_county":
            sw[c] = int(w.sum())
        elif pd.api.types.is_numeric_dtype(out[c]):
            sw[c] = float(np.average(out[c].astype(np.float64), weights=w))
        else:
            sw[c] = ""
    return pd.concat([out, pd.DataFrame([sw])], ignore_index=True)


def validate_cnty_df(df, n_counties, allow_zero=()):
    """Standard checks on a finished DataFrame (with the Statewide row).

    allow_zero: county_fips codes whose rate may legitimately be 0 (areas
    with no property tax at all, e.g., Alaska census areas with no taxing
    city). Every other county must have a positive rate.
    """
    cnty = df[df["county_name"] != STATEWIDE]
    assert df["county_name"].iloc[-1] == STATEWIDE, "Statewide must be last"
    assert (df["county_name"] == STATEWIDE).sum() == 1
    assert len(cnty) == n_counties, (
        f"Expected {n_counties} counties, got {len(cnty)}"
    )
    assert not cnty["county_name"].duplicated().any(), "Duplicate counties"
    for c in CLASS_COLS + RATE_COLS + ["pop_county"]:
        assert c in df.columns, f"Missing column {c}"
        assert df[c].notna().all(), f"NaN in {c}"
    zero_ok = cnty["county_fips"].astype(str).isin([str(f) for f in allow_zero])
    assert (cnty.loc[~zero_ok, "avg_eff_prop_tax_rate"] > 0).all(), (
        "Non-positive rates"
    )
    assert (cnty["avg_eff_prop_tax_rate"] >= 0).all(), "Negative rates"
    assert np.allclose(df["avg_eff_prop_tax_pct"],
                       df["avg_eff_prop_tax_rate"] * 100)
    assert np.allclose(
        df["avg_eff_prop_tax_rate"],
        REAL_SHARE * df["eff_rate_real"] + PERS_SHARE * df["eff_rate_pers"],
    )
    out_of_range = cnty[(cnty["avg_eff_prop_tax_rate"] < 0.002) |
                        (cnty["avg_eff_prop_tax_rate"] > 0.035)]
    if len(out_of_range) > 0:
        print("WARNING: counties outside the 0.2%-3.5% plausibility range:")
        print(out_of_range[["county_name", "avg_eff_prop_tax_rate"]])
    show = ["county_name", "pop_county", "eff_rate_real", "eff_rate_pers",
            "avg_eff_prop_tax_pct"]
    print("Highest 5 counties:")
    print(cnty.nlargest(5, "avg_eff_prop_tax_rate")[show].to_string())
    print("Lowest 5 counties:")
    print(cnty.nsmallest(5, "avg_eff_prop_tax_rate")[show].to_string())
    print("Statewide (population-weighted) row:")
    print(df.iloc[-1][show].to_string())
