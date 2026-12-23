#!/usr/bin/env python3
"""walk_s1576.py -- S1576_DESK_PHONE walk on a made-up root.
    python3 -B walk_s1576.py --live <the app folder> [--files <folder with asset_register.py and desk_mobile.py>] --mode kit|control
The real app on a fresh made-up database with two made-up scans (no live data read or written). Prints 'FAILS <n> of <m>'."""
import io, os, re, shutil, sqlite3, subprocess, sys, tempfile
def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LIVE, FILES, MODE = opt("--live", "/root/assetapp"), opt("--files"), opt("--mode", "kit")
work = tempfile.mkdtemp(prefix="walk_s1576_")
APP = os.path.join(work, "app"); os.makedirs(APP)
for f in os.listdir(LIVE):
    p = os.path.join(LIVE, f)
    if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
        shutil.copy(p, os.path.join(APP, f))
if MODE == "kit":
    for f in ("asset_register.py", "desk_mobile.py"):
        shutil.copy(os.path.join(FILES, f), os.path.join(APP, f))
elif os.path.exists(os.path.join(APP, "desk_mobile.py")):
    os.remove(os.path.join(APP, "desk_mobile.py"))
for d in ("uploads", "key", "fin", "shared"):
    os.makedirs(os.path.join(work, d))
open(os.path.join(work, "key", "k"), "w").write("made-up\n")
db_path = os.path.join(work, "assets.db"); UP = os.path.join(work, "uploads")
os.environ.update(ASSETS_DB=db_path, ASSETS_UPLOADS=UP, SHARED_LIB_DIR=os.path.join(work, "shared"),
                  SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "k"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1",
                  CLINIC_PORTAL_DIR=os.path.join(work, "no"), FINANCE_LOCAL_URL="http://127.0.0.1:9",
                  FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "s.json"), READER_WATCH_STATE=os.path.join(work, "r.json"),
                  READER_WATCH_STUB=os.path.join(work, "r.l"), READER_WATCH_ALL_OFF=os.path.join(work, "off"),
                  FINANCE_DB_FOR_STOCK=os.path.join(work, "n1"), FINANCE_DB_FOR_SCANS=os.path.join(work, "n2"),
                  SPINE_DB_FOR_SCANS=os.path.join(work, "n3"), OTHERDOC_ALL_OFF=os.path.join(work, "ALL_OFF"))
os.chdir(APP); sys.path.insert(0, APP)
import asset_register as A                                   # noqa: E402
R = []
def ok(name, cond, extra=""):
    R.append((bool(cond), name)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)) if (extra and not cond) else ""))
U = {"owner": {"id": 1, "username": "manoj", "display_name": "Dr Manoj", "role": "owner", "active": 1},
     "manager": {"id": 2, "username": "shavez", "display_name": "Shavez", "role": "manager", "active": 1},
     "reception": {"id": 3, "username": "shivani", "display_name": "Shivani", "role": "reception", "active": 1}}
WHO = {"u": None}
A.current_user = lambda: WHO["u"]
c = A.app.test_client()
def get(k, path):
    WHO["u"] = U[k]; return c.get(path)
con = sqlite3.connect(db_path); con.row_factory = sqlite3.Row
if "page_of" not in [r_[1] for r_ in con.execute("PRAGMA table_info(bills)")]:
    con.execute("ALTER TABLE bills ADD COLUMN page_of INTEGER"); con.commit()
