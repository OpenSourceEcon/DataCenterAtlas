# Nevada data
The State of Nevada has 17 counties, which include 16 traditional counties and one independent city (Carson City).

Nevada levies no state income tax, and property taxes fund schools, counties, cities, unincorporated towns, special districts (fire, library, hospital, water, and others), redevelopment agencies, and the State, which levies 17 cents per $100 of assessed value. The Nevada Constitution and statutes cap the combined tax rate in any tax district at $3.64 per $100 of assessed value (NRS 361.453), plus a 2-cent State levy that the 2025 Legislature placed outside the cap, so the highest possible combined rate is $3.66 per $100.

**Assessment.** Nevada assesses all taxable property, real and personal, commercial and residential, at 35% of *taxable value* (NRS "[361.225](https://www.leg.state.nv.us/NRS/NRS-361.html#NRS361Sec225)"). Taxable value is not market value. Land is valued at full cash value, but improvements are valued at replacement cost new less depreciation of 1.5% a year (up to 50%), and taxable value may not exceed full cash value (NRS "[361.227](https://www.leg.state.nv.us/NRS/NRS-361.html#NRS361Sec227)"). For a long-held home in a fast-appreciating market, taxable value can be far below market value. For a newly built data center, it is close to cost: land at full cash value, buildings at replacement cost new, and equipment at acquisition cost.

**Business personal property.** Personal property is taxed at the same 35% assessment ratio and the same combined tax rates as real property. Its taxable value is acquisition cost less depreciation under the Department of Taxation's schedules. So a data center's servers, networking, cooling, and electrical equipment are taxable.

**Tax cap abatements.** Nevada's general property tax abatement limits the year-over-year increase in the tax bill on existing property: 3% for owner-occupied homes and qualifying rentals, and up to 8% (set by county by formula) for all other property, including commercial property (NRS 361.4722–361.4724). See Nevada Governor's Office of Economic Development, "[Tax Abatements Overview](https://goed.nv.gov/wp-content/uploads/2024/03/Tax-Abatements-Overview-MAR2024.pdf)," Mar. 2024. The cap applies to increases on existing property, not to a new facility's first-year bill, and a data center's equipment depreciates, so the cap matters little for a new data center.

**Data center incentives.** Nevada treats data centers differently from other commercial property. Since 2015, it has offered special tax abatements for qualifying data centers that meet investment and employment requirements:
- Up to 75% abatement of personal property taxes for 10 or 20 years. Business tangible personal property is often a large portion of a data center's value.
- Major sales and use tax reductions, to a minimum of 2%.

The requirements to receive the 10-year abatements are:
- Within 5 years, employ 10 full-time employees who are Nevada residents.
- Pay at least 100% of the statewide average wage.
- Within 5 years, invest at least $25 million in cumulative capital expenditures between the applicant and tenants.

The requirements to receive the 20-year abatements are:
- Within 5 years, employ 50 full-time employees who are Nevada residents.
- Pay at least 100% of the statewide average wage.
- Within 5 years, invest at least $100 million in cumulative capital expenditures between the applicant and tenants.

There are some other basic requirements for both lengths of abatement, like maintaining the business in Nevada for 10 years. See Nevada Governor's Office of Economic Development, "[Business Incentives](https://goed.nv.gov/incentives)" page, section "Data Center Abatements." These abatements mean that a qualifying data center will face a much lower effective property tax rate than other businesses, because tangible personal property is such a large portion of its value. The county rates below do **not** reflect these abatements. Users can capture them with the exemption slider in the [DataCenterAtlas.org](https://www.datacenteratlas.org/) web tool.

## Data and method
Nevada Department of Taxation, Division of Local Government Services, "[Property Tax Rates for Nevada Local Governments, Fiscal Year 2026-2027](https://tax.nv.gov/wp-content/uploads/2026/06/FY-2026-2027-Tax-Levied-Revised-page-iii.pdf)" (the "Redbook"), certified by the Nevada Tax Commission June 25, 2026 (accessed Dec. 1, 2026). This is the edition with the revised page iii, listed on the Department's "[Local Government Finance (LGF) Publications](https://tax.nv.gov/news-publications/local-government-finance-publications)" page. We have also saved this file as [`/data/NV/FY-2026-2027-Tax-Levied-Revised-page-iii.pdf`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/NV/FY-2026-2027-Tax-Levied-Revised-page-iii.pdf) in the open source GitHub repository for the [DataCenterAtlas.org](https://www.datacenteratlas.org/) web tool. FY 2026-27 is labeled 2027, the year it ends.

