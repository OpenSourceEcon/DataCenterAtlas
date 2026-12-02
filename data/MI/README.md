# Michigan data
Michigan has 83 counties, and every one is a Census county. There are no independent cities or other county-equivalents. Every parcel lies in exactly one township or city; villages lie inside townships.

Property taxes in Michigan are levied by the State (the 6-mill State Education Tax, SET), counties, townships, cities, villages, local school districts, intermediate school districts (ISDs), community college districts, and authorities (library, transit, airport, district library, and others). Local school districts levy up to 18 mills for operating purposes on non-homestead property, which homesteads don't pay. On commercial, industrial, and utility property, school taxes (including the SET) were 62% of all 2025 levies. Michigan Department of Treasury, "[2025 Commercial, Industrial and Utility Property Tax Report](https://www.michigan.gov/taxes/-/media/Project/Websites/taxes/Tax-Levy-Reports/2025-CIU-Tax-Levy-Report.pdf)" (Form 2825), p. ii (accessed Dec. 2, 2026).

**Assessment.** Property is assessed at 50% of true cash (market) value. That is its state equalized value (SEV), after county and State Tax Commission equalization (Mich. Const. art. IX, § 3; [MCL 211.27a](https://legislature.mi.gov/Laws/MCL?objectName=mcl-211-27a)). Since Proposal A (1994), taxes are levied on *taxable value* (TV). TV starts at SEV, and after that it can grow each year by no more than the lesser of 5% or inflation until the property is sold, while additions are added at SEV. So a newly built data center enters the roll with TV = SEV = 50% of true cash value. The ratio is the same for every class of property. Personal property's TV equals its SEV, because its depreciated value falls faster than the cap allows TV to grow.

**Residential relief.** A principal residence (homestead) is exempt from the 18 school operating mills ([MCL 380.1211(1)](https://legislature.mi.gov/Laws/MCL?objectName=mcl-380-1211)). In 2025 the statewide average rate was 35.10 mills on homesteads and 54.01 mills on non-homestead property (Treasury, "[2025 Ad Valorem Property Tax Report](https://www.michigan.gov/taxes/-/media/Project/Websites/taxes/Tax-Levy-Reports/2025-Ad-Valorem-Tax-Levy-Report.pdf)," p. 1). Rates computed over all property therefore understate the rate on commercial property.

**Business personal property.** Michigan taxes business personal property. It classifies personal property by the class of the parcel it sits on ([MCL 211.34c(3)](https://legislature.mi.gov/Laws/MCL?objectName=mcl-211-34c)):
- *Commercial personal property* (CPP) is "all equipment, furniture, and fixtures on commercial parcels." A commercial parcel is one used for business, including "providing services" (§ 211.34c(2)(b)).
- *Industrial personal property* (IPP) is "all machinery and equipment ... on industrial parcels," and an industrial parcel is one used for manufacturing or processing or as a utility site (§ 211.34c(2)(d)).

A data center provides services and doesn't manufacture, so we treat its parcel as commercial and its servers, networking, cooling, and electrical equipment as CPP. CPP is "exempt from 12 of the mills levied under this section," that is, 12 of the 18 school operating mills ([MCL 380.1211(4)](https://legislature.mi.gov/Laws/MCL?objectName=mcl-380-1211)). It pays the SET and every other levy. IPP is exempt from all 18 school operating mills and from the 6-mill SET. Treasury's levy reports say the same thing: "Industrial Personal Property [is exempt] from up to 18 mills of local school district operating millage and the 6 mill State Education Tax. Commercial Personal Property is exempted from up to 12 mills of local school district operating millage" (CIU report, Preface). These are statutory exemptions that apply automatically to every parcel in the class, so under the project rule they go into the rate (see the 20/80 section below). **Decision (Dec. 2026): we keep data center equipment classified as commercial personal property.** The industrial personal property version is kept only as the comparison column `ipp_avg_eff_rate`.

Two other statutory exemptions don't change the rate for a data center:
- The *eligible manufacturing personal property* (EMPP) exemption (MCL 211.9m, 211.9n) requires property used more than 50% in industrial processing or direct integrated support, which a data center doesn't do.
- The *small business taxpayer exemption* (MCL 211.9o) covers a taxpayer whose commercial and industrial personal property in a local unit totals less than $180,000 of true cash value. That is negligible for a data center.

**Data center incentives.** These are **not** reflected in the county rates. Users can capture them with the exemption slider in the [DataCenterAtlas.org](https://www.datacenteratlas.org/) web tool.
- *Enterprise data center sales and use tax exemption* (2024 PA 207 and 2024 PA 181; [MCL 205.54ee](https://legislature.mi.gov/Laws/MCL?objectName=mcl-205-54ee), MCL 205.94cc). The Michigan Strategic Fund certifies qualifying data centers, which are then exempt from the 6% sales and use tax on data center equipment from April 22, 2025 through 2050, or 2065 on brownfield or former power plant sites. No new certificates can be issued after 2029. This is not a property tax incentive. It works the other way: a certified facility must not receive "any state or local Property Tax Benefit including, but not limited to, property tax benefits available under the General Property Tax Act ..., the Michigan Renaissance Zone Act ..., or under 1974 PA 198 ..., unless the Governing Body of each Local Unit of Government affected by the property tax benefit approves the receipt of the Property Tax Benefit by resolution." Michigan Economic Development Corporation, "[Enterprise Data Center Guidelines](https://www.michiganbusiness.org/globalassets/documents/data-center/enterprise-data-center-guidelines.pdf)" (accessed Dec. 2, 2026). Certified data centers are therefore expected to pay the full statutory rate unless every affected local unit votes otherwise.
- *Local, discretionary abatements.* These include Industrial Facilities Exemption certificates (1974 PA 198, MCL 207.551 et seq.; roughly half the millage on new facilities, granted by the local unit and approved by the State Tax Commission), New Personal Property exemptions in eligible distressed communities (1998 PA 328, MCL 211.9f; local and Michigan Strategic Fund approval), Commercial Facilities (1978 PA 255) and Commercial Rehabilitation (2005 PA 210) exemptions, Renaissance Zones (MCL 125.2681 et seq.), and payments in lieu of taxes. All of them need an application and local approval, so they stay out of the rate. [MCL 211.7ff](https://legislature.mi.gov/Laws/MCL?objectName=mcl-211-7ff) (2015 PA 252) exempts the personal property of a data center at a Renaissance Zone site approved in 2016 with at least $100 million of investment. It is tied to one discretionary zone designation, not a broad class of property, so it stays out too.
- *Brownfield tax increment financing* (1996 PA 381) captures the increase in taxes on a site but doesn't lower the owner's bill.

## Data and method
Michigan Department of Treasury, "[2025 Commercial, Industrial and Utility Property Tax Report](https://www.michigan.gov/taxes/-/media/Project/Websites/taxes/Tax-Levy-Reports/2025-CIU-Tax-Levy-Report.pdf)" (Form 2825, "Taxable Valuations and Average Tax Rate Data, Tax Levies for Counties, Townships, Cities, Villages and Schools"), March 2026, linked from Treasury's "[Commercial, Industrial & Utility Property Tax Levy Reports](https://www.michigan.gov/taxes/property/commercial-industrial-utility-property-tax-levy-reports)" page (accessed Dec. 2, 2026). We have also saved this file as [`/data/MI/2025-CIU-Tax-Levy-Report.pdf`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/MI/2025-CIU-Tax-Levy-Report.pdf) in the open source GitHub repository for the [DataCenterAtlas.org](https://www.datacenteratlas.org/) web tool. Treasury uses this report to set the statewide average rate on state-assessed utility property. It is the newest edition as of Dec. 2, 2026 and covers tax year 2025 (summer and winter 2025 levies), so our output is labeled 2025.

For comparison only, we also use Treasury's "[2025 Ad Valorem Property Tax Report](https://www.michigan.gov/taxes/-/media/Project/Websites/taxes/Tax-Levy-Reports/2025-Ad-Valorem-Tax-Levy-Report.pdf)" (Form 625, all classes of property), from the "[Ad Valorem Property Tax Levy Reports](https://www.michigan.gov/taxes/property/reports/ad-valorem-property-tax-levy-reports)" page (accessed Dec. 2, 2026), saved as [`/data/MI/2025-Ad-Valorem-Tax-Levy-Report.pdf`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/MI/2025-Ad-Valorem-Tax-Levy-Report.pdf).

**Extraction.** Both reports are PDFs exported from Excel. [`/code/MI/mi_extract_pdfs.py`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/code/MI/mi_extract_pdfs.py) runs `pdftotext -layout` on the county summary pages and parses each county row with a regular expression. It writes:
- [`2025-CIU-Tax-Levy-Report_cnty_summary.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/MI/2025-CIU-Tax-Levy-Report_cnty_summary.csv), from report pp. 1–12: "Average Property Tax Rate Data" (CIU taxable value, SET, all other taxes, total tax levied, and average rate) and the county, township, city, village, and school "Property Taxes Levied" tables.
- [`2025-Ad-Valorem-Tax-Levy-Report_cnty_avg_rate.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/MI/2025-Ad-Valorem-Tax-Levy-Report_cnty_avg_rate.csv), the all-class "Average Property Tax Rate Data" table.

Each file has the 83 counties plus the printed "STATE TOTALS" row. The script asserts that:
- every column sums to the printed totals;
- SET plus other taxes equals each county's total levy, and levy ÷ TV reproduces each printed average rate;
- township plus city TV equals county TV;
- the county + township + city + village + school levies add up to each county's total.

The extraction turned up two problems in Treasury's tables:
- The village table has no row for Presque Isle County, although its STATE TOTALS include it. We filled the row with the totals minus the 82 printed counties ($2,105,522 TV; $10,578.47 levy). With that fill, Presque Isle's components match its total levy to the cent.
- Huron County's total levy in the average-rate table is $14,910.66 (0.05%) more than its components. The same gap separates that table's STATE TOTALS from the report's recap total, so it is a Treasury inconsistency. We keep the printed total; the effect is 0.017 mills.

**Method (Tier B).** For county $j$, the CIU report gives $L_j$, the total 2025 tax levied by every jurisdiction (SET, county, township, city, village, authorities, local school, ISD, and community college) on commercial, industrial, and utility real and personal property. It also gives that property's taxable value, $TV_j$. Abated property under PA 198 and similar acts is on separate specific-tax rolls and is not in either number. The published CIU average rate $L_j/TV_j$ is a CIU-value-weighted average over every taxing district in the county. Tax increment captures by DDAs and brownfield authorities are included in the levies, as they should be.

That average is diluted by IPP and Renaissance Zone property, which don't pay the SET or school operating mills. In 2025 they had $7.29 billion and $0.60 billion of CIU TV statewide (p. 1). Every other dollar of CIU TV pays exactly 6 SET mills. So the share of CIU TV that pays the SET is

$$
s_j = \frac{SET_j}{0.006 \times TV_j}
$$

$s_j$ is 0.94 statewide. It is as low as 0.42 in Gratiot, 0.53 in Huron, and 0.57 in Tuscola, where wind farms are IPP. If the exempt property pays every levy except the 24 SET and school operating mills, the average rate on CIU property that pays the full non-homestead millage is

$$
\tau^{full}_j = \frac{L_j}{TV_j} + 24 \times (1 - s_j) \quad\text{mills}
$$

Statewide, this is 55.57 mills, against the published CIU average of 54.14 mills and Treasury's all-class non-homestead average of 54.01 mills. It is higher than the latter because CIU property is concentrated in cities, which have high millage.

## 20/80 data center rule
DataCenterAtlas.org treats a representative data center's market value as 20% real property (land, buildings, site improvements) and 80% tangible personal property (servers, networking, cooling, and electrical equipment). The county rate is the value-weighted average of the effective rates on the two classes:

$$
\tau_{avg,eff,j} = 0.2 \times AR_{j,real} \times \tau_{j,real} + 0.8 \times AR_{j,pers} \times \tau_{j,pers}
$$

Michigan is **case 2**. The assessment ratio is the same for both classes, $AR_{real} = AR_{pers} = 0.5$ (TV = SEV = 50% of true cash value for new property). The tax rates differ: real property on a commercial parcel pays $\tau^{full}_j$, and the equipment, as CPP, pays 12 fewer school operating mills:

$$
\tau_{avg,eff,j} = 0.2 \times 0.5 \times \frac{\tau^{full}_j}{1000} + 0.8 \times 0.5 \times \frac{\tau^{full}_j - 12}{1000} = 0.5 \times \frac{\tau^{full}_j}{1000} - 0.0048
$$

The CPP exemption lowers every county's rate by 0.48 percentage points. Equipment depreciates quickly under the State Tax Commission's personal property multiplier tables, so the personal share of a data center's *taxable* value falls over its life unless servers are refreshed. The real property's TV also falls below 50% of market value over time if market value grows faster than the Proposal A cap.

The output keeps every input: CIU TV, SET, other and total levies, the levy components, the published average rate (`ciu_avg_rate_mills`), `set_paying_share`, `ciu_exempt_share`, `full_nonhmstd_rate_mills`, `cpp_rate_mills`, and the standard 20/80 columns. It also has three comparison columns the web tool does not use:
- `unadj_ciu_avg_eff_rate`: 0.5 × the published CIU average rate for both classes, with no IPP add-back and no CPP exemption. Our rate is 74%–113% of it (median 83%).
- `ipp_avg_eff_rate`: the 20/80 rate if the equipment were IPP (exempt from all 24 SET and school operating mills), for example if an assessor classified a data center parcel as industrial. It is about 0.48 percentage points below our rate, at 1.83% statewide.
- `all_class_avg_rate_mills`: Treasury's all-class average rate (levies on all property ÷ all TV), which includes homesteads.

The output also includes `county_fips` and `pop_county`, each county's July 1, 2025 resident population from U.S. Census Bureau, "[County Population Totals: 2020-2025](https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/counties/totals/co-est2025-alldata.csv)" (Vintage 2025), saved as [`/data/all/co-est2025-alldata.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/co-est2025-alldata.csv). Treasury's "Saint Clair" and "Saint Joseph" become the Census names "St. Clair" and "St. Joseph". The last row, with `county_name` equal to "Statewide" and `county_fips` equal to "26000", gives the population-weighted average of every numeric column across the 83 counties. Its `pop_county` is the state's total population (10,127,884). The shared code for the 20/80 rule, populations, and the Statewide row is [`/code/all/cnty_tools.py`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/code/all/cnty_tools.py).

Our code for calculating the average effective property tax rates by county in Michigan for 2025 is in the [`/code/MI/mi_analyses.py`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/code/MI/mi_analyses.py) file. The resulting data are saved as [`/data/MI/cnty_prop_tax_rates_mi_2025.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/MI/cnty_prop_tax_rates_mi_2025.csv) in the open source GitHub repository for the [DataCenterAtlas.org](https://www.datacenteratlas.org/) web tool.

## Results
Data center rates range from **1.34% (Leelanau)** to **3.17% (Ingham)**, with a county median of **1.98% (Baraga, Ionia, Iron)** and a population-weighted statewide rate of **2.31%**.
- *Highest:* Ingham (Lansing, 73.1 full mills), Wayne (Detroit, 2.88%), Washtenaw (2.63%), Kalamazoo (2.51%), and Calhoun (2.47%).
- *Lowest:* Leelanau, Mackinac, Alcona, Berrien, and Oscoda (1.34%–1.51%), resort and rural counties with low millage.
- *Gap between the two averages:* the population-weighted rate is above the median because the most populous counties (Wayne, Oakland, Macomb, Kent, and Washtenaw) have high city and school millage.
- *Counties with data center projects:* Kent 2.06%, Oakland 2.20%, Washtenaw 2.63%, Macomb 2.37%, Genesee 2.43%, and Lenawee 2.05%.

**Comparison with published statewide figures.** Treasury's statewide CIU average rate is 54.14 mills of taxable value (p. ii). At a 50% ratio that is 2.71% of market value on real property; our statewide full non-homestead rate of 55.57 mills gives 2.78%. The data center rate is lower, 2.31% population-weighted, because 80% of the value is CPP, which pays 12 fewer mills. All-class figures are much lower. Treasury's all-class average rate is 42.19 mills, and statewide TV is only 70% of SEV ($511.1 billion vs. $732.9 billion) because of the Proposal A cap. That implies about 1.47% of market value for all property and less for homesteads, which is the basis of third-party "effective rate" figures. A new commercial property pays more than those figures for three reasons: it pays the 18 non-homestead school mills, its TV starts at the full 50% of value, and much of it sits in high-millage cities.

**Cross-state check.** In `code/all/cross_state_stats.py` (Dec. 2, 2026, 37 states, 2,385 counties), Michigan's row in [`/data/all/cnty_prop_tax_rate_stats.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/cnty_prop_tax_rate_stats.csv) is:
- 83 counties;
- simple mean 1.98%, population-weighted mean 2.31%, median 1.98%;
- minimum 1.34% (Leelanau), maximum 3.17% (Ingham).

Michigan's median is 1.23 standard deviations above the other 36 states' medians, inside the ±2 range, so the state is not flagged. No Michigan county appears in [`/data/all/cnty_prop_tax_rate_outliers.csv`](https://github.com/OpenSourceEcon/DataCenterAtlas/blob/main/data/all/cnty_prop_tax_rate_outliers.csv). Michigan sits with the higher-rate states (IN, CO, MS, VA, SC) because it taxes business personal property at the full non-homestead millage less 12 mills, with no general exemption.

**Caveats.**
- *Cities vs. townships.* The county rate is weighted by CIU taxable value, which is concentrated in cities. Cities levy far more than townships: statewide, CIU property paid 55.55 mills (excluding the SET) in cities and 40.06 mills in townships (report pp. 51 and 60). Large data centers are often built in townships, so in many counties the rate at a specific site will be lower than the county rate. Wayne County's rate in particular reflects Detroit's millage.
- *Renaissance Zones.* The add-back assumes the property missing from the SET base pays every levy except the 24 SET and school operating mills, which is true of IPP. Renaissance Zone property ($0.60 billion statewide) pays almost no local levies either, so in counties with large zones $\tau^{full}_j$ is still slightly too low.
- *CPP inside the full rate.* $\tau^{full}_j$ averages over all SET-paying CIU property, including CPP, which pays 12 fewer mills, and school districts that levy less than 18 operating mills after Headlee rollbacks. Both make it slightly lower than the rate on commercial real property. CPP is a small share of CIU TV (total personal property of all classes was $37.6 billion of TV statewide, much of it utility property), so the bias is a fraction of a mill.
- *Classification.* If an assessor classified a data center parcel as industrial, its equipment would be IPP, and the rate would be `ipp_avg_eff_rate`, about 0.48 points lower.
- *Incentives.* PA 198, PA 328, Renaissance Zone, and other local abatements, and PILOTs, can cut a project's bill sharply. They are left out and can be captured with the web tool's exemption slider. Certified enterprise data centers must forgo them unless every affected local unit approves.

## What we did not use
- **Treasury "Total Rates" reports** ("[2025 Total Rates](https://www.michigan.gov/taxes/property/estimator/related/millage-rates)," homestead and non-homestead total millage for every township/city × school district combination). They list the statutory non-homestead rate for each combination but give no taxable values, so a county average would weight a tiny township–school district fragment the same as a city. The CIU report's levy ÷ TV is already value-weighted.
- **All-class average rates** (Ad Valorem report). They include homesteads, which don't pay the 18 school operating mills, so they understate the commercial rate by roughly 10 mills. We keep them only as `all_class_avg_rate_mills`.
- **The published CIU average rate without adjustment.** It mixes in IPP and Renaissance Zone property, which pay no SET or school operating mills, and in wind-farm counties it understates the rate on commercial property by up to 14 mills (Gratiot). We keep it as `unadj_ciu_avg_eff_rate`.
- **State Tax Commission SEV and TV by class** ("[2025 Annual Report](https://www.michigan.gov/treasury/-/media/Project/Websites/treasury/STC/2025/2025-Annual-Report.pdf)," Appendix 3). It has values by county and class but no levies, and personal property is not split into commercial, industrial, and utility.
- **Third-party effective rates** (Tax Foundation and similar). They measure homeowners' bills on capped taxable values.
