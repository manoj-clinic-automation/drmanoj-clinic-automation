"""walk_s1156.py -- S1156_VEHICLE_PAPERS_ONE walk (S641). Device VM or the server's [3/6], on COPIES (D656).
usage: python3 walk_s1156.py <finance dir> <finance.db copy> <the Scan App's renewals_one.py>
The made-up assets.db carries the Renewals rows as they stood on 07-Dec 06:2x (read in his browser) in the Scan App's own tables."""
import datetime as dt
import io
import contextlib
import json
import os
import shutil
import sqlite3
import sys
import tempfile

FIN, DBSRC, RO = sys.argv[1], sys.argv[2], sys.argv[3]
WORK = tempfile.mkdtemp(prefix="w1156_")
DB = os.path.join(WORK, "finance.db")
_s, _d = sqlite3.connect("file:%s?mode=ro" % DBSRC, uri=True), sqlite3.connect(DB)
_s.backup(_d)
_d.close()
_s.close()
ADB = os.path.join(WORK, "assets.db")
os.environ["ASSETS_DB"] = ADB
os.environ["S1156_RENEWALS_PY"] = RO
os.environ["MONTHJOBS_NOW"] = "2026-12-07T10:00:00"                         # the walk's day is fixed: it stays green after the 07-Dec dates age
sys.path.insert(0, FIN)
RES = []


def check(cid, ok, what):
    RES.append((cid, bool(ok), what))
    print("%s %s  %s" % ("PASS" if ok else "FAIL", cid, what))


def finish():
    bad = [x for x in RES if not x[1]]
    print("RESULT %d/%d pass" % (len(RES) - len(bad), len(RES)))
    shutil.rmtree(WORK, ignore_errors=True)
    sys.exit(1 if bad else 0)


# ---------------------------------------------------------------- the Scan App's tables, by its own DDL, and 07-Dec's rows
import importlib.util                                                       # noqa: E402
spec = importlib.util.spec_from_file_location("_w1156_ro", RO)
ROM = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ROM)
a = sqlite3.connect(ADB)
a.row_factory = sqlite3.Row
ROM.ensure(a)
a.execute("CREATE TABLE IF NOT EXISTS rm_vehicle(id INTEGER PRIMARY KEY, vkey TEXT NOT NULL UNIQUE, name TEXT NOT NULL, words TEXT NOT NULL DEFAULT '', "
          "sort INTEGER NOT NULL DEFAULT 0, active INTEGER NOT NULL DEFAULT 1)")
for i, (vk, nm, w) in enumerate((("scooty", "Scooty", r"\b(scooty|scooter|aviator)\b"), ("bike", "Bike", r"\b(bike|tvs|star city)\b"),
                                 ("wagonr", "Wagon R", r"\bwagon\s*-?\s*r\b"), ("vento", "VW Vento", r"\bvento\b"),
                                 ("carnival", "Kia Carnival", r"\b(carnival|kia)\b")), 1):
    a.execute("INSERT INTO rm_vehicle (vkey, name, words, sort) VALUES (?,?,?,?)", (vk, nm, w, i))
for what, exp, rd in (("Scooty insurance", "2027-01-19", 30), ("Bike insurance", "2027-12-05", 30), ("Kia Carnival RC", "2038-03-30", 45),
                      ("Kia Carnival insurance", "2027-03-27", 30), ("VW Vento registration (RC) renewal", "2028-07-02", 45),
                      ("VW Vento insurance", "2027-03-26", 30), ("VW Vento PUC certificate", "2027-03-16", 7), ("Wagon R RC", "2031-08-04", 45),
                      ("Wagon R insurance", "2027-07-30", 30), ("Wagon R PUC certificate", "2027-08-25", 7)):
    a.execute("INSERT INTO renewal_item (what, grp, expires_on, remind_days) VALUES (?, 'Vehicle', ?, ?)", (what, exp, rd))
a.commit()
a.close()

# ---------------------------------------------------------------- the app
from flask import Flask, request, jsonify                                  # noqa: E402
app = Flask("w1156")
_c = {}


def db():
    if "c" not in _c:
        c = sqlite3.connect(DB, check_same_thread=False)
        c.row_factory = sqlite3.Row
        _c["c"] = c
    return _c["c"]


ROLES = {"manoj": ["checker"], "darpan": ["maker"]}


