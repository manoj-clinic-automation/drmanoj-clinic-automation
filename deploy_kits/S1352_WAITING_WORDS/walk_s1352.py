"""walk_s1352.py -- S1352_WAITING_WORDS (the parent, S706, 15-Dec-2026). Usage: walk_s1352.py <dir holding escalate.py> [DUTY_MAP.json]
Made-up lists only (no database of the clinic is read). The control (today's escalate.py 0c3ad615) must give 2/6."""
import datetime as dt, importlib.util, json, os, sqlite3, sys
d = sys.argv[1]
spec = importlib.util.spec_from_file_location("esc_walk", os.path.join(d, "escalate.py"))
E = importlib.util.module_from_spec(spec); spec.loader.exec_module(E)
def L(dot, text, **k):
    x = dict(dot=dot, text=text); x.update(k); return x
names = {"reception": "Reception", "alisha": "Alisha", "shivani": "Shivani", "shavez": "Shavez Khan", "bhati": "Bhati"}
works = {"shivani": ["reception"], "alisha": ["alisha", "reception"], "shavez": ["shavez"]}
def it(i, p, en, since, late=True):
    return dict(id=i, person=p, kind="sql", n=2, en=en, since=since, late=late, door="/finance/x", tile="T")
items = [it("reception.bill_scan", "reception", "Bill scan waiting: 2", "2026-12-10"), it("alisha.counter_sheet", "alisha", "Counter sheet", "2026-12-14"),
         it("shavez.month_reports", "shavez", "Month reports", "2026-12-01")]
aaj = dict(names=names, works=works, items=items, on=True)
con = sqlite3.connect(":memory:"); E.ensure(con)
now = dt.datetime(2026, 12, 15, 11, 0)
res = []
def t(k, ok, why): res.append((k, bool(ok), why))
att_none = {"day": {"present": []}}
s0 = E.section(con, dict(aaj=aaj, att=att_none, now=now), L)
t("W1", s0["word"].startswith("3 open · nobody has punched yet"), "before anyone punches: '3 open · nobody has punched yet' (was: '0 flagged · 0 coming up · 3 on time')")
t("W2", "on time" not in s0["word"], "no 'on time' before anyone punches")
att = {"day": {"present": [{"name": "Shivani", "first": dt.datetime(2026, 12, 15, 8, 5)}, {"name": "Alisha", "first": dt.datetime(2026, 12, 15, 9, 0)},
                            {"name": "Shavez Khan", "first": dt.datetime(2026, 12, 15, 9, 40)}]}}
ev = E.evaluate(aaj, att, con, now)
t("W3", ev["people"]["reception"]["name"] == "Reception (Shivani · Alisha)", "the shared reception list is named with its people: %r" % ev["people"]["reception"]["name"])
t("W4", ev["people"]["alisha"]["name"] == "Alisha" and ev["people"]["shavez"]["name"] == "Shavez Khan", "every other list keeps its own name")
s1 = E.section(con, dict(aaj=aaj, att=att, now=now), L)
t("W5", s1["word"].startswith("3 flagged") and "on time" in s1["word"], "once people are in, the old words stand: %r" % s1["word"])
fl = [x for x in s1["lines"] if x.get("b", "").startswith("Reception (Shivani · Alisha)")]
t("W6", len(fl) == 1 and any(a[0] == "standin" for a in fl[0].get("acts", [])), "the flagged reception line shows the names and keeps its buttons")
if len(sys.argv) > 2:
    j = json.load(open(sys.argv[2], encoding="utf-8"))
    du = [x for x in j["duties"] if x.get("id") == "bhati.availability"][0]
    line = du["owner_line"].format(n=1, days=0, since="Tue 15-Dec", person="Bhati")
    t("W7", j["version"] == 33 and "0 days" not in line and "{days}" not in du["owner_line"], "the Bhati line reads: %r" % line)
for k, ok, why in res:
    print(("PASS " if ok else "FAIL ") + k + " " + why)
print("RESULT S1352 %d/%d" % (sum(1 for r in res if r[1]), len(res)))
