"""
Extract the tables that code/MS/ms_analyses.py uses from the Mississippi
sources saved unmodified in data/MS/, and write them as CSV files in data/MS/.

You only need to run this if you want to reproduce the extracted CSV files.
It requires the `pdftotext` command line tool (Poppler), which is not a Python
package; it is not needed to run ms_analyses.py.

    uv run python code/MS/ms_extract_sources.py

Sources:
1. Mississippi Department of Revenue (DOR), "Annual Report Fiscal Year 2022"
   (160 pages), https://www.dor.ms.gov/sites/default/files/statistics/annual-reports/MSDOR%20Annual%20Report%20FY%202022.pdf,
   linked from https://www.dor.ms.gov/statistics, accessed Dec. 1, 2026,
   saved as data/MS/MSDOR Annual Report FY 2022.pdf. Property tax tables for
   calendar (tax) year 2021, extracted with `pdftotext -layout` and regular
   expressions:
   - PDF pages 148-149 (printed 146-147), "Ad Valorem Assessments for All
     Counties Calendar Year 2021": assessed value of personal property
     (Class III and V), real property Class I and Class II, public service
     property (Class IV), and the property subject only to the Sec. 27-39-329
     one-mill levy and school taxes, by county
     -> MSDOR_AR_FY2022_cy2021_assessments_by_county.csv
   - PDF pages 144-147 (printed 142-145), "Assessment of Personal Property by
     Category" and "Assessment of Real Property by Category" Calendar Year
     2021: the "In Lieu" columns (property under fee-in-lieu agreements),
     cultivatable land, and total true value of personal and real property,
     by county
     -> MSDOR_AR_FY2022_cy2021_in_lieu_true_value_by_county.csv
   - PDF page 135 (printed 133), "Exempt Assessed Values Homestead Exemption"
     Calendar Year 2021, by county
     -> MSDOR_AR_FY2022_cy2021_homestead_exempt_av.csv
   - PDF pages 136-137 (printed 134-135), "Homestead Exemption Actual Tax
     Loss" Calendar Year 2021: combined county and municipal school district
     tax loss by county (regular, elderly & disabled), and the tax loss of
     each municipality
     -> MSDOR_AR_FY2022_cy2021_homestead_tax_loss_cnty_school.csv and
        MSDOR_AR_FY2022_cy2021_homestead_tax_loss_muni.csv
2. U.S. Census Bureau, 2022 Census of Governments: Finance, "2022 Individual
   Unit File" (released July 2026),
   https://www2.census.gov/programs-surveys/gov-finances/tables/2022/2022_Individual_Unit_File.zip,
   accessed Dec. 1, 2026, saved as data/MS/2022_Individual_Unit_File.zip
   (the repository's .gitignore excludes *.zip). Item T01 (property tax, in
   thousands of dollars) for every Mississippi government (state code 28),
   with the unit names, county, special district function code, and fiscal
   year end from Fin_PID_2022.txt -> census_cog2022_ms_property_tax_by_unit.csv

Checks (asserted below): 82 counties in every DOR table, and every column
sums to the printed "Total" row (the elderly and disabled homestead tax loss
column sums to $1 more than its printed total, and the 317 municipal tax
losses to $3 less than the printed $39,204,187); the Census extract sums to the published
Mississippi local and state T01 totals in 22statetypepu.txt.
"""
import io
import os
import re
import subprocess
import zipfile
from pathlib import Path
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "MS")
AR = os.path.join(data_dir, "MSDOR Annual Report FY 2022.pdf")
ZIP = os.path.join(data_dir, "2022_Individual_Unit_File.zip")
N_COUNTIES = 82
DOLLAR = r"\$[\d,]+"


def pdf_text(first, last):
    """pdftotext -layout text of PDF pages first..last (1-based)."""
    return subprocess.run(
        ["pdftotext", "-layout", "-f", str(first), "-l", str(last), AR, "-"],
        check=True, capture_output=True, text=True,
    ).stdout


