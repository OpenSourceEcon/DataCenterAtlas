"""
Extract the Pennsylvania DCED Municipal Statistics tax reports (.xls) to CSV
for DataCenterAtlas.org

The PA Department of Community and Economic Development (DCED), Municipal
Statistics, publishes local tax rates only as Excel 97-2003 (.xls, BIFF8)
downloads. The project has no .xls reader (xlrd is not a dependency), so this
script reads the two raw files with a small standard-library BIFF8 reader
(below) and writes the rows we need to CSV files in data/PA/:

1. data/PA/CountyTaxSummary_Dyn_Excel_2025.xls
   "County Tax Information," reporting year 2025,
   https://apps.dced.pa.gov/munstats-public/ReportInformation2.aspx?report=CountyTaxSummary_Dyn_Excel
   (Year = 2025, "Display Report"), downloaded Dec. 2, 2026.
   -> data/PA/CountyTaxSummary_Dyn_Excel_2025.csv (every row, 9 columns)
2. data/PA/taxes_Dyn_Excel_2025.xls
   "Municipal Tax Information," all counties, reporting year 2025,
   https://apps.dced.pa.gov/munstats-public/ReportInformation2.aspx?report=taxes_Dyn_Excel
   (County = All Counties, Year = 2025, "Display Report"), downloaded
   Dec. 2, 2026.
   -> data/PA/taxes_Dyn_Excel_2025_real_estate.csv (rows whose tax name
      starts with "Real Estate", first 20 columns; the dropped columns are
      tax collector contact details)

The BIFF8 reader was checked against xlrd 2.0 outside this project: all
27,044 x 48 cells of the municipal file and 277 x 9 cells of the county file
match exactly. Run from the repo root:
    uv run python code/PA/pa_extract_xls.py
"""
# %%
import datetime as dt
import os
import struct
from pathlib import Path
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "PA")
CTY_XLS = "CountyTaxSummary_Dyn_Excel_2025.xls"
MUNI_XLS = "taxes_Dyn_Excel_2025.xls"


