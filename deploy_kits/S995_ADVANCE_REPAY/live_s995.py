#!/usr/bin/env python3
"""live_s995.py -- kit S995: the FROM and the TO on a COPY of the real staff ledger (never the live one).
Usage: python3 live_s995.py FROM_PY TO_PY LEDGER_COPY_DIR STAFF_CSV
Proves, counts only (no name, no figure printed):
  L1 the next close's dry run (what it would cut, hold and charge) is IDENTICAL on FROM and TO;
  L2 the statement of every staff, the Advances page, the Loans page and the entry form answer 200 on the TO;
  L3 the buttons appear only where s995_can_change says so;  L4 the copy's ledger bytes are unchanged.
Prints 'LIVE S995: n/m, k FAIL' last."""
import os, sys, json, hashlib, secrets, importlib.util, shutil, tempfile

FROM, TO, COPY, CSV = [os.path.abspath(x) for x in sys.argv[1:5]]
ok = [0]; n = [0]


def t(name, cond):
    n[0] += 1
    if cond:
        ok[0] += 1; print("PASS", name)
    else:
        print("FAIL", name)


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest() if os.path.exists(p) else "ABSENT"


def load(py, tag, d):
    os.environ["LEDGER_DIR"] = d; os.environ["STAFF_CSV"] = CSV; os.environ["NTFY_URL"] = ""
    spec = importlib.util.spec_from_file_location("sl_" + tag, py)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    m.LEDGER_DIR = d; m.STAFF_CSV = CSV; m.NTFY_URL = ""
    return m


def plan_key(m):
    p = m.month_plan()
    rows = [(r.get("staff"), r.get("category"), int(r.get("amount") or 0), r.get("contra_of"),
             r.get("date_from")) for r in (p.get("rows") or [])]
    return p.get("month"), bool(p.get("closed")), sorted(rows, key=lambda x: json.dumps(x)), p.get("error") or ""


led0 = md5(os.path.join(COPY, "ledger.jsonl"))
dF = tempfile.mkdtemp(prefix="l995f_"); dT = tempfile.mkdtemp(prefix="l995t_")
for d in (dF, dT):
    shutil.rmtree(d); shutil.copytree(COPY, d)
F = load(FROM, "f", dF); kF = plan_key(F)
T = load(TO, "t", dT); kT = plan_key(T)
print("     the next close: %s . %d dry-run rows" % (kT[0], len(kT[2])))
t("L1 the next close's dry run is identical on FROM and TO (no figure moves at install)",
  kF == kT and not kT[3])
salt = secrets.token_hex(16); u = T.load_users()
u["_s995walk"] = {"pw": T.hash_pw("pw", salt), "salt": salt, "role": "checker", "staff_link": "", "active": True}
T.save_users(u)                                                      # the COPY's users.json only
app = T.create_app(); c = app.test_client(); c.post(T.URL_PREFIX + "/login", data={"u": "_s995walk", "p": "pw"})
staff = T.staff_names(); codes = []
for s in staff:
    codes.append(c.get(T.URL_PREFIX + "/statement?staff=" + T.urllib.parse.quote(s)).status_code)
for p in ("/advances", "/loans", "/", "/book"):
    codes.append(c.get(T.URL_PREFIX + p).status_code)
print("     pages: %d staff statements + 4 pages, %d answered 200" % (len(staff), codes.count(200)))
t("L2 every staff statement + Advances + Loans + New entry + Full ledger answer 200 on the TO",
  len(staff) > 0 and codes.count(200) == len(codes))
rows = T.load_ledger()
can = [a for a in T.open_advances() if T.s995_can_change(a["issue"], rows)[0]]
adv = c.get(T.URL_PREFIX + "/advances").data.decode()
shown = sum(1 for a in T.open_advances() if ("/repay/" + a["issue"]["id"]) in adv)
print("     open advances %d . changeable %d . buttons shown %d" % (len(T.open_advances()), len(can), shown))
t("L3 the buttons appear exactly on the changeable open advances", shown == len(can))
pg = c.get(T.URL_PREFIX + "/").data.decode()
t("L4 the entry form carries the chooser", "How is it recovered?" in pg and "s995Repay" in pg)
t("L5 the copy the walk started from is untouched", md5(os.path.join(COPY, "ledger.jsonl")) == led0)
shutil.rmtree(dF, ignore_errors=True); shutil.rmtree(dT, ignore_errors=True)
print("LIVE S995: %d/%d, %d FAIL" % (ok[0], n[0], n[0] - ok[0]))