def require(*roles, unit="medical"):
    have = set(ROLES.get(request.headers.get("X-U", ""), []))
    if not have.intersection(roles):
        return None, (jsonify(ok=False), 403)
    return {"user": request.headers.get("X-U"), "roles": sorted(have)}, None


err = io.StringIO()
with contextlib.redirect_stderr(err):
    import month_jobs as MJ                                                 # noqa: E402
    MJ.init(app, db, require, None, "medical")
cl = app.test_client()
g = lambda p, w: cl.get(p, headers={"X-U": w})                              # noqa: E731
po = lambda p, w, d: cl.post(p, headers={"X-U": w}, data=d)                 # noqa: E731
check("V00", "month_jobs vehicle papers S1156" in err.getvalue(), "mounted: %s" % err.getvalue().strip()[:120])
today = dt.date(2026, 12, 7)
rows = {(r["vehicle"]["name"], r["paper"]): r for r in MJ.paper_rows(db(), today)}
bi = rows.get(("Bike", "insurance")) or {}
check("V01", bi.get("expiry") == "2027-12-05" and not bi.get("gone") and not bi.get("due"),
      "the Bike insurance reads the Renewals row 05-12-2027, not the typed 05-12-2026 (%s)" % bi.get("expiry"))
check("V02", (rows.get(("Kia", "rc")) or {}).get("expiry") == "2038-03-30" and (rows.get(("Bike", "pollution")) or {}).get("expiry") is None,
      "every paper from Renewals (Kia RC 30-03-2038); a paper not on the list shows no date (Bike PUC)")
t = g("/finance/monthjobs/kaagaz", "darpan").get_data(as_text=True)
check("V03", "05-Dec-2026" not in t and "05-Dec-2027" in t and "Renewals list par" in t and "khatm ho gaya" not in t,
      "Darpan's Kaagaz ki yaad: no false 'expired', the renewed date, the note says Renewals")
j = g("/finance/monthjobs/kaagaz/api/open", "darpan").get_json() or {}
j2 = g("/finance/monthjobs/kaagaz/api/open", "nobody")
due_n = sum(1 for r in rows.values() if r["due"])
check("V04", j.get("ok") and j.get("open") == due_n and "Kaagaz ki yaad" in (j.get("text") or "") and j2.status_code == 403,
      "Darpan's line door: open = %d (the Renewals reminders); a login with no job refused" % due_n)
t = g("/finance/monthjobs/owner", "manoj").get_data(as_text=True)
check("V05", "/owner/paper' class='pd'" not in t and t.count("/scanapp/rm/vehicles/") >= 15 and "owner/papers'>One record" in t
      and "Typed dates (history, no longer read)" in t and "name='lead_pollution_n' value='7' inputmode" not in t and "type='hidden' name='lead_rc_n'" in t,
      "his page: no date boxes, an Open › per paper, the join offered, the history kept, the paper lead boxes hidden")
import re                                                                   # noqa: E402
fm = re.search(r"<form[^>]*action='[^']*/owner/settings'.*?</form>", t, re.S)
sent = {}
if fm:
    for nm, val in re.findall(r"<input[^>]*?name='([^']+)'[^>]*?value='([^']*)'", fm.group(0)):
        sent[nm] = val
    for nm, opts in re.findall(r"<select name='([^']+)'>(.*?)</select>", fm.group(0), re.S):
        sel = re.search(r"<option value='([^']*)' selected", opts) or re.search(r"<option value='([^']*)'", opts)
        sent[nm] = sel.group(1) if sel else ""
r = po("/finance/monthjobs/owner/settings", "manoj", sent)
check("V06", fm is not None and "lead_rc_n" in sent and "lead_pollution_u" in sent and r.status_code in (302, 303) and "msg=bad" not in (r.headers.get("Location") or ""),
      "his settings form, posted exactly as the page sends it (%d fields), still saves" % len(sent))
import veh_papers as VP                                                     # noqa: E402
m = VP.join_model(db(), MJ.vehicles, MJ.PAPERS)
A = sorted((x["name"], x["paper"]) for x in m["A"])
B = sorted((x["name"], x["paper"]) for x in m["B"])
check("V07", A == [("Bike", "Insurance"), ("Kia", "RC"), ("Scooty", "Insurance"), ("Wagon R", "PUC")] and len(m["C"]) == 6
      and B == [("Bike", "RC"), ("Kia", "PUC"), ("Scooty", "PUC"), ("Scooty", "RC")] and [(x["name"], x["paper"]) for x in m["N"]] == [("Bike", "PUC")],
      "the join as the mock-up: A 4 . B 4 + no date 1 . C 6 (%s | %s)" % (A, B))
