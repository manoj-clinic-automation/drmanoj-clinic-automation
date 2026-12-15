#!/usr/bin/env python3
"""S1380_RETURN_SLIP_ONLY walk. python walk_s1380.py <finance dir under test> <finance.db copy> [<spine.db>]
On its own copy of the database: the page as each of the five logins gets it, and one whole return slip from search to settlement."""
import json, os, re, shutil, sqlite3, sys, tempfile
FIN, DB = sys.argv[1], sys.argv[2]
if len(sys.argv) > 3:
    os.environ["SPINE_DB"] = sys.argv[3]
R = []
def check(n, ok, d=""):
    R.append(bool(ok)); print("%-4s %s %s" % ("OK" if ok else "RED", n, d))
tmp = tempfile.mkdtemp(prefix="w1380_"); db = os.path.join(tmp, "f.db"); shutil.copyfile(DB, db)
sys.path.insert(0, FIN)
import flask
import returns_desk as D
U = {"u": None}
def g():
    if "d" not in flask.g:
        flask.g.d = sqlite3.connect(db); flask.g.d.row_factory = sqlite3.Row
    return flask.g.d
app = flask.Flask("w1380")
@app.teardown_appcontext
def _td(e):
    c = flask.g.pop("d", None)
    if c is not None: c.close()
D.init(app, g, lambda *r, **k: (U["u"], None)); cl = app.test_client(); P = "/finance/returns/desk"
con = sqlite3.connect(db); con.row_factory = sqlite3.Row
kept = [con.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in ("jaankari_answer", "identity_dispute", "stock_spot_check")]
pages = {}
for who, role in (("darpan", "maker"), ("shavez", "viewer"), ("alisha", "viewer"), ("shivani", "viewer"), ("bhawna", "viewer")):
    U["u"] = dict(user=who, roles=[role]); r = cl.get(P); pages[who] = r.get_data(as_text=True) if r.status_code == 200 else ""
check("the page opens for all five logins", all(pages.values()))
t = pages["darpan"]
check("the questions list is off the page", "जानकारी चाहिए" not in t and "jaankari" not in t.lower() and "jkCard" not in t)
check("his rule stands on top, before the search", "नियम: बिना छपी पर्ची के पैसा वापस नहीं।" in t and t.find('id="rule"') < t.find('id="q"') and t.find('id="rule"') > 0)
ids = set(re.findall(r"\$\('([A-Za-z0-9_]+)'\)", t)); have = set(re.findall(r'id="([A-Za-z0-9_]+)"', t)) | {"fv"}
check("every part the script touches is on the page", ids and ids <= have, ",".join(sorted(ids - have)))
fns = set(re.findall(r'on(?:click|input|change)="([A-Za-z]+)\(', t)); defs = set(re.findall(r"function ([A-Za-z]+)\(", t))
check("every button's function is there", fns and fns <= defs, ",".join(sorted(fns - defs)))
check("the slip's own steps stand", all(x in t for x in ("function save(", "function printSlip(", "function doSettle(", "function doVoid(", "loadSlips();")))
# one whole slip, on the copy: a patient with a recent sale, two units of one medicine
U["u"] = dict(user="darpan", roles=["maker"])
got = None
for pid, name in con.execute("SELECT p.id, p.name FROM patient_ref p JOIN sale_item s ON s.patient_ref_id=p.id JOIN day_entry d ON d.id=s.day_entry_id WHERE d.unit='medical' "
                             "AND s.service NOT LIKE '%return%' AND p.clinic_id<>'WALK-IN' GROUP BY p.id ORDER BY MAX(d.business_date) DESC, p.id LIMIT 60").fetchall():
    it = [x for x in (cl.get(P + "/api/items?pid=%d" % pid).get_json() or {}).get("items", []) if (x.get("bought_units") or 0) >= 2 and (x.get("unit_net_p") or x.get("unit_p")) and not x.get("last_expired")]
    if it:
        got = (pid, name, it[0]); break
check("a patient's medicines are found", got)
if got:
    pid, name, it = got; up = it.get("unit_net_p") or it.get("unit_p")
    s = cl.get(P + "/api/search?q=" + str(name)[:5]).get_json() or {}
    check("the search answers", s.get("patients"))
    line = dict(item_key=it["item_key"], item_name=it["item_name"], units=2, unit_p=up, amount_p=2 * up, condition="sealed")
    bad = dict(line, condition="opened")
    j = cl.post(P + "/api/slip", json=dict(patient_ref_id=pid, patient_label="walk", lines=[line, bad], closure="nothing")).get_json() or {}
    check("the slip is made: the sealed one taken, the opened one refused with its reason", j.get("ok") and j["lines"][0]["accepted"] == 1 and j["lines"][1]["accepted"] == 0
          and j["lines"][1]["reasons"] == ["damaged_or_opened"] and j["refund_p"] == 2 * up and j["lines"][0]["bills"])
    k = cl.post(P + "/api/slip/settle", json=dict(slip_no=j.get("slip_no"), how="cash", cash_paid_by="darpan")).get_json() or {}
    l = [x for x in (cl.get(P + "/api/slips").get_json() or {}).get("slips", []) if x["slip_no"] == j.get("slip_no")]
    check("the cash is written on it, and it stands in today's slips", k.get("ok") and l and l[0]["settle_state"] == "cash")
    j2 = cl.post(P + "/api/slip", json=dict(patient_ref_id=pid, patient_label="walk", lines=[line], closure="nothing")).get_json() or {}
    v = cl.post(P + "/api/slip/void", json=dict(slip_no=j2.get("slip_no"), reason="matra_galat")).get_json() or {}
    check("a wrong slip can be cancelled the same day", v.get("ok"))
check("the old questions and answers are all kept", kept == [con.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in ("jaankari_answer", "identity_dispute", "stock_spot_check")], str(kept))
shutil.rmtree(tmp, ignore_errors=True)
print("WALK %d/%d" % (sum(R), len(R)))
