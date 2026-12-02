# Hawaii data
Hawaii has five Census counties: Hawaii (15001), Honolulu (15003, the consolidated City and County of Honolulu), Kalawao (15005), Kauai (15007), and Maui (15009). Kalawao County, the Kalaupapa Settlement on the north shore of Molokai, has no county government. It is "under the jurisdiction and control of the department of health" ([HRS §326-34](https://data.capitol.hawaii.gov/hrscurrent/Vol06_Ch0321-0344/HRS0326/HRS_0326-0034.htm), accessed Dec. 1, 2026), and its 2025 population was 82.

**Who levies property tax.** Only the four county governments (Honolulu, Maui, Hawaii, and Kauai) levy property tax. The State has no property tax, and Hawaii has no independent school districts or special taxing districts. The State Department of Education is funded from the State general fund. Since 1981 the Hawaii Constitution has provided that "all functions, powers and duties relating to the taxation of real property shall be exercised exclusively by the counties, with the exception of the county of Kalawao" ([Haw. Const. art. VIII, §3](https://data.capitol.hawaii.gov/hrscurrent/Vol01_Ch0001-0042F/05-CONST/CONST_0008-0003.htm), accessed Dec. 1, 2026). Each county council sets a tax rate per $1,000 of net taxable value for each land use class every year. So a county's rate for a class is the complete rate that every property in that class pays anywhere in the county. There are no overlapping jurisdictions to add.

**Assessment.** Each county appraises all taxable real property (land and buildings) annually at 100% of market value. The Lincoln Institute summary says, "All taxable real property is assessed at 100 percent of fair market value," and that only the four county governments use the property tax and "only real property is taxed" (Lincoln Institute of Land Policy, "[Significant Features of the Property Tax: State-by-State Property Tax at a Glance, Hawaii](https://www.lincolninst.edu/sites/default/files/hi_october_2023.pdf)," Oct. 2023, accessed Dec. 1, 2026). Hawaii has no cap on assessed value growth for commercial or industrial property. Several counties once taxed land and improvements at different rates, including Honolulu's "inverted" split rate and Kauai's until fiscal year 2013. Today, "in all four counties, land and improvements within each class are taxed at a single rate" (Lincoln Institute, p. 5). The FY 2026-27 rate tables give one rate per class, so we don't need to split a data center's real property into land and buildings.

**Classes and residential relief.** Rates vary widely by class. Owner-occupied homes pay the lowest rates and get large home exemptions. Hotel and resort, timeshare, short-term rental, and high-value non-owner-occupied residential property pay the highest. In FY 2026-27 the commercial and industrial rates are flat (not tiered by value) in all four counties. They are equal in Honolulu, Hawaii, and Kauai counties, while Maui's industrial rate is $1.00 per $1,000 above its commercial rate. None of the residential exemptions or tiers apply to a data center.

**Business tangible personal property.** Hawaii does not tax personal property. The counties' constitutional power covers only real property. In *In re Tax Appeal of Kaheawa Wind Power, LLC v. County of Maui*, SCAP-17-0000816 (Haw. Jan. 21, 2020) ([opinion](https://www.courts.state.hi.us/wp-content/uploads/2020/01/SCAP-17-0000816ada.pdf), accessed Dec. 1, 2026), the Hawaii Supreme Court held that Maui County "exceeded its constitutional authority by amending MCC § 3.48.005 to expand its definition of 'real property' to include 'personal property'" so that it could tax wind turbines. A data center's servers, networking, and other equipment are therefore not subject to property tax. Hawaii taxes business equipment through the general excise tax on its sale and use tax on imports, not through the property tax. This is case 3 of the 20/80 rule below.

**Data center incentives.** We found no statutory or county property tax incentive specific to data centers in Hawaii (as of Dec. 1, 2026). The following are **not** reflected in the county rates. Users can capture any incentive with the exemption slider in the [DataCenterAtlas.org](https://www.datacenteratlas.org/) web tool.
- *Technology infrastructure renovation tax credit.* Bills in the 2024–2026 legislative sessions would revive this credit and extend "technology-enabled infrastructure" to include data servers. Examples are SB 338 ([SD2, 2025](https://data.capitol.hawaii.gov/sessions/session2025/bills/SB338_SD2_.pdf) and [HD1, 2026](https://data.capitol.hawaii.gov/sessions/session2026/bills/SB338_HD1_.PDF)) and [HB 1784 (2024)](https://data.capitol.hawaii.gov/sessions/session2024/bills/HB1784_HD1_.pdf). The credit is against the State's income tax, not the county property tax, and we could not confirm from an official source that any version was enacted.
- *Enterprise zones* ([HRS chapter 209E](https://data.capitol.hawaii.gov/hrscurrent/Vol04_Ch0201-0257/HRS0209E/)). Qualifying businesses get State general excise and income tax benefits. The Lincoln Institute summary notes that enterprise zones "may include a property tax reduction" at a county's option. Any such reduction is discretionary and requires an application.
- *County exemptions.* Each county's real property tax code has its own exemptions. Examples are exemptions for nonprofit, government-leased, and dedicated agricultural land. These explain the gap between gross and net commercial and industrial valuation below. None is specific to data centers.

## Data and method
Technical Branch, Real Property Assessment Division, Department of Budget and Fiscal Services, City and County of Honolulu, "[2026-27 Statewide Reports](https://realproperty.honolulu.gov/statewide-reports/2026-27/)," July 2026 (accessed Dec. 1, 2026). The Real Property Assessment Division compiles these reports each year for all four counties from the counties' certified tax rolls and council-adopted rates. We used and saved six of the PDFs in the open source GitHub repository for the [DataCenterAtlas.org](https://www.datacenteratlas.org/) web tool:
- "[Real Property Tax Rates for Tax Year July 1, 2026 to June 30, 2027](https://realproperty.honolulu.gov/media/b3pcwo2o/state-report-fy27-final_tax-rates.pdf)," saved as [`/data/HI/state-report-fy27-final_tax-rates.pdf`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/HI/state-report-fy27-final_tax-rates.pdf). This is the tax rate per $1,000 of net taxable value for every county and land use class.
- "[Statewide Real Property Tax Valuation for Tax Year July 1, 2026 to June 30, 2027](https://realproperty.honolulu.gov/media/fmnbucie/state-report-fy27-state.pdf)," saved as [`/data/HI/state-report-fy27-state.pdf`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/HI/state-report-fy27-state.pdf).
- The four county valuation reports. Each gives gross valuation, exemptions, net valuation, valuation for tax rate, tax rate, and amounts raised by land use class, in thousands of dollars:
  - [City and County of Honolulu](https://realproperty.honolulu.gov/media/uegfccnp/state-report-fy27-final_honolulu.pdf), saved as [`/data/HI/state-report-fy27-final_honolulu.pdf`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/HI/state-report-fy27-final_honolulu.pdf)
  - [Maui County](https://realproperty.honolulu.gov/media/quanfjfh/state-report-fy27_final_maui.pdf), saved as [`/data/HI/state-report-fy27_final_maui.pdf`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/HI/state-report-fy27_final_maui.pdf)
  - [Hawaii County](https://realproperty.honolulu.gov/media/1qkhsgej/state-report-fy27-final_hawaii.pdf), saved as [`/data/HI/state-report-fy27-final_hawaii.pdf`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/HI/state-report-fy27-final_hawaii.pdf)
  - [Kauai County](https://realproperty.honolulu.gov/media/3txnaost/state-report-fy27-final_kauai.pdf), saved as [`/data/HI/state-report-fy27-final_kauai.pdf`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/HI/state-report-fy27-final_kauai.pdf)

Hawaii's tax year is the county fiscal year, July 1, 2026 to June 30, 2027 (FY 2026-27). Following the project's convention for fiscal years, we label it with the year it ends, **2027**. It is the newest year published as of Dec. 1, 2026. The FY 2025-26 commercial and industrial rates were the same in every county.

**Extraction.** We extracted each PDF with `pdftotext -layout` and a regular expression parser, [`/code/HI/hi_extract_pdfs.py`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/code/HI/hi_extract_pdfs.py), into a CSV of the same name in `/data/HI/`. These are [`state-report-fy27-final_tax-rates.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/HI/state-report-fy27-final_tax-rates.csv) (61 county-class rates), [`state-report-fy27-state.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/HI/state-report-fy27-state.csv), and the four county CSVs. The county CSVs have one row per class, one row per value tier of tiered classes, and the printed TOTAL row. The script checks the extraction against the PDFs four ways:
1. In each county report, the class rows sum to the printed TOTAL for every value column within $5,000 of rounding.
2. Tier rows sum to their class row.
3. Rate × valuation for tax rate ÷ 1,000 equals the printed amount raised within $1,000 for every rated row.
4. The commercial and industrial rates in each county report equal those in the tax rate report, and the four counties' commercial, industrial, and TOTAL rows sum to the statewide report.

**Which class.** We use the **Industrial** class rate. Data centers are usually sited on industrially zoned land. In Maui County, classification depends on a parcel's highest and best use, with "major consideration" to zoning (Maui County Code §3.48.305, as described in county FAQs; see Maui County Real Property Assessment Division, "[Classification for Tax Rate Purposes](https://www.mauicounty.gov/755/Classification-for-Tax-Rate-Purposes)"). Honolulu, Hawaii, and Kauai counties tax commercial and industrial property at the same rate, so the choice matters only in Maui. There, the industrial rate ($7.05) is 16.5% above the commercial rate ($6.05). The output keeps the commercial rate (`comm_rate_per_1000`, `comm_tax_rate`) and the data center rate under the commercial class (`comm_class_dc_rate`) for comparison.

This is closest to Tier C in our ranking. The county's statutory class rate is the complete rate (no overlapping jurisdictions), and assessment is at 100% of market value, so the tax per dollar of market value on real property in county $i$ is

$$
\tau^{real}_{eff,i} = AR_{real} \times \tau_{i,ind} = 1.0 \times \frac{\text{Industrial rate per \$1,000}_i}{1000}
$$

**Kalawao County.** The constitution excludes Kalawao from the counties' real property taxing power, and none of the valuation reports lists it. Nearly all of its land is State-owned and in the Kalaupapa National Historical Park, which is not taxable and could not host a data center. For taxation and other purposes, the statutes group Kalawao with Maui County: "The islands of Maui, Molokai, Lanai, and Kahoolawe and the counties of Maui and Kalawao" form one district group, with Kalawao as its own "Kalawao district" ([HRS §4-1(2)](https://data.capitol.hawaii.gov/hrscurrent/Vol01_Ch0001-0042F/HRS0004/HRS_0004-0001.htm), accessed Dec. 1, 2026). A 2026 bill would end Kalawao County and fold it into Maui County ([SB 1432 HD2](https://data.capitol.hawaii.gov/sessions/session2026/bills/SB1432_HD2_.HTM)). We therefore give Kalawao **Maui County's rates**, marked by `rate_county` = "Maui", with its valuation columns set to 0. With 82 residents, it has no effect on the population-weighted statewide rate.

## 20/80 data center rule
DataCenterAtlas.org treats a representative data center's market value as 20% real property (land, buildings, site improvements) and 80% tangible personal property (servers, networking, cooling, and electrical equipment). The county rate is the value-weighted average of the effective rates on the two classes:

$$
\tau_{avg,eff,i} = 0.2 \times AR_{i,real} \times \tau_{i,real} + 0.8 \times AR_{i,pers} \times \tau_{i,pers}
$$

Hawaii is **case 3**: personal property is not taxed anywhere in the state (Haw. Const. art. VIII, §3; *Kaheawa Wind Power*), so $AR_{i,pers} = 0$ and

$$
\tau_{avg,eff,i} = 0.2 \times 1.0 \times \frac{\text{Industrial rate per \$1,000}_i}{1000}
$$

The output keeps `tax_rate_pers` equal to the industrial rate for reference, but with `assess_ratio_pers` = 0 it contributes nothing. Equipment depreciates quickly, so in states that tax personal property its share of a data center's taxable value falls over the facility's life unless servers are refreshed. In Hawaii that doesn't matter for the tax, because equipment isn't taxed at all; the 80% weight simply dilutes the real property rate. Cooling and electrical systems that are built into the structure are part of the building and are taxed as real property. To the extent the 20/80 rule counts them as personal property, the case 3 rate understates a Hawaii data center's tax.

## Results
| County | Industrial rate per $1,000 | Real property rate | Data center rate |
|---|---|---|---|
| Hawaii | $10.70 | 1.070% | 0.214% |
| Honolulu | $12.40 | 1.240% | **0.248%** |
| Kalawao (Maui rates) | $7.05 | 0.705% | 0.141% |
| Kauai | $8.10 | 0.810% | 0.162% |
| Maui | $7.05 | 0.705% | **0.141%** |
| Statewide (population-weighted) | $11.33 | 1.133% | **0.227%** |

The data center rate ranges from **0.141% (Maui and Kalawao)** to **0.248% (Honolulu)**, with a county median of **0.162%** (Kauai). The population-weighted statewide rate is **0.227%**, well above the median because Honolulu, with 69% of the state's population, has the highest rate. Under the commercial class instead, only Maui and Kalawao change, to 0.121%.

**Comparison with published statewide figures.** In FY 2026-27, the four counties raise $593.6 million from commercial and industrial property on $51.9 billion of valuation for tax rate. That is a value-weighted rate of 1.144%, close to our population-weighted real property rate of 1.133%. On all classes, the counties raise $3.30 billion on $485.4 billion of valuation, 0.68%, because homes pay much lower rates. The Lincoln Institute ranks Hawaii's effective tax rate on a median-value owner-occupied home last among the 50 states and D.C., at 0.3% (Table HI-1, 2016–2020). As a comparison column, `ci_tax_per_gross_val` divides commercial and industrial taxes by *gross* (pre-exemption) valuation. It is 1.06% in Honolulu, 0.96% in Hawaii, 0.69% in Kauai, and 0.59% in Maui, lower than the statutory rates because 4–16% of commercial or industrial gross value is exempt (nonprofit, government, and other exemptions). A new taxable data center would not get those exemptions, so we use the statutory rate.

**Cross-state check.** In `code/all/cross_state_stats.py` (Dec. 1, 2026, 26 states, 1,716 counties), comparing Hawaii with 25 other states, Hawaii's row in [`/data/all/cnty_prop_tax_rate_stats.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/cnty_prop_tax_rate_stats.csv) is:
- 5 counties
- simple mean 0.18%, population-weighted mean 0.23%, median 0.16%
- minimum 0.14% (Kalawao and Maui), maximum 0.25% (Honolulu)

Hawaii's median is 1.31 standard deviations below the other states' medians, inside the 2-SD range, so the state is not flagged. (It was flagged, at 2.03 standard deviations below, when compared with 20 other finished states.) Three counties, Maui, Kalawao, and Kauai, fall below both the other states' log-scale fence (0.182%) and the 0.2% plausibility floor, and are listed in [`/data/all/cnty_prop_tax_rate_outliers.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/cnty_prop_tax_rate_outliers.csv). The fence and z-score move as states are added. These flags are real, not errors. Hawaii combines the nation's lowest property tax rates with case 3, under which only 20% of a data center's value is taxed. Its real property rates on commercial and industrial property, 0.7%–1.24% of market value, are ordinary. The other case 3 states, New York and Ohio, sit at 0.24%–0.66% with real property rates about twice Hawaii's. The rates are the statutory rates printed in the official table, applied per $1,000 (rate ÷ 1000), and they reproduce the amounts raised in each county report, which rules out a units or parsing error.

**Caveats.**
- *Class choice.* A data center sited in a commercial zone in Maui County would pay the commercial rate, 14% less than our Maui figure.
- *Equipment fixtures.* See the 20/80 section. Built-in cooling and electrical systems are taxed as real property, so the true rate is somewhat higher than the case 3 rate.
- *Timing.* County councils reset rates every June. The commercial and industrial rates were unchanged from FY 2025-26 to FY 2026-27.
- *Incentives.* County enterprise zone or other exemptions, if granted, would lower a data center's tax. Users can capture them with the exemption slider in the web tool.

Our code for calculating the average effective property tax rates by county in Hawaii for 2027 (FY 2026-27) is in the [`/code/HI/hi_analyses.py`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/code/HI/hi_analyses.py) file. The resulting data are saved as [`/data/HI/cnty_prop_tax_rates_hi_2027.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/HI/cnty_prop_tax_rates_hi_2027.csv) in the open source GitHub repository for the [DataCenterAtlas.org](https://www.datacenteratlas.org/) web tool. Besides the standard columns, the output keeps the following columns:
- `rate_county`: the county whose rates are used
- `ind_rate_per_1000` and `comm_rate_per_1000`: the industrial and commercial rates per $1,000
- `comm_*_thous` and `ind_*_thous`: commercial and industrial gross valuation, net valuation, and amounts raised, in thousands of dollars
- `ind_tax_rate` and `comm_tax_rate`: the industrial and commercial rates as fractions
- `ci_tax_per_gross_val`: commercial and industrial taxes per dollar of gross valuation
- `comm_class_dc_rate`: the data center rate under the commercial class

## County population and Statewide row
The output also includes `pop_county`, each county's resident population from U.S. Census Bureau, "[County Population Totals: 2020-2025](https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv)" (Vintage 2025), saved as [`/data/all/co-est2025-alldata.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/co-est2025-alldata.csv). The data year is 2027, so we use July 1, 2025, the newest year in the file. The last row, with `county_name` equal to "Statewide" and `county_fips` equal to "15000", gives the population-weighted average of every numeric column across the 5 counties. Its `pop_county` is the state's total population (1,432,820). The averages of the valuation columns in that row have no economic meaning.

## What we did not use
- *State of Hawaii Data Book, Table 9.48 "Real Property Tax Rates, by County"* (DBEDT, e.g. [2024 edition](https://files.hawaii.gov/dbedt/economic/databook/2024-individual/09/094924.pdf)). It reprints the same county rates but lags a year or more behind the Real Property Assessment Division's statewide reports.
- *Amounts raised ÷ valuation for all classes* (0.68% statewide). This blends in owner-occupied residential property, which pays far lower rates and gets large exemptions, so it would understate the rate on a data center.
- *Third-party homeowner effective rates* (Tax Foundation, Lincoln Institute). These measure homeowners' bills, not the commercial or industrial class.
- *Kalawao-specific rate.* There is none; see Kalawao County above.
