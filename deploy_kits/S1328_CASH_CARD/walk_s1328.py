#!/usr/bin/env python3
"""S1328_CASH_CARD walk. python walk_s1328.py <finance dir under test> <finance.db copy>
Works on a COPY of the database (copied again into a temp folder); never the live file. Imports darpan_kal from the dir."""
import os, shutil, sqlite3, sys, tempfile
FIN, DB = sys.argv[1], sys.argv[2]
R = []
def check(name, ok, detail=""):
    R.append(bool(ok)); print("%-4s %s %s" % ("OK" if ok else "RED", name, detail))
tmp = tempfile.mkdtemp(prefix="w1328_"); db = os.path.join(tmp, "f.db"); shutil.copyfile(DB, db)
sys.path.insert(0, FIN)
import flask
import darpan_kal as K
USER = {"u": None}
def req(*roles):
    return USER["u"], None
def dbget():
    c = sqlite3.connect(db); c.row_factory = sqlite3.Row; return c
app = flask.Flask("w1328"); K.init(app, dbget, req, "medical"); cl = app.test_client()
BH = {"user": "bhawna", "roles": ["viewer"]}; OW = {"user": "manoj", "roles": ["checker"]}; ST = {"user": "darpan", "roles": ["maker"]}
con = dbget()
con.execute("INSERT INTO setting (key, value) VALUES ('darpan_kal.recipients','manoj:dr_manoj,bhawna:dr_bhawna') ON CONFLICT(key) DO UPDATE SET value=excluded.value")
# three recent counter days made fresh ON THE COPY: filed, no handover, no cover -- D1 Darpan -> Bhawna ; D2 Darpan -> Manoj ; D3 nobody
import datetime as _dt
rows = con.execute("SELECT business_date FROM day_entry WHERE unit='medical' AND status<>'closed_holiday' AND business_date < ? "
                   "ORDER BY business_date DESC LIMIT 3", (_dt.date.today().isoformat(),)).fetchall()
D1, D2, D3 = rows[0][0], rows[1][0], rows[2][0]
for d in (D1, D2, D3):
    con.execute("UPDATE day_entry SET status='submitted' WHERE unit='medical' AND business_date=?", (d,))
    con.execute("DELETE FROM darpan_kal_day WHERE unit='medical' AND business_date=?", (d,))
    try:
        con.execute("DELETE FROM cash_handover_cover WHERE unit='medical' AND covers_date=?", (d,))
    except sqlite3.Error:
        pass
con.commit(); con.close()
USER["u"] = ST
for d, amt, to in ((D1, 500000, "dr_bhawna"), (D2, 400000, "dr_manoj")):
    cl.post("/finance/darpan/kal/api/handover", json={"date": d, "handed_p": amt, "handed_to": to, "reason": "other", "reason_note": "walk"})
def card(u):
    USER["u"] = u; return cl.get("/finance/darpan/kal/api/s1328/card").get_json() or {}
