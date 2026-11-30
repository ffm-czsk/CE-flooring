"""Build the CE Flooring site: one password-protected page per report (reports.json) and a hub.

Usage:
  GCP_SA_KEY='<service account JSON>' python scripts/build.py      # fetch every enabled report's tab from Google
  python scripts/build.py --local data.json                        # testing: data.json = values of the DA tab
  python scripts/build.py --local da=da.json tv=tv.json            # testing several reports

Writes site/<id>/index.html for every enabled report and site/index.html:
- while only one report is enabled, the root IS that report (visitors see no difference),
- with two or more, the root is a hub where the visitor picks a report, then enters its password.
Exits with an error, and builds nothing, when a sheet cannot be read or its header is not as
expected, so the live site stays as it was.
"""
import datetime
import json
import shutil
from html import escape as html_escape
import os
import pathlib
import sys
import urllib.parse
import zoneinfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHEET_ID = os.environ.get("SHEET_ID", "1xPIF0L-8NAwdra_KCYxxm6ftXvdCJlCWu11rvCPAQ9c")
CONFIG = json.loads((ROOT / "reports.json").read_text(encoding="utf-8"))


def _session():
    from google.auth.transport.requests import AuthorizedSession
    from google.oauth2 import service_account
    info = json.loads(os.environ["GCP_SA_KEY"])
    creds = service_account.Credentials.from_service_account_info(
        info, scopes=["https://www.googleapis.com/auth/spreadsheets.readonly",
                      "https://www.googleapis.com/auth/drive.readonly"])
    return AuthorizedSession(creds)


_XLSX = {}


