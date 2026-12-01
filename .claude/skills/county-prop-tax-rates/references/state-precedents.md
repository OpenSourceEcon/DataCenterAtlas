# State precedents

How each state already in the repo was handled. Each state's `data/XX/README.md` and `code/XX/*.py` are the authoritative versions; this is a quick index for choosing a template. Status as of Dec. 2026. Re-check with `ls data/*/cnty_prop_tax_rates_*.csv`.

**Dec. 2026 redo.** Every finished state was redone under the 20/80 rule (see SKILL.md). Each now has the standard columns, `county_fips`, `pop_county`, and a population-weighted Statewide row, all built with `code/all/cnty_tools.py`. OK is the reference implementation. The cross-state statistics live in `data/all/cnty_prop_tax_rate_stats.csv`.

| State | Year | 20/80 case | Effect of the redo on county rates | Column renames | Pop-weighted statewide | Cross-state flags |
|---|---|---|---|---|---|---|
| CA | 2025 | 1 (unsecured roll taxed at full value at the secured rate, outside Prop 13) | none | `county` → `county_name`; published rate kept as `avg_tax_rate_pct` | 1.15% | none |
| FL | 2025 | 1 (TPP at 100% of just value, $25k exemption) | new standard file | — | 1.67% | none |
| GA | 2025 | 1 (all property at 40%) | **+1.54% of each rate**: 0.40 × levies/net AV replaces the homestead-adjusted FMV; old rate kept as `old_homestead_adj_eff_rate` | — | 1.29% | none |
| ID | 2025 | 1 ($250k business PP exemption is negligible) | none | `_2025` suffixes dropped; overall rate kept as `avg_all_prop_tax_pct` | 0.64% | Blaine (0.30%) below the log fence; real (resort county) |
| ME | 2024 | 1 (LD 713, P.L. 2025 ch. 768, removes data centers starting operations on or after Aug. 1, 2026 from BETE) | new standard file | — | 1.10% | none |
| NC | 2025 | 1 | Dec. 2026: special district rates added (fire/rescue to the unincorporated row, school districts to the towns they serve) and 120 double-counted cross-county rows removed; median +0.01 pt, a few counties −0.08 to −0.135 or +0.04 to +0.11 | old `avg_proptax_rate_by_cnty_nc_2025_2026.csv` kept unchanged (original method) | 0.89% (was 0.90%) | none |
| NV | 2027 | 1 (35% of taxable value for both) | **about 2× higher**: switched from third-party rates to the official Redbook (Dec. 2026; see the NV entry) | new file `cnty_prop_tax_rates_nv_2027.csv`; old 2025 file deleted | 1.09% (was 0.51%) | none (median z 0.33; was −1.08) |
| NY | 2025 | **3** (RPTL § 300: no tax on personal property) | **every rate × 0.2**, and (Dec. 2026) the source was fixed from county-government-only to all local levies: upstate real property rates rose 3–11× | `cnty_name` → `county_name`; old county-only rate kept as `cnty_only_full_val_tax_rate` | 0.48% (was 0.26%) | 9 low-rate counties below the log fence (expected for case 3); no state flag (z = −1.8) |
| OK | 2024 | 2 (real 11–13.5%, personal 10–15%) | none (built under the rule) | — | 1.27% | none |
| OR | 2025 | 1 | none (trailing spaces in four county names fixed) | `_2025` suffixes dropped | 0.90% | none |
| TX | 2025 | 1 (BPP at 100% of market value) | none | `avg_eff_prop_tax_rate_pct` → `avg_eff_prop_tax_pct`; levy ratio kept as `levy_per_txbl_val` | 1.90% | state flag (median z = 2.2); Throckmorton 3.64%, Willacy 3.06%, Knox 3.00% |
| UT | 2025 | 1 (≤$25k PP exemption only) | none (new standard file; script no longer rewrites its input) | old `avg_proptax_rate_by_cnty_ut_2025.csv` kept for `presentations/UT` | 0.98% | none |
| WA | 2025 | 1 | none | `_2025` suffixes dropped; Table 27 rate kept as `eff_rate_tab27_pct` | 0.83% | none |

## Finished: `cnty_prop_tax_rates_xx_YYYY.csv` exists

### CA: Tier A (published average tax rate)
- **Source:** CA Board of Equalization, "Property Tax Allocations (Table 14, 15)", `PropTaxGenPropTaxLevies.csv`.
- **Method:** Uses the "Average Tax Rate" column (total levies of county, city, school, and special districts ÷ net taxable assessed value). Reads only the first 58 rows, because later rows are prior years. The published value is a percent, so ÷100.
- **Notes:** Prop 13 (1% base rate, at most 2% annual growth in assessed value until sale) means assessed value lags FMV for long-held property, so the rate is a lower bound for new data centers, which are assessed at near-FMV.
- **Output columns:** `county, net_txbl_assessed_val, tot_prop_tax_alloc_levies, avg_eff_prop_tax_rate, avg_eff_prop_tax_pct`.

