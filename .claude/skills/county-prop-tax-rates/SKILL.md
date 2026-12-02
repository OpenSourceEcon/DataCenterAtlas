---
name: county-prop-tax-rates
description: Build a state's average effective property tax rates by county for DataCenterAtlas.org — the `data/XX/cnty_prop_tax_rates_xx_YYYY.csv` file, plus the raw source data, the `code/XX/xx_analyses.py` script that generates it, and the `data/XX/README.md` that documents it. Use when asked to add a new US state, finish a partially done state, or update a state to a newer data year.
---

# County average effective property tax rates for a US state

DataCenterAtlas.org estimates the property tax revenue a new data center would generate in each US county. The key input is the **average effective property tax rate by county**: the tax liability per dollar of **fair market value (FMV)** that a commercial property, ideally a data center, pays in that county.

$$
\tau_{avg,eff,j} = \frac{\sum_i L_{i,j}}{\sum_i FMV_{i,j}}
$$

$L_{i,j}$ is the total tax levied on property $i$ in county $j$ by **every** overlapping jurisdiction: state levy (if any), county, municipal/town, school district, and special districts. $FMV_{i,j}$ is the property's market value, **not** its assessed or taxable value.

### Rule for all states: a data center is 20% real property and 80% personal property

In every state, treat a representative data center's market value as **20% real property** (land, buildings, site improvements) and **80% tangible personal property** (servers, networking, cooling, and electrical equipment). The county rate the web tool uses is the value-weighted average of the effective rates on the two classes:

$$
\tau_{avg,eff,i} = 0.2 \cdot \tau^{real}_{eff,i} + 0.8 \cdot \tau^{pers}_{eff,i}, \qquad \tau^{c}_{eff,i} = AR_{i,c} \cdot \tau_{i,c}
$$

$\tau^{c}_{eff,i}$ is the tax per dollar of market value on class $c$ in county $i$: the assessment ratio $AR_{i,c}$ (assessed ÷ market value) times the tax rate per dollar of assessed value $\tau_{i,c}$. Use whichever tier (Step 2) gives the best measure of each class rate. Three cases:

1. **Both classes are taxed the same way** (same assessment ratio and same levy rate). Then $\tau^{real}_{eff,i} = \tau^{pers}_{eff,i}$ and the weights drop out. A single county rate is fine, but keep the `real_share`/`pers_share` columns and say in the README that the weights don't matter.
2. **The classes differ in assessment ratio or rate** (OK: county real 11–13.5% vs. personal 10–15%; classified states such as HI or states with a separate business TPP or "computer equipment" rate such as VA). Compute each class rate separately and weight them 20/80.
3. **The state exempts business TPP from property tax statewide** (or taxes it only through a separate state-level mechanism). Then $\tau^{pers}_{eff,i} = 0$ and $\tau_{avg,eff,i} = 0.2\,\tau^{real}_{eff,i}$. This is a *structural* feature of the state's tax base, so it goes into the rate. It is different from a data-center-specific exemption or abatement, which stays out of the rate (see Step 2).

Implementation:
- The shares are defined once, as `REAL_SHARE = 0.2` and `PERS_SHARE = 0.8` in [`code/all/cnty_tools.py`](../../../code/all/cnty_tools.py). Apply the rule with its `add_20_80_rates()` function; never hard-code 0.2/0.8 in a state script.
- Output both class effective rates and both shares as intermediate columns (Step 5).
- Don't weight the classes by the county's existing property base (for example, total commercial tax ÷ total commercial value). That base is mostly buildings in cities and often oil and gas equipment in rural counties, so it doesn't look like a data center. You may keep such a rate as a comparison column.
- In the README, state the 20/80 assumption and note that equipment depreciates quickly, so the personal share of *taxable* value falls over a data center's life unless servers are refreshed.

**Finished states.** In Dec. 2026 every finished state (CA, FL, GA, ID, ME, NC, NV, NY, OK, OR, TX, UT, WA) was redone under this rule, and AZ, CO, LA, MT, NM, OH, AK, AL, AR, HI, MS, SC, VA, WY, SD, ND, MN, WI, IL, IN, MI, PA, VT, and NH were added under it (37 states), and CT, DE, IA, KS, KY, MD, MA, MO, NE, NJ, RI, TN, WV, and DC completed the set (all 50 states and DC, 51 jurisdictions), with the population column and Statewide row below. See [references/state-precedents.md](references/state-precedents.md) for each state's case.