t = g("/finance/monthjobs/owner/papers", "darpan")
t2 = po("/finance/monthjobs/owner/papers", "darpan", {"vkey": "bike", "kind": "ins", "decision": "keep"})
check("V08", t.status_code == 403 and t2.status_code == 403 and "Keep Renewals" not in t.get_data(as_text=True)
      and not VP.answers(db()), "the join is his alone (Darpan refused, reading and answering)")
cnt = lambda: sqlite3.connect(ADB).execute("SELECT COUNT(*) FROM renewal_item").fetchone()[0]   # noqa: E731
n0 = cnt()
po("/finance/monthjobs/owner/papers", "manoj", {"vkey": "bike", "kind": "ins", "decision": "keep"})
check("V09", cnt() == n0 and sqlite3.connect(ADB).execute("SELECT expires_on FROM renewal_item WHERE what='Bike insurance'").fetchone()[0] == "2027-12-05",
      "Keep Renewals: nothing written to Renewals")
po("/finance/monthjobs/owner/papers", "manoj", {"vkey": "scooty", "kind": "ins", "decision": "use"})
ad = sqlite3.connect(ADB)
check("V10", ad.execute("SELECT expires_on FROM renewal_item WHERE what='Scooty insurance'").fetchone()[0] == "2027-01-20"
      and ad.execute("SELECT COUNT(*) FROM renewal_fix").fetchone()[0] == 1, "Use 20-01-2027: the Renewals row corrected through fix_expiry (kept as a correction)")
po("/finance/monthjobs/owner/papers", "manoj", {"vkey": "scooty", "kind": "rc", "decision": "add"})
rows = {(r["vehicle"]["name"], r["paper"]): r for r in MJ.paper_rows(db(), today)}
check("V11", cnt() == n0 + 1 and (rows.get(("Scooty", "rc")) or {}).get("expiry") == "2029-08-11",
      "Add to Renewals: a new row through add_vehicle_row, read back as the Scooty's RC 11-08-2029")
r = po("/finance/monthjobs/owner/papers", "manoj", {"vkey": "scooty", "kind": "rc", "decision": "add"})
check("V12", "already answered" in r.get_data(as_text=True) and cnt() == n0 + 1, "a second answer is refused, nothing added twice")
r = po("/finance/monthjobs/owner/papers", "manoj", {"decision": "done"})
t = g("/finance/monthjobs/owner/papers", "manoj").get_data(as_text=True)
check("V12b", "Renewals kept ✓" in t and "your date put on Renewals ✓" in t and "added to Renewals ✓" in t and "Done — the Renewals" not in t,
      "answered rows stay in their place with a tick; no Done while rows wait")
check("V13", "answer every row first" in r.get_data(as_text=True), "Done refused while rows wait")
for vk, kd, dc in (("carnival", "rc", "keep"), ("wagonr", "puc", "keep"), ("bike", "rc", "add"), ("carnival", "puc", "leave"), ("scooty", "puc", "add")):
    po("/finance/monthjobs/owner/papers", "manoj", {"vkey": vk, "kind": kd, "decision": dc})
r = po("/finance/monthjobs/owner/papers", "manoj", {"decision": "done"})
t = g("/finance/monthjobs/owner", "manoj").get_data(as_text=True)
check("V14", r.status_code in (302, 303) and "owner/papers'>One record" not in t and cnt() == n0 + 3, "all answered (one 'Leave it off'), Done: the join closes; 3 rows added in all")
# his month view
import month_read as MR                                                     # noqa: E402
un = []
gg = MR.g_darpan(db(), {"assets": ADB}, today.strftime("%Y-%m"), today, "open", un)
texts = [r["text"] for r in gg["rows"]]
check("V15", any(x.startswith("Vehicle papers · none due · 13 dates on the Renewals list") for x in texts)
      and any(x.startswith("Bike PUC · no paper") for x in texts) and any(x.startswith("Kia PUC · no paper") for x in texts)
      and any(r.get("href") == "/scanapp/rm/vehicles/bike" for r in gg["rows"]) and not any("not typed" in x or "due within 45 days" in x for x in texts),
      "his month view: the Renewals line + Bike PUC, the old typed-date line gone (%s)" % [x for x in texts if "aper" in x][:3])
