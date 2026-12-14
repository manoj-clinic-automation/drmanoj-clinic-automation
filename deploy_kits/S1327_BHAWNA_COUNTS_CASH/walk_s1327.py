#!/usr/bin/env python3
"""S1327_BHAWNA_COUNTS_CASH walk. python walk_s1327.py <finance dir under test> <finance.db copy> [<the old page>]
Works on a COPY of the database it is given (copied again into a temp folder); never the live file. Imports darpan_kal from the dir."""
import os, re, shutil, sqlite3, sys, tempfile
FIN, DB = sys.argv[1], sys.argv[2]
OLDPAGE = sys.argv[3] if len(sys.argv) > 3 else None
R = []
def check(name, ok, detail=""):
    R.append(bool(ok)); print("%-4s %s %s" % ("OK" if ok else "RED", name, detail))
def done():
    print("WALK %d/%d %s" % (sum(R), len(R), "GREEN" if all(R) else "RED")); sys.exit(0 if all(R) else 1)
tmp = tempfile.mkdtemp(prefix="w1327_"); db = os.path.join(tmp, "f.db"); shutil.copyfile(DB, db)
sys.path.insert(0, FIN)
import flask
import darpan_kal as K
COUNTED = getattr(K, "s1327_counted", lambda c, i: None)
USER = {"u": None}
def req(*roles):
    return USER["u"], None
def dbget():
    c = sqlite3.connect(db); c.row_factory = sqlite3.Row; return c
app = flask.Flask("w1327"); K.init(app, dbget, req, "medical"); cl = app.test_client()
BH = {"user": "bhawna", "roles": ["viewer"]}; OW = {"user": "manoj", "roles": ["checker"]}; ST = {"user": "darpan", "roles": ["maker"]}
con = dbget()
con.execute("INSERT INTO setting (key, value) VALUES ('darpan_kal.recipients','manoj:dr_manoj,bhawna:dr_bhawna') ON CONFLICT(key) DO UPDATE SET value=excluded.value")
# a test day: Darpan's own typed handover to Dr Bhawna, not received; and a second one
row = con.execute("SELECT business_date FROM day_entry WHERE unit='medical' AND status<>'closed_holiday' AND business_date NOT IN "
                  "(SELECT business_date FROM darpan_kal_day WHERE unit='medical') ORDER BY business_date DESC LIMIT 3").fetchall()
D1, D2, D3 = row[0][0], row[1][0], row[2][0]
con.commit(); con.close()
USER["u"] = ST
for d, amt in ((D1, 500000), (D2, 400000)):
    r = cl.post("/finance/darpan/kal/api/handover", json={"date": d, "handed_p": amt, "handed_to": "dr_bhawna", "reason": "other", "reason_note": "walk"})
