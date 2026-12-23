#!/usr/bin/env python3
"""walk_s1570.py -- S1570_XRAY_GOTO walk on a made-up root.
    python3 -B walk_s1570.py --live <the app folder> [--files <folder with scanapp_home.py>] --mode kit|control
The app's files are copied into a fresh work folder (the kit's scanapp_home.py over them in kit mode); the real app runs on a fresh
made-up database, every outside door pointed at made-up paths -- no live data read or written. Prints 'FAILS <n> of <m>'."""
import os, re, shutil, sys, tempfile
def opt(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
LIVE, FILES, MODE = opt("--live", "/root/assetapp"), opt("--files"), opt("--mode", "kit")
work = tempfile.mkdtemp(prefix="walk_s1570_")
APP = os.path.join(work, "app"); os.makedirs(APP)
for f in os.listdir(LIVE):
    p = os.path.join(LIVE, f)
    if os.path.isfile(p) and re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f):
        shutil.copy(p, os.path.join(APP, f))
if FILES and MODE == "kit":
    shutil.copy(os.path.join(FILES, "scanapp_home.py"), os.path.join(APP, "scanapp_home.py"))
for d in ("uploads", "key", "fin", "shared"):
    os.makedirs(os.path.join(work, d))
open(os.path.join(work, "key", "k"), "w").write("made-up\n")
db_path = os.path.join(work, "assets.db")
os.environ.update(ASSETS_DB=db_path, ASSETS_UPLOADS=os.path.join(work, "uploads"), SHARED_LIB_DIR=os.path.join(work, "shared"),
                  SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "key", "k"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1",
                  CLINIC_PORTAL_DIR=os.path.join(work, "no"), FINANCE_LOCAL_URL="http://127.0.0.1:9",
                  FINANCE_RENEWALS_STATE=os.path.join(work, "fin", "s.json"), READER_WATCH_STATE=os.path.join(work, "r.json"),
                  READER_WATCH_STUB=os.path.join(work, "r.l"), READER_WATCH_ALL_OFF=os.path.join(work, "off"),
                  FINANCE_DB_FOR_STOCK=os.path.join(work, "n1"), FINANCE_DB_FOR_SCANS=os.path.join(work, "n2"),
                  SPINE_DB_FOR_SCANS=os.path.join(work, "n3"))
os.chdir(APP)
sys.path.insert(0, APP)
import asset_register as A                                   # noqa: E402
R = []
def ok(name, cond, extra=""):
    R.append((bool(cond), name)); print(("PASS " if cond else "FAIL ") + name + ((" -- " + str(extra)) if (extra and not cond) else ""))
U = {"owner": {"id": 1, "username": "manoj", "display_name": "Dr Manoj", "role": "owner", "active": 1},
     "manager": {"id": 2, "username": "shavez", "display_name": "Shavez", "role": "manager", "active": 1}}
WHO = {"u": None}
A.current_user = lambda: WHO["u"]
c = A.app.test_client()
def get(k, path):
    WHO["u"] = U[k]; return c.get(path)
H = 'href="/finance/slips/xray"'
r = get("owner", "/bills"); b = r.get_data(as_text=True)
ok("owner: All papers 200", r.status_code == 200)
ok("owner: Go to carries the X-rays page", H in b and "X-rays \u2014 everything \u2197" in b)
ok("owner: X-ray films still there", "X-ray films" in b)
i1, i2 = b.find("X-ray films"), b.find(H)
ok("owner: the X-rays line sits after X-ray films (Clinic stock)", 0 <= i1 < i2, (i1, i2))
ok("owner: the link once", b.count(H) == 1, b.count(H))
i3 = b.find("3 \u00b7 Machines")
ok("owner: inside Clinic stock (before group 3)", i3 < 0 or i2 < i3, (i2, i3))
r = get("owner", "/assets"); ok("owner: the machines page carries it too", r.status_code == 200 and H in r.get_data(as_text=True), (r.status_code, r.get_data(as_text=True)[:300]))
r = get("manager", "/bills"); b = r.get_data(as_text=True)
ok("manager: page 200", r.status_code == 200)
ok("manager: no X-rays line (the page is his alone)", H not in b)
sh = sys.modules.get("scanapp_home")
ok("scanapp_home mounted", sh is not None and getattr(sh, "MOUNTED", False))
n = sum(1 for g, _ in R if not g)
print("FAILS %d of %d" % (n, len(R)))
shutil.rmtree(work, ignore_errors=True)
sys.exit(0 if n == 0 else 1)