### GA: Tier B (levies ÷ assessed value converted to FMV)
- **Sources:** GA DOR "2025 Summary of Ad Valorem Taxes Levied Report.pdf" (county total levies, extracted to `county_tot_levies_ga_2025.csv`) and "Digest Export 4.6.26.xlsx" (rows with District Code 0 give the county "Total Assessed Value – M&O").
- **Method:** All property is assessed at 40% of FMV. The README assumes about 60% of value is residential, where the homestead exemption cuts the effective ratio to 39%: `FMV = 0.6·TAV/0.39 + 0.4·TAV/0.40`, then rate = levies ÷ FMV. The output also keeps the unadjusted `avg_prop_tax_rate` (levies ÷ assessed value).
- **Gotchas:** County names in the digest have typos (`ATKINS`, `HEARD KA`, `WHEELE`) and need title-casing with exceptions (`DeKalb`, `McDuffie`, `McIntosh`). The script asserts names match after the merge.
- **Rejected:** The millage-rate PDF, because it's unclear which rates stack and there are no weights.

### ID: Tier A (published overall average rate)
- **Source:** ID State Tax Commission, Chart VIII "2025 Average Property Tax Rates Based on Levied Amounts" (EPB00129 PDF), extracted to `EPB00129_12-04-2025.csv`.
- **Method:** Uses the overall (not urban or rural) average rate. Commercial property is assessed at 100% of market value; residential gets a homeowner's exemption (50%, capped at $125k).
- **Output columns:** keeps the urban and rural rates as intermediate columns.

### NV: Tier B on official data (Redbook average combined rate × 35%)
- **Source:** NV Department of Taxation, "Property Tax Rates for Nevada Local Governments, FY 2026-2027" (the "Redbook"), `FY-2026-2027-Tax-Levied-Revised-page-iii.pdf`, certified June 25, 2026. It's on the Department's Local Government Finance Publications page; a new edition is certified each June. FY 2026-27 is labeled 2027.
- **Extraction:** Page II ("Property Tax Distribution") gives assessed value and projected revenue for schools, counties, cities, towns, special districts, and the State by county → `FY-2026-2027-Tax-Levied_cnty_summary.csv`. Section E gives redevelopment agency incremental AV and the county each is excluded from → `FY-2026-2027-Tax-Levied_rda_incremental.csv`. The script asserts the printed totals.
- **Method:** τ = total projected revenue ÷ (AV + RDA incremental AV), because RDA revenue is in the special districts column but RDA value is excluded from county AV. Rate = 0.35 × τ for both classes (NRS 361.225; case 1). A new data center's taxable value ≈ cost, so this is the rate per dollar of market value. Sanity check: the maximum possible is 0.35 × 3.66% = 1.281% ($3.64 cap plus the 2-cent State levy outside it), which is Mineral County's rate.
- **Gotchas:** The computed τ matches the Redbook's published "Average Co. Wide Tax Rate" in 16 of 17 counties. Clark's published 2.9656 is below its components (3.0081), so use the components. Use *projected* revenue, not revenue net of the 3%/8% tax-cap abatement (page iii), because a new facility's first-year bill isn't capped.
- **History:** Until Dec. 2026, NV used Property Tax Explorer / Tax Foundation rates (Tier E). They were about half the official rates (0.51% vs. 1.09% statewide) because they reflect homeowners' bills (depreciated taxable value, 3% residential cap). An earlier official attempt (allowed revenue ÷ AV/0.35 × a statewide exemption ratio) gave implausible results and was dropped. **Lesson:** when official data look implausible, look for the state's own combined-rate publication (here the Redbook) before falling back to third-party rates.

