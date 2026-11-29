"""shape_s1001 -- kit S1001_EVENING_REFUNDS. Reads the last 45 real days' evening answer (check()) with the code in <codedir>,
from the database READ-ONLY, and writes counts and keys only (no names, no IDs): {day: [missing, [shape keys without IDs], refunds]}.
Usage: shape_s1001.py <codedir> <db> <out.json>"""
import datetime as dt, json, os, sqlite3, sys
code, db, outp = sys.argv[1], sys.argv[2], sys.argv[3]
sys.path.insert(0, code)
os.chdir(code)
import evening_check as EV
con = sqlite3.connect("file:%s?mode=ro" % os.path.abspath(db), uri=True)
con.row_factory = sqlite3.Row
out = {}
t = EV.now_ist().date()
for i in range(1, 46):
    d = (t - dt.timedelta(days=i)).isoformat()
    try:
        c = EV.check(con, d)
    except Exception as ex:                               # noqa: BLE001
        out[d] = ["ERR " + type(ex).__name__]
        continue
    if c is None:
        continue
    try:                                                  # a patient with a radd that day: TO names his refund, not a money line
        rc = {str(r[0] or "").strip() for r in con.execute("SELECT DISTINCT s.clinic_id FROM slip s JOIN slip_adjust a ON a.slip_id=s.id "
                                                           "WHERE s.day=? AND a.kind='cancel' AND a.state IN ('pending','approved')", (d,))}
    except sqlite3.Error:
        rc = set()
    out[d] = [len(c["rows"]), sorted("%s:%s" % (x["shape"], x["kind"]) for x in c.get("shapes") or [] if x["cid"] not in rc),
              len(c.get("refunds") or []), c["err"][:40]]
json.dump(out, open(outp, "w"), sort_keys=True)
print("SHAPE days %d" % len(out))
