# Utah data
The Utah State Tax Commission (USTC) publishes annual tax rates by area. See https://tax.utah.gov/propertytax/rates/area-rates/. The PDF for the 2025 report is at https://files.tax.utah.gov/propertytax/tax-rates/area-rates/taxarearates2025.pdf. This document for 2025 ([taxarearates2025.pdf](https://files.tax.utah.gov/propertytax/tax-rates/area-rates/taxarearates2025.pdf)) shows the final adopted property tax rate for each tax area within each county as the sum of county, municipal, and special district property tax rates. We then calculate the county average tax rate as the equally weighted average of each tax area total tax rate within the county.

A better approach would be to have weight values for each tax area in calculating the county average tax rate. But we could not find any good weights for each tax area. The ideal weighting data to get more accurate county averages would be total property tax revenue per tax area.

We have posted our CSV file summary of the USTC PDF, as well as a summary .csv file of that document ([data/UT/rates_ut_2025.csv](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/UT/rates_ut_2025.csv)), a more highly summarized data file of average Utah 2025 property tax rates by county ([data/UT/avg_proptax_rate_by_cnty_ut_2025.csv](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/UT/avg_proptax_rate_by_cnty_ut_2025.csv)) and the code that created it ([code/UT/ut_analyses.py](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/code/UT/ut_analyses.py)) in the open source GitHub repository for this article (https://github.com/OpenSourceEcon/DataCenterAtlas).

In Utah, commercial properties and data centers are assessed at 100% of the value of the land, buildings, site improvements, and business personal property after application of depreciation schedules. This is in contrast to residential properties which are assessed at 55% of market value, a 45% residential property tax exemption. See the description in the Utah County Assessor’s “Real Property” page https://assessor.utahcounty.gov/real-property. The 100% commercial assessment ratio and the 55% residential assessment ratio are common across all counties in Utah.

## Data center rate (20/80 rule) and standard output file
**Business personal property.** Utah taxes business tangible personal property at fair market value. "All tangible taxable property located within the state shall be assessed and taxed at a uniform and equal rate on the basis of its fair market value, as valued on January 1, unless otherwise provided by law." See Utah Code "[§ 59-2-103(2)](https://le.utah.gov/xcode/Title59/Chapter2/59-2-S103.html)." Only residential property gets the 45% residential exemption (§ 59-2-103(3)). A taxpayer's tangible personal property is exempt if its total taxable value in a county is $25,000 or less, an amount indexed to the CPI since 2023. See Utah Code "[§ 59-2-1115(2)(b)](https://le.utah.gov/xcode/Title59/Chapter2/59-2-S1115.html)." That exemption is immaterial for a data center.

**20/80 rule.** For every state, DataCenterAtlas.org treats a representative data center's market value as 20% real property (land, buildings, site improvements) and 80% tangible personal property (servers, networking, cooling, and electrical equipment). The county rate is

$$
\tau_{avg,eff,i} = 0.2 \times AR_{i,real} \times \tau_{i,real} + 0.8 \times AR_{i,pers} \times \tau_{i,pers}
$$

Utah is **case 1**: commercial real property and business personal property are both assessed at 100% of fair market value ($AR_{i,real} = AR_{i,pers} = 1$) and taxed at the same tax-area rates ($\tau_{i,real} = \tau_{i,pers}$ = the county's equal-weighted average tax-area rate described above). So the 20/80 weights do not change the county rates, which equal the original county averages exactly.

**Standard output file.** The script now also writes [`/data/UT/cnty_prop_tax_rates_ut_2025.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/UT/cnty_prop_tax_rates_ut_2025.csv), the standard DataCenterAtlas.org file. It has one row for each of the 29 counties and these columns:
- `county_name`, `county_fips`, `pop_county`
- `n_tax_areas`: the number of tax areas averaged
- `rate_cnty_avg`
- the 20/80 class columns: `assess_ratio_*`, `tax_rate_*`, `eff_rate_*`, `real_share`, `pers_share`
- `avg_eff_prop_tax_rate` and `avg_eff_prop_tax_pct`

`pop_county` is each county's July 1, 2025 resident population from U.S. Census Bureau, "[County Population Totals: 2020-2025](https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv)" (Vintage 2025), saved as [`/data/all/co-est2025-alldata.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/co-est2025-alldata.csv). The last row, with `county_name` equal to "Statewide" and `county_fips` equal to "49000", gives the population-weighted average of every numeric column across the 29 counties. Its `pop_county` is the state's total population (3,538,904). The population-weighted statewide data center rate is 0.98%, compared with a county median of 0.89%; populous Salt Lake, Davis, and Weber counties have above-median rates. County rates range from 0.43% (Rich) to 1.51% (Emery).

The original file [`/data/UT/avg_proptax_rate_by_cnty_ut_2025.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/UT/avg_proptax_rate_by_cnty_ut_2025.csv) (`cnty_name`, `rate_cnty_avg`) is kept unchanged because the Utah legislator briefing ([`/presentations/UT/src/build.py`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/presentations/UT/src/build.py)) reads it. The script no longer rewrites its input file [`/data/UT/rates_ut_2025.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/UT/rates_ut_2025.csv). That file's `rate_cnty_avg` column was written by an earlier version of the script and is ignored.