### NY: Tier B (all local levies ÷ county taxable full value) plus a NYC special case
- **Sources:** (1) NY OSC `2025-local-governments.xlsx`: County tab ("Total County Tax Levy", "County Taxable Full Value" = denominator), City tab ("City Levy"), Town tab ("Total Tax Levy" + "Tax Levy for Fire District" + "Other Independent Special Districts"), Village tab ("Village Levy"). (2) NYS DTF data.ny.gov dataset `iq85-sdzs`, "Real Property Tax Rates Levy Data By Municipality," saved as `Real_Property_Tax_Rates_Levy_Data_By_Municipality_roll2021-2024.csv`, for **school district levies** (the OSC workbook has none).
- **Method:** τ_real = sum of all levies by county ÷ county taxable full value (full value = market value, so AR_real = 1). Case 3: rate = 0.2 × τ_real.
- **NYC:** all five boroughs get the City tab's City of New York rate (its levy includes schools; 25.7 mills).
- **Gotchas:**
  - Select DTF rows by **fiscal_year_ending** (2025), not roll_year. Westchester towns and a few others are on a different roll schedule, so their FYE 2025 rows are roll year 2023; filtering roll_year = 2024 drops 67 of Westchester's 72 segments. Fall back to a segment's latest year if FYE 2025 is missing (only Bronxville/Eastchester).
  - Sum only the DTF **school** levies: each row is a school-district segment of a town, and school levies are split by segment, but the county and municipal levy columns repeat the town's whole levy on every segment.
  - Check: segment full values implied by school levy ÷ full-value rate sum to within ~2% of OSC county full value.
  - Delinquent filers: City of Ithaca (use DTF FYE 2024 municipal levy, SWIS 500700); six small villages left out.
- **Validation:** NYS DTF's "Overall full-value tax rates by county (all taxing purposes)" stops at 2021. Our 2025 rates average 77% of the 2021 rates (58%–88%), consistent with levies capped at ~2%/yr while full values rose quickly.
- **History:** Until Dec. 2026 the County tab rate (county government levy only) was used for upstate counties, which understated rates 3–11×. **Lesson:** check that a published "county rate" covers every overlapping jurisdiction, and compare it with the state's all-purpose rate if one exists.
- **Known gaps:** NYC and Nassau tax classes at different rates (RPTL Art. 18), so the all-property average understates commercial rates there. IDA PILOTs are common (exemption slider).