def num(s):
    return int(s.replace("$", "").replace(",", ""))


# %%
# 1. Ad Valorem Assessments for All Counties, Calendar Year 2021 (pp. 148-149)
cols = ["pers_class_3_5_av", "pers_school_only_av", "real_class_1_av",
        "real_class_2_av", "real_school_only_av", "pub_svc_class_4_av",
        "tot_excl_school_only_av", "tot_school_only_av", "tot_av"]
row_re = re.compile(r"^\s*([A-Z][A-Za-z .']+?)\s+((?:\$[\d,]+\s+){8}\$[\d,]+)"
                    r"\s*$")
rows = []
for ln in pdf_text(148, 149).splitlines():
    m = row_re.match(ln)
    if m and m.group(1).strip() != "Total":
        rows.append([m.group(1).strip()] + [num(v) for v in
                                            re.findall(DOLLAR, m.group(2))])
av = pd.DataFrame(rows, columns=["county"] + cols)
assert len(av) == N_COUNTIES and av["county"].is_unique, len(av)
printed = {  # printed "Total" row (split over two lines in the PDF)
    "pers_class_3_5_av": 9_573_413_751, "pers_school_only_av": 857_083_319,
    "real_class_1_av": 8_157_918_534, "real_class_2_av": 10_891_169_961,
    "real_school_only_av": 376_399_404, "pub_svc_class_4_av": 3_575_025_430,
    "tot_excl_school_only_av": 32_197_527_676,
    "tot_school_only_av": 1_233_482_723, "tot_av": 33_431_010_399,
}
for c, v in printed.items():
    assert av[c].sum() == v, (c, av[c].sum(), v)
# Row identities
assert (av[["pers_class_3_5_av", "real_class_1_av", "real_class_2_av",
            "pub_svc_class_4_av"]].sum(axis=1)
        == av["tot_excl_school_only_av"]).all()
assert (av["pers_school_only_av"] + av["real_school_only_av"]
        == av["tot_school_only_av"]).all()
assert (av["tot_excl_school_only_av"] + av["tot_school_only_av"]
        == av["tot_av"]).all()
av.to_csv(os.path.join(
    data_dir, "MSDOR_AR_FY2022_cy2021_assessments_by_county.csv"),
    index=False)
print("Assessments by county:", av.shape)

# %%
# 2. In-lieu assessed value and true value by county (pp. 144-147)
# Personal property, first page: County, Automobiles, Mobile Homes, Furniture
# & Fixtures, Machinery & Equipment, Leased Equipment, Inventories, Banks,
# In Lieu (8 dollar columns).
p1_re = re.compile(r"^\s*([A-Z][A-Za-z .']+?)\s+((?:\$[\d,]+\s+){7}\$[\d,]+)"
                   r"\s*$")
rows = []
for ln in pdf_text(144, 144).splitlines():
    m = p1_re.match(ln)
    if m:
        rows.append([m.group(1).strip()] + [num(v) for v in
                                            re.findall(DOLLAR, m.group(2))])
pers1 = pd.DataFrame(rows, columns=[
    "county", "autos_av", "mobile_homes_av", "furn_fix_av", "mach_equip_av",
    "leased_equip_av", "inventories_av", "banks_av", "pers_in_lieu_av"])
pers_tot = pers1[pers1["county"] == "Total"].iloc[0]
pers1 = pers1[pers1["county"] != "Total"].reset_index(drop=True)
assert len(pers1) == N_COUNTIES and pers1["county"].is_unique
for c in pers1.columns[1:]:
    assert pers1[c].sum() == pers_tot[c], c
assert pers_tot["pers_in_lieu_av"] == 475_859_754