We used `pdftotext -layout` and a regular expression parser to extract two tables from the Redbook to CSV files, and checked them against the totals printed in the PDF:

| File | Redbook table | Check |
|---|---|---|
| [`FY-2026-2027-Tax-Levied_cnty_summary.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/NV/FY-2026-2027-Tax-Levied_cnty_summary.csv) | Page II, "Property Tax Distribution for FY 2026-2027": total assessed value (including net proceeds of minerals), projected property tax revenue for schools, counties, cities, towns, combined special districts, and the State, total revenue, and the published "Average Co. Wide Tax Rate" for FY 2026-27 and FY 2025-26 | Assessed value matches the printed total ($222,121,132,050) exactly; revenue is within $3 of the printed $7,199,930,417 (rounding) |
| [`FY-2026-2027-Tax-Levied_rda_incremental.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/NV/FY-2026-2027-Tax-Levied_rda_incremental.csv) | Section E, redevelopment agencies: incremental assessed value and the county each is excluded from | The 14 agencies sum to the $9,490,141,418 in the page II footnote |

**Average combined tax rate.** The Redbook's county assessed value leaves out the incremental value of redevelopment areas, but its special districts column includes the tax revenue those agencies receive. So we compute each county's average combined tax rate per dollar of assessed value, across all overlapping jurisdictions, as total projected revenue divided by assessed value plus redevelopment incremental value:

$$
\tau_i = \frac{Rev^{schools}_i + Rev^{county}_i + Rev^{cities}_i + Rev^{towns}_i + Rev^{special}_i + Rev^{state}_i}{AV_i + RDA_i} \quad\text{for all}\quad i
$$

This reproduces the Redbook's published "Average Co. Wide Tax Rate" to four decimal places in 16 of the 17 counties. The exception is Clark County, whose published rate ($2.9656 per $100) is below the rate implied by its own components ($3.0081). The published figure also implies a drop of 5.7% from FY 2025-26, even though Clark's revenue rose 2.8% and its assessed value 2.4%. We use the component-based rate and keep the published rates in the output for comparison (`avg_cnty_wide_tax_rate_2627`, `avg_cnty_wide_tax_rate_2526`).

The revenue is *projected* revenue before the tax cap abatement (page iii of the Redbook shows revenue net of abatement: $5.67 billion statewide versus $7.10 billion projected, about 20% lower). That is the right basis for a new data center, whose first-year bill is not capped.

