"""
Extract the New Jersey DCA Division of Local Government Services (DLGS)
"2025 Property Tax Information" workbooks (.xls) to CSV for
DataCenterAtlas.org

DLGS publishes these tables only as Excel 97-2003 (.xls, BIFF8) files on its
"Property Tax Information" page,
https://www.nj.gov/dca/dlgs/resources/Property_Tax_info.shtml (accessed
Dec. 2, 2026). The project has no .xls reader (xlrd is not a dependency), so
this script reads them with a small standard-library BIFF8 reader (copied
from code/PA/pa_extract_xls.py, which was checked cell by cell against
xlrd 2.0) and writes the rows we need to CSV files in data/NJ/:

1. data/NJ/25abstract.xls, "2025 Abstract of Ratables" (all 564
   municipalities; the 21 county boards' abstracts compiled by DLGS),
   https://www.nj.gov/dca/dlgs/resources/Property_Tax/25_data/25abstract.xls
   -> data/NJ/25abstract_abstracts.csv: sheet "Abstracts", the 564
      municipality rows, all 68 data columns, named by the abstract's
      column numbers (row 2 of the sheet, e.g. "col_6", "col_12D").
   -> data/NJ/25abstract_taxing_districts.csv: sheet "Taxing Districts"
      (special taxing districts: fire, garbage, special improvement,
      water), every district row as published.
2. data/NJ/25lirateables.xls, "2025 Property Value Classification"
   (assessed value and parcels by property class, 564 municipalities),
   https://www.nj.gov/dca/dlgs/resources/Property_Tax/25_data/25lirateables.xls
   -> data/NJ/25lirateables.csv: the 564 municipality rows, all 28 columns.
3. data/NJ/25taxes.xls, "2025 Property Tax Information" (sheet "Municipal
   Tax Summary"),
   https://www.nj.gov/dca/dlgs/resources/Property_Tax/25_data/25taxes.xls
   -> data/NJ/25taxes_municipal_tax_summary.csv: the 564 municipality rows,
      columns 0-39 (tax base, levies, rates, equalization ratios, equalized
      values, and equalized tax rates; the dropped columns are residential
      credits and deductions).

The script asserts 564 municipalities in each file, that the municipality
rows sum to the printed state totals, and that the three files agree on net
valuation taxable. Run from the repo root:
    uv run python code/NJ/nj_extract_xls.py
"""
# %%
import os
import struct
from pathlib import Path
import numpy as np
import pandas as pd

proj_dir = Path(__file__).resolve().parent.parent.parent
data_dir = os.path.join(proj_dir, "data", "NJ")
N_MUNIS = 564  # New Jersey has 564 municipalities


# %%
# Minimal standard-library reader for Excel 97-2003 (BIFF8) workbooks,
# copied unchanged from code/PA/pa_extract_xls.py.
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


# %%
def is_muni(code):
    """Municipality rows have a 4-digit county/district code (CCDD) whose
    district part is not 00 (00 rows are county summaries)."""
    return isinstance(code, str) and len(code) == 4 and code[2:] != "00"


def num(df, cols):
    """Coerce columns to float (blank cells -> NaN)."""
    for c in cols:
        df[c] = pd.to_numeric(df[c], errors="coerce").astype(np.float64)
    return df


# %%
# 1. Abstract of Ratables: sheet "Abstracts". Row 1 holds the abstract's
# column numbers (1a, 1b, 2, 3, ..., 12D, 13A, ...), row 2 the long titles,
# rows 3-566 the municipalities, row 567 the state TOTAL, and rows 570-590
# a county summary.
abs_rows = read_xls(os.path.join(data_dir, "25abstract.xls"))["Abstracts"]
col_ids = abs_rows[1]
names = ["mcode", "municipality", "county"]
for j in range(3, len(col_ids)):
    cid = col_ids[j]
    if cid is None:
        names.append(f"blank_{j}")
    else:
        cid = str(int(cid)) if isinstance(cid, float) else str(cid)
        names.append("col_" + cid.replace(" ", "").replace("(", "")
                     .replace(")", ""))
abs_df = pd.DataFrame([r for r in abs_rows if is_muni(r[0])], columns=names)
abs_df = abs_df.drop(columns=[c for c in names if c.startswith("blank_")])
data_cols = [c for c in abs_df.columns if c.startswith("col_")]
abs_df = num(abs_df, data_cols)
assert len(abs_df) == N_MUNIS and abs_df["mcode"].is_unique
tot = [r for r in abs_rows if r[2] == "TOTAL"][0]
for j, c in enumerate(names):
    if c in ("col_6", "col_11", "col_12D", "col_4"):
        assert np.isclose(abs_df[c].sum(), tot[j], rtol=1e-9), c
