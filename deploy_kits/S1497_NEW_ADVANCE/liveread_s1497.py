#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""liveread_s1497.py -- before anything is placed: the New advance page drawn over THIS server's own month. Reads only.
  python3 liveread_s1497.py <new files: staff_register/ staff_ledger.py> <live staff_register dir> <scratch>
The register's database is a COPY in the scratch folder; the ledger is only read; nothing is posted. Prints counts, never a name or an amount.
Last line 'LIVEREAD S1497: OK' or what is wrong."""
import glob, importlib.util, json, logging, os, re, shutil, sqlite3, sys, time
NEW, LIVE, SCR = [os.path.abspath(x) for x in sys.argv[1:4]]
D = os.path.join(SCR, "lr")
os.makedirs(D)
for f in glob.glob(LIVE + "/*.py") + glob.glob(LIVE + "/*.json") + glob.glob(LIVE + "/*.jsonl"):
    if ".bak" not in os.path.basename(f):
        shutil.copy(f, D)
for f in glob.glob(NEW + "/staff_register/*.py"):
    shutil.copy(f, D)
DBL = os.environ.get("LR_DB") or os.path.join(LIVE, "staff_register.db")
src, dst = sqlite3.connect("file:%s?mode=ro" % DBL, uri=True), sqlite3.connect(D + "/lr.db")
src.backup(dst)
src.close(), dst.close()
os.environ.update(SR_DB_PATH=D + "/lr.db", ATT_REGISTER_DB=D + "/lr.db", STAFF_REGISTER_DB=D + "/lr.db", NTFY_URL="")
sys.path[:0] = [D, NEW]
spec = importlib.util.spec_from_file_location("staff_register", D + "/staff_register.py")
M = importlib.util.module_from_spec(spec)
sys.modules["staff_register"] = M
spec.loader.exec_module(M)
logging.getLogger("werkzeug").disabled = True
A = sys.modules.get("advance_new")
if A is None or A.SR is not M:
    print("LIVEREAD S1497: the new page did not load")
    sys.exit(1)
import advance_view as V                                                   # noqa: E402
import salary_policy as P                                                  # noqa: E402
import staff_ledger as L                                                   # noqa: E402
LJ = os.path.join(L.LEDGER_DIR, "ledger.jsonl")
before = open(LJ, "rb").read()
bad = []
A.print = lambda *a, **k: bad.append(" ".join(str(x) for x in a))         # a page that failed says so here
M.current_user = lambda req: {"user": "manoj", "role": "override", "via": "sso", "caps": {k: True for k in ("active", "maker", "check", "salary", "lock", "present", "override")}}
C = M.app.test_client()
t0 = time.time()
t = C.get("/register/salary/advances").get_data(as_text=True)
sec = time.time() - t0
m = re.search(r"<script type='application/json' id='d'>(.*?)</script>", t, re.S)
d = json.loads(m.group(1)) if m else {"staff": [], "notes": []}
ym = M._today()[:7]
old = {p["name"]: p for p in V.build(ym, P, L)["staff"]}
if not m:
    bad.append("the page was not drawn")
if [x["name"] for x in d["staff"]] != list(old):
    bad.append("the staff differ from the page of today")
if L.next_close_month() == ym:
    for x in d["staff"]:
        if not x["nobase"] and x["left"] != int(old[x["name"]]["left"]):
            bad.append("a 'left to give' differs from the page of today")
names = set(L.staff_names())
if any(x["name"] not in names for x in d["staff"]):
    bad.append("a name the ledger does not know")
me = L.load_users().get("manoj") or {}
if me.get("role") != "checker":
    bad.append("the owner's login is not the ledger's checker")
n = u = 0
con = M.get_db()
led = A.ledger_names(L)
for r in con.execute("SELECT staff_id, name FROM staff WHERE active=1"):
    n, u = n + 1, u + (led.get(str(r["staff_id"])) is not None)
print("   %s: %d staff drawn in %.1f s, %d with nothing left to give, %d running advances; each figure as on the page of today" % (
    ym, len(d["staff"]), sec, sum(1 for x in d["staff"] if x["left"] <= 0 and not x["nobase"]), sum(len(x["subs"]) for x in d["staff"])))
print("   %d of %d staff of the register are on the salary list by number" % (u, n))
if C.get("/register/advance/api/console").get_json() != {"ok": True, "lines": []} and not con.execute("SELECT 1 FROM advance_request").fetchone():
    bad.append("the console's door")
if sys.modules["staff_register"].ME_HTML.count('id="advme"') != 1:
    bad.append("the Advance card is not on Meri attendance")
if open(LJ, "rb").read() != before:
    bad.append("the staff ledger file moved while it was read")
print("LIVEREAD S1497: " + ("OK" if not bad else "; ".join(bad)[:600]))
sys.exit(0 if not bad else 1)
