"""
Running cross-state statistics and outlier flags for the county average
effective property tax rates in DataCenterAtlas.org.

Re-run this after adding or updating any state:
    uv run python code/all/cross_state_stats.py            # all states
    uv run python code/all/cross_state_stats.py --state OK # focus on one

It reads the newest data/XX/cnty_prop_tax_rates_xx_YYYY.csv for every state
(county rows only; the "Statewide" row is used for the population-weighted
mean) and writes:
- data/all/cnty_prop_tax_rate_stats.csv: one row per finished state plus an
  "All finished states" row pooling every county: number of counties, simple
  mean, population-weighted mean, median, standard deviation, min and max
  (with the county names), and an outlier flag for the state as a whole.
- data/all/cnty_prop_tax_rate_outliers.csv: every flagged county.

Outlier rules (each county and state is compared with all OTHER states, so a
new state can't hide its own outliers):
- County: log rate outside the pooled [Q1 - 2*IQR, Q3 + 2*IQR] fence of the
  other states' counties' log rates, or outside the 0.2%-3.5% plausibility
  range. The fence is on log rates because rates are positive and
  right-skewed; on the raw scale the lower fence falls below zero and can
  never flag a low county. Fence flags need at least MIN_OTHER_STATES (5)
  other states to compare with.
- State: median county rate more than 2 standard deviations from the mean of
  the other states' median county rates.

Case 3 peer check (user decision, Dec. 2026): a case 3 state (business
personal property untaxed statewide, so every county's eff_rate_pers is 0 and
the rate is 0.2 x the real property rate) sits low against the full set by
construction. Every county or state in a case 3 state that the full
comparison flags is therefore also compared with the OTHER case 3 states only
(same log fence and z rules). The result is in the `case3_peer_check` column
of the outliers file and `median_z_vs_case3_states` in the stats file. The
full-comparison flag itself is unchanged. Case 3 states are detected from the
data, not listed by hand.
"""
import argparse
import glob
import os
import re
from pathlib import Path
import numpy as np
import pandas as pd

PROJ_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = os.path.join(PROJ_DIR, "data")
OUT_STATS = os.path.join(DATA_DIR, "all", "cnty_prop_tax_rate_stats.csv")
OUT_FLAGS = os.path.join(DATA_DIR, "all", "cnty_prop_tax_rate_outliers.csv")
RATE = "avg_eff_prop_tax_rate"
STATEWIDE = "Statewide"
IQR_K = 2.0
STATE_Z = 2.0
MIN_OTHER_STATES = 5  # no fence flags until this many states to compare
PLAUS = (0.002, 0.035)


def latest_files():
    """Newest cnty_prop_tax_rates_xx_YYYY.csv per state folder."""
    files = {}
    for f in glob.glob(os.path.join(DATA_DIR, "*", "cnty_prop_tax_rates_*.csv")):
        m = re.search(r"cnty_prop_tax_rates_([a-z]{2})_(\d{4})\.csv$", f)
        if not m:
            continue
        st, yr = m.group(1).upper(), int(m.group(2))
        if st not in files or yr > files[st][1]:
            files[st] = (f, yr)
    return dict(sorted(files.items()))


def load_all():
    cnty, sw, case3 = [], {}, set()
    for st, (f, yr) in latest_files().items():
        df = pd.read_csv(f, dtype={"county_fips": str})
        if RATE not in df.columns or "pop_county" not in df.columns or (
            df["county_name"].iloc[-1] != STATEWIDE
        ):
            print(f"SKIP {st}: {os.path.basename(f)} does not follow the "
                  "standard output contract yet")
            continue
        sw[st] = (yr, df.iloc[-1])
        if "eff_rate_pers" in df.columns and (
                df.iloc[:-1]["eff_rate_pers"] == 0).all():
            case3.add(st)
        c = df.iloc[:-1][["county_name", "pop_county", RATE]].copy()
        c["state"], c["year"] = st, yr
        cnty.append(c)
    return pd.concat(cnty, ignore_index=True), sw, case3


def log_fence(rates):
    """[lo, hi] from the 2xIQR fence on log rates, ignoring zero rates."""
    lr = np.log(rates[rates > 0])
    q1, q3 = lr.quantile([0.25, 0.75])
    return (float(np.exp(q1 - IQR_K * (q3 - q1))),
            float(np.exp(q3 + IQR_K * (q3 - q1))))


def median_z(medians, st):
    om = medians.drop(st)
    return ((medians[st] - om.mean()) / om.std()
            if len(om) > 1 and om.std() > 0 else np.nan)


