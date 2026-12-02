# State precedents

How each state already in the repo was handled. Each state's `data/XX/README.md` and `code/XX/*.py` are the authoritative versions; this is a quick index for choosing a template. Status as of Dec. 2026. Re-check with `ls data/*/cnty_prop_tax_rates_*.csv`.

**Dec. 2026 redo.** AZ, CO, LA, MT, NM, and OH were added the same month, then AK, AL, AR, HI, MS, SC, and VA, then (Dec. 2) WY, SD, ND, MN, WI, IL, IN, MI, PA, VT, and NH (bottom rows). Every finished state was redone under the 20/80 rule (see SKILL.md). Each now has the standard columns, `county_fips`, `pop_county`, and a population-weighted Statewide row, all built with `code/all/cnty_tools.py`. OK is the reference implementation. The cross-state statistics live in `data/all/cnty_prop_tax_rate_stats.csv`.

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
- **CT:** No county government. The Census switched from 8 counties to 9 planning regions in 2022. Property tax is levied by 169 towns (the OPM publishes equalized mill rates by town). Ask the user whether to aggregate to the legacy counties or to the planning regions, and which weights to use (e.g., equalized net grand list).
- **RI:** No county government. Towns levy the tax. Aggregate the 39 municipalities to the 5 counties.
- **MA:** Several counties have no government. Municipal rates are published by the DLS. Aggregate municipalities to counties.
- **VA** (done Dec. 2026; see the VA entry): 95 counties plus 38 independent cities, all county-equivalents. Every independent city needs its own row. VA also has significant local data center incentives and a separate business TPP (computer equipment) rate. Document both.
- **HI** (done Dec. 2026; see the HI entry): 4 counties levy by property class (commercial and industrial rates differ from residential). Use the commercial or industrial class rate, and treat Kalawao County specially.
- **MD:** 23 counties plus Baltimore City.
- **MO:** 114 counties plus St. Louis City.