**The 20/80 data center rule.** Following the rule we apply to every state in the [DataCenterAtlas.org](https://www.datacenteratlas.org/) web tool, a representative data center's market value is 20% real property (land, buildings, site improvements) and 80% tangible personal property (servers, networking, cooling, and electrical equipment). The county rate is the value-weighted average of the effective rates on the two classes, where each class rate is the assessment ratio $AR_{i,j}$ times the tax rate per dollar of assessed value $\tau_{i,j}$:

$$
\tau_{avg,eff,i} = 0.2 \times AR_{i,real} \times \tau_{i,real} + 0.8 \times AR_{i,pers} \times \tau_{i,pers} \quad\text{for all}\quad i
$$

Nevada is **case 1**: $AR_{i,real} = AR_{i,pers} = 0.35$ and $\tau_{i,real} = \tau_{i,pers} = \tau_i$, so the 20/80 weights do not change the rate, and $\tau_{avg,eff,i} = 0.35 \times \tau_i$. Because a new data center's taxable value is close to its cost, this is its tax per dollar of market value. As a check, the highest possible rate is $0.35 \times 3.66\% = 1.281\%$, which is exactly Mineral County's rate.

**Populations and the Statewide row.** The output also includes `county_fips` and `pop_county`, each county's July 1, 2025 resident population (the newest year available) from U.S. Census Bureau, "[County Population Totals: 2020-2025](https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv)" (Vintage 2025), saved as [`/data/all/co-est2025-alldata.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/co-est2025-alldata.csv). The last row, with `county_name` equal to "Statewide" and `county_fips` equal to "32000", gives the population-weighted average of every numeric column across the 17 counties; its `pop_county` is the state's total population (3,282,188).

Our code is in [`/code/NV/nv_analyses.py`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/code/NV/nv_analyses.py), which uses the shared helpers in [`/code/all/cnty_tools.py`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/code/all/cnty_tools.py). The resulting data are saved as [`/data/NV/cnty_prop_tax_rates_nv_2027.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/NV/cnty_prop_tax_rates_nv_2027.csv) in the open source GitHub repository for the [DataCenterAtlas.org](https://www.datacenteratlas.org/) web tool.

**Results.** County rates range from 0.73% (Eureka) to 1.28% (Mineral), with a median of 1.09%. The population-weighted statewide rate is 1.09%. Clark County (Las Vegas, 73% of the state's population) is 1.05%, and Washoe County (Reno) is 1.23%. Eureka and Humboldt have the lowest combined tax rates ($2.08 and $2.58 per $100); both are major gold-mining counties with large tax bases, including net proceeds of minerals, relative to their populations. In `code/all/cross_state_stats.py` (Dec. 2, 2026, 37 states, 2,385 counties), Nevada's median is 0.08 standard deviations above the other 36 states' medians, and no county is flagged; see [`/data/all/cnty_prop_tax_rate_stats.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/cnty_prop_tax_rate_stats.csv) and [`/data/all/cnty_prop_tax_rate_outliers.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/cnty_prop_tax_rate_outliers.csv).

**Caveats.**
- *Within-county variation.* $\tau_i$ is an average over every tax district in the county. A data center's actual rate depends on its tax district (for example, whether it is inside a city, town, or fire district) and can be higher or lower.
- *Taxable value vs. market value.* The rate is per dollar of taxable value. It equals the rate per dollar of market value for a new facility, but as buildings depreciate at 1.5% a year for tax purposes, an older data center's taxable value can drift below market value.
- *Incentives.* The data center abatements (up to 75% of personal property tax) are not in the rates.

## Comparison with the earlier third-party rates
Before Dec. 2026, this file used county effective rates from [Property Tax Explorer](https://propertytaxexplorer.com/us/nevada), which appear to be the same as the Tax Foundation's [county property tax rates](https://taxfoundation.org/data/all/state/property-taxes-by-state-county/). Their method is not published. Those rates are about half the official-data rates: 0.51% statewide (population-weighted) versus 1.09%. The likely reason is that they measure homeowners' tax bills relative to home market values. Homes' taxable values are well below market (depreciated replacement cost for buildings) and their bills are held down by the 3% residential cap, neither of which applies to a new data center.

| County | Official-data rate | Earlier third-party rate | Difference (pct. points) | Ratio |
|---|---|---|---|---|
| Carson City | 1.24% | 0.46% | +0.78 | 2.69 |
| Churchill | 1.07% | 0.52% | +0.55 | 2.06 |
| Clark | 1.05% | 0.52% | +0.53 | 2.02 |
| Douglas | 1.09% | 0.45% | +0.64 | 2.42 |
| Elko | 1.07% | 0.56% | +0.51 | 1.91 |
| Esmeralda | 1.09% | 0.52% | +0.57 | 2.10 |
| Eureka | 0.73% | 0.34% | +0.39 | 2.14 |
| Humboldt | 0.90% | 0.56% | +0.34 | 1.61 |
| Lander | 1.18% | 0.73% | +0.45 | 1.61 |
| Lincoln | 1.08% | 0.54% | +0.54 | 1.99 |
| Lyon | 1.25% | 0.50% | +0.75 | 2.49 |
| Mineral | 1.28% | 0.73% | +0.55 | 1.75 |
| Nye | 1.20% | 0.51% | +0.69 | 2.35 |
| Pershing | 1.09% | 0.68% | +0.41 | 1.61 |
| Storey | 1.21% | 0.42% | +0.79 | 2.88 |
| Washoe | 1.23% | 0.46% | +0.77 | 2.68 |
| White Pine | 1.28% | 0.55% | +0.73 | 2.33 |
| **Statewide (population-weighted)** | **1.09%** | **0.51%** | **+0.58** | **2.14** |

## What we did not use
- **Property Tax Explorer / Tax Foundation county effective rates.** Replaced in Dec. 2026, as described above: the method is unpublished and the rates reflect homeowners' tax bills.
- **Revenue projections divided by an estimated market value.** An earlier approach divided the "Total Allowed Ad Valorem Revenue" from the Department's "[Local Government Finance Revenue Projections, Fiscal Year 2025-2026, Final](https://tax.nv.gov/wp-content/uploads/2025/03/Final-Revenue-Projections-FY25.26.pdf)" by a market value estimated as assessed value ÷ 0.35 times a statewide before/after-exemption ratio from the Department's "[Annual Report: Fiscal Year 2025](https://tax.nv.gov/wp-content/uploads/2026/01/FY25_AnnualReport_FINAL.pdf)." It gave implausible rates, because it mixed entity-level allowed revenue with a statewide exemption adjustment. The Redbook's county revenue totals and assessed values make that adjustment unnecessary.
- **The Redbook's published county average rates as the input.** We reproduce them from their components instead, because Clark County's published rate is inconsistent with its components (see above).
