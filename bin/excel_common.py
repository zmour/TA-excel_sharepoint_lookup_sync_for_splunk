"""Read .xlsx/.xlsm/.csv files from SharePoint Online or OneDrive (Microsoft Graph) and parse them into rows."""
import csv
import io
import re
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile

ADDON = "TA-excel_sharepoint_lookup_sync_for_splunk"
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "pr": "http://schemas.openxmlformats.org/package/2006/relationships"}
MAX_ROWS, MAX_COLS = 200000, 200


class SyncError(Exception):
    pass


def locate(graph, location, site, library, path):
    """Return (drive_id, item) for the file."""
    q = urllib.parse.quote(path)
    if location == "onedrive":
        item = graph.get("/v1.0/users/{}/drive/root:{}".format(urllib.parse.quote(site), q))
        return item["parentReference"]["driveId"], item
    host, _, spath = site.strip("/").partition("/")
    s = graph.get("/v1.0/sites/{}:/{}".format(host, spath) if spath else "/v1.0/sites/{}".format(host))
    drives = graph.get("/v1.0/sites/{}/drives".format(s["id"])).get("value") or []
    drive = next((d for d in drives if (d.get("name") or "").lower() == (library or "Documents").lower()), None)
    if not drive:
        raise SyncError("library {} not found (available: {})".format(library, ", ".join(d.get("name", "") for d in drives)))
    return drive["id"], graph.get("/v1.0/drives/{}/root:{}".format(drive["id"], q))


def download(graph, drive_id, item_id):
    url = "{}/v1.0/drives/{}/items/{}/content".format(graph.base, drive_id, item_id)
    status, headers, body = graph.client.request("GET", url, headers=graph.headers)
    return body


def _col(ref):
    letters = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n - 1


def xlsx_rows(data, sheet=None):
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise SyncError("not an Excel .xlsx/.xlsm file")
    wb = ET.fromstring(z.read("xl/workbook.xml"))
    sheets = [(s.get("name"), s.get("{%s}id" % NS["r"])) for s in wb.find("m:sheets", NS)]
    if not sheets:
        raise SyncError("workbook has no worksheet")
    match = [s for s in sheets if sheet and s[0] == sheet] if sheet else sheets[:1]
    if not match:
        raise SyncError("worksheet {} not found (available: {})".format(sheet, ", ".join(s[0] for s in sheets)))
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    target = next(r.get("Target") for r in rels if r.get("Id") == match[0][1])
    target = target.lstrip("/") if target.startswith("/") else "xl/" + target
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
            shared.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
    rows = []
    for row in ET.fromstring(z.read(target)).iter("{%s}row" % NS["m"]):
        vals = {}
        for c in row.findall("m:c", NS):
            t, v = c.get("t"), c.find("m:v", NS)
            if t == "s" and v is not None:
                val = shared[int(v.text)]
            elif t == "inlineStr":
                val = "".join(x.text or "" for x in c.iter("{%s}t" % NS["m"]))
            elif t == "b" and v is not None:
                val = "true" if v.text == "1" else "false"
            else:
                val = v.text if v is not None else ""
                if val and re.match(r"^-?\d+\.0+$", val):
                    val = val.split(".")[0]
            idx = _col(c.get("r")) if c.get("r") else len(vals)
            if idx < MAX_COLS:
                vals[idx] = val
        if vals:
            width = max(vals) + 1
            rows.append([vals.get(i, "") for i in range(width)])
        else:
            rows.append([])
        if len(rows) > MAX_ROWS:
            raise SyncError("more than {} rows".format(MAX_ROWS))
    return rows


def csv_rows(data):
    text = data.decode("utf-8-sig", "replace")
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
    except csv.Error:  # empty file or single column: no delimiter to detect
        dialect = csv.excel
    return [r for r in csv.reader(io.StringIO(text), dialect)]


def clean_name(h, used):
    n = re.sub(r"[^a-z0-9]+", "_", (h or "").strip().lower()).strip("_") or "column"
    if n[0].isdigit():
        n = "c_" + n
    base, i = n, 2
    while n in used:
        n, i = "{}_{}".format(base, i), i + 1
    used.add(n)
    return n


def to_records(rows, header_row=1, key_column=None):
    if len(rows) < header_row:
        raise SyncError("header row {} is beyond the end of the sheet".format(header_row))
    used = set()
    header = [clean_name(x, used) for x in rows[header_row - 1]]
    key = clean_name(key_column, set()) if key_column else None
    if key and key not in header:
        raise SyncError("key column {} not found (columns: {})".format(key_column, ", ".join(header)))
    out, keys, skipped = [], set(), 0
    for r in rows[header_row:]:
        rec = {header[i]: (r[i] if i < len(r) else "").strip() for i in range(len(header))}
        if not any(rec.values()):  # empty row, or values only outside the header columns
            continue
        if key:
            k = rec.get(key)
            if not k or k in keys:
                skipped += 1
                continue
            keys.add(k)
            rec["_key"] = k
        out.append(rec)
    return header, out, skipped