# Personal property, second page: Miscellaneous, Sec. 27-39-329 & School Tax,
# Total Assessed Value, Total True Value, Number of Parcels, Personal
# Excluding Auto & Mobile Home, Average Value Per Parcel, County.
p2_re = re.compile(r"^\s*((?:\$[\d,]+\s+){4})([\d,]+)\s+(\$[\d,]+)\s+"
                   r"(\$[\d,]+)\s+([A-Z][A-Za-z .']+?)\s*$")
rows = []
for ln in pdf_text(145, 145).splitlines():
    m = p2_re.match(ln)
    if m:
        d = [num(v) for v in re.findall(DOLLAR, m.group(1))]
        rows.append([m.group(5).strip(), d[0], d[1], d[2], d[3]])
pers2 = pd.DataFrame(rows, columns=[
    "county", "misc_av", "pers_school_only_av", "pers_tot_av_incl_so",
    "pers_true_val"])
pers2_tot = pers2[pers2["county"] == "Total"]
pers2 = pers2[pers2["county"] != "Total"].reset_index(drop=True)
assert len(pers2) == N_COUNTIES and pers2["county"].is_unique
if len(pers2_tot):
    for c in pers2.columns[1:]:
        assert pers2[c].sum() == pers2_tot[c].iloc[0], c

# Real property, second page: In Lieu, Sec. 27-39-329 & School Tax, Total
# Assessed Value of Realty, True Value, Number of Parcels, Total Acreage
# Subject to Taxation, County.
r2_re = re.compile(r"^\s*((?:\$[\d,]+\s+){4})([\d,]+)\s+([\d,]+)\s+"
                   r"([A-Z][A-Za-z .']+?)\s*$")
rows = []
for ln in pdf_text(147, 147).splitlines():
    m = r2_re.match(ln)
    if m:
        d = [num(v) for v in re.findall(DOLLAR, m.group(1))]
        rows.append([m.group(4).strip(), d[0], d[1], d[2], d[3]])
real2 = pd.DataFrame(rows, columns=[
    "county", "real_in_lieu_av", "real_school_only_av",
    "real_tot_av_incl_so", "real_true_val"])
real_tot = real2[real2["county"] == "Total"].iloc[0]
real2 = real2[real2["county"] != "Total"].reset_index(drop=True)
assert len(real2) == N_COUNTIES and real2["county"].is_unique
for c in real2.columns[1:]:
    assert real2[c].sum() == real_tot[c], c
assert real_tot["real_in_lieu_av"] == 221_907_171
assert real_tot["real_true_val"] == 156_766_905_746

# Real property, first page: Class I Land, Class I Improvements, Cultivatable
# Land, Building & Improvements on County Lands, Uncultivatable Lands, Urban
# Real Estate, Urban Improvements (7 dollar columns).
r1_re = re.compile(r"^\s*([A-Z][A-Za-z .']+?)\s+((?:\$[\d,]+\s+){6}\$[\d,]+)"
                   r"\s*$")
rows = []
for ln in pdf_text(146, 146).splitlines():
    m = r1_re.match(ln)
    if m:
        rows.append([m.group(1).strip()] + [num(v) for v in
                                            re.findall(DOLLAR, m.group(2))])
real1 = pd.DataFrame(rows, columns=[
    "county", "class1_land_av", "class1_impr_av", "cultivatable_land_av",
    "county_bldg_impr_av", "uncultivatable_land_av", "urban_real_est_av",
    "urban_impr_av"])
real1_tot = real1[real1["county"] == "Total"].iloc[0]
real1 = real1[real1["county"] != "Total"].reset_index(drop=True)
assert len(real1) == N_COUNTIES and real1["county"].is_unique
for c in real1.columns[1:]:
    assert real1[c].sum() == real1_tot[c], c
assert real1_tot["cultivatable_land_av"] == 1_129_034_726

il = pers1[["county", "pers_in_lieu_av"]].merge(
    pers2[["county", "pers_school_only_av", "pers_true_val"]],
    on="county", how="inner", validate="1:1").merge(
    real2[["county", "real_in_lieu_av", "real_school_only_av",
           "real_true_val"]], on="county", how="inner", validate="1:1")
