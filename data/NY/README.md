# New York data
New York has no state property tax rate. New York property taxes are levied by county, city, town, village, municipal, school districts, and special taxing district authorities. School districts are typically the  largest component of a New York property tax bill.

Assesment is done locally, usually by the town/city assessors. Assessed values reflect a locality's chosen level of assessment relative to market value, whyc varies significantly across the state. For this reason, New York publishes equilization rates to make assessments comparable across jurisdictions.

Data centers in New York are generally taxed under the same real property tax rules as other commercial and industrial property. However, because data centers are extremely capital intensive, serveral aspects of New York law are particularly important.

As mentioned above, assessment ratios (called level of assessment or LOA in New York) vary across New York local jurisdictions, usually cities or towns. Table 5 from New York State Department of Taxation and Finance ["Assessment Equity in New York: Results from the 2025 Market Value Survey"](https://www.tax.ny.gov/research/property/reports/cod/2025mvs/reporttext.htm) shows that levels of assessment across jurisdictions in New York in 2025 ranged widely.

Table 5. Level of assessment, as measured by 2025 State equalization rate
| Level of assessment | Number of assessing units | Percent of assessing units |
| :--- | ---: | ---: |
| 0.00 - 10.00  | 57 | 5.8% |
| 10.01 - 25.00 | 36 | 3.7%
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

The New York Office of the Swtate Comptroller (OSC) publishes the ["OSC Real Property Tax Levies, Taxable Full Value and Full Value Tax Rates"](https://www.osc.ny.gov/local-government/data/real-property-tax-levies-taxable-full-value-and-full-value-tax-rates) spreadsheet of annual tax tables. We have also included this spreadsheet in the [`/data/NY/2025-local-governments.xlsx`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/NY/2025-local-governments.xlsx) path of the open source GitHub repository for the [DataCenterAtlas.org](https://www.datacenteratlas.org/) web tool. The "County" tab of this spreadsheet includes the county full value tax rate.

> The county full value tax rate that is presented in the table has been adjusted to reflect the various payments and credits made between counties and their component local governments. It reflects the most accurate depiction of overall property tax burden at the county level and is comparable from one county to the next (see [Data Description document](https://www.osc.ny.gov/files/local-government/data/pdf/datadescription2015.pdf) for OSC data file).

For our average effective property tax rates by county, we use the full value tax rate variable in the last column of the "County" tab of the spreadsheet [`/data/NY/2025-local-governments.xlsx`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/NY/2025-local-governments.xlsx). For the five counties associated with the five boroughs (Bronx, Kings, New York, Queens, and Richmond), we use the "City" tab average effective property tax rate from the "Full Value Tax Rate" column for the City of New York City row. The code for gathering these data from the spreadsheet is available in the [`/code/NY/ny_analyses.py`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/code/NY/ny_analyses.py) file in the open source GitHub repository for the [DataCenterAtlas.org](https://www.datacenteratlas.org/) web tool. The average effective property tax rate data from this computation is stored as [`/data/NY/cnty_prop_tax_rates_ny_2025.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/NY/cnty_prop_tax_rates_ny_2025.csv) in the open source GitHub repository for the [DataCenterAtlas.org](https://www.datacenteratlas.org/) web tool.

## 20/80 data center rule
DataCenterAtlas.org treats a representative data center's market value as 20% real property (land, buildings, site improvements) and 80% tangible personal property (servers, networking, cooling, and electrical equipment). The county rate is the value-weighted average of the effective rates on the two classes, where each class rate is the assessment ratio $AR_{j,c}$ times the tax rate $\tau_{j,c}$:

$$
\tau_{avg,eff,j} = 0.2 \times AR_{j,real} \times \tau_{j,real} + 0.8 \times AR_{j,pers} \times \tau_{j,pers}
$$

New York is **case 3**: business tangible personal property is exempt statewide. Real Property Tax Law § 300 provides that "personal property, whether tangible or intangible, shall not be liable to ad valorem taxation." See [RPTL § 300](https://www.nysenate.gov/legislation/laws/RPT/300) and NYS Department of Taxation and Finance, "[Real Property Defined](https://www.tax.ny.gov/research/property/assess/training/Real%20Property%20Defined.pdf)" (accessed Dec. 1, 2026). So $AR_{j,pers} = 0$. For real property we use the full value tax rate, which is levy per dollar of full (market) value, so $AR_{j,real} = 1$ and $\tau_{j,real}$ = `full_val_tax_rate_mills` / 1,000:

$$
\tau_{avg,eff,j} = 0.2 \times \frac{\text{full value tax rate (mills)}_j}{1{,}000}
$$

This cuts every county's rate to 20% of its previous value. For example, Albany falls from 0.278% to 0.056%, and the five New York City counties fall from 2.573% to 0.515%.

*Caveat on fixtures.* Under RPTL § 102(12), some equipment attached to a building, such as heating, ventilation, air conditioning, and electrical systems, can be classified as real property (fixtures) and taxed. Part of a data center's cooling and electrical equipment, which the 20/80 rule counts as personal property, may therefore be taxable in New York. If so, the case 3 rate understates the true rate. Servers and networking equipment are personal property and are not taxed.

The output file includes the eight class columns (`assess_ratio_real`, `tax_rate_real`, `eff_rate_real`, `real_share`, `assess_ratio_pers`, `tax_rate_pers`, `eff_rate_pers`, `pers_share`) along with the original inputs. We renamed `cnty_name` to the standard `county_name`. The previous rate (full value tax rate ÷ 1,000) is kept as `full_val_tax_rate`.

## County population and Statewide row
The output also includes `county_fips` and `pop_county`, each county's July 1, 2025 resident population from U.S. Census Bureau, "[County Population Totals: 2020-2025](https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv)" (Vintage 2025, `POPESTIMATE2025`), saved as [`/data/all/co-est2025-alldata.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/co-est2025-alldata.csv). The last row, with `county_name` equal to "Statewide" and `county_fips` equal to "36000", gives the population-weighted average of every numeric column across the 62 counties. Its `pop_county` is the state's total population (20,002,427). The population-weighted statewide data center rate is 0.26%, compared with a county median of 0.10%. The gap reflects the five New York City counties, which hold 43% of the state's population and use the all-purpose city rate (see the known limitation below). The shared code for the 20/80 rule, populations, and the Statewide row is [`/code/all/cnty_tools.py`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/code/all/cnty_tools.py).

## Known limitation: the County tab rate covers only the county government
The full value tax rate on the OSC "County" tab is the **county government's levy only** ("County Wide Levy" plus county district levies, divided by county taxable full value). It does not include town, city, village, school district, fire district, or other special district levies. Outside New York City, school districts are usually the largest part of the tax bill. New York City is different: the "City" tab rate for the City of New York (25.7 mills) covers all city purposes, including schools. So the 57 counties outside New York City are understated relative to the five NYC counties, and 55 of the 62 counties fall below our 0.2% plausibility screen.

For comparison, the NYS Department of Taxation and Finance's "[Overall full-value tax rates by county (all taxing purposes)](https://www.tax.ny.gov/research/property/reports/fvtaxrates/overall_county_13.htm)" for 2021, the latest year on that page, compared with the 2025 County tab rates we use:

| County | County tab rate we use (mills, 2025) | DTF all-purpose rate (mills, 2021) |
|---|---:|---:|
| Albany | 2.78 | 27.40 |
| Allegany | 10.12 | 41.40 |
| Broome | 5.50 | 42.40 |
| Erie | 3.72 | 25.40 |

A correct all-jurisdiction rate needs the county, town, city, village, fire, and special district levies on the County, Town, City, and Village tabs of [`2025-local-governments.xlsx`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/NY/2025-local-governments.xlsx), plus school district levies. Those come from a separate OSC or Department of Taxation and Finance school district file, because this workbook has no school district tab. The levies would be summed by county and divided by county taxable full value. This fix has not been made yet.