### NC: Tier D (equal-weighted rows) with special districts
- **Sources:** NC DOR FY 2025-26 `2025-2026_Tax_Rates_&_Effective_Tax_Rates.xlsx` (county and municipal rates) and the full workbook `2025-2026_tax_rates.xlsx` (same rates plus a "Special District Rates" sheet: ~1,300 fire, rescue, school, and other districts, rates per $100). Both are linked from the DOR's "County and Municipal Property Tax Rates and Year of Most Recent Reappraisal" page; a new year is posted each summer.
- **Method:** equal-weighted mean over each county's "county only" row and municipality rows of (county + municipal + special district) rates. The county's average fire rate and average rescue/EMS rate go on the "county only" row. The 14 supplemental school districts are mapped by hand to the rows they serve (`SCHOOL_DIST_ROWS`; the script asserts the list is complete). Downtown, municipal service, beach, and other small-area districts are left out. Case 1, ÷100.
- **Gotchas:**
  - Keep only rows whose "Ratio / Appraisal County" equals the county group. Multi-county towns appear under every county they touch, each with the other county's rate, and all 120 are duplicates.
  - DOR county and municipal rates exclude special districts (workbook note 1).
  - Classify fire districts by name too: some are typed "Other Special Districts" (e.g., Davidson's FDs).
  - The new-file label is the tax year (Jan. 1, 2025 listing → 2025), not the FY end year.
- **Extra column:** `uninc_comb_rate_with_spec` (county + fire + rescue) is the rate where large sites usually are. Equal weighting gives the fire rate little weight in counties with many towns.

### OK: Tier B (millage × class assessment ratios, 20/80 data center weighting)
- **Source:** OTC Ad Valorem Division, "Ad Valorem Statistics 2024" (`2024StatBook.pdf`, the "Stat Book"), the newest edition published as of Dec. 2026, so the output is `cnty_prop_tax_rates_ok_2024.csv`. Look for newer editions at `.../publications/ad-valorem/YYYYStatBook.pdf` on the OTC Publications page.
- **Extraction:** The Stat Book is a 344-page PDF exported from Excel. Five tables were pulled with `pdftotext -layout` and a regex parser into `data/OK/2024StatBook_*.csv`: county effective millage rate (EMR), real and personal "Fractional Assessment Percentages Applied", gross commercial real property, gross commercial personal property, and net locally valued property. Every value column was checked against the PDF's printed TOTALS row. The parser itself isn't in the repo.
- **Method (first state built with the 20/80 rule; the reference implementation):** Every levy applies to all assessed value, so the tax rate is the same for both classes, τ = EMR (published in $ per $ of assessed value, e.g. 0.119506). Real and personal assessment ratios differ by county (real 11–13.5%, personal 10–15%; Oklahoma County uses 13.75% for personal). The rate weights the two classes 20% real / 80% personal: `rate = 0.2·AR_real·τ + 0.8·AR_pers·τ`. The shares are `REAL_SHARE` and `PERS_SHARE` at the top of the script.
- **Rejected:** The first version used commercial tax ÷ commercial fair cash value, which weights the classes by each county's existing commercial base (personal share 25–98%, often oil and gas equipment). The user replaced it with the fixed 20/80 data center mix. The old rate is kept as the comparison column `comm_wgt_eff_rate`, along with `all_net_eff_rate` (all property classes, net of exemptions).
- **Checks:** The published assessment ratios equal commercial AV ÷ FCV, and commercial tax ÷ AV equals EMR in every county. The script asserts both.
- **Gotchas:** The Stat Book spells Le Flore County "LeFlore". The OTC county numbers 01–77 follow Census FIPS order ("Mc" sorts before "Ma"), so FIPS = 40000 + 2·co_num − 1. Public service property, assessed at 22.85%, is excluded. The OTC "ADVAR" annual reports cover only manufacturing exemption reimbursements, not rates. OSU mill-levy PDFs sit behind a Cloudflare challenge that `curl` can't pass.
- **Incentives documented, not applied:** The five-year exemption in 68 O.S. § 2902 covers NAICS 5182 firms with ≥80% out-of-state revenue, and since 2021 only their real property (Google's Mayes County campus is grandfathered for personal property through 2036). Local Development Act exemptions run up to 25 years for 518210 under 62 O.S. § 860 (Stillwater/Google). Data center sales tax exemptions are in § 1357.

### OR: Tier A (rate on the base closest to market value)
- **Source:** OR DOR "FY 2024-25 Property Tax Statistics Detail Tables.xlsx", Table 1.6 (sheet `1.6`).
- **Method:** Uses "Average Tax Rate ($ per 1000) M5V Base", ÷1000. M5V (Measure 5 value) is close to real market value. **Not** the NAV-based rate, because Measure 50 caps NAV growth at 3% a year, so NAV sits far below market value.
- **Year:** FY 2024-25 is labeled `2025`.

### TX: Tier B (sum of levies across unit types ÷ county taxable value)
- **Sources:** TX Comptroller 2025 rates and levies workbooks for counties, school districts, cities, and special districts (four files).
- **Method:** Sum the `calculated_levy` column in all four files by `county_id`, then divide by the county unit's taxable value. Cities and special districts missing from a county are filled with 0.
- **Gotchas:** Strip the `" *"` flag from county names (e.g., `Culberson *`). County IDs 001–254 are alphabetical, and FIPS = 48000 + 2·id − 1.
- **Rejected:** The total-rates file (no geography to tell which rates stack).

### WA: Tier A (published levy ÷ value)
- **Source:** WA DOR "Property Tax Statistics 2025", `Table_27_2025.xlsx`, sheet "Effective Rates", column P (percent). The first 39 rows are counties; the statewide row is dropped.
- **Notes:** County assessment ratios run 75–96%, so a published levy ÷ value table is preferred over raw levy rates per $1,000 of assessed value.

## Partial work: build on it and read the README first

| State | What exists | What's missing / notes |
|---|---|---|
| **MT** | README stub only (no state levy for local purposes). | Everything. |
| **LA** | README stub only (64 parishes). | Everything. Use parish names without the "Parish" suffix. |

FL, ME, NC, and UT were finished in Dec. 2026; see the table at the top. FL is Tier C (total millage ÷ 1000; the script fixes "Dade" → Miami-Dade, "Saint Johns/Lucie" → St., and footnote digits such as "Orange1"). ME is Tier A (full value mill rates; it reads the extracted CSV because `xlrd` isn't installed). NC and UT are Tier D (equal-weighted averages, method unchanged).

## Non-county special cases in other states

- **AK:** Boroughs and census areas, and large unorganized areas with no local property tax. Use the Census county-equivalents. An unorganized area may legitimately have a rate near 0; document it.
- **CT:** No county government. The Census switched from 8 counties to 9 planning regions in 2022. Property tax is levied by 169 towns (the OPM publishes equalized mill rates by town). Ask the user whether to aggregate to the legacy counties or to the planning regions, and which weights to use (e.g., equalized net grand list).
- **RI:** No county government. Towns levy the tax. Aggregate the 39 municipalities to the 5 counties.
- **MA:** Several counties have no government. Municipal rates are published by the DLS. Aggregate municipalities to counties.
- **VA:** 95 counties plus 38 independent cities, all county-equivalents. Every independent city needs its own row. VA also has significant local data center incentives and a separate business TPP (computer equipment) rate. Document both.
- **HI:** 4 counties levy by property class (commercial and industrial rates differ from residential). Use the commercial or industrial class rate, and treat Kalawao County specially.
- **MD:** 23 counties plus Baltimore City.
- **MO:** 114 counties plus St. Louis City.