jo, jb = card(OW), card(BH)
ko = {(d["date"], d["kind"]) for d in jo.get("days", [])}; kb = {(d["date"], d["kind"]) for d in jb.get("days", [])}
check("C1 his card: both Darpan days to count and the day nobody entered", jo.get("ok") and {(D1, "unreceived"), (D2, "unreceived"), (D3, "unlogged")} <= ko, str(jo.get("error", "")))
check("C2 her card: her Darpan day and the day nobody entered, not his", jb.get("ok") and (D1, "unreceived") in kb and (D3, "unlogged") in kb and (D2, "unreceived") not in kb)
USER["u"] = ST
check("C3 Darpan cannot open the doctors' card", cl.get("/finance/darpan/kal/api/s1328/card").status_code == 403)
USER["u"] = BH
r = cl.post("/finance/darpan/kal/api/s1328/not_received", json={"date": D2})
check("N1 she cannot mark a day handed to Dr Manoj as not received", r.status_code == 403)
j = cl.post("/finance/darpan/kal/api/s1328/not_received", json={"date": D1}).get_json() or {}
con = dbget(); row = dict(con.execute("SELECT owner_decision, owner_note, received_at FROM darpan_kal_day WHERE unit='medical' AND business_date=?", (D1,)).fetchone()); con.close()
check("N2 her 'not received' becomes Dr Manoj's question to Darpan on that day", j.get("ok") and row["owner_decision"] == "ask" and "not received by Dr Bhawna" in (row["owner_note"] or "") and not row["received_at"], str(row))
USER["u"] = ST
a = (cl.get("/finance/darpan/kal/api/s1328/asks").get_json() or {}).get("asks", [])
check("N3 Darpan's page lists it", any(x["date"] == D1 and x["kind"] == "not_received" for x in a))
USER["u"] = BH
j = cl.post("/finance/darpan/kal/api/log", json={"date": D1, "amount_p": 500000}).get_json() or {}
USER["u"] = ST
a = (cl.get("/finance/darpan/kal/api/s1328/asks").get_json() or {}).get("asks", [])
check("N4 once she saves the day after all, it leaves Darpan's list", j.get("ok") and not any(x["date"] == D1 for x in a), str(j)[:120])
USER["u"] = OW
j = cl.post("/finance/darpan/kal/api/s1328/remind", json={"date": D3}).get_json() or {}
USER["u"] = ST
a = (cl.get("/finance/darpan/kal/api/s1328/asks").get_json() or {}).get("asks", [])
check("M1 'Remind Darpan' puts the day on his page", j.get("ok") and any(x["date"] == D3 and x["kind"] == "remind" for x in a))
cl.post("/finance/darpan/kal/api/handover", json={"date": D3, "handed_p": 100000, "handed_to": "dr_manoj", "reason": "other", "reason_note": "walk"})
a = (cl.get("/finance/darpan/kal/api/s1328/asks").get_json() or {}).get("asks", [])
check("M2 once Darpan enters it, the reminder is gone", not any(x["date"] == D3 for x in a))
USER["u"] = OW
r = cl.post("/finance/darpan/kal/api/s1328/remind", json={"date": D3})
check("M3 a day Darpan has entered cannot be reminded", r.status_code == 409)
j = cl.post("/finance/darpan/kal/api/log", json={"date": D2, "amount_p": 390000, "party": "dr_manoj"}).get_json() or {}
res = (j.get("results") or [{}])[0]
check("S1 his save on his Darpan day (his count) goes through the existing log", j.get("ok") and res.get("handed_p") == 390000, str(res)[:120])
check("P1 his card page and the card script are served", cl.get("/finance/darpan/kal/card").status_code == 200 and cl.get("/finance/darpan/kal/cash_card.js").status_code == 200)
page = open(os.path.join(FIN, "darpan_kal.html"), encoding="utf-8").read()
js = open(os.path.join(FIN, "darpan_cash_card.js"), encoding="utf-8").read() if os.path.exists(os.path.join(FIN, "darpan_cash_card.js")) else ""
check("P2 Kal ka hisaab shows the card in place of the old block (both doctors)", '<script src="/finance/darpan/kal/cash_card.js"></script>' in page and "return '<div id=\"s1328box\"></div>';" in page and " if(!window.S1328) return pendingHTML_s1327();\n" in page)
check("P3 Darpan's page lists the doctors' asks on top", 'fetch("/finance/darpan/kal/api/s1328/asks?_="' in page and "function renderStaff_s1328(j){" in page)
check("P4 the card: two blocks, expected marked as the system's, Save -> Confirm -> Saved", "Darpan gave — type what you counted" in js and "the system’s figure, not his" in js and 'data-c="1">Confirm' in js and '"Saved — "' in js)
check("P5 the card never shows Hindi (his and her screens)", bool(js) and not any("ऀ" <= ch <= "ॿ" for ch in js))
shutil.rmtree(tmp, ignore_errors=True)
print("WALK %d/%d %s" % (sum(R), len(R), "GREEN" if all(R) else "RED")); sys.exit(0 if all(R) else 1)