Each state needs five deliverables:

| # | Deliverable | Path |
|---|---|---|
| 1 | Raw source file(s), saved unmodified | `data/XX/<original filename>` |
| 2 | Analysis script that reads only the files in (1) (plus the shared Census population file) and writes (3) | `code/XX/xx_analyses.py` |
| 3 | Output CSV, with `pop_county` and a final population-weighted "Statewide" row | `data/XX/cnty_prop_tax_rates_xx_YYYY.csv` |
| 4 | Documentation | `data/XX/README.md` |
| 5 | Updated cross-state statistics and outlier flags | `data/all/cnty_prop_tax_rate_stats.csv`, `data/all/cnty_prop_tax_rate_outliers.csv` |

Shared tools every state uses:
- [`code/all/cnty_tools.py`](../../../code/all/cnty_tools.py): `add_20_80_rates()` (the 20/80 rule), `add_pop_and_statewide()` (Census populations plus the Statewide row), `order_columns()` (standard column order), and `validate_cnty_df()` (standard checks). Import it with `sys.path.insert(0, os.path.join(proj_dir, "code", "all"))`.
- [`code/all/cross_state_stats.py`](../../../code/all/cross_state_stats.py): the running cross-state statistics and outlier flags (Step 6).
- `data/all/co-est2025-alldata.csv`: U.S. Census Bureau Vintage 2025 county population estimates (July 1, 2020–2025), saved unmodified from https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv. When a newer vintage is published, save it next to this one and point `POP_FILE` in `cnty_tools.py` at it.

`XX` is the uppercase two-letter USPS abbreviation (folder names) and `xx` is lowercase (filenames).

## Before you start

1. Read [references/state-precedents.md](references/state-precedents.md). It summarizes how each finished state was done. The precedent closest to your state's data is usually the best template.
2. Check the current status. Don't rely on memory or on the precedents file:
   ```bash
   ls data/*/cnty_prop_tax_rates_*.csv      # finished states
   ls data/XX/ code/XX/ 2>/dev/null         # any partial work for your state
   ```
   If `data/XX/README.md` already exists, read it first. The user may already have chosen a source and method (for example, FL has a chosen source and README but no code or output yet). Build on that work; don't replace it without asking.
3. Read at least two finished states end to end, README plus code. Pick one with a similar method; for most states that means GA or TX (levy ÷ value) and WA or OR (published rate).

## Step 1: Research the state's property tax system

Answer these before choosing a source. The answers go in the README.

