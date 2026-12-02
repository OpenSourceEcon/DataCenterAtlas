"""
Download helper for Indiana (IN) in DataCenterAtlas.org

Downloads the Indiana Gateway report "Certification of Net Assessed Values by
District" (report CNav_2017, DLGF data on gateway.ifionline.org) for budget
year 2026 (pay 2026 taxes; Jan. 1, 2025 assessment date) for all 92 counties,
and saves each county's CSV export unmodified as
data/IN/CNav_2026/CNav_2026_<county number>.csv.

The report page is a Microsoft SQL Server Reporting Services ReportViewer
(https://gateway.ifionline.org/report_builder/Default3a.aspx?rpttype=assessedValue&rpt=CNav_2017),
so this script reproduces the two form posts a browser makes (choose the
budget year, then the county and "View Report") and then requests the
viewer's CSV export. Uses only the Python standard library. Accessed
Dec. 2, 2026. Re-running it overwrites the CSVs with whatever Gateway serves
at the time, so it is not run by in_analyses.py.

Usage (from the repo root):
    uv run python code/IN/in_download_cnav.py
"""
# %%
import html
import http.cookiejar
import os
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

proj_dir = Path(__file__).resolve().parent.parent.parent
out_dir = os.path.join(proj_dir, "data", "IN", "CNav_2026")
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
HOST = "https://gateway.ifionline.org"
URL = (HOST + "/report_builder/Default3a.aspx?rpttype=assessedValue"
       "&rpt=CNav_2017&rptName=Certification%20of%20Net%20Assessed%20Values"
       "%20by%20District")
YEAR_OPT = "2"  # option value of budget year 2026 in the year drop-down
YEAR_DD = "ReportViewer1$ctl04$ctl03$ddValue"
CNTY_DD = "ReportViewer1$ctl04$ctl05$ddValue"


def hidden_fields(page):
    """Return the ASP.NET hidden form fields of a page as a dict."""
    out = {}
    for m in re.finditer(r'<input[^>]*type="hidden"[^>]*>', page):
        n = re.search(r'name="([^"]*)"', m.group(0))
        v = re.search(r'value="([^"]*)"', m.group(0))
        if n:
            out[html.unescape(n.group(1))] = (
                html.unescape(v.group(1)) if v else ""
            )
    return out


def get_county(cnty_opt):
    """Return the CSV export (bytes) for one county drop-down option."""
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

    def req(url, data=None):
        body = urllib.parse.urlencode(data).encode() if data else None
        r = urllib.request.Request(url, data=body,
                                   headers={"User-Agent": UA})
        return op.open(r, timeout=600).read()

    page = req(URL).decode("utf-8", "ignore")
    f = hidden_fields(page)
    f[YEAR_DD] = YEAR_OPT
    f["__EVENTTARGET"] = YEAR_DD
    page = req(URL, f).decode("utf-8", "ignore")
    f = hidden_fields(page)
    f[YEAR_DD] = YEAR_OPT
    f[CNTY_DD] = str(cnty_opt)
    f["ReportViewer1$ctl04$ctl00"] = "View Report"
    page = req(URL, f).decode("utf-8", "ignore")
    m = re.search(r'ExportUrlBase":"([^"]+)"', page)
    assert m, f"No export URL for county option {cnty_opt}"
    return req(HOST + m.group(1).replace("\\u0026", "&") + "CSV")


# %%
if __name__ == "__main__":
    os.makedirs(out_dir, exist_ok=True)
    for opt in range(1, 93):
        csv = get_county(opt)
        txt = csv.decode("utf-8-sig", "ignore")
        num = re.search(r"County_number\s*\r?\n(\d{2})", txt).group(1)
        assert "-- " + "2026" in txt.replace("--  2026", "-- 2026")
        path = os.path.join(out_dir, f"CNav_2026_{num}.csv")
        with open(path, "wb") as fh:
            fh.write(csv)
        print(opt, num, len(csv))
        time.sleep(1)