def describe(c, label, year=None, pop_wtd=None):
    r = c[RATE]
    return {
        "state": label, "data_year": year, "n_counties": len(c),
        "mean_rate": r.mean(),
        "pop_wtd_mean_rate": (np.average(r, weights=c["pop_county"])
                              if pop_wtd is None else pop_wtd),
        "median_rate": r.median(), "std_rate": r.std(),
        "min_rate": r.min(), "min_county": c.loc[r.idxmin(), "county_name"],
        "max_rate": r.max(), "max_county": c.loc[r.idxmax(), "county_name"],
    }


def main(focus=None):
    cnty, sw, case3 = load_all()
    states = sorted(cnty["state"].unique())
    rows, flags = [], []
    medians = cnty.groupby("state")[RATE].median()
    for st in states:
        c = cnty[cnty["state"] == st]
        n_other = cnty.loc[cnty["state"] != st, "state"].nunique()
        # Zero rates (areas with no property tax, e.g., parts of Alaska) are
        # left out of the log fence; the plausibility range still flags them.
        lo, hi = log_fence(cnty.loc[cnty["state"] != st, RATE])
        is_c3 = st in case3
        peers = sorted(case3 - {st})
        if is_c3:
            plo, phi = log_fence(cnty.loc[cnty["state"].isin(peers), RATE])
        for _, r in c.iterrows():
            why = []
            if n_other >= MIN_OTHER_STATES and (r[RATE] < lo or r[RATE] > hi):
                why.append(f"outside other states' {IQR_K:g}xIQR log fence "
                           f"[{lo:.4%}, {hi:.4%}]")
            if r[RATE] < PLAUS[0] or r[RATE] > PLAUS[1]:
                why.append("outside 0.2%-3.5% plausibility range")
            if why:
                peer = ""
                if is_c3 and len(peers) >= MIN_OTHER_STATES:
                    side = ("inside" if plo <= r[RATE] <= phi else "OUTSIDE")
                    peer = (f"{side} the other {len(peers)} case 3 states' "
                            f"{IQR_K:g}xIQR log fence [{plo:.4%}, {phi:.4%}]")
                flags.append({"state": st, "county_name": r["county_name"],
                              RATE: r[RATE], "reason": "; ".join(why),
                              "case3_peer_check": peer})
        z = median_z(medians, st)
        d = describe(c, st, sw[st][0], float(sw[st][1][RATE]))
        d["case3"] = is_c3
        d["median_z_vs_other_states"] = z
        d["state_flag"] = bool(abs(z) > STATE_Z) if not np.isnan(z) else False
        d["median_z_vs_case3_states"] = (
            median_z(medians[sorted(case3)], st)
            if is_c3 and d["state_flag"] and len(peers) > 1 else np.nan)
        d["n_flagged_counties"] = sum(f["state"] == st for f in flags)
        rows.append(d)
    tot = describe(cnty, "All finished states")
    tot["n_flagged_counties"] = len(flags)
    rows.append(tot)
    stats = pd.DataFrame(rows)
    flags = pd.DataFrame(flags, columns=["state", "county_name", RATE,
                                         "reason", "case3_peer_check"])
    stats.to_csv(OUT_STATS, index=False)
    flags.to_csv(OUT_FLAGS, index=False)

    pct = ["mean_rate", "pop_wtd_mean_rate", "median_rate", "min_rate",
           "max_rate"]
    show = stats.copy()
    for col in pct:
        show[col] = (show[col] * 100).map("{:.2f}%".format)
    pd.set_option("display.width", 200)
    print(show[["state", "data_year", "n_counties"] + pct +
               ["min_county", "max_county", "median_z_vs_other_states",
                "state_flag", "n_flagged_counties"]].to_string(index=False))
    sel = flags if focus is None else flags[flags["state"] == focus]
    print(f"\nFlagged counties ({len(sel)}):")
    print(sel.drop(columns="case3_peer_check").to_string(index=False)
          if len(sel) else "  none")
    c3 = sel[sel["case3_peer_check"] != ""]
    if len(c3):
        print(f"\nCase 3 peer check for flagged case 3 counties "
              f"(case 3 states: {', '.join(sorted(case3))}):")
        print(c3[["state", "county_name", RATE, "case3_peer_check"]]
              .to_string(index=False))
    if focus is not None:
        st = stats[stats["state"] == focus]
        if st.empty:
            print(f"\n{focus} has no standard output file yet.")
        elif bool(st["state_flag"].iloc[0]):
            print(f"\nSTATE FLAG: {focus}'s median county rate is "
                  f"{st['median_z_vs_other_states'].iloc[0]:.1f} SD from "
                  "the other states' medians. Check the method and units.")
    print(f"\nWrote {os.path.relpath(OUT_STATS, PROJ_DIR)} and "
          f"{os.path.relpath(OUT_FLAGS, PROJ_DIR)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", help="two-letter state to focus on, e.g. OK")
    main(ap.parse_args().state.upper() if ap.parse_known_args()[0].state
         else None)