# %%
# Minimal standard-library reader for Excel 97-2003 (BIFF8) workbooks
def read_cfb_stream(path, name="Workbook"):
    """Return the bytes of one stream from an OLE2 compound file."""
    with open(path, "rb") as f:
        data = f.read()
    assert data[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", "not an OLE2 file"
    ssz = 1 << struct.unpack_from("<H", data, 30)[0]
    n_fat, dir_start = struct.unpack_from("<II", data, 44)
    mini_cutoff = struct.unpack_from("<I", data, 56)[0]
    difat_start, n_difat = struct.unpack_from("<II", data, 68)

    def sector(i):
        o = 512 + i * ssz
        return data[o:o + ssz]

    difat = list(struct.unpack_from("<109I", data, 76))
    d = difat_start
    for _ in range(n_difat):
        vals = struct.unpack("<%dI" % (ssz // 4), sector(d))
        difat += vals[:-1]
        d = vals[-1]
    fat = []
    for i in difat[:n_fat]:
        fat += struct.unpack("<%dI" % (ssz // 4), sector(i))

    def chain(start):
        out, i = [], start
        while i < 0xFFFFFFFA:
            out.append(sector(i))
            i = fat[i]
            assert len(out) <= len(fat), "FAT chain loop"
        return b"".join(out)

    dirs = chain(dir_start)
    for k in range(len(dirs) // 128):
        e = dirs[k * 128:(k + 1) * 128]
        nlen = struct.unpack_from("<H", e, 64)[0]
        ename = e[:max(nlen - 2, 0)].decode("utf-16-le")
        start, size = struct.unpack_from("<II", e, 116)
        if ename == name:
            assert size >= mini_cutoff, "mini stream not supported"
            return chain(start)[:size]
    raise KeyError(name)


def _rk(v):
    """Decode an RK-encoded number."""
    if v & 2:
        x = float((v >> 2) - (1 << 30) if v & 0x80000000 else v >> 2)
    else:
        x = struct.unpack("<d", struct.pack("<Q", (v & 0xFFFFFFFC) << 32))[0]
    return x / 100 if v & 1 else x


def _read_str(buf, pos, cch_size=2):
    """Read a BIFF8 unicode string; return (string, next position)."""
    cch = struct.unpack_from("<H" if cch_size == 2 else "<B", buf, pos)[0]
    pos += cch_size
    flags = buf[pos]
    pos += 1
    runs = ext = 0
    if flags & 8:
        runs = struct.unpack_from("<H", buf, pos)[0]
        pos += 2
    if flags & 4:
        ext = struct.unpack_from("<I", buf, pos)[0]
        pos += 4
    if flags & 1:
        s = buf[pos:pos + 2 * cch].decode("utf-16-le")
        pos += 2 * cch
    else:
        s = buf[pos:pos + cch].decode("latin-1")
        pos += cch
    return s, pos + 4 * runs + ext


def _parse_sst(chunks):
    """Shared string table: SST record body plus its CONTINUE bodies."""
    out = []
    n = struct.unpack_from("<I", chunks[0], 4)[0]
    ci, pos, buf = 0, 8, chunks[0]
    while len(out) < n:
        if pos >= len(buf):
            ci, pos = ci + 1, 0
            buf = chunks[ci]
        cch = struct.unpack_from("<H", buf, pos)[0]
        flags = buf[pos + 2]
        pos += 3
        runs = ext = 0
        if flags & 8:
            runs = struct.unpack_from("<H", buf, pos)[0]
            pos += 2
        if flags & 4:
            ext = struct.unpack_from("<I", buf, pos)[0]
            pos += 4
        parts, left, wide = [], cch, flags & 1
        while True:
            take = min(left, (len(buf) - pos) // (2 if wide else 1))
            if wide:
                parts.append(buf[pos:pos + 2 * take].decode("utf-16-le"))
                pos += 2 * take
            else:
                parts.append(buf[pos:pos + take].decode("latin-1"))
                pos += take
            left -= take
            if left == 0:
                break
            # A string split across records restarts with a new flags byte
            ci, pos = ci + 1, 0
            buf = chunks[ci]
            wide = buf[0] & 1
            pos = 1
        out.append("".join(parts))
        skip = 4 * runs + ext
        while skip > 0:
            if pos >= len(buf):
                ci, pos = ci + 1, 0
                buf = chunks[ci]
            step = min(skip, len(buf) - pos)
            pos += step
            skip -= step
    return out


def read_xls(path):
    """Return {sheet name: list of rows} for a BIFF8 workbook. Cells are
    str, float, or None. Dates are left as Excel serial numbers."""
    recs = []
    wb = read_cfb_stream(path)
    pos = 0
    while pos + 4 <= len(wb):
        rtype, rlen = struct.unpack_from("<HH", wb, pos)
        recs.append((rtype, wb[pos + 4:pos + 4 + rlen]))
        pos += 4 + rlen
    sst, names = [], []
    i = 0
    while i < len(recs):
        t, b = recs[i]
        if t == 0x00FC:  # SST
            chunks = [b]
            while i + 1 < len(recs) and recs[i + 1][0] == 0x003C:
                i += 1
                chunks.append(recs[i][1])
            sst = _parse_sst(chunks)
        elif t == 0x0085:  # BOUNDSHEET
            names.append(_read_str(b, 6, cch_size=1)[0])
        i += 1
    sheets, cur, depth, pending = [], None, 0, None
    for t, b in recs:
        if t == 0x0809:  # BOF
            depth += 1
            if depth == 1 and struct.unpack_from("<H", b, 2)[0] == 0x0010:
                cur = {}
            continue
        if t == 0x000A:  # EOF
            depth -= 1
            if cur is not None and depth == 0:
                sheets.append(cur)
                cur = None
            continue
        if cur is None:
            continue
        if t == 0x00FD:  # LABELSST
            r, c, _, k = struct.unpack_from("<HHHI", b)
            cur[(r, c)] = sst[k]
        elif t == 0x0203:  # NUMBER
            r, c, _, v = struct.unpack_from("<HHHd", b)
            cur[(r, c)] = v
        elif t == 0x027E:  # RK
            r, c, _, v = struct.unpack_from("<HHHI", b)
            cur[(r, c)] = _rk(v)
        elif t == 0x00BD:  # MULRK
            r, c0 = struct.unpack_from("<HH", b)
            for j in range((len(b) - 6) // 6):
                v = struct.unpack_from("<I", b, 4 + 6 * j + 2)[0]
                cur[(r, c0 + j)] = _rk(v)
        elif t == 0x0204:  # LABEL
            r, c, _ = struct.unpack_from("<HHH", b)
            cur[(r, c)] = _read_str(b, 6)[0]
        elif t == 0x0006:  # FORMULA (cached result)
            r, c, _ = struct.unpack_from("<HHH", b)
            res = b[6:14]
            if res[6:8] == b"\xff\xff":
                if res[0] == 0:
                    pending = (r, c)  # string result in next STRING record
                elif res[0] == 1:
                    cur[(r, c)] = float(res[2])
            else:
                cur[(r, c)] = struct.unpack("<d", res)[0]
        elif t == 0x0207 and pending is not None:  # STRING
            cur[pending] = _read_str(b, 0)[0]
            pending = None
        elif t == 0x0205:  # BOOLERR
            r, c, _, v, e = struct.unpack_from("<HHHBB", b)
            if e == 0:
                cur[(r, c)] = float(v)
    out = {}
    for nm, cells in zip(names, sheets):
        nr = max(r for r, _ in cells) + 1 if cells else 0
        nc = max(c for _, c in cells) + 1 if cells else 0
        out[nm] = [[cells.get((r, c)) for c in range(nc)] for r in range(nr)]
    return out


def excel_date(x):
    """Excel serial date (1900 system) -> ISO date string."""
    if x is None or isinstance(x, str) or pd.isna(x):
        return None if not isinstance(x, str) else x
    return (dt.date(1899, 12, 30) + dt.timedelta(days=int(x))).isoformat()


def sheet_df(path):
    sheets = read_xls(path)
    assert len(sheets) == 1, f"Expected one sheet in {path}"
    rows = list(sheets.values())[0]
    return pd.DataFrame(rows[1:], columns=rows[0])


# %%
# County tax rates (all counties, reporting year 2025)
cty = sheet_df(os.path.join(data_dir, CTY_XLS))
assert cty.columns.tolist() == [
    "County", "Reporting Year", "Tax Name", "Tax Amount",
    "Low Income Exemption", "Homestead/Farmstead Exclusion",
    "Effective Date", "Tax Abatement Ordinance",
    "Tax Increment Financing Program",
], cty.columns.tolist()
assert len(cty) == 276, len(cty)
assert (cty["Reporting Year"] == 2025).all()
cty["Reporting Year"] = cty["Reporting Year"].astype(int)
cty["Effective Date"] = cty["Effective Date"].map(excel_date)
# Every county except Philadelphia (a consolidated city-county whose real
# estate tax is in the municipal file) has one "Real Estate Total(mills)"
# row equal to the sum of its millage rows (general purpose, debt service,
# library, and so on).
mills = cty[cty["Tax Name"].str.contains("(mills)", regex=False)]
is_tot = mills["Tax Name"] == "Real Estate Total(mills)"
tot = mills[is_tot].set_index("County")["Tax Amount"]
comp = mills[~is_tot].groupby("County")["Tax Amount"].sum()
assert tot.index.is_unique and len(tot) == 66
assert sorted(set(cty["County"]) - set(tot.index)) == []
assert "PHILADELPHIA" not in tot.index
assert (tot - comp.reindex(tot.index)).abs().max() < 1e-6
print(f"County file: {len(cty)} rows, {len(tot)} counties with a real "
      "estate total")
cty.to_csv(os.path.join(data_dir, CTY_XLS.replace(".xls", ".csv")),
           index=False)

# %%
# Municipal and school district tax rates (all counties, reporting year
# 2025). One row per municipality x school district x tax.
muni = sheet_df(os.path.join(data_dir, MUNI_XLS))
assert len(muni) == 27043, len(muni)
assert (muni["Reporting Year"] == 2025).all()
keep = muni.columns[:20].tolist()
assert keep[:10] == [
    "Reporting Year", "County", "Municipality ID", "Municipality",
    "School District ID", "School District", "Tax Name",
    "Municipal Tax Amount", "School District Tax Amount", "Total Tax Rate",
], keep
re_muni = muni.loc[
    muni["Tax Name"].str.upper().str.startswith("REAL ESTATE"), keep
].copy()
re_muni["Reporting Year"] = re_muni["Reporting Year"].astype(int)
# A few amounts are stored as the text "0"; convert all three to numbers.
for c in ["Municipal Tax Amount", "School District Tax Amount",
          "Total Tax Rate"]:
    re_muni[c] = pd.to_numeric(re_muni[c], errors="raise")
for c in ["Municipal Effective Date", "School District Effective Date"]:
    re_muni[c] = re_muni[c].map(excel_date)
# Check: each municipality x school district has one total row whose
# municipal and school amounts equal the sums of the component rows.
is_tot = re_muni["Tax Name"] == "REAL ESTATE - TOTAL (mills)"
k = ["Municipality ID", "School District ID"]
amt = ["Municipal Tax Amount", "School District Tax Amount"]
t = re_muni[is_tot].set_index(k)[amt].fillna(0)
c = re_muni[~is_tot].groupby(k)[amt].sum().reindex(t.index)
assert t.index.is_unique
assert (t - c).abs().max().max() < 1e-6
print(f"Municipal file: {len(muni)} rows, {len(re_muni)} real estate rows, "
      f"{len(t)} municipality x school district totals")
re_muni.to_csv(
    os.path.join(data_dir, MUNI_XLS.replace(".xls", "_real_estate.csv")),
    index=False,
)
print("Wrote CSVs to data/PA/")

# %%