def fetch_values(tab):
    """Values of one tab, as text. Sheets API first; if it is not available for the service
    account's project, the whole file is exported from Drive as .xlsx and the tab read from it."""
    session = _session()
    rng = urllib.parse.quote(f"{tab}!A1:Z")
    r = session.get(f"https://sheets.googleapis.com/v4/spreadsheets/{SHEET_ID}/values/{rng}",
                    params={"valueRenderOption": "FORMATTED_VALUE"}, timeout=60)
    if r.ok:
        return r.json().get("values", [])
    print(f"Sheets API failed ({r.status_code}); reading the Drive .xlsx export instead.", file=sys.stderr)
    if "wb" not in _XLSX:
        import io
        import openpyxl
        x = session.get(f"https://www.googleapis.com/drive/v3/files/{SHEET_ID}/export",
                        params={"mimeType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}, timeout=120)
        x.raise_for_status()
        _XLSX["wb"] = openpyxl.load_workbook(io.BytesIO(x.content), read_only=True, data_only=True)
    wb = _XLSX["wb"]
    names = {n.lower(): n for n in wb.sheetnames}
    if tab.lower() not in names:
        sys.exit(f"Tab '{tab}' not found in the sheet. Tabs: {wb.sheetnames}")

    def text(v):
        if v is None:
            return ""
        if isinstance(v, float) and v.is_integer():
            v = int(v)
        if isinstance(v, (int, float)):  # same look as the sheet: 24 790 / 24 790,5
            t = f"{v:,}".replace(",", " ").replace(".", ",")
            return t
        return str(v)

    return [[text(v) for v in row] for row in wb[names[tab.lower()]].iter_rows(values_only=True)]


def encrypt(text, password):
    """AES-256-GCM with a key from PBKDF2-SHA256; the page decrypts it in the browser."""
    import base64, secrets
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    salt, iv, iterations = secrets.token_bytes(16), secrets.token_bytes(12), 250_000
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=iterations).derive(password.encode())
    ct = AESGCM(key).encrypt(iv, text.encode(), None)
    b = lambda x: base64.b64encode(x).decode()
    return json.dumps({"enc": 1, "iter": iterations, "salt": b(salt), "iv": b(iv), "ct": b(ct)})


def normalise(values, columns, name):
    if not values:
        sys.exit(f"{name}: the sheet is empty.")
    header = [h.strip() for h in values[0]]
    columns = columns or header  # a report without a fixed column list gets the sheet's own order
    missing = [c for c in columns if c not in header]
    if missing:
        sys.exit(f"{name}: sheet header changed, missing columns: {missing}. Found: {header}")
    idx = [header.index(c) for c in columns]
    rows = []
    for raw in values[1:]:
        raw = list(raw) + [""] * (len(header) - len(raw))
        row = [" ".join(str(raw[i]).split()) for i in idx]  # tabs/newlines -> single spaces
        if any(row):
            rows.append(row)
    if len(rows) < 10:
        sys.exit(f"{name}: only {len(rows)} rows read; refusing to publish a near-empty page.")
    return rows


def build_report(rep, values, now, out):
    rows = normalise(values, rep.get("columns"), rep["name"])
    pw_env = rep.get("password_env", "PAGE_PASSWORD")
    password = os.environ.get(pw_env, "")
    if not password and pw_env != "PAGE_PASSWORD" and os.environ.get("PAGE_PASSWORD"):
        # the report's own secret is not set yet: use the main password rather than stop every report
        print(f"{rep['name']}: secret {pw_env} not set, using PAGE_PASSWORD", file=sys.stderr)
        password = os.environ["PAGE_PASSWORD"]
    doc = {"report": rep["id"], "updated": now.strftime("%-d. %-m. %Y %H:%M"), "columns": rep.get("columns"), "rows": rows}
    token = os.environ.get("DISPATCH_TOKEN", "")
    if token and password:  # the refresh token is only ever published inside the encrypted data
        doc["refresh"] = {"repo": os.environ.get("GITHUB_REPOSITORY", "ffm-czsk/CE-flooring"),
                          "workflow": "update.yml", "token": token}
    data = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
    if password:
        data = encrypt(data, password)
    elif os.environ.get("GITHUB_ACTIONS"):
        sys.exit(f"{rep['name']}: secret {rep.get('password_env', 'PAGE_PASSWORD')} is not set; refusing to publish the data without a password.")
    html = (ROOT / rep["template"]).read_text(encoding="utf-8")
    assert "__DATA__" in html, rep["template"]
    page = html.replace("__DATA__", data.replace("</", "<\\/"))
    d = out / rep["id"]
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(page, encoding="utf-8")
    shutil.copytree(ROOT / "assets", d / "assets", dirs_exist_ok=True)
    cols = rep.get("columns") or []
    wi = cols.index("Week") if "Week" in cols else 0
    weeks = sorted({r[wi] for r in rows if r and r[wi]})
    print(f"Built site/{rep['id']}/: {len(rows)} rows, weeks {', '.join(weeks)}")
    return page


def build_hub(enabled, out):
    cards = []
    for rep in CONFIG["reports"]:
        e = html_escape
        if rep in enabled:  # enabled = listed reports here
            cards.append(f'<a class="card" href="{rep["id"]}/"><h2>{e(rep["name"])}</h2><p>{e(rep["description"])}</p><span class="go">Open report →</span></a>')
        else:
            cards.append(f'<div class="card" aria-disabled="true"><h2>{e(rep["name"])}</h2><p>{e(rep["description"])}</p><span class="go">Coming soon</span></div>')
    hub = (ROOT / "hub.html").read_text(encoding="utf-8")
    return (hub.replace("__TITLE__", html_escape(CONFIG["title"])).replace("__SUBTITLE__", html_escape(CONFIG["subtitle"]))
               .replace("__CARDS__", "\n".join(cards)))


def main():
    local = {}
    if len(sys.argv) > 2 and sys.argv[1] == "--local":
        for arg in sys.argv[2:]:
            rid, _, path = arg.rpartition("=")
            values = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
            local[rid or CONFIG["reports"][0]["id"]] = values.get("values", values) if isinstance(values, dict) else values
    enabled = [r for r in CONFIG["reports"] if r.get("enabled")]
    if not enabled:
        sys.exit("No report is enabled in reports.json.")
    now = datetime.datetime.now(zoneinfo.ZoneInfo("Europe/Prague"))
    out = ROOT / "site"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir()
    pages = {}
    for rep in enabled:
        if local and rep["id"] not in local:
            sys.exit(f"--local: no data given for report '{rep['id']}'")
        values = local[rep["id"]] if local else fetch_values(rep["tab"])
        pages[rep["id"]] = build_report(rep, values, now, out)
    shutil.copytree(ROOT / "assets", out / "assets", dirs_exist_ok=True)
    listed = [r for r in enabled if r.get("listed", True)]
    if len(listed) == 1:  # one listed report: the root is that report, exactly as before
        (out / "index.html").write_text(pages[listed[0]["id"]], encoding="utf-8")
        print(f"Root = {listed[0]['name']} (hub appears once a second report is listed); "
              f"also built: {', '.join('/' + r['id'] + '/' for r in enabled)}")
    else:
        (out / "index.html").write_text(build_hub(listed, out), encoding="utf-8")
        print("Root = hub: " + ", ".join(r["name"] for r in CONFIG["reports"]))
    print(f"{now:%Y-%m-%d %H:%M} Prague")


if __name__ == "__main__":
    try:
        main()
    except SystemExit as e:
        if e.code not in (0, None) and os.environ.get("GITHUB_ACTIONS"):
            print(f"::error::{e.code}")  # shows up in the run summary
        raise
    except Exception as e:
        if os.environ.get("GITHUB_ACTIONS"):
            print(f"::error::{type(e).__name__}: {str(e)[:500]}")
        raise