assert len(il) == N_COUNTIES
# The school-only columns agree with the all-counties table
chk = il.merge(av, on="county", suffixes=("", "_av"), validate="1:1")
assert len(chk) == N_COUNTIES
assert (chk["pers_school_only_av"] == chk["pers_school_only_av_av"]).all()
assert (chk["real_school_only_av"] == chk["real_school_only_av_av"]).all()
il = il.merge(real1[["county", "cultivatable_land_av"]], on="county",
              how="inner", validate="1:1")
assert len(il) == N_COUNTIES
il = il[["county", "pers_in_lieu_av", "real_in_lieu_av",
         "cultivatable_land_av", "pers_true_val", "real_true_val"]]
il.to_csv(os.path.join(
    data_dir, "MSDOR_AR_FY2022_cy2021_in_lieu_true_value_by_county.csv"),
    index=False)
print("In lieu and true value by county:", il.shape)

# %%
# 3. Exempt Assessed Values Homestead Exemption, Calendar Year 2021 (p. 135).
# Three side-by-side columns: county, county, separate school district. Keep
# the (name, value) pairs that start in the first two columns.
pair_re = re.compile(r"([A-Z][A-Za-z .']*?[a-z])\s+(\$[\d,]+)")
rows = []
for ln in pdf_text(135, 135).splitlines():
    for m in pair_re.finditer(ln):
        if m.start() < 90:
            rows.append([m.group(1).strip(), num(m.group(2))])
hs = pd.DataFrame(rows, columns=["county", "homestead_exempt_av"])
hs_tot = hs[hs["county"] == "Totals"]
hs = hs[hs["county"] != "Totals"].reset_index(drop=True)
assert len(hs) == N_COUNTIES and hs["county"].is_unique, len(hs)
assert hs["homestead_exempt_av"].sum() == 4_333_180_235
assert hs_tot["homestead_exempt_av"].iloc[0] == 4_333_180_235
assert set(hs["county"]) == set(av["county"])
hs = hs.sort_values("county").reset_index(drop=True)
hs.to_csv(os.path.join(
    data_dir, "MSDOR_AR_FY2022_cy2021_homestead_exempt_av.csv"),
    index=False)
print("Homestead exempt AV by county:", hs.shape)

# %%
# 3b. Homestead Exemption Actual Tax Loss, Combined County and Municipal
# School Districts, Calendar Year 2021 (p. 136). Two side-by-side columns:
# county, regular, elderly & disabled.
loss_re = re.compile(r"([A-Z][A-Za-z .']*?[a-z])\s+(\$[\d,]+)\s+(\$[\d,]+)")
rows = []
for ln in pdf_text(136, 136).splitlines():
    for m in loss_re.finditer(ln):
        rows.append([m.group(1).strip(), num(m.group(2)), num(m.group(3))])
loss = pd.DataFrame(rows, columns=["county", "hs_loss_regular",
                                   "hs_loss_elderly_disabled"])
loss_tot = loss[loss["county"] == "Total"].iloc[0]
loss = loss[loss["county"] != "Total"].reset_index(drop=True)
assert len(loss) == N_COUNTIES and loss["county"].is_unique, len(loss)
assert set(loss["county"]) == set(av["county"])
assert loss["hs_loss_regular"].sum() == loss_tot["hs_loss_regular"] \
    == 93_994_558
# The county rows sum to $1 more than the printed total (rounding)
assert loss_tot["hs_loss_elderly_disabled"] == 226_101_672
assert loss["hs_loss_elderly_disabled"].sum() == 226_101_672 + 1
loss = loss.sort_values("county").reset_index(drop=True)
loss.to_csv(os.path.join(
    data_dir, "MSDOR_AR_FY2022_cy2021_homestead_tax_loss_cnty_school.csv"),
    index=False)
print("Homestead tax loss (county and school) by county:", loss.shape)

