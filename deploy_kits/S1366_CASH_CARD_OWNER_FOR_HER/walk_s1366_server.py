#!/usr/bin/env python3
"""S1366 server proof (no server file changes): the owner's Save on a day Darpan gave to Dr Bhawna lands through api/log exactly as
her own Save would -- received, her name kept as the receiver, Darpan's amount. python walk_s1366_server.py <finance dir> <finance.db copy>"""
import os, shutil, sqlite3, sys, tempfile
FIN, DB = sys.argv[1], sys.argv[2]
R = []
def check(name, ok, detail=""):
    R.append(bool(ok)); print("%-4s %s %s" % ("OK" if ok else "RED", name, detail))
tmp = tempfile.mkdtemp(prefix="w1366_"); db = os.path.join(tmp, "f.db"); shutil.copyfile(DB, db)
sys.path.insert(0, FIN)
import flask
import darpan_kal as K
USER = {"u": None}
def req(*roles):
    return USER["u"], None
def dbget():
    c = sqlite3.connect(db); c.row_factory = sqlite3.Row; return c
app = flask.Flask("w1366"); K.init(app, dbget, req, "medical"); cl = app.test_client()
OW = {"user": "manoj", "roles": ["checker"]}
con = dbget()
con.execute("INSERT INTO setting (key, value) VALUES ('darpan_kal.recipients','manoj:dr_manoj,bhawna:dr_bhawna') ON CONFLICT(key) DO UPDATE SET value=excluded.value")
r = con.execute("SELECT business_date, handed_p FROM darpan_kal_day WHERE unit='medical' AND handed_to='dr_bhawna' AND received_at IS NULL "
                "AND handed_p IS NOT NULL ORDER BY business_date DESC LIMIT 1").fetchone()
if not r:   # make one on the copy: the newest received Bhawna day, its receipt taken off
    r = con.execute("SELECT business_date, handed_p FROM darpan_kal_day WHERE unit='medical' AND handed_to='dr_bhawna' ORDER BY business_date DESC LIMIT 1").fetchone()
    con.execute("UPDATE darpan_kal_day SET received_at=NULL, received_by=NULL WHERE unit='medical' AND business_date=?", (r[0],))
con.commit(); d, amt = r[0], int(r[1]); con.close()
USER["u"] = OW
j = cl.post("/finance/darpan/kal/api/log", json={"date": d, "amount_p": amt, "party": "dr_bhawna"}).get_json() or {}
res = (j.get("results") or [{}])[0]
con = dbget(); row = dict(con.execute("SELECT * FROM darpan_kal_day WHERE unit='medical' AND business_date=?", (d,)).fetchone()); con.close()
check("S1 the owner's Save on her day is accepted", j.get("ok") and res.get("ok"), str(j)[:160])
check("S2 the day is received, the receiver still Dr Bhawna, Darpan's amount unchanged",
      row.get("received_at") and row.get("handed_to") == "dr_bhawna" and int(row.get("handed_p")) == amt, "%s %s %s" % (d, row.get("handed_to"), row.get("received_by")))
j2 = cl.post("/finance/darpan/kal/api/log", json={"date": d, "amount_p": amt, "party": "dr_bhawna"}).get_json() or {}
check("S3 a second Save is refused (already received)", ((j2.get("results") or [{}])[0]).get("error") == "already_received", str(j2)[:120])
shutil.rmtree(tmp, ignore_errors=True)
print("WALK %d/%d %s" % (sum(R), len(R), "GREEN" if all(R) else "RED"))
sys.exit(0 if all(R) else 1)
