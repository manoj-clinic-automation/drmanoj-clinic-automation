#!/usr/bin/env python3
"""walk_s1382.py <portal code dir> <dir with shavez_home.py> [--out DIR] -- S948/S951's made-up console.db + inbox.db (numbers 500000xxxx).
Each of his home's lines is compared with the line the Call Console itself makes for the same caller. 'RESULT S1382 n/9'. CONTROL -> 3/9."""
import json, os, sys, tempfile
sys.dont_write_bytecode = True
K = os.path.dirname(os.path.abspath(__file__)); P, HM = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
sys.argv = [sys.argv[0], "walk", P]
sys.path.insert(0, K)
RES = []
def ok(n, c, why=""):
    RES.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:260]))
try:
    import walk_s951 as Y
    W = Y.W
    W.CODE = P
    root = tempfile.mkdtemp(prefix="s1382w_"); con_p, inbox_p = Y.fixture(root)
    app, cc = Y.setup(root, con_p, inbox_p, W.NOW)
    cl = app.test_client(); st, d = Y.lists(cl)
    T = d["tabs"]; ms, wa = T["missed"], T["wa"]; TD, YD = W.TODAY, Y.YDAY
    ok("A1 the lists still come: 200, the same tabs and counts", st == 200 and set(T) == {"due", "again", "eve", "missed", "wa", "mine"} and d["counts"]["missed"] == len(ms) and len(ms) > 4)
    ok("A2 every missed call and every WhatsApp says its day; today's and yesterday's both stand", all(r.get("day") for r in ms + wa) and {TD, YD} <= {r.get("day") for r in ms} and all((r.get("day") == TD) == (r["sub"].startswith("Incoming missed") and "(23:59)" not in r["sub"]) for r in ms), [(r["sub"][:30], r.get("day")) for r in ms])
    import sqlite3
    conn = sqlite3.connect("file:%s?mode=ro" % con_p, uri=True); conn.row_factory = sqlite3.Row
    def console(day):
        L = cc.wa_load(conn, day, day, W.NOW, inbox_p); pp, it, _n = cc.build_people(conn, day, day, W.NOW, wa=L["span"], ctx=L["ctx"], dz=L["dz"])
        return {x["phone"]: x for x in cc.needs_you(pp, it, W.NOW) if x["tone"] == "rose"}, L
    def same(r, n):
        l = r.get("line") or {}
        return (l.get("who"), l.get("unknown"), l.get("text"), l.get("n"), l.get("sub", "").split(" · ")[0], [(c["kind"], c["t_h"], c["svg"]) for c in l.get("chain", [])]) == \
               (n["who"], bool(n["unknown"]), n["text"], n["n"], n["sub"], [(c["kind"], c["t_h"], cc.ICONS[c["kind"]]) for c in n["chain"]])
    ny, L = console(TD); t_ = [r for r in ms if r.get("day") == TD]
    ok("A3 today's missed lines = the Call Console's own Needs-you lines, piece by piece", t_ and all(r["phone"] in ny and same(r, ny[r["phone"]]) for r in t_), [(r["phone"][-4:], r.get("line"), ny.get(r["phone"])) for r in t_ if not (r["phone"] in ny and same(r, ny[r["phone"]]))][:1])
    y_ = [r for r in ms if r.get("day") == YD]; ky, _l = console(YD)
    bad = [r["phone"][-4:] for r in y_ if r["phone"] in ky and not same(r, ky[r["phone"]])]
    ok("A4 yesterday's lines = the console's lines of that day; no line without its icons", y_ and not bad and all((r.get("line") or {}).get("chain") and r["day_h"] for r in y_) and sum(1 for r in y_ if r["phone"] in ky) >= 5, (bad, len(y_)))
    aw = {c["phone"]: c for c in cc.wa_awaiting(conn, L, W.NOW)["chats"]}
    def card(r, c):
        k = r.get("card") or {}
        return k and all(k[f] == c[f] for f in ("wait_h", "tone", "phone_h", "last_h", "n", "first_h", "media", "text", "tried")) and k["who"] == ((c["name"] + (" · ID " + c["cid"] if c["cid"] else "")) if c["name"] else "Unknown number")
    ok("A5 each WhatsApp card = the console's awaiting card; its day is the day they last wrote", wa and len(wa) == len(aw) and all(card(r, aw[r["phone"]]) and r.get("day") == aw[r["phone"]]["upto"][:10] for r in wa), [r.get("card") for r in wa][:1])
    import importlib.util
    s = importlib.util.spec_from_file_location("sh82", os.path.join(HM, "shavez_home.py")); sv = importlib.util.module_from_spec(s); s.loader.exec_module(sv)
    h = sv.page_html("", "/portal", "/portal?tiles=1")
    ok("H1 his home folds the earlier days and draws the console's line and card", "Pichhle din ke baaki" in h and "function cMiss" in h and "function cChat" in h and "nobody has answered" not in h)
    ok("H2 the page is whole; the version moves", h.rstrip().endswith("</html>") and sv.VERSION == "S1382" and "fresh(d&&d.version)" in h and "v==='S1382'" in h and "__" not in h.replace("__ckbar", "") and "confirm(" not in h)
    ok("H3 no link to the owner's console, his own doors only", 'href="/portal/console"' not in h and "/portal/console/staff/api/lists" in h and "mycard" not in h)
    pg = cl.get("/portal/console/staff", headers=W.H("shivani")).get_data(as_text=True)
    ok("A6 the staff's own console page opens as before", "p-missed" in pg and "S1382" not in pg)
    if OUT:
        json.dump(d, open(os.path.join(OUT, "lists.json"), "w")); open(os.path.join(OUT, "home.html"), "w", encoding="utf-8").write(h)
except Exception as ex:                                  # noqa: BLE001
    import traceback; traceback.print_exc(); ok("SETUP", False, repr(ex))
print("RESULT S1382 %d/9" % sum(RES))
