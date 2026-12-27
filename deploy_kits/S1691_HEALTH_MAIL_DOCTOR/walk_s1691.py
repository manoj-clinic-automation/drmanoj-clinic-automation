#!/usr/bin/env python3
"""walk_s1691.py -- S1691's walk (the parent, S804, 27-Dec-2026). Read-only; sends nothing.
  walk_s1691.py <clinic_health_report.py> <dir of doctor_core.py>            -> RESULT S1691 n/m (all green = the new section)
  walk_s1691.py --preview <clinic_health_report.py> <fin dir> <finance.db>    -> the section from the live db, opened mode=ro
A file without the S1691 section (the live 7af21432) goes red: that is the control."""
import importlib.util, sqlite3, sys

def load(path):
    spec = importlib.util.spec_from_file_location("chr_s1691", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

if sys.argv[1] == "--preview":
    m = load(sys.argv[2]); sys.path.insert(0, sys.argv[3]); import doctor_core as dc
    c = sqlite3.connect("file:%s?mode=ro" % sys.argv[4], uri=True, timeout=10)
    try:
        sec = m.doctor_section(c, dc)
    finally:
        c.close()
    print("\n".join("PREVIEW " + s for s in sec))
    sys.exit(0 if sec and sec[0].startswith("DOCTOR") else 1)

path, fin = sys.argv[1], sys.argv[2]
sys.path.insert(0, fin)
import doctor_core as dc
ok = []
def t(name, cond):
    ok.append(bool(cond)); print("%s %s" % ("PASS" if cond else "FAIL", name))
try:
    m = load(path); t("the file loads", True)
except Exception as e:                                                # noqa: BLE001
    t("the file loads (%s)" % type(e).__name__, False); print("RESULT S1691 0/1"); sys.exit(1)
t("it has the doctor section", hasattr(m, "doctor_section"))
t("it has the IST helper", hasattr(m, "_s1691_ist"))
src = open(path, encoding="utf-8").read()
t("no timer time printed as UTC", "UTC (%.1fh ago)" not in src)
t("doctor_core's one line is no longer the mail's head", "_s1621_dc.line(" not in src)
if not (hasattr(m, "doctor_section") and hasattr(m, "_s1691_ist")):
    print("RESULT S1691 %d/%d" % (sum(ok), len(ok))); sys.exit(1)
t("07:00 IST from 01:30Z", m._s1691_ist("2026-12-27T01:30:05Z") == "27-Dec 07:00 IST")
t("an unreadable stamp comes back as it came", m._s1691_ist("garbage") == "garbage")
db = sqlite3.connect(":memory:"); dc.ensure(db)
def add(sev, proj, what, need="", state="open", fs="2026-12-26 08:00:00"):
    db.execute('INSERT INTO clinic_finding ("check",key,first_seen,last_seen,severity,state,project,what,need) VALUES (?,?,?,?,?,?,?,?,?)',
               ("errors", what, fs, fs, sev, state, proj, what, need))
e = m.doctor_section(db, dc)
t("nothing open says so", e[0].startswith("DOCTOR") and "nothing open" in e[0] and e[1].startswith("https://"))
B = "https://followup.dr-manoj.in/finance/approvals#bankCard"
add("S1", "nk", "A save on this page crashed")
add("S2", "parent", "Money came into the bank", "Say what this money was, on the Bank card: %s" % B)
add("S3", "sanj", "Counter cash not logged", "Log the counter cash you received.")
for i in range(12): add("S3", "parent", "restart %d" % i)
add("S2", "parent", "restarted by itself", state="treated")
s = m.doctor_section(db, dc); body = "\n".join(s)
t("the totals line", "15 open" in s[0] and "S1 urgent: 1" in s[0] and "S3 minor: 13" in s[0])
t("needs you counted", "NEEDS YOU (2):" in body)
t("a page address stands whole on its own line", ("     " + B) in s)
t("the action text without the address", "Say what this money was, on the Bank card" in body and ": https" not in body)
t("a need with no address kept", "Log the counter cash you received." in body)
t("S2 first among needs", body.index("Money came") < body.index("Counter cash"))
t("the S1 with nothing for him is watched", "BEING WATCHED" in body and "[S1 · NK Pathology] A save" in body)
t("every project named, the empty one too", all(n in body for n in ("Clinic", "Sanjeevni", "NK Pathology", "Scan App      nothing open")))
t("treated counted", "still on the card: 1" in body)
t("no line cut short", all(len(x) < 400 for x in s))
for i in range(11): add("S3", "parent", "need %d" % i, "do %d" % i)
t("more than ten needs are counted, not printed", "... and 3 more on the console." in "\n".join(m.doctor_section(db, dc)))
print("RESULT S1691 %d/%d" % (sum(ok), len(ok)))
sys.exit(0 if all(ok) else 1)