# a paper INSIDE its reminder: Wagon R PUC runs out 10-Dec (its reminder 7 days -> due since 03-Dec)
ad = sqlite3.connect(ADB)
ad.execute("UPDATE renewal_item SET expires_on='2026-12-10' WHERE what='Wagon R PUC certificate'")
ad.commit()
ad.close()
t = g("/finance/monthjobs/kaagaz", "darpan").get_data(as_text=True)
j = g("/finance/monthjobs/kaagaz/api/open", "darpan").get_json() or {}
gd = MR.g_darpan(db(), {"assets": ADB}, today.strftime("%Y-%m"), today, "open", [])
check("V20", j.get("open") == 1 and "1 kaagaz" in (j.get("text") or "") and "10-Dec-2026" in t
      and any(r["text"].startswith("1 vehicle paper to renew") for r in gd["rows"]),
      "a Renewals row inside its reminder reaches Darpan's page, his line's count (1) and the month view")
# Darpan's Aaj-ka-kaam line
d = json.load(open(os.path.join(FIN, "aaj_duties.json")))
du = next((x for x in d.get("extra", []) if x.get("id") == "darpan.paper_renewal"), {})
check("V16", du.get("kind") == "fetch" and (du.get("fetch") or {}).get("url") == "/finance/monthjobs/kaagaz/api/open" and "sql" not in du
      and du.get("door") == "/finance/monthjobs/kaagaz", "Darpan's 'Kaagaz ki yaad' line asks the door (no SQL on the typed dates)")
os.environ.setdefault("DUTY_MAP_JSON", "/root/deploy/repo/claude_code_briefs/DUTY_MAP.json")
import aaj_kaam as AK                                                       # noqa: E402
mm, xx = AK.load_defs()
check("V17", not xx.get("_err") and any(x.get("id") == "darpan.paper_renewal" for x in xx.get("extra") or []), "the duty file still loads clean (%s)" % xx.get("_err"))
# fail-soft: renewals_one not there -> no date, said; never the typed dates
VP._RO.clear()
os.environ["S1156_RENEWALS_PY"] = os.path.join(WORK, "none.py")
VP.RENEWALS_PY = os.environ["S1156_RENEWALS_PY"]
rows = {(r["vehicle"]["name"], r["paper"]): r for r in MJ.paper_rows(db(), today)}
r1 = g("/finance/monthjobs/kaagaz", "darpan")
gn = MR.g_darpan(db(), {"assets": os.path.join(WORK, "no.db")}, today.strftime("%Y-%m"), today, "open", [])
check("V19", any("due within 45 days" in r["text"] or "not typed" in r["text"] or r["text"].startswith("Paper reminders") for r in gn["rows"])
      and not any("Renewals list" in r["text"] for r in gn["rows"]), "his month view where Renewals cannot be read: the old line stays, never 'no paper' x15")
j1 = g("/finance/monthjobs/kaagaz/api/open", "darpan").get_json() or {}
o1 = g("/finance/monthjobs/owner", "manoj").get_data(as_text=True)
h1 = g("/finance/monthjobs", "darpan").get_data(as_text=True)
k1 = g("/finance/monthjobs/gaadi", "darpan").get_data(as_text=True)
check("V18", r1.status_code == 200 and all(r["expiry"] is None for r in rows.values()) and "Renewals list abhi nahin" in r1.get_data(as_text=True)
      and j1.get("ok") is False and "open" not in j1 and "could not be read just now" in o1
      and "abhi koi kaagaz khatm nahin ho raha" not in h1 and "Renewals list abhi nahin" in h1 and "Renewals list abhi nahin" in k1,
      "Renewals unreadable: no date (never the typed ones), said on Kaagaz / owner / hub / gaadi, the count door ok:false (never 'nothing due')")
VP._RO.clear()
VP.RENEWALS_PY = RO
h2 = g("/finance/monthjobs", "darpan").get_data(as_text=True)
j2 = g("/finance/monthjobs/kaagaz/api/open", "darpan").get_json() or {}
check("V21", "Renewals list abhi nahin" not in h2 and j2.get("ok") is True and j2.get("open") == 1,
      "the fault belongs to its own request: readable again -> the hub and the count door are normal (open 1)")
finish()
