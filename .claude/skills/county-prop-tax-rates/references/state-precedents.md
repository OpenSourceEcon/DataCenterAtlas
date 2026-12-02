# State precedents

How each state already in the repo was handled. Each state's `data/XX/README.md` and `code/XX/*.py` are the authoritative versions; this is a quick index for choosing a template. Status as of Dec. 2026. Re-check with `ls data/*/cnty_prop_tax_rates_*.csv`.

**Dec. 2026 redo.** AZ, CO, LA, MT, NM, and OH were added the same month, then AK, AL, AR, HI, MS, SC, and VA, then (Dec. 2) WY, SD, ND, MN, WI, IL, IN, MI, PA, VT, and NH, then (Dec. 2, built in parallel by one agent per state) CT, DE, IA, KS, KY, MD, MA, MO, NE, NJ, RI, TN, WV, and DC (bottom rows). With them all 50 states and DC are finished (51 jurisdictions, 3,144 county rows). Cross-state z-scores in the last 14 rows are from the 51-jurisdiction run; earlier rows cite the 37-state run, and no earlier state's county or state flag changed in the 51-jurisdiction run (the log fence moved from about 0.06%–15.3% to 0.07%–12.9%). Every finished state was redone under the 20/80 rule (see SKILL.md). Each now has the standard columns, `county_fips`, `pop_county`, and a population-weighted Statewide row, all built with `code/all/cnty_tools.py`. OK is the reference implementation. The cross-state statistics live in `data/all/cnty_prop_tax_rate_stats.csv`.

