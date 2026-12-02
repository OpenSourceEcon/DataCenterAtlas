# North Dakota data
North Dakota has 53 counties, all of them Census counties. There are no independent cities or other county-equivalents.

Property tax in North Dakota is levied in mills on taxable value. Every parcel pays the levies of every taxing district it lies in. That means the county; a city or an organized township (or the county's unorganized road levy); a school district; and special districts such as city park districts, rural fire protection, rural ambulance, hospital, soil conservation, water resource, and recreation service districts. There is also a 1-mill state medical center levy and, in 28 counties, the Garrison Diversion Conservancy District levy. School districts are the largest piece: $745.8 million of the $1,559.0 million in 2025 ad valorem and special taxes. North Dakota Office of State Tax Commissioner, "[2025 Property Tax Statistical Report](https://www.tax.nd.gov/sites/default/files/documents/property-tax/2025-property-tax-statistical-report.pdf)," Table 3, June 2026 (accessed Dec. 2, 2026).

**Assessment.** Assessors value all property at its "true and full value" (market value) ([N.D.C.C. § 57-02-27.1](https://ndlegis.gov/cencode/t57c02.pdf), accessed Dec. 2, 2026). "Assessed valuation" is 50% of true and full value (§ 57-02-01(3)). Taxable valuation is a percentage of assessed value (§ 57-02-27(1)):
- residential property: 9%, so 4.5% of market value;
- commercial property: 10%, so **5% of market value**;
- agricultural land: 10% of an assessed value set by a statutory productivity formula (§ 57-02-27.2), not market value;
- centrally assessed (railroad, pipeline, and utility) property: 10%.

So the assessment ratio on market value for a data center's real property is $AR_{real} = 0.5 \times 0.10 = 0.05$. North Dakota caps levy growth, not assessed value growth, so new commercial property enters the roll at its full appraised value.

**Residential relief.** Several credits apply only to homes:
- the state-paid *Primary Residence Credit*, up to $1,600 per owner-occupied home, applied on the tax statement ([N.D.C.C. § 57-02-08.9](https://ndlegis.gov/cencode/t57c02.pdf); Office of State Tax Commissioner, "[Primary Residence Credit](https://www.tax.nd.gov/primary-residence-credit)," accessed Dec. 2, 2026);
- the income-limited *homestead credit* (§ 57-02-08.1);
- the *disabled veterans credit* (§ 57-02-08.8), which reduces a homestead's taxable value.

None of them apply to commercial property. Our measure is commercial taxes *levied* ÷ commercial taxable value, so none of them enters it.

**Business tangible personal property.** "All personal property is exempt" from property tax ([N.D.C.C. § 57-02-08(25)](https://ndlegis.gov/cencode/t57c02.pdf)). There are three exceptions:
- personal property of entities the State Board of Equalization assesses under N.D. Const. art. X, § 4 (pipelines and electric and gas utilities, but not railroads);
- property subject to a tax in lieu of ad valorem taxes;
- particular classes taxed by another law (mobile homes).

Personal property is everything that isn't real property (§ 57-02-05.1). Real property includes buildings and their heating, air-conditioning, ventilating, lighting, and plumbing systems. It excludes "machinery or equipment used for trade or manufacture" that is not an integral part of the building, is not essential to support it, and can be removed without materially limiting the building's use (§ 57-02-04(2)). A data center's servers, storage, and networking equipment, and most of its process cooling and power equipment, are therefore exempt. Office of State Tax Commissioner, "[Property Tax Exemptions & Credits](https://www.tax.nd.gov/property-tax-exemptions-credits)" (accessed Dec. 2, 2026): "North Dakota exempts all personal property from property taxation except" the cases above.

**Data center incentives.** These are **not** reflected in the county rates. Users can capture them with the exemption slider in the [DataCenterAtlas.org](https://www.datacenteratlas.org/) web tool.
- *Sales and use tax exemption for qualified data centers* ([N.D.C.C. § 57-39.2-04.17](https://ndlegis.gov/cencode/t57c39-2.pdf)). It exempts enterprise information technology equipment (servers, routers, cooling systems, and related equipment) and computer software bought for a newly built or substantially refurbished qualified data center. The Tax Commissioner must certify the purchases. It replaced the 2015 exemption in § 57-39.2-04.13, which expired after 2020 (N.D. Legislative Council, "[Data Center Sales and Use Tax Exemption](https://ndlegis.gov/sites/default/files/resource/research-document/27.9096.01000.pdf)," Sept. 2025). It is not a property tax incentive, and the equipment it covers is already exempt from property tax.
- *New and expanding business exemption* ([N.D.C.C. ch. 40-57.1](https://ndlegis.gov/cencode/t40c57-1.pdf)). "After negotiation with a potential project operator," a city or county may grant a partial or complete exemption of a project's buildings, structures, fixtures, and improvements for up to five years, or accept payments in lieu of taxes. The project needs a Department of Commerce certification that it is a primary sector business (§ 40-57.1-03). It is local, negotiated, and discretionary, so under the project's incentive rule it stays **out** of the rate.
- *Renaissance zone exemptions* (N.D.C.C. ch. 40-63), the local-option exemption for improvements to older commercial and residential buildings (N.D.C.C. ch. 57-02.2), and tax increment financing (N.D.C.C. ch. 40-58) all need local designation or approval. They stay out of the rate too.

We found no North Dakota statute that automatically exempts or classifies data center real property, or a broad class of commercial property that includes it, for property tax purposes. No incentive is built into the rate.

## Data and method
North Dakota Office of State Tax Commissioner, "[2025 Property Tax Statistical Report](https://www.tax.nd.gov/sites/default/files/documents/property-tax/2025-property-tax-statistical-report.pdf)" (SFN 24842, published June 22, 2026; accessed Dec. 2, 2026), and its companion Excel file, "[2025 Property Tax Statistical Report data](https://www.tax.nd.gov/sites/default/files/documents/property-tax/2025-property-tax-statistical-report-data.xlsx)" (linked from the report's table of contents; accessed Dec. 2, 2026). We have saved both files unmodified as [`/data/ND/2025-property-tax-statistical-report.pdf`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/ND/2025-property-tax-statistical-report.pdf) and [`/data/ND/2025-property-tax-statistical-report-data.xlsx`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/ND/2025-property-tax-statistical-report-data.xlsx) in the open source GitHub repository for the [DataCenterAtlas.org](https://www.datacenteratlas.org/) web tool. The report covers property taxes levied for 2025, which are payable in 2026. It is the newest edition as of Dec. 2, 2026, so the output is labeled 2025. Because the Excel release exists, no PDF extraction is needed. The script reads only the Excel file and checks it against the totals printed in the PDF.

The script uses three tables, all by county:
- **Table 1**, "Taxable Valuation of Property Subject to the General Property Tax": *Commercial Property* taxable value (the denominator), from the county auditors' abstracts of the tax list.
- **Table 5**, "Taxes Levied on Classes of Property": ad valorem taxes levied on *Rural Commercial* and *City Commercial* property (the numerator), plus *Tax Increments*.
- **Table 8**, "Average Mill by County": all-property ad valorem taxes ÷ total taxable value, used only as a comparison.

Taxes levied on a class are the sum, over every parcel in the class, of its taxable value times the total mills of every district it lies in. So taxes levied on commercial property ÷ commercial taxable value is the commercial-value-weighted average total mill rate on commercial property in the county, covering every overlapping jurisdiction. Tax increment (TIF) taxes are reported in a separate column. We allocate them to commercial property in proportion to city commercial taxes' share of city real estate taxes, because TIF districts are inside cities, the increment value is part of commercial taxable value, and its owners pay the full mill rate. The allocation adds $4.4 million to the $462.6 million of commercial taxes statewide. This is Tier B (levies ÷ value):

$$
\text{comm mills}_j = 1000 \times \frac{T^{rural\,comm}_j + T^{city\,comm}_j + T^{TIF}_j \cdot \dfrac{T^{city\,comm}_j}{T^{city\,ag}_j + T^{city\,res}_j + T^{city\,comm}_j}}{TV^{comm}_j}
$$

$$
\tau^{real}_{eff,j} = AR_{real} \times \frac{\text{comm mills}_j}{1000} = 0.05 \times \frac{\text{comm mills}_j}{1000}
$$

**Checks** (all asserted in the script):
- every column of Tables 1 and 5 sums to the printed statewide "Totals" row, including commercial taxable value of $1,828,593,309, rural and city commercial taxes of $66,540,226.23 and $396,096,480.18, and ad valorem taxes of $1,519,435,382.94;
- in every county, the Table 5 class columns add to the ad valorem subtotal, and the Table 1 classes add to the grand total;
- Table 8's average mill rate equals Table 5's ad valorem subtotal ÷ Table 1's grand total in every county, to its printed precision of 0.1 mill.

## 20/80 data center rule
DataCenterAtlas.org treats a representative data center's market value as 20% real property (land, buildings, site improvements) and 80% tangible personal property (servers, networking, cooling, and electrical equipment). The county rate is the value-weighted average of the effective rates on the two classes:

$$
\tau_{avg,eff,j} = 0.2 \times AR_{j,real} \times \tau_{j,real} + 0.8 \times AR_{j,pers} \times \tau_{j,pers}
$$

North Dakota is **case 3**: business personal property is exempt statewide (N.D.C.C. § 57-02-08(25)), so $AR_{j,pers} = 0$ and

$$
\tau_{avg,eff,j} = 0.2 \times 0.05 \times \frac{\text{comm mills}_j}{1000} = 0.01 \times \frac{\text{comm mills}_j}{1000}
$$

Equipment depreciates quickly, so in states that tax personal property its share of a data center's taxable value falls over the facility's life unless servers are refreshed. In North Dakota that doesn't matter, because the equipment isn't taxed; the 80% weight simply dilutes the real property rate. The output keeps `tax_rate_pers` equal to the commercial rate for reference, but with `assess_ratio_pers` = 0 it contributes nothing.

*Caveat on fixtures.* Cooling and electrical systems that are built into the structure and serve the building, rather than the equipment, are real property under § 57-02-04(2). If an assessor treats more of a data center's mechanical and electrical plant as real property than the 20% share implies, our case 3 rate understates the true rate.

## Results
County commercial mill rates range from 111.7 mills (Billings) to 367.4 mills (Walsh), with a county median of 278.2. The statewide commercial-value-weighted rate is 255.4 mills. On market value, that is a real property rate of 0.56% to 1.84%. After the 20/80 rule, the data center rate ranges from **0.112% (Billings)** to **0.367% (Walsh)**, with a county median of **0.278%** (Pembina) and a population-weighted statewide rate of **0.273%**.

The highest rates are in the Red River Valley and north-central counties: Walsh, Ransom, Ramsey, Grand Forks, and Hettinger. The lowest are in the Bakken oil counties and the coal and power plant counties of the west: Billings, Mountrail, McKenzie, Dunn, Slope, Burke, Williams, Oliver, and Mercer. In those counties the oil and gas gross production tax (N.D.C.C. ch. 57-51) and the coal conversion and coal severance taxes (chs. 57-60, 57-61) are levied in lieu of property tax, and part of their revenue goes to counties, cities, and school districts there. Oil-era growth has also enlarged the taxable base, so local levies are far lower. In the larger counties the rate is 0.299% in Cass (Fargo), 0.233% in Burleigh (Bismarck), 0.336% in Grand Forks, and 0.309% in Ward (Minot). In counties with reported large data center projects, it is 0.243% in Dickey (Ellendale), 0.303% in Stutsman (Jamestown), and 0.299% in Cass (Harwood).

**Comparison with published statewide figures.** The report's statewide all-property average is 238.32 mills (Table 8: $1.519 billion of ad valorem taxes ÷ $6.376 billion of taxable value). Our statewide commercial rate is 255.4 mills. It is higher because commercial property sits mostly in cities, which add city and park district levies, and because centrally assessed pipeline property in the low-levy oil counties weighs on the all-property average. On market value, the commercial real property rate of 1.28% compares with roughly 4.5% × 238 mills ≈ 1.07% for homes before credits. The data center rate is a fifth of the real property rate, because 80% of the facility is untaxed equipment.

**Cross-state check.** In `code/all/cross_state_stats.py` (Dec. 2, 2026, 37 states, 2,385 counties), North Dakota's row in [`/data/all/cnty_prop_tax_rate_stats.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/cnty_prop_tax_rate_stats.csv) is: 53 counties, simple mean 0.26%, population-weighted mean 0.27%, median 0.28%, minimum 0.11% (Billings), and maximum 0.37% (Walsh). North Dakota's median county rate is 0.97 standard deviations below the other 36 states' medians, inside the ±2 range, so the state is not flagged.

Nine counties are flagged in [`/data/all/cnty_prop_tax_rate_outliers.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/cnty_prop_tax_rate_outliers.csv):
- Billings, Dunn, McKenzie, and Mountrail (0.112%–0.129%) and Slope, Burke, Williams, Oliver, and Mercer (0.165%–0.199%) are below the 0.2% plausibility floor.
- All nine are inside the other states' log-scale fence (about 0.06%–15%). In an earlier run with 28 states, when the fence was 0.151%, Billings, Dunn, McKenzie, and Mountrail were also below it.

The rates are real. They are the report's own commercial taxes and values. Each of these counties' all-property average mill rate in Table 8 (109.8–237.5 mills) is also among the lowest in the state, and the extraction checks above rule out a parsing error. Two things combine:
1. North Dakota is a case 3 state, so the rate is only 20% of the real property rate. The other case 3 states (Hawaii, New York, Ohio, South Dakota, Minnesota, Wisconsin, Illinois, Pennsylvania, New Hampshire) also sit at the bottom of the cross-state distribution.
2. The flagged counties get in-lieu energy tax revenue and so levy few mills.

On real property alone, the flagged counties' rates are 0.56%–0.99% of market value.

**Case 3 peer check.** Because a case 3 state's rates are 0.2 × its real property rates, `cross_state_stats.py` also compares each flagged county in a case 3 state with the other nine case 3 states only (HI, IL, MN, ND, NH, NY, OH, PA, SD, WI, detected as states where every county's `eff_rate_pers` is 0). Against them, all nine flagged counties are inside the 2×IQR log fence [0.0736%, 1.9559%], so the flags reflect the state's structure (no tax on business personal property), not a data problem. See the `case3_peer_check` column of [`/data/all/cnty_prop_tax_rate_outliers.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/cnty_prop_tax_rate_outliers.csv).

**Caveats.**
- *Average across districts.* The rate is a commercial-value-weighted average over every taxing district in the county, and it is dominated by city commercial property (86% of commercial taxes statewide). A data center outside city limits pays no city or park district levy, so it will usually pay less than the county average. Rural commercial property can't be split out, because Table 1 doesn't divide commercial taxable value between rural and city property.
- *Assessment level.* We convert taxable value to market value with the statutory 5% ratio. Existing commercial property is assessed at somewhat less than market value on average; the State Board of Equalization reviews sales ratios and can adjust county classes that fall outside its tolerance. If so, the commercial mills × 0.05 slightly overstates the tax per dollar of current market value on *existing* property. A new data center is appraised at full value when it's built and pays the same mills, so 0.05 × mills is the right rate for it.
- *Timing.* The rates are for taxes levied in 2025. 2025 legislation limits most local levy growth, which will hold mill rates roughly flat or lower them as values rise.
- *Incentives.* Five-year new and expanding business exemptions, PILOTs, Renaissance zones, and TIF can lower a specific project's tax far below these rates. Users can capture them with the exemption slider in the web tool.

Our code for calculating the average effective property tax rates by county in North Dakota for 2025 is in the [`/code/ND/nd_analyses.py`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/code/ND/nd_analyses.py) file. The resulting data are saved as [`/data/ND/cnty_prop_tax_rates_nd_2025.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/ND/cnty_prop_tax_rates_nd_2025.csv) in the open source GitHub repository for the [DataCenterAtlas.org](https://www.datacenteratlas.org/) web tool. Besides the standard columns, the output keeps:
- `comm_txbl_val`, commercial taxable value;
- `rural_comm_tax`, `city_comm_tax`, `tif_tax`, `tif_comm_alloc`, and `comm_tax`, commercial taxes and the TIF allocation;
- `comm_fmv`, implied commercial market value, `comm_txbl_val` ÷ 0.05;
- `comm_mills` and `comm_mills_no_tif`, the commercial mill rate with and without the TIF allocation;
- `res_mills`, residential taxes ÷ residential taxable value;
- `avg_mill_all_prop`, the Table 8 all-property average mill rate;
- `comm_tax_rate`, commercial mills ÷ 1000;
- `all_prop_eff_rate_real`, 0.05 × Table 8 mills ÷ 1000, a comparison real property rate.

## County population and Statewide row
The output also includes `county_fips` and `pop_county`, each county's July 1, 2025 resident population from U.S. Census Bureau, "[County Population Totals: 2020-2025](https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv)" (Vintage 2025, `POPESTIMATE2025`), saved as [`/data/all/co-est2025-alldata.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/co-est2025-alldata.csv). The last row, with `county_name` equal to "Statewide" and `county_fips` equal to "38000", gives the population-weighted average of every numeric column across the 53 counties. Its `pop_county` is the state's total population (799,358). Its dollar columns are population-weighted means of county totals and have no direct meaning. The population-weighted data center rate (0.273%) is just below the county median (0.278%). The populous counties (Cass, Burleigh, Grand Forks, Ward) are near or a little above the median, but Burleigh and the oil counties of Williams, McKenzie, and Stark pull it down. The shared code for the 20/80 rule, populations, and the Statewide row is [`/code/all/cnty_tools.py`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/code/all/cnty_tools.py).

## What we did not use
- **Table 8, "Average Mill by County," as the main rate.** Its denominator includes agricultural land, valued by a productivity formula far below market value, and centrally assessed pipeline and utility property. Its numerator includes taxes on that property. The all-property average is 7% below the commercial rate statewide (from 29% below, in Sheridan, to 20% above in individual counties), so we keep it only as the comparison column `avg_mill_all_prop`.
- **Table 7, "County Mill Rates."** These are levies of county government only (general fund, road and bridge, and so on). They leave out school, city, township, and special district levies, the bulk of the tax.
- **Net taxes after the Primary Residence, homestead, and disabled veterans credits.** These credits are residential only. Using taxes net of them would mix residential relief into the measure. Table 5's taxes levied are before the credits.
- **Special taxes and special assessments** (Table 5, parts 3–5). These include payments in lieu of taxes, mobile home taxes, the electric generation, distribution, and transmission taxes, and per-parcel special assessments for streets, drains, and similar improvements. They are not mill levies on taxable value, and a new data center's special assessments depend on its site. They are left out of both the numerator and the denominator.
- **State Board of Equalization sales ratio adjustments.** A new data center is assessed at its appraised value, so we use the statutory 5% ratio rather than a sales-ratio-adjusted one (see the caveats).
- **Third-party effective rates** (Tax Foundation and similar). They measure homeowners' bills at the 9% residential ratio, after residential credits, and include no structural treatment of North Dakota's personal property exemption.
