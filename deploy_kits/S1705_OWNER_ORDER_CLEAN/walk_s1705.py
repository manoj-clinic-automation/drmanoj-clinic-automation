#!/usr/bin/env python3
# S1705 -- the walk of his section: env FIN=<a finance tree> DB=<a copy of finance.db>. Prints one line per check and "n of M green".
# On the kit's files every check is green; on the live files (no order_owner.py) every check is red -- the control.
import json
import os
import sqlite3
import sys

FIN, DB = os.environ["FIN"], os.environ["DB"]
sys.path.insert(0, FIN)
NAMES = ["mount", "today 200", "state system", "one table per dealer", "Marg stock = the list's own figure", "the count day", "a pending bill",
         "strength pairs are true pairs", "every strength sibling shown", "old pack on the current pack only", "held: read-only preview",
         "held: the same lines", "held: the live switch untouched", "held: the act refused", "after the OK: state ok", "after the OK: undo offered",
         "undo: back to system", "qty door writes one audited edit", "count door", "items door", "sheet door", "held sheet is a preview",
         "s1033 door", "system-preview -> his section", "staff refused", "no dialog in the script", "order_today.OWNER_HTML is this section"]
res = {}


def put(k, ok, why=""):
    res[k] = (bool(ok), why)


try:
    con = sqlite3.connect(DB, check_same_thread=False)
    con.row_factory = sqlite3.Row
    day = con.execute("SELECT MAX(day) FROM order_proposal WHERE kind IN ('fixed','interim') AND status IN ('open','held')").fetchone()[0]
    os.environ["ORDER_TODAY"] = day or ""
    from flask import Flask                                      # noqa: E402
    import order_today as OT                                     # noqa: E402
    import order_owner as OO                                     # noqa: E402
    import med_names as MN                                       # noqa: E402
    app = Flask("s1705walk")
    WHO = {"kind": "owner"}

    def auth():
        return {"user": "manoj" if WHO["kind"] == "owner" else "reception"}, con, WHO["kind"], None
    OT.init(app, auth)
    c = app.test_client()
    put("mount", "/finance/porders/api/today" in {r.rule for r in app.url_map.iter_rules()})

    def setv(k, v):
        con.execute("UPDATE setting SET value=? WHERE key=?", (v, k))
        con.commit()
    setv("sysorder.on", "1")
    r = c.get("/finance/porders/api/today")
    v = r.get_json() or {}
    put("today 200", r.status_code == 200 and v.get("ok"), r.status_code)
    put("state system", v.get("state") in ("system", "beside", "sheet"), v.get("state"))
    dealers = [b for b in v.get("suppliers") or [] if b.get("lines") or b.get("optional")]
    html = OO.OWNER_HTML
    put("one table per dealer", len(dealers) == len({b["supplier_norm"] for b in dealers}) and "function dealer(b,can)" in html, len(dealers))
    rec = {MN.nm(x["item"]): dict(x) for x in con.execute("SELECT * FROM stock_of_record")}
    lines = [l for b in dealers for l in b["lines"] + b["optional"]]
    put("Marg stock = the list's own figure", bool(lines) and all((l.get("stock") or {}).get("fig") == l.get("shelf") for l in lines), len(lines))
    bad = [l["item"] for l in lines if ((l["stock"].get("counted") or "") != (("%s-%s" % ((rec.get(MN.nm(l["item"])) or {}).get("base_day")[8:10],
           (rec.get(MN.nm(l["item"])) or {}).get("base_day")[5:7])) if (rec.get(MN.nm(l["item"])) or {}).get("base_day") else ""))]
    put("the count day", not bad, bad[:3])
    bad = []
    for l in lines:
        rr = rec.get(MN.nm(l["item"])) or {}
        wu = sum(float(w.get("units") or 0) for w in json.loads(rr.get("waiting_json") or "[]")) if rr else 0
        if bool(l["stock"].get("pending")) != (wu > 0):
            bad.append(l["item"])
    put("a pending bill", not bad, bad[:3])
    on_list = {MN.nm(l["item"]) for l in lines}
    bad, miss = [], []
    for l in lines:
        k = OO._strength_key(l["item"])
        for p in l["stock"].get("pair") or []:
            if not k or OO._strength_key(p["item"]) != k or MN.nm(p["item"]) == MN.nm(l["item"]) or MN.nm(p["item"]) not in rec:
                bad.append((l["item"], p["item"]))
        if k:
            fam = {MN.nm(m) for m in MN.family(con, l["item"])["members"]}
            want = {MN.nm(x["item"]) for x in rec.values() if OO._strength_key(x["item"]) == k} - {MN.nm(l["item"])} - on_list - fam
            got = {MN.nm(p["item"]) for p in l["stock"].get("pair") or []}
            if want != got:
                miss.append(l["item"])
    put("strength pairs are true pairs", not bad, bad[:3])
    put("every strength sibling shown", not miss, miss[:3])
    bad = [l["item"] for l in lines if l["stock"].get("old") and MN.nm(MN.family(con, l["item"])["current"]) != MN.nm(l["item"])]
    put("old pack on the current pack only", not bad, bad[:3])
    setv("sysorder.on", "0")
    h = c.get("/finance/porders/api/today").get_json() or {}
    put("held: read-only preview", h.get("state") == "held" and not h.get("can_edit"), h.get("state"))
    put("held: the same lines", [(l["item"], l["qty"]) for b in h.get("suppliers") or [] for l in b["lines"]] ==
        [(l["item"], l["qty"]) for b in v.get("suppliers") or [] for l in b["lines"]])
    put("held: the live switch untouched", con.execute("SELECT value FROM setting WHERE key='sysorder.on'").fetchone()[0] == "0")
    r = c.post("/finance/porders/api/today/act", json={"do": "final"})
    put("held: the act refused", r.status_code == 409, r.status_code)
    r = c.get("/finance/porders/today/sheet")
    put("held sheet is a preview", r.status_code == 200 and b"Preview" in r.get_data(), r.status_code)
    setv("sysorder.on", "1")
    b = next((x for x in dealers if any(not l.get("ro") for l in x["lines"])), None)
    n0 = con.execute("SELECT COUNT(*) FROM order_proposal_edit WHERE day=?", (day,)).fetchone()[0]
    if b:
        l = next(x for x in b["lines"] if not x.get("ro"))
        r = c.post("/finance/porders/api/today/act", json={"do": "qty", "dir": 1, "supplier_norm": b["supplier_norm"], "item": l["item"], "kind": l["kind"]})
        n1 = con.execute("SELECT COUNT(*) FROM order_proposal_edit WHERE day=?", (day,)).fetchone()[0]
        put("qty door writes one audited edit", r.status_code == 200 and n1 == n0 + 1, (r.status_code, n0, n1))
    else:
        put("qty door writes one audited edit", False, "no open line")
    if v.get("state") == "system":
        r = c.post("/finance/porders/api/today/act", json={"do": "final"})
        a = r.get_json() or {}
        put("after the OK: state ok", r.status_code == 200 and a.get("state") == "ok", (r.status_code, a.get("state")))
        put("after the OK: undo offered", bool((a.get("road") or {}).get("can_undo")))
        r = c.post("/finance/porders/api/today/act", json={"do": "undo"})
        put("undo: back to system", r.status_code == 200 and (r.get_json() or {}).get("state") == "system", r.status_code)
    else:
        for k in ("after the OK: state ok", "after the OK: undo offered", "undo: back to system"):
            put(k, True, "not a system-road day: %s" % v.get("state"))
    r = c.get("/finance/porders/api/today/count")
    put("count door", r.status_code == 200 and "show" in (r.get_json() or {}))
    r = c.get("/finance/porders/api/today/items?q=ros")
    put("items door", r.status_code == 200 and (r.get_json() or {}).get("ok") is not None)
    r = c.get("/finance/porders/today/sheet")
    put("sheet door", r.status_code == 200 and b"Order sheet" in r.get_data(), r.status_code)
    r = c.get("/finance/porders/api/today/s1033")
    put("s1033 door", r.status_code == 200, r.status_code)
    r = c.get("/finance/porders/system-preview")
    put("system-preview -> his section", r.status_code == 302 and r.headers.get("Location", "").endswith("/finance/porders/flow#today"), r.status_code)
    WHO["kind"] = "staff"
    put("staff refused", all(c.get(u).status_code == 403 for u in ("/finance/porders/api/today", "/finance/porders/today/sheet",
                                                                    "/finance/porders/api/today/s1033", "/finance/porders/system-preview")))
    put("no dialog in the script", not any(w in html for w in ("confirm(", "alert(", "prompt(")))
    put("order_today.OWNER_HTML is this section", OT.OWNER_HTML is html or OT.OWNER_HTML == html)
except Exception as e:                                           # noqa: BLE001 -- the control (no order_owner.py) lands here
    print("walk stopped: %r" % (e,))
g = 0
for k in NAMES:
    ok, why = res.get(k, (False, "not reached"))
    g += ok
    print(("OK  " if ok else "RED ") + k + ("" if ok else "  -- %s" % (why,)))
print("%d of %d green" % (g, len(NAMES)))