def made_pdf(path, pages):
    """A plain PDF written by hand (no PIL needed): each page 600 x 850 points with one black bar."""
    try:
        objs = ["<< /Type /Catalog /Pages 2 0 R >>", None]
        kids = []
        for i in range(pages):
            pn = 3 + 2 * i
            kids.append("%d 0 R" % pn)
            body = b"0 0 0 rg 40 760 260 50 re f"
            objs.append("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 850] /Contents %d 0 R >>" % (pn + 1))
            objs.append("<< /Length %d >>\nstream\n%s\nendstream" % (len(body), body.decode()))
        objs[1] = "<< /Type /Pages /Kids [%s] /Count %d >>" % (" ".join(kids), pages)
        out = b"%PDF-1.4\n"
        offs = []
        for n, o in enumerate(objs, 1):
            offs.append(len(out))
            out += ("%d 0 obj\n%s\nendobj\n" % (n, o)).encode()
        x = len(out)
        out += ("xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)).encode()
        for o in offs:
            out += ("%010d 00000 n \n" % o).encode()
        out += ("trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, x)).encode()
        open(path, "wb").write(out)
        return True
    except Exception:                                        # noqa: BLE001
        return False
def jpeg_size(b):
    """(width, height) from a JPEG's frame header; no PIL needed."""
    i = 2
    while i + 9 < len(b):
        if b[i] != 0xFF:
            i += 1
            continue
        m = b[i + 1]
        if m in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            return (b[i + 7] << 8 | b[i + 8], b[i + 5] << 8 | b[i + 6])
        if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
            i += 2
            continue
        i += 2 + (b[i + 2] << 8 | b[i + 3])
    raise ValueError("no frame header")
def add(stamp, f, subgroup=None, by="Shavez", lane="clinic"):
    bid = con.execute("INSERT INTO bills(kind, source_stored) VALUES('Consumable', ?)", (f,)).lastrowid
    con.execute("UPDATE bills SET stamp_no=?, lane=?, status='draft', subgroup=?, submitted_by=? WHERE id=?", (stamp, lane, subgroup, by, bid))
    con.commit(); return bid
have_pdf = made_pdf(os.path.join(UP, "two.pdf"), 2)
made_pdf(os.path.join(UP, "priv.pdf"), 1)
b1 = add("T-1", "two.pdf"); b2 = add("T-2", "priv.pdf", subgroup="personal"); b3 = add("T-3", "gone.pdf")
con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('desk.on','on')"); con.commit()
M = "S1576_DESK_PHONE"
r = get("owner", "/desk"); bo = r.get_data(as_text=True)
ok("owner: desk 200", r.status_code == 200, r.status_code)
ok("owner: the phone layout's style and script on the desk", M in bo and "id=s1576css" in bo and "S1576" in bo)
ok("owner: inserted once, before </body>", bo.count(M) == 1 and bo.rfind(M) < bo.rfind("</body>"))
ok("owner: the desk's own page whole (scan frame, Save, list)", all(x in bo for x in ("id=scan", "id=save", "id=list", "id=groups", "id=kinds")))
ok("on a computer every added part stays hidden", "html:not(.dm) #dmbar" in bo and "html:not(.dm) #list img.dmth" in bo)
ok("the phone rules act only below 1100 px", "@media (max-width:1100px)" in bo and bo.count("@media") >= 3)
r = get("manager", "/desk"); bm = r.get_data(as_text=True)
ok("manager: desk 200", r.status_code == 200, r.status_code)
ok("manager, switch off: the desk as today", M not in bm)
con.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('desk.mobile','on')"); con.commit()
ok("manager, switch on: the phone layout", M in get("manager", "/desk").get_data(as_text=True))
sw = sys.modules.get("switches")
ok("desk.mobile on the Switches card (OFF when absent)", sw is not None and any(x[0] == "desk.mobile" and x[4] == "off" for x in sw.REGISTRY))
if have_pdf:
    r = get("owner", "/desk/m/pages/%d" % b1); ok("pages: a two-page scan says 2", r.status_code == 200 and r.get_json().get("n") == 2, r.get_data(as_text=True)[:80])
    r = get("owner", "/desk/m/page/%d/1" % b1); ok("page 1 is a JPEG picture", r.status_code == 200 and r.mimetype == "image/jpeg" and r.data[:2] == b"\xff\xd8", r.status_code)
    p1 = r.data
    r = get("owner", "/desk/m/page/%d/2" % b1); ok("page 2 is a JPEG picture", r.status_code == 200 and r.data[:2] == b"\xff\xd8")
    ok("page 3 of two: 404", get("owner", "/desk/m/page/%d/3" % b1).status_code == 404)
    try:
        if p1[:2] != b"\xff\xd8":
            raise ValueError("no page picture")
        w0, h0 = jpeg_size(p1)
        r = get("owner", "/desk/m/page/%d/1?rot=90" % b1)
        if subprocess.run(["convert", "-version"], capture_output=True).returncode == 0 and b"ImageMagick" in subprocess.run(["convert", "-version"], capture_output=True).stdout:
            w1, h1 = jpeg_size(r.data)
            ok("Turn: the picture comes turned (width and height swap)", (w1, h1) == (h0, w0), ((w0, h0), (w1, h1)))
        else:
            ok("Turn: a picture still comes (no ImageMagick here)", r.status_code == 200 and r.data[:2] == b"\xff\xd8")
        ok("a page is about 1400 px on its long side", max(w0, h0) >= 1300, (w0, h0))
    except ValueError:
        ok("Turn and size: no page picture to measure", False)
    ok("manager: a Personal paper's page 403", get("manager", "/desk/m/page/%d/1" % b2).status_code == 403)
    ok("owner: a Personal paper's page 200", get("owner", "/desk/m/page/%d/1" % b2).status_code == 200)
    ok("reception: a paper it did not scan 403", get("reception", "/desk/m/pages/%d" % b1).status_code == 403)
else:
    ok("made-up PDF written", False)
ok("a missing scan file 404", get("owner", "/desk/m/pages/%d" % b3).status_code == 404)
ok("an unknown paper 404", get("owner", "/desk/m/pages/99999").status_code == 404)
WHO["u"] = None
ok("not signed in: sent to sign in", c.get("/desk/m/pages/%d" % b1).status_code in (302, 401, 403))
m = re.search(r"<script>\s*(\(function\(\)\{.*?\}\)\(\);)\s*</script>\s*$", bo[bo.find(M):bo.rfind("</body>")], re.S)
ok("the script found", m is not None)
if m and shutil.which("node"):
    js = os.path.join(work, "s.js"); open(js, "w").write(m.group(1))
    ok("the script parses (node --check)", subprocess.run(["node", "--check", js], capture_output=True).returncode == 0)
n = sum(1 for g_, _ in R if not g_)
print("FAILS %d of %d" % (n, len(R)))
con.close(); shutil.rmtree(work, ignore_errors=True)
sys.exit(0 if n == 0 else 1)