| State | Year | 20/80 case | Effect of the redo on county rates | Column renames | Pop-weighted statewide | Cross-state flags |
|---|---|---|---|---|---|---|
| CA | 2025 | 1 (unsecured roll taxed at full value at the secured rate, outside Prop 13) | none | `county` → `county_name`; published rate kept as `avg_tax_rate_pct` | 1.15% | none |
| FL | 2025 | 1 (TPP at 100% of just value, $25k exemption) | new standard file | — | 1.67% | none |
| GA | 2025 | 1 (all property at 40%) | **+1.54% of each rate**: 0.40 × levies/net AV replaces the homestead-adjusted FMV; old rate kept as `old_homestead_adj_eff_rate` | — | 1.29% | none |
| ID | 2025 | 1 ($250k business PP exemption is negligible) | none | `_2025` suffixes dropped; overall rate kept as `avg_all_prop_tax_pct` | 0.64% | Blaine (0.30%) below the log fence; real (resort county) |
| ME | 2024 | 1 (LD 713, P.L. 2025 ch. 768, removes data centers starting operations on or after Aug. 1, 2026 from BETE) | new standard file | — | 1.10% | none |
| NC | 2025 | 1 | Dec. 2026: special district rates added (fire/rescue to the unincorporated row, school districts to the towns they serve) and 120 double-counted cross-county rows removed; median +0.01 pt, a few counties −0.08 to −0.135 or +0.04 to +0.11 | old `avg_proptax_rate_by_cnty_nc_2025_2026.csv` kept unchanged (original method) | 0.89% (was 0.90%) | none |
| NV | 2027 | 1 (35% of taxable value for both) | **about 2× higher**: switched from third-party rates to the official Redbook (Dec. 2026; see the NV entry) | new file `cnty_prop_tax_rates_nv_2027.csv`; old 2025 file deleted | 1.09% (was 0.51%) | none (median z 0.33; was −1.08) |
| NY | 2025 | **3** (RPTL § 300: no tax on personal property) | **every rate × 0.2**, and (Dec. 2026) the source was fixed from county-government-only to all local levies: upstate real property rates rose 3–11× | `cnty_name` → `county_name`; old county-only rate kept as `cnty_only_full_val_tax_rate` | 0.48% (was 0.26%) | none in the 37-state run (z = −0.70) |
| OK | 2024 | 2 (real 11–13.5%, personal 10–15%) | none (built under the rule) | — | 1.27% | none |
| OR | 2025 | 1 | none (trailing spaces in four county names fixed) | `_2025` suffixes dropped | 0.90% | none |
| TX | 2025 | 1 (BPP at 100% of market value) | none | `avg_eff_prop_tax_rate_pct` → `avg_eff_prop_tax_pct`; levy ratio kept as `levy_per_txbl_val` | 1.90% | Throckmorton 3.64% (above 3.5%); no state flag in the 37-state run (z = 0.79) |
| UT | 2025 | 1 (≤$25k PP exemption only) | none (new standard file; script no longer rewrites its input) | old `avg_proptax_rate_by_cnty_ut_2025.csv` kept for `presentations/UT` | 0.98% | none |
| WA | 2025 | 1 | none | `_2025` suffixes dropped; Table 27 rate kept as `eff_rate_tab27_pct` | 0.83% | none |
| AZ | 2025 | 2 (class 1 at 16% for both; buildings on capped LPV) | new | — | 1.59% | none |
| CO | 2025 | 1 (nonresidential 27% for both) | new | — | 2.42% | none in the 37-state run (z = 1.10; was flagged at z = 2.28 before SC and VA were added) |
| LA | 2024 | 2 (real 14.5% = 10% land at 10% + 90% improvements at 15%; personal 15%) | new | — | 1.69% | none |
| MT | 2024 | 1 under class 17 (0.9% for all data center property; user decision Dec. 2026); standard classes would be case 2 | new | — | 0.53% | none in the 37-state run (z = −0.70) |
| NM | 2026 | 1 (1/3 for both, nonresidential rates) | new | — | 1.13% | none |
| OH | 2024 | **3** (general business TPP taxed at 0% since TY 2009) | new | — | 0.46% | none in the 37-state run (z = −0.85) |
| AK | 2025 | 2, with case 3 per municipality (AR_real = municipal A/V ratio; AR_pers = 1 where BPP taxed, 0 where exempt) | new | — | 0.82% | 16 counties: 8 no-tax areas at exactly 0, 3 census areas where only a small city levies, 5 boroughs that exempt BPP |
| AL | 2024 | 1 (Class II 20% for both) | new | — | 0.91% | none |
| AR | 2025 | 1 (20% for both) | new | — | 1.02% | none |
| HI | 2027 | **3** (counties tax real property only) | new | — | 0.23% | Maui, Kauai, Kalawao below 0.2% (real: lowest rates in the nation × case 3); no state flag in the 37-state run (z = −1.12) |
| MS | 2021 | 1 (Class II and III at 15%) | new | — | 1.92% | none |
| SC | 2025 | 2 (real 6%, BPP 10.5%) | new | — | 3.43% | **state flag** (z = 4.20) and 29 counties above 3.5%: Act 388 puts school operating mills on non-homestead property |
| VA | 2025 | 2 (AR = 1 for both; real rate vs. data center computer equipment TPP rate) | new | — | 2.78% | **state flag** (z = 2.81) and 37 counties above 3.5%, driven by TPP rates |
| WY | 2026 | 1 (9.5% for real and BPP; industrial 11.5% does not apply) | new | — | 0.65% | none (z = −0.48) |
| SD | 2024 | **3** (SDCL 10-4-6.1: personal property exempt) | new | — | 0.30% | Buffalo 0.195% (below 0.2%; no city, tiny county levy) |
| ND | 2025 | **3** (N.D.C.C. 57-02-08(25)) | new | — | 0.27% | 9 oil/coal counties below 0.2% (coal and oil taxes in lieu allow tiny levies) |
| MN | 2026 | **3** (Minn. Stat. 272.02 subd. 9, 272.03) | new | — | 0.61% | none (z = −0.57) |
| WI | 2025 | **3** (2023 Act 12, Wis. Stat. 70.111(28), from TY 2024) | new | — | 0.28% | 9 counties below 0.2% (northern lake/resort counties, Waukesha) |
| IL | 2024 | **3** (Ill. Const. art. IX § 5(c)) | new | — | 0.80% | none (z = −0.63) |
| IN | 2026 | 1 (100% of true tax value for both; 3% circuit breaker) | new | — | 2.44% | none (z = 1.44) |
| MI | 2025 | 2 (50% for both; commercial PP exempt from 12 school operating mills) | new | — | 2.31% | none (z = 1.23) |
| PA | 2026 | **3** (no TPP tax) | new | — | 0.27% | 9 small counties below 0.2% (real rate ≈ 0.9% × 0.2) |
| VT | 2026 | 2 (M&E exempt from the education tax; taxed at municipal rates in the 42 towns that haven't voted to exempt it) | new | — | 0.57% | none (z = −0.79) |
| NH | 2025 | **3** (RSA 72:6: real estate only) | new | — | 0.28% | Carroll 0.15% (below 0.2%; resort towns; inside the case 3 peer fence) |
| CT | 2026 | 2 (both classes at 70% and the same mill rate by law; real stays at last-revaluation value, CIP sales ratio ~55%) | new | — | 2.05% | none (z = 0.98) |
| DE | 2026 | **3** (9 Del. C. § 8103: no personal property tax) | new | — | 0.19% | Kent 0.119% (below 0.2%) and Sussex 0.058% (below the full fence and the case 3 peer fence: real, lowest-rate resort county); no state flag (z = −1.23) |
| IA | 2027 | **3** (Iowa Code 427A.2: no personal property tax) | new | — | 0.65% | none (z = −0.59) |
| KS | 2025 | **3** (K.S.A. 79-223: post-2006 C&I M&E exempt) | new | — | 0.67% | none (z = −0.39); highest case 3 state |
| KY | 2025 | 2 (100% FCV for both; state 10.6¢ real vs. 45¢ computer equipment; separate local real/tangible rates) | new | — | 1.46% | none (z = 0.39) |
| MD | 2027 | 2 (AR = 1; personal rate ≈ 2.5× county real, no State personal rate; 7 counties exempt all business PP by local law, built in by user decision) | new | — | 2.61% | Baltimore city 4.97% (above 3.5%; $5.62 PP rate); no state flag (z = 1.61) |
| MA | 2026 | 2 in form, effectively 1 (equipment taxed at the CIP rate at full value) | new | — | 1.91% | none (z = 0.84) |
| MO | 2025 | 2 (commercial real 32% + county surtax from the Show-Me Institute 2022 map, user decision; personal 33⅓%) | new | — | 2.27% | none (z = 1.01) |
| NE | 2025 | 1 (100% of actual value / net book value; real property statement credits make τ_real < τ_pers) | new | — | 1.60% | none (z = 0.15) |
| NJ | 2025 | **3** (N.J.S.A. 54:4-1: business TPP untaxed except local telephone) | new (Oct. 1, 2025 equalization ratios, user decision) | — | 0.37% | Cape May 0.183% (below 0.2%; shore resort towns; inside the case 3 peer fence); no state flag (z = −0.86) |
| RI | 2026 | 2 (AR = 1; COMM rate vs. much higher Class 3 TPP rate) | new | — | 3.45% | Kent 3.52% and Providence 4.24% (above 3.5%; high TPP rates); no state flag (z = 0.47) |
| TN | 2025 | 2 (I&C real 40%, I&C TPP 30%, both × SBOE appraisal ratio, user decision; same rate) | new | — | 0.82% | none (z = −0.59) |
| WV | 2026 | 2 (AR_real 0.60; AR_pers 0.60 × 5% salvage under § 11-6J; user decision Dec. 2026) | new | — | 0.33% | 8 counties just below 0.2% (no excess levies × salvage); no state flag (z = −0.96) |
| DC | 2027 | 2 (AR = 1; Class 2 $1.89 whole-value tier vs. $3.40 personal property) | new | — | 3.10% | **state flag** (z = 2.64): single urban jurisdiction with a high equipment rate; inside the county fence and below 3.5% |

## Finished: `cnty_prop_tax_rates_xx_YYYY.csv` exists

### AZ: Tier B (ADOR average total rate × class 1 ratio, LPV-adjusted for buildings)
- **Source:** ADOR "State and County Abstract of the Assessment Roll" (`PROPERTY_AbstractAssessmentRoll.pdf`, overwritten at the same URL every year; save each year's copy). Page VII has the average primary + secondary rates by county (per $100 of net assessed value, all jurisdictions; no state levy since 2022). County legal-class pages give class 01.12 (commercial real) and 01.13 (commercial personal) LPV and FCV. `code/AZ/az_extract_pdfs.py` rebuilds the extracted CSVs.
- **Method:** class 1 ratio 16% (TY 2025; 15.5% in 2026, 15% from 2027, A.R.S. § 42-15001). Real AR = 0.16 × the county's class 01.12 LPV/FCV, because new construction's LPV is set comparable to similar property (§ 42-13302). Personal AR = 0.16 (LPV = FCV).
- **Gotchas:** Yavapai's printed total ≠ its components. Greenlee is low because mines dominate. The BPP exemption ($270k–$535k) is negligible for a data center. The unadjusted rate is kept as `rate_no_lpv_adj`.

### CO: Tier B (revenue ÷ assessed value, school and local split, × 27%)
- **Source:** DPT "Annual Report to the Governor and the General Assembly" (2025 = 55th), linked from dpt.colorado.gov/annual-reports to Google Drive. DPT returns 403 to WebFetch; use curl with a browser user-agent.
- **Method:** τ = non-school revenue ÷ local-government AV + school revenue ÷ school AV, because from 2025 residential AV differs for school levies. Rate = 0.27 × τ (nonresidential ratio, HB24B-1001). The ratio falls to 26%/25% in 2026 and 25% from 2027; recheck each year.
- **Gotchas:** the DPT average-levy table double-counts Broomfield's levy, so use the revenue table. Dolores's school revenue conflicts across three tables. The published "Total Average County Levy" overstates the nonresidential levy by about 2%.
- **State flag** (z ≈ 2.3) before SC and VA were added; none in the 37-state run (z = 1.10). The high rate is real: classified state.

### LA: Tier B (parish local taxes ÷ taxable value × blended ratio)
- **Source:** Louisiana Tax Commission Annual Report 2024 (`stax.latax.la.gov/API/v1/UploadDocuments/<id>`). Tables 41, 42, and 47–48 and Part II tax items. Orleans runs a year ahead.
- **Method:** τ = Table 42 total taxes ÷ Table 48 taxable value (net of homestead), which reproduces Table 47 parishwide millage. Real AR = 0.1 × 10% + 0.9 × 15% = 14.5%; personal AR = 15% (Const. art. VII § 18). Rate = 0.149 × τ.
- **Gotcha:** the LTC report covers only taxes on the parish roll, so many city taxes are missing. They were added from the Census 2022 Census of Governments unit file (city property tax), the Lafayette Parish Assessor report, and estimates for Baton Rouge fire and transit (about 2.8% of taxes). The LTC-only rate is kept as `ltc_only_avg_eff_rate`. The Census zip is gitignored; the extracted LA rows CSV is saved.

### MT: Tier B (commercial average mills × class 17 ratio)
- **Source:** MT DOR Biennial Report (July 2022 – June 2024), Appendix: County Summaries, TY 2024. Commercial taxes ÷ commercial taxable value = average commercial mills (all jurisdictions, including the 95 state school and 6 university mills). The user's stub said "no state property tax"; that was wrong and has been corrected.
- **Method (user decision, Dec. 2026):** a qualified data center is class 17 (MCA 15-6-162), taxed at 0.9% of market value on all property, so rate = 0.009 × τ (case 1). The standard-class rate (1.89% class 4 commercial, 3% class 8 equipment above $7M) is kept as `std_class_eff_rate`.
- **Check:** the one class 17 facility in TY 2024 (Silver Bow) paid 0.55%; our Silver Bow rate is 0.54%.

### NM: Tier B (value-weighted nonresidential rates ÷ 3)
- **Source:** NM DFA Local Government Division "Certificates of Property Tax Rates," TY 2026 (33 county xlsx files, posted each September; some are revised later). "Property Tax Facts" is used only for comparison.
- **Method:** the county rate is the nonresidential rate of each tax district weighted by its net taxable value, ÷ 3 (1/3 assessment, case 1).
- **Decided Dec. 2026 (user): leave out other taxing entities.** "other taxing entities" (conservancy, flood control, soil and water) are listed on whole tax districts but cover only parts of them, which implies $316M against DFA's roughly $102M. The main rate uses the core levies, and the Grand Total is kept as `nonres_grand_rate_mills` (an upper bound; up to 27% higher).

### OH: Tier A (published county Class II effective rate × 35% × 0.2)
- **Source:** ODT Annual Report (FY 2025), Data Appendix Table 45: TY 2024 Class II effective rates by county, after HB 920 reduction factors and before credits. The older PR-6 series stopped at TY 2017.
- **Method:** case 3. General business TPP has been taxed at 0% since TY 2009 (R.C. 5711.22(G)(5)). Rate = 0.2 × 0.35 × Class II mills / 1000.
- **Check:** the Class II value-weighted average equals ODT's printed 66.69 mills.

### AK: Tier B (OSA effective mills + city levies, by municipality)
- **Source:** DCCED Office of the State Assessor, "Alaska Taxable 2025" (PDF via the DCCED ViewFile URL; the landing page has a captcha). Its tables are **images**: no text layer and no OCR in this environment, so Tables 1A, 2, and 4A/4B were transcribed by hand from `pdftoppm -r 200` images and asserted against every printed total.
- **Method:** boroughs use Table 2's effective mill rate (borough-wide taxes ÷ taxable value) plus city levies inside the borough (Table 1A collections ÷ borough AV). AR_real = the municipality's A/V sales ratio; AR_pers = 1 if it assesses personal property, else 0 (FNSB, Mat-Su, Haines, Petersburg, Skagway, Wrangell, Yakutat, Cordova, Craig, Nenana, Valdez exempt BPP). Census areas: population-weighted taxing cities, 0 elsewhere. The AS 43.56 oil and gas levy is excluded.
- **Gotchas:** 8 county-equivalents have no property tax → rate exactly 0; `validate_cnty_df(..., allow_zero=NO_TAX)` (added Dec. 2026) and `cross_state_stats.py` leaves zeros out of the log fence. Anchorage's Table 1A property tax ($956.8M, verified on the page image) implies 22.7 mills, far above the OSA's 14.13 effective mills; the OSA rate is used. Use FIPS, not names (Chugach 02063, Copper River 02066).

### AL: Tier B (collections ÷ net assessed value, by level, × 20%)
- **Source:** ALDOR "2025 Annual Report" (TY 2024: Oct. 1, 2023 lien date), Property Tax Division tables: net assessed values and net collections after all exemptions split State/County/School/Municipal, abatements, AV by class. `code/AL/al_extract_pdfs.py`. The ALDOR "Millage Rates" PDF (Oct. 2026) is a cross-check only (no values, no district boundaries).
- **Method:** τ = C_state/AV_state + C_county/AV_county + C_school/AV_school + (C_muni/AV_muni)·(AV_muni/AV_county). Each level's own AV keeps homestead exemptions and abatements out of the denominator. Rate = 0.20 τ.
- **Gotchas:** collections, not levies (no levy table). Abatements (Code ch. 40-9B; data processing centers, local and discretionary, school levies can't be abated) are info columns only (`abated_av_share`; Jackson 27% from Google). **User decision (Dec. 2026): abatements stay out of the rate**; the web tool's exemption slider handles them. This is the general test in SKILL.md.

### AR: Tier D (state-published equal-weighted average millage × 20%)
- **Source:** DFA Assessment Coordination Division, "2025 Millage Report (2026 Collections)", the Oct. 21, 2026 **revision** (changes 10 counties vs. the March edition). Section I "Average Overall Total" = equal-weighted mean of every school × city/rural row, fringe districts included. `code/AR/ar_extract_pdfs.py`.
- **Method:** rate = 0.20 × mills/1000. No levy-by-county table exists, so Tier B is impossible. Comparison: DESE "Statewide Assessment Report" AV-weighted school millage (`alt_av_wtd_school_eff_rate`), within ±12% everywhere (asserted).
- **Gotchas:** special districts charge flat dues, not millage. Act 9 bond PILOTs (≥35% of tax) are negotiated: not applied.

### HI: Tier C (county industrial class rate, case 3)
- **Source:** City & County of Honolulu Real Property Assessment Division, "2026-27 Statewide Reports" (rate table + state and four county valuation reports). FY July 2026–June 2027 → labeled 2027. `code/HI/hi_extract_pdfs.py`.
- **Method:** rate = 0.2 × industrial rate/1000 (AR_real = 1; no personal property tax, HI Const. art. VIII §3). Commercial = industrial except Maui ($6.05 vs $7.05); commercial kept as comparison. Kalawao gets Maui's rates (HRS §4-1(2)).
- **Gotchas:** don't use taxes ÷ gross value (4–16% of C&I value is exempt). The Statewide row's population-weighted valuation columns are meaningless.

### MS: Tier B (Census COG local property tax + homestead loss ÷ DOR assessed value × 15%)
- **Source:** MS DOR "Annual Report FY 2022" (calendar-year 2021 roll: AV by class, fee-in-lieu AV, homestead loss) + Census 2022 Census of Governments Individual Unit File (property tax by unit; zip is gitignored, extract saved as CSV, as for LA). DOR "Combined Millage Rate Schedules.xlsx" (2024-25) is a check and comparison only. `code/MS/ms_extract_sources.py`.
- **Method:** τ = (local property tax + homestead tax loss) ÷ (AV − fee-in-lieu AV + school-only value share). Rate = 0.15 τ. Multi-county units allocated (by AV or cultivatable land); drainage districts (per-acre) dropped; Kemper, Choctaw, Jefferson overridden with DOR millage.
- **Gotchas:** **data year 2021** because DOR publishes no county levy totals; 2021 is the newest year where Census taxes and DOR AV align. Average county millage barely moved through 2024-25. **User decision (Dec. 2026): keep 2021 with all levies** rather than the 2024-25 county + school millage (`dor_avg_mills_2024_25_rate`, which misses city and special district levies).

### SC: Tier D weighted (county association millage compilation × 6% / 10.5%)
- **Source:** SC Association of Counties, "2025 South Carolina Property Tax Rates by County" (from the 46 auditors; RFA links to it because no state agency publishes all-jurisdiction millage) + RFA "Estimated Value of One Mill, TY 2024" (non-owner-occupied school district AV, for weights) + Census subcounty populations (`sub-est2025_45.csv`). `code/SC/sc_extract_pdfs.py`.
- **Method:** τ = county + AV-weighted school (operating + debt; commercial pays school operating under Act 388) + population-weighted municipal + special districts by coverage. Rate = 0.2·0.06·τ + 0.8·0.105·τ = 0.096 τ (§12-43-220; data centers are merchants, not manufacturers).
- **Gotchas:** highest state (median 3.74%); the check is DOR's statewide average 349.8 mills vs. our 356.9. Nearly every large SC data center has a negotiated FILOT (6% or 4% ratio); kept as `filot_6pct_eff_rate`, not applied. **User decision (Dec. 2026): keep the statutory rate** (negotiated deals are never built in).

### VA: Tier C/D (Virginia Tax local rates; real rate + data center computer equipment TPP rate)
- **Source:** Virginia Tax, "Tax Rates for County, City, Town, and Districts, TY 2025" (Tables 1–5), "Assessment/Sales Ratio Study TY 2025", JLARC Report 598 (2024), locality documents for data center equipment rates, Census subcounty populations for towns. `code/VA/va_extract_pdfs.py`.
- **Method:** τ_real = county/city rate + countywide districts + C&I add-on (§58.1-3221.3: Fairfax and Arlington only; Virginia Tax's $0.013 for Arlington replaced with $0.125) + population-weighted town rates. τ_pers = the separate data center computer equipment rate (§58.1-3506(A)(43); 23 localities hard-coded with sources) else the general business TPP rate. AR = 1 for both. Comparison columns: general TPP rate, sales-ratio-adjusted real, no towns, `avg_eff_rate_ar_pers_0_6`.
- **Gotchas:** 133 rows (95 counties + 38 cities; Census-style names "Fairfax" and "Alexandria city"). Partial-area districts (Route 28, Dulles Rail) left out. AR_pers = 1 treats Virginia's steep cost-percentage schedules as market value (§58.1-3503), as in TX and FL. **User decision (Dec. 2026): keep AR_pers = 1**; the 0.6 version is a comparison column only.

### WY: Tier B (DOR total taxes levied ÷ total assessed value × 9.5%)
- **Source:** WY DOR "2026 DoR Annual Report" (Sept. 29, 2026; TY 2026), linked from revenue.wyo.gov/annual-reports to Google Drive. Tables "Grand Total All Taxes Levied" (p. 28), "Comparison of State and Local Assessed Valuation" (p. 19), "Locally Assessed Valuations" (p. 10). `code/WY/wy_extract_pdfs.py`, asserted against the printed totals.
- **Method:** τ = all taxes levied (county, municipal, special districts, education incl. the 12-mill foundation and 6-mill county school levies, community college) ÷ state + locally assessed value. Rate = 0.095 τ: data centers are "all other property" at 9.5% (W.S. 39-13-103(b)(iii)), not industrial (11.5%, kept as `industrial_eff_rate`).
- **Gotchas:** DOR's printed "Average Mill Levy" is a simple mean of county figures (kept as `dor_avg_mill_eff_rate`). Mineral value (48% of AV) pulls τ low for in-town sites in Campbell, Converse, Sublette. Draft bill 27LSO-0111 would make data centers industrial (+21%). Only the data center sales tax exemption exists (39-15-105(a)(viii)(S)).

### SD: Tier B ("Other" class taxes ÷ "Other" taxable value × 0.85, case 3)
- **Source:** SD DOR "Property Tax Statistical Report, FY 2024" (Dec. 17, 2025; taxes payable 2024). County pages give taxable value and taxes by class inside/outside cities; municipal levy tables. `code/SD/sd_extract_pdfs.py`.
- **Method:** τ = "Other" (commercial, utility, non-owner-occupied residential; pays the school non-ag levy) taxes ÷ "Other" taxable value. AR_real = 0.85 (SDCL 10-13-37). Rate = 0.2 × 0.85 × τ. Check: value-weighted 17.22 mills vs. DOR's 17.20; 1.46% vs. DOR's 1.44% "Other" effective rate.
- **Gotchas:** county pages don't sum to the state summary. Rates rebuilt from published levies; where page and levy rates differ by >15% (Hamlin, Hand, Jerauld, McPherson, Tripp, Union) the levy rate is used. Inside-city "Other" pays ~18.4 mills vs. ~15.2 outside (both kept). The school non-ag cap falls for taxes payable 2027. SDCL 10-6-137 discretionary formulas are county-adopted: out.

### ND: Tier B (commercial taxes levied ÷ commercial taxable value × 5%, case 3)
- **Source:** ND Office of State Tax Commissioner, "2025 Property Tax Statistical Report" (June 2026; taxes levied 2025, payable 2026) and its companion Excel file (no PDF extraction needed).
- **Method:** mills = (rural + city commercial taxes levied, Table 5, + TIF taxes allocated by city commercial share) ÷ commercial taxable value (Table 1). AR_real = 50% × 10% = 0.05 (N.D.C.C. 57-02-01, 57-02-27). Rate = 0.2 × 0.05 × mills/1000. "Taxes levied" are before the primary residence/homestead credits.
- **Gotchas:** 86% of commercial tax is city tax, so rural sites pay less than the county average. Oil and coal counties (Billings, Dunn, McKenzie, Mountrail) levy few mills because production taxes stand in. 40-57.1 new-business exemptions and Renaissance zones are local: out.

### MN: Tier A adjusted (DOR C/I effective rate converted to the marginal 2% class rate, case 3)
- **Source:** MN DOR "Property Tax History Data" "Download All Data" workbook (taxes payable 2026), plus "State General Property Tax History" (state C/I levy rate 28.313%). The workbook is 76 MB and **gitignored**; `code/MN/mn_extract_xlsx.py` saves the 87 county rows as `data-portal-excel_county_2026.csv` (asserted against state totals), which the analysis reads.
- **Method:** DOR's commercial/industrial effective rate (net tax ÷ EMV; all levies, fiscal disparities, TIF, referendum, state levy, credits) is reproduced, then converted to the marginal dollar of a large property: real rate = 0.02 × local rate + 0.02 × state rate + referendum market rate (raises rates 1.04–1.19×). DOR's average-parcel rate kept as `ci_avg_eff_rate`. Rate = 0.2 × real rate.
- **Gotchas:** the border city credit (273.1398) is automatic for C/I property, so it stays in (Clay is low). The state-levy share of C/I tax capacity is estimated statewide (0.888).

### WI: Tier A (DOR net effective full-value rate, case 3)
- **Source:** WI DOR "2025 Town, Village and City Taxes" (`tvc25.xlsx`, sheet "Municipal Data", and `tvc25.PDF`), June 2026; taxes levied 2025.
- **Method:** τ = (total tax − School Levy Tax Credit) ÷ full value incl. TIF, summed over 1,913 districts by county; matches DOR's printed county rates to 5 decimals. Rate = 0.2 × τ (personal property exempt from TY 2024; computers already exempt, 70.11(39)).
- **Gotchas:** the School Levy Tax Credit is automatic for all taxable real estate by value (79.10(4)), so it passes the incentive test and the net rate is used; gross kept as a comparison. Lottery and first-dollar credits (residential) excluded, as in DOR's rate.

### IL: Tier B (commercial taxes extended ÷ commercial EAV × EAV/market ratio, case 3)
- **Source:** IDOR "Property Tax Statistics" TY 2024 (Table 11 commercial extensions, Table 15 commercial EAV, Table 8 rates as a check), IDOR Sales Ratio Table 3 (2024 equalization factors and assessment levels; PDF, `code/IL/il_extract_pdfs.py`), Cook County Assessor class codes.
- **Method:** τ = commercial extensions ÷ commercial EAV (matches Table 8 within 0.005 pts). EAV/FMV = IDOR's equalized level outside Cook (≈ 1/3); Cook = 0.25 × 3.0355 = 0.759. Rate = 0.2 × ratio × τ.
- **Gotchas:** Cook (1.17%) is about twice downstate because of its 25% commercial level times the multiplier; a 33⅓% Cook alternative and an industrial-class version are comparison columns. IDOR Table 1's 2024 total EAV is misaligned for Macon–McLean: not used. Enterprise zones, §18-165 abatements, Cook 6b/7/8 classes: out.

### IN: Tier B from district rates (3% circuit breaker applied district by district)
- **Source:** DLGF, taxes payable 2026: Certified Tax Rates by District and by District/Unit (fund), Certified Budget/Levy/CNAV (cross-check), and Gateway "Certification of Net Assessed Values by District" CSVs for 92 counties (`code/IN/in_download_cnav.py`).
- **Method:** per district, rate = min(non-referendum rate, 3%) + referendum rate (referendum levies are outside the cap). Real class weighted by 3%-class real value, personal by business personal property value (both incl. TIF). AR = 1 for both (true tax value; the 30% floor is gone for equipment placed in service after 2025). Case 1 in law; class rates differ only through weights.
- **Gotchas:** cap binds in 245 districts (Gary 8.10% gross) and lowers the statewide rate from 2.66% to 2.44%. St. Joseph tops 3% from South Bend referendum levies. Local income tax property tax relief credits for nonresidential property not applied (slightly high). IC 6-1.1-12.1 abatements and 6-1.1-10-44 equipment exemptions are local: out.

### MI: Tier B (Treasury CIU levies ÷ CIU taxable value, SET-adjusted, × 50%)
- **Source:** MI Treasury "2025 Commercial, Industrial and Utility Property Tax Report" (Form 2825, Mar. 2026); the all-class Ad Valorem levy report for comparison. Both PDF; `code/MI/mi_extract_pdfs.py`.
- **Method:** s = SET ÷ (0.006 × taxable value) is the share paying the SET/school operating mills; τ_full = levy ÷ TV + 24 mills × (1 − s) (industrial PP and Renaissance Zones pay neither). New property enters at TV = SEV = 50% of market. Data center equipment is commercial personal property (211.34c), exempt from 12 of 18 school operating mills (380.1211(4), automatic). Rate = 0.1 τ_full + 0.4 (τ_full − 12 mills).
- **Gotchas:** industrial-PP version kept as `ipp_avg_eff_rate` (~0.48 pts lower). Presque Isle village levy filled from printed totals. PA 198 IFT, PA 328, Renaissance Zones, brownfield TIF: out. The 2024 data center sales tax law has no property break.

### PA: Tier B (segment millage × STEB CLR, case 3)
- **Source:** STEB 2025 Market Value Report (2,627 school district × municipality segments, assessed values as weights), STEB 2025 common level ratios (PDF), DCED Municipal Statistics county and municipal millage (.xls, read with a stdlib reader in `code/PA/pa_extract_xls.py` because `xlrd` isn't installed), PDE school millage FY 2025-26, PDE AFR revenues FY 2024-25 (check). Labeled 2026 (FY end).
- **Method:** county τ = assessed-value-weighted mean over segments of county + municipal + school millage; real rate = τ × CLR; rate = 0.2 × real rate. CLR (assessed ÷ sale price) rather than STEB market value, which lags sales (STEB-based version kept, ~1.66× higher).
- **Gotchas:** Crawford Central SD's published 11.795 mills would raise only 24% of its collections. **User decision (Dec. 2026): keep the lower published millage** (scaling to the median ratio would raise Crawford from 0.219% to 0.270%). DCED unit fixes for Scranton, Wilkes-Barre, Noyes Twp. Pittsburgh and Scranton schools tax on calendar years. LERTA, KOZ, TIF: out.

### VT: Tier B/D hybrid (town rates × C+I assessment ratio, weighted by C+I equalized value)
- **Source:** VT Department of Taxes PVR "Annual Report Data: 2025" Excel files (tax rates, effective rates, grand lists by category, personal property taxation by town); PVR 2026 Annual Report PDF for checks. Labeled 2026 (FY2026 bills).
- **Method:** per town, real = (nonhomestead education + municipal + local agreement + coverage-weighted district rates) × C+I listed/equalized ratio; personal = municipal + local agreement + district rate (ratio 1) in the 42 towns that tax M&E, else 0 (education tax excludes M&E, 32 V.S.A. § 5401(10)(D); towns may exempt by vote, § 3849). County = C+I-equalized-value-weighted mean.
- **Gotchas:** county taxes are inside municipal rates. Town M&E exemption votes cover all business equipment in the town, so they are treated as structural (like AK borough BPP exemptions); stabilization agreements and TIF are out. Weighting by total value gives 0.49% statewide vs. 0.57%. The host town matters more than the county.

### NH: Tier A (DRA full value tax rate, case 3)
- **Source:** NH DRA "Equalization Survey Including Utilities" (2025, PDF) from the DRA's 2025 Equalization Reports page, plus "2025 Municipal Tax Rates" (PDF, Internet Archive capture) for the rate components. **revenue.nh.gov returns 403 to all scripted requests**, so the user downloaded the survey by hand. `code/NH/nh_extract_pdfs.py` parses both PDFs.
- **Method:** county τ = equalized-value-weighted mean of town full value rates (all municipal, county, state education, local school taxes ÷ equalized value incl. utilities). Rate = 0.2 × τ.
- **Gotchas:** the survey PDF has **no Belknap County section**; the 11 places no county section lists are assigned to Belknap (asserted against the town list and Belknap's printed total). Survey names drop apostrophes ("Beans Grant") and abbreviate "Thom. & Mes. Purchase". Six unincorporated Coos places with zero rates are left out. Village districts are left out (no values or boundaries). The "Tables by County" workbook has no equalized values: not needed. The first build used the 2024 Excel survey (statewide 0.278% vs. 0.277% for 2025); the 2024 files were deleted.

### CT: Tier B (town + district levies by coverage × CIP sales ratio / 70%, equalized-value-weighted to 9 planning regions)
- **Source:** OPM on data.ct.gov: "Mill Rates for FY 2014-2027" (emyx-j53e), "Tax Levy by Municipality and Special Tax District, FY 2019-2027" (he33-brru), "Equalized Net Grand List by Town (2011-2024 GL)" (8rr8-a322); MFI totals (ryvc-y5rf) for the check; Census `sub-est2025_9.csv` maps 169 towns to planning regions 09110–09190. FY 2026 (2024 GL), labeled 2026; FY 2027 rates exist but the 2025 ENGL doesn't yet.
- **Method:** per town, real mills = all real levies (town + ~350 districts) ÷ base AV (base levy ÷ base rate), so districts are weighted by coverage; personal mills = town rate × all PP levies ÷ town PP levy. AR_real = OPM's sales-based CIP ratio (real property held at last-revaluation value; median 55%); AR_pers = 0.70 (valued annually). Case 2. Regions = towns weighted by total equalized net grand list (CIP-weighted version kept). **User decision (Dec. 2026): 9 planning regions, not the 8 historical counties.**
- **Gotchas:** Stamford's and Norwalk's town rows are personal property rates (27.17, 32.00 mills); real property pays district rates, and Meriden District 2 is an alternative total (`ALT_TOTAL_ROWS`). The ENGL file has a "Total" row. Rebuilt FY 2023 equalized mill rate 16.90 vs. OPM's 16.82. CGS 32-286 data center exemptions need a DECD agreement and host fee agreement: out.

### DE: Tier B/D hybrid (county + school + municipal rates per $100, non-residential, AR = 1, case 3)
- **Source:** DDOE "Assessment and Tax Rates – Delaware Public Schools 2025-26" (Table 1 residential and non-residential rates; page 1 assessed values by district part), NCC 2025-2026 rate sheet (Sept. 2025 revision), Kent Levy Court and Sussex FY 2026 rates (web pages, hard-coded), Census 2022 COG municipal property tax, Census `sub-est2025_10.csv`. DDOE and newcastlede.gov block scripts: PDFs came from Internet Archive captures. `code/DE/de_extract_sources.py`.
- **Method:** τ = county rate (NCC population-weighted over its 16 tax districts) + Kent library tax + non-residential-AV-weighted school + vo-tech + crossing guard rates + municipal FY 2022 levies ÷ county AV. AR = 1 (100% of FMV at the 2023/2024 reassessment dates, 9 Del. C. § 8306). No personal property tax (§ 8103): rate = 0.2 τ/100. Labeled 2026 (FY 2025-26).
- **Gotchas:** NCC school districts split rates under HB 242 of 2025 (non-residential ≈ 1.7–2× residential); use non-residential (`res_avg_eff_rate` kept). Use Table 1, not Table 6 (capitation taxes). Milford, Smyrna, Woodbridge, Polytech cross county lines: assign parts geographically. No ratio study; `hpi_adj_avg_eff_rate` is 4–9% lower. Sussex (0.058%) is the one county outside even the case 3 peer fence: real.

### IA: Tier B (tax district consolidated rates weighted by commercial taxable value × 90%, case 3)
- **Source:** IA DOM Iowa Data Hub dataset 909 "Tax District Property Valuation Data" (valuation year 2025) and dataset 934 "Consolidated Property Tax Rates … by Tax District" (FY 2027, labeled 2027). Both downloads are zips of all years (51 MB and 60 MB, gitignored by `*.zip`); `code/IA/ia_extract_zips.py` saves the rows used.
- **Method:** τ = commercial-taxable-value-weighted mean of district consolidated rates. AR_real = 0.90 (441.21(5)(b)(2): 90% above $150k per property unit; the Business Property Tax Credit, ch. 426C, was repealed July 2024). Rate = 0.2 × 0.9 × τ/1000. No personal property tax (427A.2).
- **Gotchas:** 909's rate for TIF *increment* districts is only the reserved rate, so take 934's full `consolidated_rate` (asserted). 934's county field is wrong for 134 districts: link by district number. 335 "city exempt" districts (0.1%) excluded. Rural commercial ~26% lower (column kept). Check: all-property $32.35 vs. LSA's FY 2026 $32.42.

### KS: Tier B (all district taxes ÷ assessed value, 20-mill school levy restored, × 25%, case 3)
- **Source:** KDOR PVD "2025 Real and Personal Property Value and Tax Summary," one PDF per county + Statewide (`ksrevenue.gov/PVDMAPS/<County>.pdf`; TY 2025), saved in `data/KS/PVDMAPS/`; PVD Table IV average levies (rural/urban) for checks. `code/KS/ks_extract_pdfs.py`. The "Statistical Report" is email-only.
- **Method:** comm mills = (Σ district taxes − "UNFD General") ÷ AV + 20, because homes are exempt from the 20-mill school levy on $75k (79-201x) and commercial isn't. AR_real = 0.25 (Const. art. 11 §1). Case 3: post-June 2006 C&I M&E exempt (79-223). Rate = 0.05 × mills/1000.
- **Gotchas:** PVD county numbers are strictly alphabetical (Marion, Marshall, McPherson): merge by name. State levy = exactly 1.5 mills checks the AV base. SB 35 repeals the 1.5 state mills from TY 2026 (`ty2026_no_state_levy_rate`). All-property district weighting; urban version ≈ 1.16× (kept). SB 98 (2025) is sales tax only; IRBs, art. 11 §13, NRP: out.

### KY: Tier D weighted (Rate Book statutory rates by district, population-weighted, case 2)
- **Source:** KY DOR "2025 Property Tax Rate Book" (xlsx + pdf; state rates and every local district's real estate and tangible rates; no values). Weights from Census `sub-est2025_21.csv` and SAIPE 2024 school district populations. KDE rates-levied file as a check.
- **Method:** τ_c = state (10.6¢ real; 45¢ computer equipment, which also pays full local rates) + printed county-wide total + county school district adjusted by population-weighted independent districts + population-weighted city rates + countywide ambulance/college districts + unincorporated share × mean fire district rate (as in NC). AR = 1. Rate = 0.2 τ_real + 0.8 τ_pers. `avg_eff_rate_uninc` kept.
- **Gotchas:** county headers repeat on continuation pages; Census names La Center, Middlesborough, La Grange. Caverna/Corbin split by city parts. 80 partial districts left out, incl. Louisville's Urban Services District (+0.52 pts if inside). Rate Book vs. KDE school rates differ in 5 districts (Rate Book kept). Sales tax exemption (KRS 139.499) and IRB PILOTs: out.

### MD: Tier C/D (SDAT county + municipal + State rates, special districts, population-weighted towns)
- **Source:** SDAT "2026-2027 Tax Rates & Homestead Credit Caps" (Nov. 2026 revision; labeled 2027): municipal, county and State real and personal rates for every county and municipality. DLS FY2026 rate tables, Montgomery FY27 Schedule E, PG CR-079-2025 and Tax Facts 2027 (via Wayback), SDAT personal property exemption charts, Census `sub-est2025_24.csv`. `code/MD/md_extract_pdfs.py`.
- **Method:** per row, real = municipal + county + 0.112 + special; personal = municipal + county (≈ 2.5× real; no State rate) + 2.5× special. Population-weighted over the unincorporated row and 160 municipal parts. AR = 1; case 2.
- **Gotchas:** SDAT's county rate omits special districts and Montgomery's MCPS portion. Seven counties (Caroline, Dorchester, Frederick, Garrett, Kent, Queen Anne's, Talbot) and 10 towns exempt all business personal property by local law: treated as structural, like VT/AK (**user decision, Dec. 2026**; `avg_eff_rate_no_pp_exempt` kept). § 7-248 certified data center reductions: out. Use PG towns' Commercial rows. Baltimore city 4.97% (above 3.5%).

### MA: Tier B/D hybrid (DLS municipal class rates, weighted by C+I+P assessed value)
- **Source:** DOR Division of Local Services Municipal Databank (DLS Gateway) "Tax Rates by Class" and "Assessed Values by Class", FY2026 (labeled 2026), exported by sending the report form with curl. Census `sub-est2025_25.csv` maps 351 towns to counties. mass.gov returns 403 to scripts (Wayback for articles).
- **Method:** the municipal rate is the whole bill; AR = 1 (c.59 §38). Real = commercial/industrial rate, personal = personal property rate (÷ 1000); county = CIP-value-weighted mean. Data center equipment is taxable (LLCs: all PP; corporations: "machinery used in the conduct of the business", cl. 16(2), less air-conditioning machinery).
- **Gotchas:** C/I/P rates differ only where the §5I small commercial exemption applies. Devens excluded. FY2027 incomplete (169 of 351) in Dec. 2026. c.64H §6(zz) data center exemption is sales tax only; EDIP TIF and 121A: out.

### MO: Tier B (Auditor levied rates by layer, coverage-weighted; commercial surtax on real)
- **Source:** MO State Auditor "2025 Property Tax Rates" (Report 2026-006; TY 2025): App. VII and VIII (authority AV, rate per $100, revenue), listed under the primary county only. `code/MO/mo_extract_pdfs.py`, asserted to printed revenue totals. STC reports have AV but no taxes.
- **Method:** τ = 0.03 state + county levies + AV-weighted school levy + Σ other levies × min(1, AV_k/AV_county). Multi-county cities split by population; 11 big multi-county districts spread over their counties (service areas hard-coded by the agent from its own knowledge, not checked against an official source); St. Louis County's Special School District as an overlay. Rate = 0.2·0.32·(τ_real + surtax)/100 + 0.8·(1/3)·τ_pers/100 (RSMo 137.115).
- **Gotchas:** no official table of the merchants'/manufacturers' replacement surtax: hard-coded from a Show-Me Institute 2022 map (Clay updated to $1.44); **user decision (Dec. 2026): include it with those rates** (without it, 2.22%). Auditor county names need a prefix match ("NewMadrid"). Check: Lincoln KC commercial 3.086% vs. Jackson real 3.16%. Chapter 100/353/TIF and the 144.810 sales tax exemption: out.

### NE: Tier B (Table 19 class taxes ÷ class value, real net of statement credits)
- **Source:** NE DOR PAD "2025 Annual Report" (Mar. 2026; TY 2025). Table 19 xlsx (value and taxes by property type and subdivision, per county); Table 28A/B (credits); Tables 7, 27A, 27B PDF-parsed (`code/NE/ne_extract_pdfs.py`). Table 7 statewide 1.4738% reproduced exactly.
- **Method:** τ_real = "Commercial, Indust., & Mineral" taxes ÷ value − Real Property Tax Credit − county LB 34 school credit ÷ real value (both automatic, built in; gross kept). τ_pers = "Commercial & Indust. Equip." taxes ÷ value. AR = 1. Rate = 0.2 τ_real + 0.8 τ_pers.
- **Gotchas:** the $10k personal property exemption ended after TY 2019. LB 1107 community college income tax credit: out (comparison column). DOR numbers McPherson after Madison: match on names. ImagiNE § 77-6831 exemptions are application-based: out.

### NJ: Tier A (2025 levies + fire districts ÷ Oct. 1, 2025 State Equalization Table true value, case 3)
- **Source:** NJ Division of Taxation `GTRhistory.xlsx` (2025 rates) and DCA/DLGS 2025 `.xls` files (`25abstract.xls` with "Taxing Districts" sheet, `25lirateables.xls` class 4A/4B values, `25taxes.xls`). `code/NJ/nj_extract_xls.py` uses PA's stdlib .xls reader. 2026 abstracts incomplete.
- **Method:** municipal τ = (2025 general levy + fire/garbage district budgets) ÷ 2025 State Equalization Table true value (Oct. 1, 2025 Director's ratios; **user decision, Dec. 2026**, because they are closer to current market value than the legal tax-year 2025 county ratios of Oct. 1, 2024); county = mean weighted by C+I true value at the same ratio; rate = 0.2 τ (N.J.S.A. 54:4-1).
- **Gotchas:** the *published* effective rate includes PILOT value in its base, understating the taxable-property rate (Teterboro −12%; kept). `GTRhistory.xlsx` renumbers municipalities and uses old names: match on names. The tax-year 2025 (Oct. 1, 2024) ratios give rates 3–14% higher (`dc_rate_ch123_ci_wtd`, statewide 0.408% vs. 0.373%). Importing PA's extract module runs its main code (it rewrites data/PA identically). PILOTs/40A:21/UEZ: out.

### RI: Tier D weighted (municipal COMM and PP class rates + fire districts, commercial-value weights)
- **Source:** RI Division of Municipal Finance FY2026 "Tax Rates by Class of Property", "Net Assessed Value by Class", "Tax Levy by Class", "2025 Fire District Tax Rates", 2023 AEWAV (comparison only); Census `sub-est2025_44.csv`. Labeled 2026. Pages 403 to scripts (links from Wayback); files download. `code/RI/ri_extract_pdfs.py`.
- **Method:** 39 towns; τ_real = COMM + mean fire district commercial rate; τ_pers = PP + mean district PP rate; AR = 1 (44-5-12); county = commercial-NAV-weighted mean. Case 2.
- **Gotchas:** West Warwick's COMM column (22.62) is the apartment rate; note 4 gives commercial 25.20. West Glocester large-commercial fire rate $2.33; Hopkinton fire 0.089 → 0.89. AEWAV ratios → −0.09 pts (column kept). $50k TPP exemption negligible. Kent and Providence above 3.5% from Class 3 TPP rates.

### TN: Tier B/D hybrid (Comptroller rates by city/SSD, weighted by I&C assessed value, × 40%/30% × appraisal ratio)
- **Source:** TN Comptroller "2025 Tax Aggregate Report" (TY 2025): Table VI rates by county/city/SSD/fire-district part, Table II I&C real and personal assessments, Table I appraisal ratios (checked against the SBOE notice). `code/TN/tn_extract_pdfs.py`.
- **Method:** τ_c = county-wide rate + Σ_j (I&C AV share_j) × (T_j − county-wide rate), separately for real and personal weights. AR_real = 0.40·R, AR_pers = 0.30·R (SBOE equalizes business TPP with the same ratio, capped at 1). Rate = 0.2·0.4R·τ_real + 0.8·0.3R·τ_pers.
- **Gotchas:** Nashville's USD add-on is only $0.032. Lynchburg and Hartsville are metro governments. **User decision (Dec. 2026): equalize equipment with R too**; unequalized AR_pers = 0.30 gives 0.89% vs. 0.82% statewide (column kept). Lincoln Nashville/Memphis commercial 1.08%/2.02% vs. our in-city real 1.13%/2.11%. IDB PILOTs: out.

### WV: Tier B (Class III taxes levied ÷ Class III assessed value × 60%; § 11-6J salvage value built in)
- **Source:** WV Tax Division "Classified Assessed Valuations, Taxes Levied, 2025 Tax Year" (FY 2025-26, labeled 2026), scanned PDF with OCR text, parsed by `code/WV/wv_extract_pdfs.py`. State Auditor "Levy Rates" TY 2025 as a cross-check; WV Treasury data center analysis (Sept. 2026).
- **Method:** τ = Class III (outside municipalities) taxes ÷ Class III AV. AR = 0.60 (§ 11-3-1). Personal property at salvage value, 5% of original cost (§ 11-6J, automatic for "high-technology business" property; the Treasury applies it to hyperscale data centers). Rate = 0.2 × 0.6 τ + 0.8 × 0.03 τ = 0.144 τ.
- **User decision (Dec. 2026):** keep salvage value in the rate (automatic statute, passes the incentive test like MT class 17); `std_class_eff_rate` = 0.6 τ (≈ 4.2× higher). Eligibility of data centers is contested (OTA 24-1067; failed bills HB 5443, SB 623, HB 4846).
- **Gotchas:** Class IV (adds municipal levies) kept as `class4_eff_rate`. Reproduces published averages of $2.19 (III) and $2.95 (IV). Eight no-excess-levy counties fall just below 0.2%. HB 2014 high impact data centers pay the same millage: out.

### DC: Tier C (statutory Class 2 and personal property rates, single jurisdiction)
- **Source:** D.C. Code § 47-812(b-9)(2)(C) (Class 2: $1.65 ≤ $5M, $1.77 ≤ $10M, $1.89 > $10M), § 47-1522 ($3.40 per $100 above $225,000), § 47-1523, OTR's rate page (hard-coded). Checked against OCFO FY2025 ACFR S-2C (`code/DC/dc_extract_pdfs.py`). Labeled 2027 (TY Oct. 2026–Sept. 2027); rates unchanged since TY2019.
- **Method:** one county-equivalent (11001); AR = 1 for both. Rate = 0.2 × 1.89% + 0.8 × 3.40% = 3.098% (case 2). Class 2 tiers apply to the whole assessed value, so $1.89 is both marginal and average above $10M. Comparison columns: $100M facility with exclusion, $25M facility, $1.65 tier.
- **Gotchas:** pass `county_fips` explicitly; the Statewide row equals the county row and the stats file's SD is blank. No data center incentive found; QHTC abatement out; BIDs left out. State flag (z = 2.64): high equipment rate × 80%, single urban jurisdiction.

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

None as of Dec. 2026.

FL, ME, NC, and UT were finished in Dec. 2026; see the table at the top. FL is Tier C (total millage ÷ 1000; the script fixes "Dade" → Miami-Dade, "Saint Johns/Lucie" → St., and footnote digits such as "Orange1"). ME is Tier A (full value mill rates; it reads the extracted CSV because `xlrd` isn't installed). NC and UT are Tier D (equal-weighted averages, method unchanged).

## Non-county special cases in other states

- **AK** (done Dec. 2026; see the AK entry): Boroughs and census areas, and large unorganized areas with no local property tax. Use the Census county-equivalents. An unorganized area may legitimately have a rate near 0; document it.
- **CT** (done Dec. 2026; see the CT entry): No county government. The Census switched from 8 counties to 9 planning regions in 2022, and the population file uses the regions (09110–09190), so CT has 9 rows. 169 towns aggregated with equalized net grand list weights.
- **RI** (done Dec. 2026): No county government. 39 municipalities aggregated to the 5 counties.
- **MA** (done Dec. 2026): Several counties have no government. 351 municipalities from the DLS Databank aggregated to counties; Devens is excluded.
- **VA** (done Dec. 2026; see the VA entry): 95 counties plus 38 independent cities, all county-equivalents. Every independent city needs its own row. VA also has significant local data center incentives and a separate business TPP (computer equipment) rate. Document both.
- **HI** (done Dec. 2026; see the HI entry): 4 counties levy by property class (commercial and industrial rates differ from residential). Use the commercial or industrial class rate, and treat Kalawao County specially.
- **MD** (done Dec. 2026): 23 counties plus Baltimore City ("Baltimore city" vs. "Baltimore").
- **MO** (done Dec. 2026): 114 counties plus St. Louis City ("St. Louis city" vs. "St. Louis").
- **DC** (done Dec. 2026): one county-equivalent (11001) plus the Statewide row (11000); the tools handle it unchanged, and the stats file's standard deviation is blank.
