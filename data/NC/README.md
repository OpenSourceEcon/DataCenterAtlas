# North Carolina data
In North Carolina, commercial properties and data centers are assessed at 100% of the value of the land, buildings, site improvements, and business personal property after application of depreciation schedules. The North Carolina Department of Revenue publishes the 2025-2026 County and Municipal Tax Rates and Effective Tax Rates, which combines the county and municipal effective tax rates for each municipality in each county for the fiscal year 2025-2026. See [2025-2026_Tax_Rates_&_Effective_Tax_Rates.xlsx](https://www.ncdor.gov/2025-2026taxrateseffectivetaxratesxlsx/open) file at https://www.ncdor.gov/2025-2026taxrateseffectivetaxratesxlsx/open. We have also posted this file in the [/data/NC/2025-2026_Tax_Rates_&_Effective_Tax_Rates.xlsx](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/NC/2025-2026_Tax_Rates_&_Effective_Tax_Rates.xlsx) path of the open source GitHub repository for this article https://github.com/OpenSourceEcon/DataCenterAtlas.

We then calculate the county average tax rate as the equally weighted average of the statutory combined property tax rate across the county's "county only" (unincorporated) row and each municipality's row in the county, where the combined rate includes special district rates as described below. We use the statutory rate instead of the effective rate because most of the reductions in effective rate from the statutory rate likely come from residential properties and not commercial properties.

Some municipalities in the North Carolina tax data showed no municipal property tax rate in which cases the combined property tax rate would default to “None”. We changed this to be the county property tax rate rather than “None”. The code for calculating the North Carolina average property tax rates by county is in the [/code/NC/nc_analyses.py](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/code/NC/nc_analyses.py) path of the open source GitHub repository for this article https://github.com/OpenSourceEcon/DataCenterAtlas.

A better approach would be to have weight values for each municipality in calculating the county average tax rate. But we could not find any good weights for each tax area. The ideal weighting data to get more accurate county averages would be total property tax revenue per municipality.

North Carolina offers major sales-and-use tax exemptions for qualifying data centers, but not broad statewide property tax exemptions comparable to those found in states such as Virginia. Qualifying North Carolina data centers can receive exemptions on electricity and certain equipment purchases if investment and employment requirements are met. See the Economic Development Partnership of North Carolina page on “Data Centers Sales & Use Tax Exemptions” https://edpnc.com/incentives/data-centers-sales-use-tax-exemptions.

## Special district rates
The DOR's county and municipal rates leave out special district rates ("No special district rates are included in either the county or municipal rates," DOR workbook, Note 1). Special districts are mostly fire districts, which tax property in unincorporated areas that cities' fire departments don't serve. The DOR publishes their rates in a separate sheet of the full FY 2025-2026 workbook, North Carolina Department of Revenue, Local Government Division, "[County and Municipal Tax Rates, Effective Tax Rates and Special District Rates, Fiscal Year 2025 - 2026](https://www.ncdor.gov/2025-2026taxratesxlsx/open)" (`2025-2026_tax_rates.xlsx`, accessed Dec. 1, 2026), saved as [`/data/NC/2025-2026_tax_rates.xlsx`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/NC/2025-2026_tax_rates.xlsx). Its "Tax Rates & Effective Tax Rates" sheet is identical to the separate file above; its "Special District Rates" sheet lists 1,311 districts with their rates per $100 of value. We group them as follows:

| Group | Districts | How we use them |
|---|---:|---|
| Fire (DOR types "Fire District," "Fire Service District," "Fire Protection Service Dist.," and "Fire/Rescue/San Dist.," plus districts named "FD" or "Fire") | 1,105 | The county's average fire district rate is added to the "county only" row. 89 counties have fire districts; their average rates range from 1 to 15.4 cents per $100 (median 8.1 cents). |
| Rescue and EMS | 35 | The county's average rate is added to the "county only" row (10 counties). |
| Supplemental school tax districts | 14 | Added to the rows of the municipalities each one serves (for example, Chapel Hill and Carrboro for the Chapel Hill school district). The Halifax County schools' supplemental tax is added to the "county only" row and the towns outside Roanoke Rapids. |
| Other (downtown and business improvement districts, municipal service districts, beach nourishment, hospital, police, watershed, sanitary, road, and similar) | 157 | Left out. They cover small areas, so averaging them into a whole municipality or county would overstate the rate most property pays. |

Eleven counties have no fire district rates in the sheet (Avery, Brunswick, Gates, Graham, Hyde, Onslow, Pasquotank, Perquimans, Swain, Tyrrell, and Washington). Their fire service is presumably funded some other way, such as through the county-wide rate or fees; we add nothing for them.

**Correction to the rows averaged.** Municipalities that straddle county lines appear in the DOR sheet under each county they touch, each time with the other county's rate (the "Ratio / Appraisal County" column). For example, the part of Burlington in Guilford County is listed under Alamance with Guilford's county rate. Before Dec. 2026, those 120 rows were counted twice, once in the wrong county. We now keep only the rows whose appraisal county is the county itself, leaving 690 rows: 100 "county only" rows and 590 municipality rows.

So the county rate is

$$
\tau_{i} = \frac{1}{N_i}\sum_{k=1}^{N_i}\frac{r^{county}_{i} + r^{muni}_{k} + r^{fire}_{k} + r^{rescue}_{k} + r^{school}_{k}}{100}
$$

where $k$ runs over the "county only" row and the $N_i - 1$ municipality rows in county $i$, $r^{muni}_k = 0$ for the "county only" row, and $r^{fire}_k$ and $r^{rescue}_k$ (the county's average fire and rescue district rates) are nonzero only for the "county only" row.

**Effect of the two changes.**
- Removing the duplicate rows lowers 29 counties, by up to 0.135 percentage points (Pasquotank 1.05% → 0.92%, Forsyth 0.95% → 0.83%, Nash 1.27% → 1.15%), and raises a few slightly.
- Adding special districts raises county rates by a median of 0.011 percentage points and by up to 0.11 (Halifax), with Orange (+0.065) and Currituck (+0.085) next.
- Together, the county median moves from 0.92% to 0.93% and the population-weighted statewide rate from 0.90% to 0.89%.

Because the average weights each municipality and the unincorporated area equally, the fire and rescue rates, which apply only to the unincorporated row, get a small weight in counties with many towns. A large data center is often built in an unincorporated area. For that case, the output also gives `uninc_comb_rate_with_spec`, the county rate plus the average fire and rescue district rates. It ranges from 0.33% to 1.07% (median 0.66%), and it is lower than the county average in 98 of the 100 counties (equal in the other 2), because unincorporated property pays no municipal tax.

## Data center rate (20/80 rule) and standard output file
**Business personal property.** North Carolina taxes business tangible personal property. "All property, real and personal, within the jurisdiction of the State shall be subject to taxation unless it is" excluded or exempted by statute. See N.C. Gen. Stat. "[§ 105-274(a)](https://www.ncleg.gov/EnactedLegislation/Statutes/HTML/BySection/Chapter_105/GS_105-274.html)." All real and personal property "shall be assessed for taxation at its true value," and county and municipal taxes "shall be levied uniformly" on those assessments. See N.C. Gen. Stat. "[§ 105-284(a)](https://www.ncleg.gov/EnactedLegislation/Statutes/HTML/BySection/Chapter_105/GS_105-284.html)." Personal property is valued each year as of January 1. Real property is valued as of the county's most recent general reappraisal. See N.C. Gen. Stat. "[§ 105-285](https://www.ncleg.gov/EnactedLegislation/Statutes/HTML/BySection/Chapter_105/GS_105-285.html)."

**20/80 rule.** For every state, DataCenterAtlas.org treats a representative data center's market value as 20% real property (land, buildings, site improvements) and 80% tangible personal property (servers, networking, cooling, and electrical equipment). The county rate is

$$
\tau_{avg,eff,i} = 0.2 \times AR_{i,real} \times \tau_{i,real} + 0.8 \times AR_{i,pers} \times \tau_{i,pers}
$$

North Carolina is **case 1**: both classes are assessed at 100% of true value ($AR_{i,real} = AR_{i,pers} = 1$) and taxed at the same county, municipal, and special district rates ($\tau_{i,real} = \tau_{i,pers} = \tau_i$ above). So the 20/80 weights do not change the county rates.

**Standard output file.** The script writes [`/data/NC/cnty_prop_tax_rates_nc_2025.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/NC/cnty_prop_tax_rates_nc_2025.csv), the standard DataCenterAtlas.org file. It has one row for each of the 100 counties, a final Statewide row, and these columns (rates in dollars per dollar of value):
- `county_name`, `county_fips`, `pop_county`
- `n_rows_averaged`: the number of rows averaged ("county only" plus municipalities)
- `cnty_rate`: the county-wide rate
- `avg_fire_dist_rate`, `avg_rescue_dist_rate`: the county's average fire and rescue/EMS district rates (0 if none)
- `uninc_comb_rate_with_spec`: the combined rate in the unincorporated area
- `avg_comb_rate_no_spec`: the county average without special districts (after the duplicate-row correction)
- `avg_spec_dist_addon`: the average special district rate added across rows
- `avg_comb_rate_with_spec`: the county average with special districts, $\tau_i$
- `rate_cnty_avg_old`: the county average used before Dec. 2026, for comparison
- the 20/80 class columns: `assess_ratio_*`, `tax_rate_*`, `eff_rate_*`, `real_share`, `pers_share`
- `avg_eff_prop_tax_rate` and `avg_eff_prop_tax_pct`

The file is labeled 2025 because the DOR's fiscal year 2025-2026 rates are levied on property listed and valued as of January 1, 2025 (tax year 2025), the same convention as the Oklahoma file. `pop_county` is each county's July 1, 2025 resident population from U.S. Census Bureau, "[County Population Totals: 2020-2025](https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv)" (Vintage 2025), saved as [`/data/all/co-est2025-alldata.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/co-est2025-alldata.csv). The last row, with `county_name` equal to "Statewide" and `county_fips` equal to "37000", gives the population-weighted average of every numeric column across the 100 counties. Its `pop_county` is the state's total population (11,197,968).

**Results.** County rates range from 0.41% (Carteret) to 1.52% (Scotland), with a median of 0.93%. The population-weighted statewide data center rate is 0.89%. In `code/all/cross_state_stats.py` (Dec. 2, 2026, 37 states, 2,385 counties), North Carolina's median is 0.13 standard deviations below the other 36 states' medians, and no county is flagged; see [`/data/all/cnty_prop_tax_rate_stats.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/cnty_prop_tax_rate_stats.csv) and [`/data/all/cnty_prop_tax_rate_outliers.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/cnty_prop_tax_rate_outliers.csv).

The original file [`/data/NC/avg_proptax_rate_by_cnty_nc_2025_2026.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/NC/avg_proptax_rate_by_cnty_nc_2025_2026.csv) (`cnty_name`, `rate_cnty_avg`) is kept unchanged. It uses the original method: no special districts, and the cross-county rows counted twice.
