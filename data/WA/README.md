# Washington data
The State of Washington has 39 counties.

Washington state assessment ratios by county are the total assessed value of property in the county divided by the total true and fair value (fair market value). In 2025, these county assessment ratios for both real and personal property (combined) ranged from 75.1 to 96.3. See Washington Department of Revenue, "[Property Tax Statistics 2025](https://dor.wa.gov/sites/default/files/2025-10/PropTx2025_2.pdf)", Table on page 16, "Comparison of Assessment Ratios for Taxes Due in 2024 and 2025 by County," Oct. 2025.

The Washington Department of Revenue, "[Property Tax Statistics 2025](https://dor.wa.gov/sites/default/files/2025-10/PropTx2025_2.pdf)" document also has a Table on page 92 of "Comparison of Average Levy Rates by Year Due in 2018-2025. These levy rates are reported by county as dollars of total property tax liability per $1,000 of assessed value.

Our definition of average effective property tax rate by county is the total levy amount by county divided by the current use assessment value by county. The "[Property Tax Statistics 2025](https://dor.wa.gov/sites/default/files/2025-10/PropTx2025_2.pdf)" document has this table on page 91. We take these as our county average effective tax rates, and extract them directly from the spreadsheet ([`Table_27_2025.xlsx`](https://dor.wa.gov/sites/default/files/2025-10/Table_27_2025.xlsx)) associated with the table on page 91 of the PDF document. We have saved this table as [`/data/WA/Table_27_2025.xlsx`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/WA/Table_27_2025.xlsx) in the open source repository for the DataCenterAtlas.org web tool.

The average effective property tax rate data from this computation is stored as [`/data/wA/cnty_prop_tax_rates_wa_2025.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/WA/cnty_prop_tax_rates_wa_2025.csv) in the open source GitHub repository for the DataCenterAtlas.org web tool. All the code that used the source data above to calculate the average effective property tax rates by county in Georgia is available as [`/code/WA/wa_analyses.py`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/code/WA/wa_analyses.py).

**Business personal property.** Washington taxes business tangible personal property (machinery, equipment, furniture, and supplies) unless specifically exempt, and "personal property tax rates are the same as for real property." See Washington Department of Revenue, "[Personal property tax](https://dor.wa.gov/education/industry-guides/real-estate-industry/personal-property-tax)," accessed Dec. 1, 2026, and RCW "[84.04.080](https://app.leg.wa.gov/RCW/default.aspx?cite=84.04.080)."

## The 20/80 data center rule, county populations, and the Statewide row
Following the rule we apply to every state in the [DataCenterAtlas.org](https://www.datacenteratlas.org/) web tool, a representative data center's market value is 20% real property (land, buildings, site improvements) and 80% tangible personal property (servers, networking, cooling, and electrical equipment). The county rate is the value-weighted average of the effective rates on the two classes, where each class rate is the assessment ratio $AR_{i,j}$ (assessed ÷ market value) times the tax rate per dollar of assessed value $\tau_{i,j}$:

$$
\tau_{avg,eff,i} = 0.2 \times AR_{i,real} \times \tau_{i,real} + 0.8 \times AR_{i,pers} \times \tau_{i,pers} \quad\text{for all}\quad i
$$

Washington is **case 1**: we set $AR_{i,real} = AR_{i,pers} = 1$ and $\tau_{i,real} = \tau_{i,pers}$ = the Table 27 effective rate, so the 20/80 weights do not change the county rates.

The output also includes `pop_county`, each county's July 1, 2025 resident population from U.S. Census Bureau, "[County Population Totals: 2020-2025](https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv)" (Vintage 2025, column `POPESTIMATE2025`), saved as [`/data/all/co-est2025-alldata.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/co-est2025-alldata.csv), and `county_fips`, the 5-digit Census county code. The last row, with `county_name` equal to "Statewide" and `county_fips` equal to "53000", gives the population-weighted average of every numeric column across the 39 counties; its `pop_county` is the state's total population (8,001,020). The population-weighted statewide data center rate is 0.83%, compared with a county median of 0.76%. The statewide average is above the median because the most populous counties have above-median rates.

The output columns were standardized in Dec. 2026: `avg_eff_prop_tax_rate_2025` and `avg_eff_prop_tax_pct_2025` became `avg_eff_prop_tax_rate` and `avg_eff_prop_tax_pct`, and the published Table 27 rate is kept as `eff_rate_tab27_pct`. The rates are unchanged except for float32 rounding (at most $10^{-9}$).