print(f"Abstracts: {len(abs_df)} municipalities, {len(data_cols)} columns")
abs_df.to_csv(os.path.join(data_dir, "25abstract_abstracts.csv"),
              index=False)

# Special taxing districts: header in row 1, one row per district, and a
# TOTAL row at the end. "Ratables" and "Budget" are "no data" for a few
# districts and "Tax Rate" is text for flat-fee districts; keep them as
# published (text) here and parse them in nj_analyses.py.
td_rows = read_xls(os.path.join(data_dir, "25abstract.xls"))[
    "Taxing Districts"]
td_df = pd.DataFrame(
    [r for r in td_rows[2:] if r[0] is not None],
    columns=["county", "municipality", "district", "ratables", "budget",
             "tax_rate"],
)
td_tot = [r for r in td_rows if r[1] == "TOTAL"][0]
assert np.isclose(pd.to_numeric(td_df["ratables"], errors="coerce").sum(),
                  td_tot[3])
assert np.isclose(pd.to_numeric(td_df["budget"], errors="coerce").sum(),
                  td_tot[4])
for c in ["municipality", "district"]:
    td_df[c] = td_df[c].astype(str).str.strip()
print(f"Taxing districts: {len(td_df)} rows")
td_df.to_csv(os.path.join(data_dir, "25abstract_taxing_districts.csv"),
             index=False)

# %%
# 2. Property Value Classification: header in row 1 (row 0 holds group
# labels), municipalities in rows 2-565, STATE TOTAL in row 566.
li_rows = read_xls(os.path.join(data_dir, "25lirateables.xls"))["LiRats 25"]
li_cols = [str(c).strip() for c in li_rows[1]]
li_df = pd.DataFrame([r for r in li_rows if is_muni(r[0])], columns=li_cols)
li_df = num(li_df, li_cols[3:])
assert len(li_df) == N_MUNIS and li_df["Muni Code"].is_unique
li_tot = [r for r in li_rows if r[1] == "STATE TOTAL"][0]
for j, c in enumerate(li_cols):
    if (c.endswith("Value") and not c.startswith("Avg")
            and "%" not in c):
        assert np.isclose(li_df[c].sum(), li_tot[j], rtol=1e-9), c
print(f"Property value classification: {len(li_df)} municipalities")
li_df.to_csv(os.path.join(data_dir, "25lirateables.csv"), index=False)

# %%
# 3. Municipal Tax Summary: header in row 1, municipalities in rows 2-565,
# STATE TOTAL in row 566. Keep columns 0-39.
tx_rows = read_xls(os.path.join(data_dir, "25taxes.xls"))[
    "Municipal Tax Summary"]
tx_cols = [str(c).strip() for c in tx_rows[1][:40]]
tx_df = pd.DataFrame([r[:40] for r in tx_rows if is_muni(r[0])],
                     columns=tx_cols)
tx_df = tx_df.drop(columns=["None"])
tx_df = num(tx_df, [c for c in tx_df.columns[3:]])
assert len(tx_df) == N_MUNIS and tx_df["MuniCode"].is_unique
tx_tot = [r for r in tx_rows if r[1] == "STATE TOTAL"][0]
for j, c in enumerate(tx_cols):
    if c in ("Net Valuation Taxable", "Total Levy on Which Tax Rate is "
             "Computed", "CY Equalized Property Value (Pre-Appeal)"):
        assert np.isclose(tx_df[c].sum(), tx_tot[j], rtol=1e-9), c
print(f"Municipal tax summary: {len(tx_df)} municipalities")
tx_df.to_csv(os.path.join(data_dir, "25taxes_municipal_tax_summary.csv"),
             index=False)

# %%
# Cross-file checks: same municipality codes; net valuation taxable (col 6)
# equals the tax summary's; land and improvements (col 4) equals the
# classification total.
m = abs_df.merge(li_df, left_on="mcode", right_on="Muni Code",
                 validate="1:1").merge(tx_df, left_on="mcode",
                                       right_on="MuniCode", validate="1:1")
assert len(m) == N_MUNIS
assert np.allclose(m["col_6"], m["Net Valuation Taxable"])
assert np.allclose(m["col_4"], m["Total Value"])
print("Wrote 4 CSVs to data/NJ/")
