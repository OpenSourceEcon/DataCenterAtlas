# New York data
New York has no state property tax rate. New York property taxes are levied by county, city, town, village, municipal, school districts, and special taxing district authorities. School districts are typically the largest component of a New York property tax bill.

Assessment is done locally, usually by the town/city assessors. Assessed values reflect a locality's chosen level of assessment relative to market value, which varies significantly across the state. For this reason, New York publishes equalization rates to make assessments comparable across jurisdictions.

Data centers in New York are generally taxed under the same real property tax rules as other commercial and industrial property. However, because data centers are extremely capital intensive, several aspects of New York law are particularly important.

As mentioned above, assessment ratios (called level of assessment or LOA in New York) vary across New York local jurisdictions, usually cities or towns. Table 5 from New York State Department of Taxation and Finance ["Assessment Equity in New York: Results from the 2025 Market Value Survey"](https://www.tax.ny.gov/research/property/reports/cod/2025mvs/reporttext.htm) shows that levels of assessment across jurisdictions in New York in 2025 ranged widely.

Table 5. Level of assessment, as measured by 2025 State equalization rate
| Level of assessment | Number of assessing units | Percent of assessing units |
| :--- | ---: | ---: |
| 0.00 - 10.00  | 57 | 5.8% |
| 10.01 - 25.00 | 36 | 3.7% |
| 25.01 - 50.00 | 177 | 18.0% |
| 50.01 - 75.00 | 347 | 35.3% |
| 75.01 - 100.00 | 365 | 37.2% |
| Greater than 100.00 | 0 | 0.0% |
| TOTAL | 982 | 100.0% |

Total property tax liability is equal to the market rate times the assessment ratio times the total (cumulative) property tax rate.

$$
\text{Total prop. tax liability}_i \: = \: FMV_i \quad\times\quad \text{AssessRatio}_j \quad\times\quad \text{CumPropTaxRate}_j
$$

The State of New York has 62 counties. The 5 counties of Bronx, Kings, New York, Queens, and Richmond are equivalent to the five boroughs of New York, with New York County being the Manhattan borough, Kings County being the Brooklyn borough, and Richmond County being the Staten Island borough.

## Data and method
We compute each county's real property tax rate from **all local levies**: county, city, town (including town special districts and fire protection districts), independent fire districts, other independent special districts, villages, and school districts, divided by the county's taxable full value. Full value is market value: the assessed value divided by the State equalization rate, so it removes the differences in local levels of assessment described above.

$$
\tau_{j,real} = \frac{L^{county}_j + L^{city}_j + L^{town}_j + L^{fire}_j + L^{special}_j + L^{village}_j + L^{school}_j}{\text{County taxable full value}_j} \quad\text{for all}\quad j
$$

**Sources.**
1. NY Office of the State Comptroller (OSC), "[Real Property Tax Levies, Taxable Full Value and Full Value Tax Rates](https://www.osc.ny.gov/local-government/data/real-property-tax-levies-taxable-full-value-and-full-value-tax-rates)," calendar year 2025 (snapshot Nov. 28, 2025), saved as [`/data/NY/2025-local-governments.xlsx`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/NY/2025-local-governments.xlsx). We use four tabs:
   - **County**: "Total County Tax Levy" (county-wide levy, county district levies, and adjustments) and "County Taxable Full Value," the denominator, for the 57 counties outside New York City.
   - **City**: "City Levy" for the 61 cities outside New York City, summed by county.
   - **Town**: "Total Tax Levy" (town levy, fire protection district levy, dependent district levies, and adjustments), "Tax Levy for Fire District," and "Other Independent Special Districts," summed by county.
   - **Village**: "Village Levy," summed by county.
2. NYS Department of Taxation and Finance (DTF), "[Real Property Tax Rates Levy Data By Municipality: Beginning 2004](https://data.ny.gov/d/iq85-sdzs)," data.ny.gov, downloaded Dec. 1, 2026 for roll years 2021–2024 and saved as [`/data/NY/Real_Property_Tax_Rates_Levy_Data_By_Municipality_roll2021-2024.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/NY/Real_Property_Tax_Rates_Levy_Data_By_Municipality_roll2021-2024.csv). The OSC workbook has no school district tab, so we take school district levies from this file. Each row is one school district's segment within one city or town, with that segment's share of the school levy, so the segments sum to county totals. We use school fiscal year 2024-25 (fiscal year ending 2025), which comes from roll year 2024 for most towns and roll year 2023 for towns, mostly in Westchester County, on a different roll schedule. One segment (Bronxville school district in the Town of Eastchester) has no fiscal year 2025 row, so it uses its latest year (2023). School levies are gross, before the STAR credit, which applies only to homeowners.

**Checks.** The script checks that the town tab's components add up to its total levy, and that the full values implied by each school segment's levy and full-value rate sum to within 5% of OSC's county taxable full value in every county (they are within 1.6% on average). So the school levies and the denominator cover the same property. We do not use the DTF file's county and municipal levy columns, which repeat a town's whole levy on each of its school segments.

**Missing filers.** Seven entities had not filed with OSC (the workbook's "Delinquent List"). For the City of Ithaca, whose levy is blank in both sources for 2025, we use its fiscal year 2024 levy from the DTF file ($31.6 million). Six villages (Hunter, Islandia, Lisle, Remsen, Savona, and Washingtonville) are left out, a small understatement in Greene, Suffolk, Broome, Oneida, Steuben, and Orange counties.

**New York City.** The five borough counties (Bronx, Kings, New York, Queens, and Richmond) all get the City of New York's rate from the OSC City tab: the city levy, which covers city and school purposes, divided by the city's taxable full value (25.7 mills). New York City has no separate county, town, village, or school district levies.

The code is in [`/code/NY/ny_analyses.py`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/code/NY/ny_analyses.py), and the output is [`/data/NY/cnty_prop_tax_rates_ny_2025.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/NY/cnty_prop_tax_rates_ny_2025.csv) in the open source GitHub repository for the [DataCenterAtlas.org](https://www.datacenteratlas.org/) web tool. The output keeps each levy component (`cnty_levy`, `city_levy`, `town_levy`, `fire_dist_levy`, `oth_spec_dist_levy`, `village_levy`, `school_levy`), the total (`tot_levy`), the denominator (`cnty_txbl_full_val`), the all-jurisdiction rate (`full_val_tax_rate_mills` and `full_val_tax_rate`), and the county-government-only rate used before Dec. 2026 (`cnty_only_full_val_tax_rate`).

## 20/80 data center rule
DataCenterAtlas.org treats a representative data center's market value as 20% real property (land, buildings, site improvements) and 80% tangible personal property (servers, networking, cooling, and electrical equipment). The county rate is the value-weighted average of the effective rates on the two classes, where each class rate is the assessment ratio $AR_{j,c}$ times the tax rate $\tau_{j,c}$:

$$
\tau_{avg,eff,j} = 0.2 \times AR_{j,real} \times \tau_{j,real} + 0.8 \times AR_{j,pers} \times \tau_{j,pers}
$$

New York is **case 3**: business tangible personal property is exempt statewide. Real Property Tax Law § 300 provides that "personal property, whether tangible or intangible, shall not be liable to ad valorem taxation." See [RPTL § 300](https://www.nysenate.gov/legislation/laws/RPT/300) and NYS Department of Taxation and Finance, "[Real Property Defined](https://www.tax.ny.gov/research/property/assess/training/Real%20Property%20Defined.pdf)" (accessed Dec. 1, 2026). So $AR_{j,pers} = 0$. The real property rate above is per dollar of full (market) value, so $AR_{j,real} = 1$:

$$
\tau_{avg,eff,j} = 0.2 \times \tau_{j,real}
$$

*Caveat on fixtures.* Under RPTL § 102(12), some equipment attached to a building, such as heating, ventilation, air conditioning, and electrical systems, can be classified as real property (fixtures) and taxed. Part of a data center's cooling and electrical equipment, which the 20/80 rule counts as personal property, may therefore be taxable in New York. If so, the case 3 rate understates the true rate. Servers and networking equipment are personal property and are not taxed.

## Results
The all-jurisdiction real property tax rate ranges from 11.8 mills (Hamilton) to 33.1 mills (Broome), with a population-weighted statewide average of 23.9 mills (2.39%). After the 20/80 rule, the data center rate ranges from 0.24% (Hamilton) to 0.66% (Broome), with a county median of 0.48% and a population-weighted statewide rate of 0.48%. The lowest rates are in resort and second-home counties with high property values relative to their budgets (Hamilton, Warren, Suffolk, Columbia, Essex, Greene, Saratoga). The highest are in the Southern Tier and central and western New York (Broome, Allegany, Cortland, Genesee, Chenango).

**Comparison with the published all-purpose rates.** The NYS Department of Taxation and Finance last published "[Overall full-value tax rates by county (all taxing purposes)](https://www.tax.ny.gov/research/property/reports/fvtaxrates/overall_county_13.htm)" for 2021. Our 2025 rates average 77% of those 2021 rates (range 58%–88% across the 56 counties on both lists; Nassau is not on that page). A decline of that size is what we'd expect: under the State's property tax cap, levies have grown about 2% a year, while full (market) values rose far faster from 2021 to 2025. A few examples, in mills:

| County | Our rate (2025) | DTF all-purpose rate (2021) | County-only rate used before Dec. 2026 |
|---|---:|---:|---:|
| Albany | 22.7 | 27.4 | 2.8 |
| Allegany | 32.8 | 41.4 | 10.1 |
| Broome | 33.1 | 42.4 | 5.5 |
| Erie | 20.2 | 25.4 | 3.7 |
| Monroe | 28.0 | 38.2 | 6.3 |
| Westchester | 24.0 | 27.2 | 3.2 |

**Change from the previous file.** Before Dec. 2026, this file used the OSC County tab's full value tax rate, which covers only the county government's own levy, for the 57 counties outside New York City. That understated their rates by a factor of 3 to 11 (for example, Albany 2.8 mills instead of 22.7), and with the 20/80 rule it put 55 counties below 0.2%. The five New York City counties are unchanged (0.515%). The population-weighted statewide data center rate rises from 0.26% to 0.48%.

**Cross-state check.** In `code/all/cross_state_stats.py` (Dec. 2, 2026, 37 states, 2,385 counties), New York's median county rate (0.48%) is 0.70 standard deviations below the other 36 states' medians, inside the ±2 range, so the state is not flagged. No New York county is flagged. The lowest, Hamilton (0.236%), is above the 0.2% plausibility floor and inside the other states' log-scale outlier fence (now about 0.06%–15%); a run against 18 other finished states, when the fence was 0.239%, flagged it. Its low rate is expected for a case 3 state, where the rate is only 20% of the real property rate, and Hamilton (Adirondacks) has the lowest real property rate in the state. Earlier runs with fewer states flagged up to nine low-rate counties; the current results are in [`/data/all/cnty_prop_tax_rate_stats.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/cnty_prop_tax_rate_stats.csv) and [`/data/all/cnty_prop_tax_rate_outliers.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/cnty_prop_tax_rate_outliers.csv).

**Caveats.**
- *Average across districts.* The county rate averages every city, town, village, and school district in the county. A data center's rate depends on its exact location and can be much higher or lower.
- *Class tax rates.* New York City and Nassau County (special assessing units under RPTL Article 18), and some other cities and towns that adopt a homestead/non-homestead split (RPTL Article 19), tax classes of property at different rates. Commercial property generally pays a higher rate than homes, so the all-property average likely understates the rate on a commercial building in those places, particularly in New York City.
- *Timing.* County, city, town, and village levies are for calendar year 2025; school levies are for the 2024-25 school year.
- *Incentives.* Payments in lieu of taxes (PILOTs) through industrial development agencies are common for large projects in New York and can greatly reduce a data center's property tax. They are not in these rates; users can capture them with the exemption slider in the [DataCenterAtlas.org](https://www.datacenteratlas.org/) web tool.

## County population and Statewide row
The output also includes `county_fips` and `pop_county`, each county's July 1, 2025 resident population from U.S. Census Bureau, "[County Population Totals: 2020-2025](https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv)" (Vintage 2025, `POPESTIMATE2025`), saved as [`/data/all/co-est2025-alldata.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/co-est2025-alldata.csv). The last row, with `county_name` equal to "Statewide" and `county_fips` equal to "36000", gives the population-weighted average of every numeric column across the 62 counties. Its `pop_county` is the state's total population (20,002,427). The shared code for the 20/80 rule, populations, and the Statewide row is [`/code/all/cnty_tools.py`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/code/all/cnty_tools.py).

## What we did not use
- **The OSC County tab full value tax rate alone.** It covers only the county government's levy (see "Change from the previous file").
- **The DTF overall full-value tax rates by county.** They are the right concept but stop at 2021. We use them only as a check.
- **The DTF file's county and municipal levies.** They repeat each town's whole levy on every school district segment, so they can't be summed by county; we use the OSC workbook for those levies instead.