# 3c. Homestead Exemption Actual Tax Loss, Municipalities, CY 2021 (p. 137).
# Four side-by-side columns of municipality, amount.
mun_re = re.compile(r"([A-Z][A-Za-z .'()]*?[a-z)])\s+(\$[\d,]+)")
txt = pdf_text(137, 137)
assert "Municipalities CY 2021: $39,204,187" in txt
rows = []
for ln in txt.splitlines():
    if "Municipalities CY 2021" in ln:
        continue
    for m in mun_re.finditer(ln):
        rows.append([m.group(1).strip(), num(m.group(2))])
mun = pd.DataFrame(rows, columns=["municipality", "hs_loss_muni"])
assert mun["municipality"].is_unique
# All 317 entries parse; they sum to $3 less than the printed total
# (rounding in the source).
assert len(mun) == 317
assert mun["hs_loss_muni"].sum() == 39_204_187 - 3, mun["hs_loss_muni"].sum()
mun.to_csv(os.path.join(
    data_dir, "MSDOR_AR_FY2022_cy2021_homestead_tax_loss_muni.csv"),
    index=False)
print("Homestead tax loss by municipality:", mun.shape)

# %%
# 4. Census of Governments 2022: item T01 (property tax) for Mississippi
zf = zipfile.ZipFile(ZIP)
pid = {}
with zf.open("2022_Individual_Unit_files/Fin_PID_2022.txt") as f:
    for ln in io.TextIOWrapper(f, encoding="latin-1"):
        if ln.startswith("28"):
            pid[ln[:12]] = (ln[12:76].strip(), ln[76:111].strip(),
                            ln[136:138].strip(), ln[140:144].strip())
recs = []
with zf.open("2022_Individual_Unit_files/2022FinEstDAT_07152026modp.txt") as f:
    for ln in io.TextIOWrapper(f, encoding="latin-1"):
        if ln.startswith("28") and ln[12:15] == "T01":
            recs.append((ln[:12], int(ln[15:27]), ln[27:31], ln[31]))
cog = pd.DataFrame(recs, columns=["gov_id", "prop_tax_thous", "data_year",
                                  "imput_flag"])
cog["gov_type"] = cog["gov_id"].str[2]
cog["county_fips"] = "28" + cog["gov_id"].str[3:6]
cog["unit_name"] = cog["gov_id"].map(lambda g: pid[g][0])
cog["census_county_name"] = cog["gov_id"].map(lambda g: pid[g][1])
cog["spec_dist_func"] = cog["gov_id"].map(lambda g: pid[g][2])
cog["fy_end_mmdd"] = cog["gov_id"].map(lambda g: pid[g][3])
cog = cog[["gov_id", "gov_type", "county_fips", "census_county_name",
           "unit_name", "spec_dist_func", "fy_end_mmdd", "prop_tax_thous",
           "data_year", "imput_flag"]].sort_values("gov_id")
# Published state totals (22statetypepu.txt): level 2 = state government,
# level 3 = local government total
pub = {}
with zf.open("2022_Individual_Unit_files/22statetypepu.txt") as f:
    for ln in io.TextIOWrapper(f, encoding="latin-1"):
        if ln.startswith("28") and ln[4:7] == "T01":
            pub[ln[2]] = int(ln[8:20])
assert cog.loc[cog["gov_type"] == "0", "prop_tax_thous"].sum() == pub["2"]
assert cog.loc[cog["gov_type"] != "0", "prop_tax_thous"].sum() == pub["3"]
for lvl, t in {"5": "1", "6": "2", "8": "4", "9": "5"}.items():
    assert cog.loc[cog["gov_type"] == t, "prop_tax_thous"].sum() == pub[lvl]
cog.to_csv(os.path.join(data_dir, "census_cog2022_ms_property_tax_by_unit.csv"),
           index=False)
print("Census T01 units:", cog.shape)
print(cog.groupby("gov_type")["prop_tax_thous"].agg(["count", "sum"]))