- **Assessment ratio.** What share of FMV is taxable for commercial/industrial property, and for residential? Is it uniform statewide or set locally? Examples: GA uses 40% for all property, NV uses 35% of "taxable value", NY's level of assessment varies by town, UT taxes commercial property at 100% and residential at 55%, and OK sets separate county ratios for real (11–13.5%) and personal (10–15%) property. Record the ratio for real property and for business personal property separately. The 20/80 rule above needs both.
- **Value caps.** Are there caps on assessed value growth (CA Prop 13, OR Measures 5 and 50, TX homestead and circuit breaker caps)? Caps push assessed value below FMV, mostly for long-held residential property.
- **Business tangible personal property (TPP).** Are servers, networking, cooling, and electrical equipment taxable? Equipment is 80% of a data center's value under the 20/80 rule, so this matters a lot. Find the assessment ratio and levy rate that apply to business TPP, or confirm that it's exempt statewide (case 3 of the rule). Say so explicitly in the README.
- **State-level levy.** Is there a state property tax that must be added (for example VT, KS, AL, or WA's state school levy)?
- **Residential relief.** Homestead exemptions, circuit breakers, and similar relief lower effective rates on homes but not on commercial property.
- **Data center incentives.** Are there statewide data center property tax abatements or exemptions, or common local ones (NV abatements, OR Enterprise Zones, ME BETE and LD 713)? Describe them in the README; don't bake them into the rate.
- **County count and equivalents.** How many counties or county-equivalents does the Census use? Watch for independent cities (VA, MD's Baltimore City, MO's St. Louis City, NV's Carson City), parishes (LA), boroughs and census areas (AK), consolidated city-counties (NYC's five boroughs), and states with no county government (CT, RI).

Prefer **official sources**: state Department of Revenue or Taxation, Comptroller, Board of Equalization, State Tax Commission, or Office of the State Comptroller. Their annual property tax statistics reports usually hold the table you need. Record each URL and your access date.

## Step 2: Choose a method (use the highest tier the data supports)

| Tier | Method | When to use | Precedents |
|---|---|---|---|
| **A** | **Use a published county effective or full-value rate**: levies ÷ market value (or ÷ a value close to market) computed by the state | The state publishes it, and its denominator is at or near FMV | CA (avg tax rate on net taxable value), WA (levy ÷ value, Table 27), OR (rate on Measure 5 value, *not* net assessed value), NY (OSC full-value tax rate), ID (overall avg rate on levied amounts) |
| **B** | **Compute Σ levies ÷ Σ value by county**, converting assessed value to FMV with the assessment ratio and exemption mix | The state publishes county levy totals and county taxable/assessed values separately | GA (levies ÷ 40%-assessed value, adjusted for residential homestead share), TX (sum of county + school + city + special district calculated levies ÷ county taxable value), OK (county effective millage × class assessment ratios, weighted 20% real / 80% personal), NV (Redbook projected revenue ÷ (AV + redevelopment increment) × 35%) |
| **C** | **Total millage by county ÷ 1000** | The state publishes one combined (all-jurisdiction) millage per county and assessment is at 100% of FMV | FL |
| **D** | **Equal-weighted average of combined statutory rates across tax areas in the county** | Only tax-area or municipality rate tables exist | UT (tax areas), NC (municipalities plus the unincorporated row, with fire/rescue/school special districts added; drop the duplicated cross-county rows; uses the *statutory* combined rate, because the effective-rate discount mostly reflects residential reassessment lag) |
| **E** | **Third-party county effective rates** (Property Tax Explorer / Tax Foundation) | Last resort, only when no official source works; explain why in the README. These usually measure homeowners' bills and can understate the rate on new commercial property by half (NV before Dec. 2026) | none currently (NV used it until Dec. 2026) |

Rules that come from the precedents:

- **Denominator must be at or near market value.** If the source divides by assessed value, convert to FMV: `FMV = AssessedValue / assessment_ratio`, adjusted for exemptions (see GA). If a state publishes several bases, pick the one closest to real market value (OR: use the M5V-based rate, not the NAV-based one).
- **Count every overlapping jurisdiction.** A county-government-only rate is far too low. School districts are often the biggest piece.
- **Don't sum overlapping district rates without boundaries.** If you can't tell which rates stack and which are alternatives (GA millage PDF, TX total-rates file), don't use that file. Mention it in a "What we did not use" section.
- **Pick a single taxable-value base per county when combining files.** TX divides by the county unit's taxable value; it does not sum taxable values across overlapping units.
- **Make residential bias explicit.** Effective rates computed over all property usually *understate* the commercial rate (homestead exemptions, caps, slow reassessment). Prefer measures that strip out residential relief, and state the direction of bias in the README.
- **Apply the 20/80 rule to every state.** Each tier produces class rates $\tau^{real}_{eff,i}$ and $\tau^{pers}_{eff,i}$, which you combine as 20% real and 80% personal (see the rule at the top). When a source gives only one all-property rate, check whether business TPP is taxed at the same ratio and rate. If so, use that rate for both classes (case 1). If not, find the TPP ratio or rate separately.
- **Don't adjust for data-center-specific incentives.** The web tool has an exemption slider for that. Document the incentives instead.
  - *Exception: statutory data center tax classes.* If state law automatically puts qualifying data centers in their own property class or ratio, with no local approval or negotiation, ask the user whether to build it into the rate. In Dec. 2026 the user chose to build in Montana's class 17 (0.9% of market value, MCA 15-6-162) and keep the standard-class rate as a comparison column. Negotiated or discretionary abatements, PILOTs, IRBs, TIFs, and exemptions that need an application and approval stay out of the rate.
  - *The test (user rule, Dec. 2026).* Build an incentive into the rate only if a statute applies it automatically, either to a broad set of commercial property that includes data centers or to data center property specifically. Everything else stays out of the rate, and users capture it with the web tool's "Property tax exemption" slider, which is maintained outside this repository. Example: Alabama's abatements for data processing centers (Code of Ala. ch. 40-9B) are granted case by case by counties, cities, or industrial development boards, so they are **not** in Alabama's rate. Information columns showing how much value is abated (e.g., AL's `abated_av_share`) are fine, as long as the rate never uses them. Measure the rate on property that is *not* abated (for example, collections ÷ assessed value net of abatements), so abatements neither lower the rate nor dilute its base. Examples that pass the test and are built in: Montana's class 17 (data center specific, with the user's approval) and Virginia's separate local tax rate on data center computer equipment (§ 58.1-3506(A)(43), which applies to every data center in a locality that adopts it). Other automatic provisions built in (Dec. 2026): Michigan's exemption of commercial personal property from 12 of the 18 school operating mills (MCL 380.1211(4)), Wisconsin's School Levy Tax Credit (applied to all taxable real estate by value), Minnesota's border city C/I credit, and Vermont town votes exempting all business machinery and equipment (treated like Alaska borough BPP exemptions). Added with the last 14 jurisdictions (user decisions, Dec. 2026): West Virginia's salvage valuation of high-technology business personal property at 5% of original cost (W. Va. Code § 11-6J, automatic, applied by the State Treasury to hyperscale data centers), Maryland county and municipal laws exempting all "other" business personal property (7 counties, 10 towns), and Nebraska's Real Property Tax Credit and LB 34 school credit on the tax statement. Left out: Indiana IC 6-1.1-12.1 abatements, Michigan PA 198/PA 328, Pennsylvania LERTA/KOZ, Illinois enterprise zones and Cook 6b/7/8, South Dakota discretionary formulas, North Dakota 40-57.1 exemptions, Vermont stabilization agreements.

