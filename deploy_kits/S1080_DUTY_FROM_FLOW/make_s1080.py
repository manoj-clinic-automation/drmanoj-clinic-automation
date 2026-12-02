# make_s1080.py -- kit S1080_DUTY_FROM_FLOW: builds DUTY_MAP v29 from v28 byte for byte (only the two order duties, version, kit change).
#   python3 make_s1080.py DUTY_MAP_v28.json DUTY_MAP_v29.json
import json, sys
SQL = ("SELECT COALESCE((SELECT n FROM order_flow_due WHERE duty = '%s'), 0) AS n, "
       "(SELECT since FROM order_flow_due WHERE duty = '%s') AS since")
CODED = ("S1080 (F-1931): counted from order_flow.groups() -- the one reading of the purchase flow (his page, reception's strip, "
         "the console) -- by order_flow_due.py every 5 minutes (07-22 IST) into order_flow_due; %s. Not raised (a duty with a door).")
WHAT = {"reception.order_arrival": "the LATE orders only (nothing came by the due day -- the strip's call row); since = the oldest order day",
        "shavez.order_followup": "the late orders + the orders with a medicine short / came less once their due day has passed (out of "
                                 "stock / substitute wait for the doctor's word); since = the oldest order day"}
raw = open(sys.argv[1], "rb").read()
d = json.loads(raw)
assert json.dumps(d, indent=1, ensure_ascii=False).encode() + b"\n" == raw, "v28 is not in the map's own layout"
assert d["version"] == 28, d["version"]
hit = 0
for du in d["duties"]:
    if du["id"] in WHAT:
        du["due_sql"] = SQL % (du["id"], du["id"])
        du["coded"] = CODED % WHAT[du["id"]]
        hit += 1
assert hit == 2, hit
d["version"] = 29
d["kit"] = "S1080_DUTY_FROM_FLOW"
open(sys.argv[2], "wb").write(json.dumps(d, indent=1, ensure_ascii=False).encode() + b"\n")
print("v29 written: 2 duties changed")