check("W0 Darpan's handovers typed on two test days", r.status_code == 200, "%s %s" % (D1, D2))
USER["u"] = BH
r = cl.post("/finance/darpan/kal/api/log", json={"date": D1, "amount_p": 480000}); j = r.get_json() or {}
res = (j.get("results") or [{}])[0]
check("W1 her count (4,800) on Darpan's 5,000 day is saved, not refused", j.get("ok") is True and res.get("ok") is True and res.get("counted") is True and res.get("typed_p") == 500000, str(res)[:160])
con = dbget(); dr = dict(con.execute("SELECT * FROM darpan_kal_day WHERE unit='medical' AND business_date=?", (D1,)).fetchone())
check("W2 the day now carries her figure, received by her", dr["handed_p"] == 480000 and dr["received_by"] == "bhawna" and dr["handed_to"] == "dr_bhawna", "%s %s" % (dr["handed_p"], dr["received_by"]))
c = COUNTED(con, D1)
check("W3 Darpan's figure kept beside hers", bool(c) and c["typed_p"] == 500000 and c["counted_p"] == 480000 and c["counted_by"] == "bhawna", str(c))
lm = con.execute("SELECT amount_p FROM cash_movement WHERE id=?", (dr["landed_movement_id"],)).fetchone() if dr.get("landed_movement_id") else None
check("W4 the landed cash movement follows her count (or nothing landed when the day has no report)", (lm is None and dr["landed_movement_id"] is None) or (lm and lm[0] == 480000), str(lm and lm[0]))
con.close()
USER["u"] = OW
j = cl.get("/finance/darpan/kal/api/day?date=" + D1).get_json() or {}
check("W5 the owner's day shows both figures", (j.get("day") or {}).get("s1327", {}).get("typed_p") == 500000, str((j.get("day") or {}).get("s1327"))[:120])
USER["u"] = BH
j = (cl.post("/finance/darpan/kal/api/log", json={"date": D2, "amount_p": 400000}).get_json() or {})
res = (j.get("results") or [{}])[0]; con = dbget()
check("W6 the same figure as Darpan's: just received, no count line", res.get("ok") is True and not res.get("counted") and COUNTED(con, D2) is None, str(res)[:120])
con.close()
j = (cl.post("/finance/darpan/kal/api/log", json={"date": D1, "amount_p": 470000}).get_json() or {})
check("W7 a received day cannot be counted again", (j.get("results") or [{}])[0].get("error") == "already_received")
USER["u"] = ST
cl.post("/finance/darpan/kal/api/handover", json={"date": D3, "handed_p": 300000, "handed_to": "dr_manoj", "reason": "other", "reason_note": "walk"})
USER["u"] = BH
j = (cl.post("/finance/darpan/kal/api/log", json={"date": D3, "amount_p": 290000}).get_json() or {})
check("W8 a day handed to Dr Manoj is not hers to count", (j.get("results") or [{}])[0].get("error") == "not_yours", str(j)[:120])
con = dbget(); con.execute("INSERT INTO setting (key, value) VALUES ('darpan_kal.s1327_count','0') ON CONFLICT(key) DO UPDATE SET value='0'")
con.execute("UPDATE darpan_kal_day SET handed_to='dr_bhawna' WHERE unit='medical' AND business_date=?", (D3,)); con.commit(); con.close()
j = (cl.post("/finance/darpan/kal/api/log", json={"date": D3, "amount_p": 290000}).get_json() or {})
check("W9 switch off: the old refusal stands", (j.get("results") or [{}])[0].get("error") == "amount_differs", str(j)[:120])
j = cl.get("/finance/darpan/kal/api/day?date=2099-01-01").get_json() or {}
# the page (file only)
page = open(os.path.join(FIN, "darpan_kal.html"), encoding="utf-8").read()
check("P1 her page opens on any day (a day not hers shows her list, not an error)", 'j.error==="not_yours"){ME={kind:"recipient"};return renderMine();}' in page)
check("P2 her screen: date box hidden, English Received, 7 days + older folded", 'el("pick").parentNode.style.display="none"' in page and "मिला · received" not in page and "Older days (" in page and "days.slice(0,7)" in page)
check("P3 her Darpan-typed day has an amount box with his figure", "Darpan typed '+R(d.handed_p)+'</span></td>'+" in page and "logDay(\\''+d.date+'\\',true,\\''+me+'\\')\">Received" in page)
check("P4 the bar's title follows the page title", 'el("s1327bt").textContent=el("ttl").textContent' in page and '<span id="s1327bt">' in page)
check("P5 the owner's day shows the count line", "Darpan had typed '+R(d.s1327.typed_p)" in page)
check("P6 the Portal home bar is still there once, to /portal/", page.count('id="s1323bar"') == 1 and '<a href="/portal/" id="s1323home">' in page)
if OLDPAGE:
    old = open(OLDPAGE, encoding="utf-8").read()
    strip = lambda t: re.sub(r"<script>.*?</script>", "", t, flags=re.S).replace('<span id="s1327bt">', "<span>")
    check("P7 outside the script nothing but the bar title's id changed", strip(old) == strip(page))
shutil.rmtree(tmp, ignore_errors=True)
done()