If no tier fits cleanly, or two tiers give materially different answers (more than about 20% apart for many counties), **stop and ask the user** which to use. Show a few sample counties under each method.

## Step 3: Get the raw data

- Save each source file **unmodified** in `data/XX/` under its original filename (spaces are fine; GA, ME, and OR do this). Prefer the Excel or CSV release over the PDF when both exist.
- **Files over 50 MB** (GitHub's warning size; 100 MB is a hard limit): keep the raw file locally but add it to `.gitignore`, save an extract of the rows you use as a CSV, assert the extract against the source's totals, and say in the README where to download the original (MN's 76 MB workbook, the LA/MS Census zips).
- **PDF-only sources:** extract the table to a CSV in `data/XX/` named after the source (for example `EPB00129_12-04-2025.csv` for ID, or `county_tot_levies_ga_2025.csv`). Keep the PDF too. Check the extraction by comparing several rows and any printed totals against the PDF. Record in the README and the script header how you extracted it. For large, regular PDFs exported from Excel (OK's 344-page Stat Book), `pdftotext -layout` plus a regex parser is reliable. Assert 1 row per county and match every column sum to the printed TOTALS row. The project has no PDF library, so don't add one to `pyproject.toml`.
- **Hard-coded numbers** are allowed only when the source is a web page with no downloadable file. Put the source URL and access date in a comment directly above the numbers.
- Note the data year. **`YYYY` in the filename is the most recent tax year the data cover.** For a fiscal year spanning two calendar years (for example FY 2024-25), use the year it ends (OR uses `2025` for FY 2024-25). For "taxes due in YYYY" data (WA), use YYYY. Use the newest year published. If the newest year is incomplete or preliminary, ask the user.

## Step 4: Write `code/XX/xx_analyses.py`

Start from [templates/xx_analyses.py](templates/xx_analyses.py) and follow the conventions of the existing scripts:

- A docstring header: `"""Code for replicating analyses for <State> (XX) in DataCenterAtlas.org"""`.
- `# %%` cell separators, so the file runs as a script or interactively in VS Code.
- Build paths from `Path(__file__).resolve().parent.parent.parent`. Never hard-code absolute paths.
- Pass explicit `names=`, `usecols=`, `header=`/`skiprows=`, `nrows=`, `sheet_name=`, and `dtype=` to `pd.read_excel`/`pd.read_csv`. Comment why a given `nrows` drops trailing rows (statewide totals, prior years).
- Fix county name typos with explicit `.replace()` calls, one per known problem (see GA).
- `print()` diagnostic blocks (dtypes, keys, head, tail, describe) after each major DataFrame.
- `assert` that merges are one-to-one and produce no NaNs.
- Plain pandas/numpy only. Don't add dependencies to `pyproject.toml` without asking.
- Set `STATE_FIPS` and `DATA_YEAR` near the top. After computing the rates, call `add_20_80_rates()`, then `add_pop_and_statewide(df, STATE_FIPS, DATA_YEAR)`, then `order_columns()`, then `validate_cnty_df()`. If a county-equivalent has no property tax at all (e.g., Alaska census areas), pass its FIPS in `validate_cnty_df(df, n, allow_zero=[...])`; every other rate must be positive. `code/OK/ok_analyses.py` is the reference implementation.

Run it from the repo root:

```bash
uv run python code/XX/xx_analyses.py
```

## Step 5: Output CSV contract

`data/XX/cnty_prop_tax_rates_xx_YYYY.csv`, written with `index=False`.

**Columns, in this order:**

1. `county_name` (string). Census county name **without** the "County"/"Parish"/"Borough" suffix, in Census capitalization (`DeKalb`, `McDuffie`, `St. Louis`, `Carson City`). Independent cities keep "city" where the Census name needs it to be unique (for example `Baltimore city` vs `Baltimore`).
2. `county_fips` (string, 5 digits, zero-padded, e.g. `"06001"`). `add_pop_and_statewide()` adds it from the Census file when the source lacks it.
3. `pop_county` (integer): the county's July 1 resident population for `DATA_YEAR` (capped at the newest year in the Census file), from `data/all/co-est2025-alldata.csv`. `add_pop_and_statewide()` adds it, matching on `county_fips` or, failing that, on normalized county names (pass `name_fixes` for anything it can't match).
4. **Intermediate inputs** used to compute the rate, with descriptive snake_case names: levies, taxable/assessed values, FMV, mill rates, and so on (for example `tot_levies`, `tot_assess_val`, `fmv_prop_val`, `full_val_tax_rate_mills`). Keep them so the result can be audited. Under the 20/80 rule, always include `assess_ratio_real`, `tax_rate_real`, `eff_rate_real`, `real_share`, `assess_ratio_pers`, `tax_rate_pers`, `eff_rate_pers`, and `pers_share` (OK is the reference implementation).
5. `avg_eff_prop_tax_rate`: decimal fraction (0.0123 = 1.23%).
6. `avg_eff_prop_tax_pct`: percentage, exactly `avg_eff_prop_tax_rate * 100`.

The last two columns are required and named exactly as shown, **with no year suffix**; the year is in the filename. Older states differ (`county`, `cnty_name`, `_2025` suffixes, TX's `avg_eff_prop_tax_rate_pct`). All finished states were converted to the standard names in Dec. 2026; don't reintroduce those variants. NC and UT also keep their older non-standard files (`avg_proptax_rate_by_cnty_*`), because `presentations/UT` reads the UT one.

**Rows:** exactly one per county or county-equivalent, sorted alphabetically by `county_name`, **followed by one final row** whose `county_name` is `Statewide`. In that row:
- `county_fips` is the state FIPS code followed by `000` (e.g. `"40000"`);
- `pop_county` is the state's total population (the sum, not a weighted mean);
- every other numeric column is the **population-weighted mean** of the county values above it, with `pop_county` as the weights;
- other string columns are blank.

`add_pop_and_statewide()` builds it. No other total, average, or blank rows. Anything that reads these files (the cross-state script, maps, presentations) must drop the `Statewide` row before treating rows as counties.

## Step 6: Validate before reporting

Write and run these checks (in the script or ad hoc):

- [ ] Row count equals the state's Census county count plus one Statewide row, which is last, with no duplicate `county_name` values. `validate_cnty_df()` checks this and the next three items.
- [ ] No NaN, zero, or negative rates.
- [ ] `avg_eff_prop_tax_pct == avg_eff_prop_tax_rate * 100`.
- [ ] Rates are plausible: nearly all US county effective rates fall between **0.2% and 3.5%**. Investigate anything outside that range and explain it if it's real.
- [ ] Units are right: mills ÷ 1000, percent ÷ 100. A rate of 12.0 or 0.00012 is a units bug.
- [ ] Print the 5 highest and 5 lowest counties. Check that the ranking makes sense (urban and high-service counties usually rank higher).
- [ ] Compare the statewide median or mean with a published statewide figure (the state report, or the Tax Foundation's state effective rate). Explain any large gap.
- [ ] Re-running the script from a clean checkout reproduces the CSV byte for byte.
- [ ] Run the cross-state check and resolve or explain every flag for your state:
  ```bash
  uv run python code/all/cross_state_stats.py --state XX
  ```
  It reads the newest standard file for every state and rewrites `data/all/cnty_prop_tax_rate_stats.csv`. That file has one row per finished state, plus an "All finished states" row pooling every county, with: number of counties, simple mean, population-weighted mean, median, standard deviation, and min and max with county names. Each county and state is compared with all the *other* states:
  - a county is flagged if its log rate lies outside the other states' pooled [Q1 − 2·IQR, Q3 + 2·IQR] fence on log rates (log scale because rates are positive and right-skewed). The fence was about 0.34%–4.1% with 26 states but widened to about 0.06%–15% once the 37-state set included ten case 3 states, whose rates cluster near a fifth of the others; with all 51 jurisdictions (14 case 3 states) it is about 0.07%–12.9%; since then, low flags come almost entirely from the 0.2% floor, and a case 3 state's low counties are expected or outside 0.2–3.5%;
  - a state is flagged if its median county rate is more than 2 SD from the other states' medians.
  - **Case 3 peer check (user decision, Dec. 2026).** Compare a case 3 state with the other case 3 states only when the full comparison flags it. The script detects case 3 states from the data (every county's `eff_rate_pers` is 0). For each flagged county in such a state, it applies the same log fence using only the other case 3 states' counties, and writes the result to the `case3_peer_check` column of the outliers file. A flagged case 3 state also gets `median_z_vs_case3_states`. The full-comparison flag stays; the peer check says whether the low rate is just the state's structure. In the 37-state run, all 32 flagged case 3 counties (HI, ND, NH, PA, SD, WI) were inside the peer fence. In the 51-jurisdiction run, 34 of 35 were inside it; the exception is Delaware's Sussex County (0.058%), a real resort-county low (2.14¢ county rate, coastal school districts at ~0.17%). Say so in the README.

  Flagged counties go to `data/all/cnty_prop_tax_rate_outliers.csv`. The fence and z-scores move every time a state is added, so in the README give the date and the number of other states compared, and link to the two `data/all/` files for current results. When a new state changes another state's flags, update that state's README sentence or check that it's dated. Report the state's row and any flags to the user. A flag isn't automatically an error (case 3 states, which exempt business TPP, will sit low), but each one needs an explanation in the README or a fix.

## Step 7: Write `data/XX/README.md`

Follow [references/readme-template.md](references/readme-template.md). Minimum content:

- The state's property tax structure (Step 1 answers), with cited links and access dates.
- The exact source file(s): official URL **and** repo URL in the form `https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/XX/<file>` (URL-encode spaces as `%20`).
- The method, with the tier and the equation(s) in `$$ ... $$` LaTeX, naming the specific variables, columns, or tables used.
- Links to `code/XX/xx_analyses.py` and the output CSV.
- The 20/80 real/personal assumption, the equation that combines the class rates, and which of the three cases the state falls under.
- Caveats: direction of bias, weighting limitations, treatment of TPP, data center incentives.
- A "What we did not use" or "Alternative method" section for sources you considered and rejected, with the reason.

## Step 8: Report back to the user

Summarize: the source and year, the tier and why, the 20/80 case, the county count, the min/median/max rate with county names, the population-weighted Statewide rate, the state's row and any flags from `cross_state_stats.py`, the statewide comparison, and any judgment calls or open questions. **Don't commit or push** unless the user asks. When they do, the repo convention is a feature branch per state (for example `git checkout -b ky`) and a PR to `main`.

## Updating a finished state to a newer year

Download the new source file next to the old one (don't overwrite it). Update the filename, `nrows`, and column letters in the script. Generate the new-year CSV and keep the old one. Update the README links, years, and access dates. Diff the old and new rates and flag any county that moved more than about 0.3 percentage points. If the state predates the 20/80 rule, report what applying it would do and ask the user whether to switch.
