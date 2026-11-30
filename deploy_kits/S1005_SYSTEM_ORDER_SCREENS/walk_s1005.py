#!/usr/bin/env python3
"""walk_s1005.py -- kit S1005_SYSTEM_ORDER_SCREENS: the walk AND the live-shape check, on its OWN copy of finance.db (the spine read only).
    python3 -B walk_s1005.py <app dir: the finance folder's files> <finance.db copy> <spine.db> [portal dir] [--control]
Every clock is set: order_rules._today / ORDER_TODAY = the next order day on or after 30-Nov-2026, the morning list made at 09:00 by
prepare_day on the copy (as S997's live check), darpan_list_open forced open (one check forces it shut). Pushes go to a stub file.
Prints counts and medicine names only -- no person, no number. Last line: S1005 walk N/N (or FAILED ...). With --control the same
checks run on the FROM files (no order_today.py): they must go red.
Never imports from its own folder (F-1756); runs without node (F-1755: the JS checks are skipped, said so, and the walk still decides)."""
import json, os, re, shutil, sqlite3, subprocess, sys, tempfile, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") not in (HERE, os.path.abspath("."))]
args = [a for a in sys.argv[1:] if not a.startswith("--")]
CONTROL = "--control" in sys.argv
APP, DBSRC, SPINE = args[0], args[1], args[2]
PORTAL = args[3] if len(args) > 3 else ""
TMP = tempfile.mkdtemp(prefix="s1005walk_")
DB = os.path.join(TMP, "finance.db")
shutil.copy2(DBSRC, DB)
STUB = os.path.join(TMP, "push.jsonl")
os.environ.update(SPINE_DB=os.path.abspath(SPINE), ORDER_PUSH_STUB=STUB, FINANCE_DB=DB, PYTHONDONTWRITEBYTECODE="1")
sys.path.insert(0, os.path.abspath(APP))
RES = []
NA = []


def na(name, info):
    NA.append(name)
    print("N/A  %-4s %s" % (name, info))


def ck(name, ok, info=""):
    RES.append((name, bool(ok)))
    print("%s %-4s %s" % ("PASS" if ok else "FAIL", name, info))


def guard(name, fn, info=""):
    try:
        r = fn()
        ck(name, r, info)
    except Exception as e:                                     # noqa: BLE001
        ck(name, False, "%s -- %r" % (info, e))


import order_rules as o                                       # noqa: E402
import order_sheet as OS                                      # noqa: E402
con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
D = dt.date(2026, 11, 30)
for i in range(0, 15):
    d = D + dt.timedelta(days=i)
    if any(o.is_order_day(con, r, d) for r in o.rules(con)):
        D = d
        break
os.environ["ORDER_TODAY"] = D.isoformat()
o._today = lambda: D
OS.now = lambda: dt.datetime(D.year, D.month, D.day, 9, 0)
o.darpan_list_open = lambda c, now=None: True
DAY = D.isoformat()
con.execute("DELETE FROM order_proposal WHERE day=?", (DAY,))
for t in ("order_optional", "order_proposal_edit"):
    if con.execute("SELECT 1 FROM sqlite_master WHERE name=?", (t,)).fetchone():
        con.execute("DELETE FROM %s WHERE day=?" % t, (DAY,))
con.execute("DELETE FROM order_notice WHERE day=?", (DAY,))
con.commit()
o.ensure(con)
con.execute("INSERT OR REPLACE INTO setting (key,value,note) VALUES ('order.s997','1','walk S1005')")
con.commit()
made = o.prepare_day(con, D)
con.commit()
print("the day: %s (%s); prepare_day: %s" % (DAY, D.strftime("%a"), str(made)[:80]))
try:
    import order_today as T                                   # noqa: E402
except Exception as e:                                        # noqa: BLE001
    T = None
    print("order_today not importable: %r" % (e,))
ck("W0", T is not None, "order_today.py beside the app")


def P(viewer="owner"):
    return T.payload(con, viewer, "manoj" if viewer == "owner" else "darpan")


def rows_now():
    out = []
    for r in con.execute("SELECT supplier_norm, kind, status, lines FROM order_proposal WHERE day=? AND status='open' AND kind IN ('fixed','interim')", (DAY,)):
        if int(o.rule_for(con, r[0]).get("paused") or 0):
            continue
        out.append((r[0], r[1], r[2], json.loads(r[3] or "[]")))
    return out


p = d = None
guard("W1", lambda: (globals().__setitem__("p", P()) or (p["ok"] and p["on"] and p["list_exists"])),
      "payload ok, on, a list on %s" % DAY)
PC = sqlite3.connect(DB)                                       # plain rows, as the porders door's connection may be
guard("W1p", lambda: (lambda q: q["n_lines"] == p["n_lines"] and q["old"]["n"] == p["old"]["n"] and PC.row_factory is None)(T.payload(PC, "owner", "manoj")),
      "the same on a connection without Row rows; its row_factory given back (old lines %s)" % ((p or {}).get("old") or {}).get("n"))
guard("W2", lambda: p["n_lines"] == sum(1 for _s, _k, _st, ls in rows_now() for l in ls if not l.get("held")),
      "the screen's medicines = the store's lines (%s)" % (p or {}).get("n_lines"))
guard("W3", lambda: all("why" in l for b in p["suppliers"] for l in b["lines"]), "his lines carry Why")
guard("W4", lambda: (globals().__setitem__("d", P("darpan")) or all("why" not in l and "old" not in l for b in d["suppliers"] for l in b["lines"] + b["optional"])),
      "Darpan's lines carry no Why, no old detail")
guard("W5", lambda: p["optional_n"] - p["ticked_n"] == sum(len(v.get("lines") or []) for sn, v in o.s997_optional(con, DAY).items()
                                                           if not int(o.rule_for(con, sn).get("paused") or 0)),
      "optional on the screen = order_optional (%s)" % (p or {}).get("optional_n"))
guard("W6", lambda: bool(p["shelf"].get("upto")), "shelf line: Marg to %s, scanned bills %d" % ((p or {}).get("shelf", {}).get("upto"), len((p or {}).get("shelf", {}).get("bills") or [])))
guard("W7", lambda: (lambda c: c["show"] and c["n"] == p["n_lines"] and not c["final"])(T.count(con)), "the portal box's count")
print("blocks: %d dealers, %d medicines, %d optional; names: %s" % (len(p["suppliers"]) if p else 0, p["n_lines"] if p else 0,
                                                                    p["optional_n"] if p else 0, ", ".join(b["display"] for b in (p or {}).get("suppliers", [])[:8])))
# ---- B qty / remove / last line
blk = next((b for b in (p or {}).get("suppliers", []) if len(b["lines"]) >= 2), None)
ck("W8", blk is not None, "a dealer with two lines or more: %s" % (blk or {}).get("display"))
if blk:
    L = blk["lines"][0]
    want = T._step(dict(qty=L["qty"], unit=L["unit"]), True)
    guard("W9", lambda: T.act(con, "owner", "manoj", dict(do="qty", dir=1, supplier_norm=blk["supplier_norm"], item=L["item"], kind=L["kind"]))[1] == 200,
          "his + on %s" % L["item"])
    guard("W10", lambda: next(l for s, k, st, ls in rows_now() if s == blk["supplier_norm"] and k == L["kind"] for l in ls if l["item"] == L["item"])["qty"] == want,
          "the store holds %s" % want)
    guard("W11", lambda: any(t["t"] == "qty" and t["text"].startswith("you ") for b in P()["suppliers"] if b["supplier_norm"] == blk["supplier_norm"]
                             for l in b["lines"] if l["item"] == L["item"] for t in l["tags"]), "his tag 'you a → b'")
    guard("W12", lambda: T.act(con, "darpan", "darpan", dict(do="qty", dir=-1, supplier_norm=blk["supplier_norm"], item=L["item"], kind=L["kind"]))[1] == 200
          and P()["changed"]["darpan"] >= 1 and P()["changed"]["owner"] >= 1, "Darpan's − ; changed by both counted")
    L2 = blk["lines"][-1]
    guard("W13", lambda: T.act(con, "darpan", "darpan", dict(do="remove", supplier_norm=blk["supplier_norm"], item=L2["item"], kind=L2["kind"]))[1] == 200
          and all(l["item"] != L2["item"] or l["kind"] != L2["kind"] for b in P()["suppliers"] if b["supplier_norm"] == blk["supplier_norm"] for l in b["lines"]),
          "Darpan's ✕ on %s" % L2["item"])
one = next((b for b in P()["suppliers"] if len(b["lines"]) == 1 and len(set(b["kinds"])) == 1), None) if T else None
if one:
    guard("W14", lambda: (lambda r: r[1] == 409 and r[0]["error"] == "last_line" and r[0]["message"] == T.MSG_HI["last_line"])(
        T.act(con, "darpan", "darpan", dict(do="remove", supplier_norm=one["supplier_norm"], item=one["lines"][0]["item"], kind=one["lines"][0]["kind"]))),
          "a dealer's last medicine stays (Hindi word)")
else:
    na("W14", "no one-line dealer today -- the last-line rule not met on this day (S997's walk proves it)")
# ---- C tick on / off
ob = next((b for b in P()["suppliers"] if b["optional"]), None) if T else None
if ob:
    oi = ob["optional"][0]["item"]
    guard("W15", lambda: T.act(con, "owner", "manoj", dict(do="tick", on=True, supplier_norm=ob["supplier_norm"], item=oi))[1] == 200
          and any(l["item"] == oi and l["optional"] for b in P()["suppliers"] if b["supplier_norm"] == ob["supplier_norm"] for l in b["lines"]),
          "his tick puts %s on the list" % oi)
    _one = [len(ls) for s_, k_, st_, ls in rows_now() if s_ == ob["supplier_norm"] and k_ == "fixed"]
    if _one == [1]:                                            # the tick made this dealer's only line: S644 never empties a row
        guard("W16", lambda: (lambda r: r[1] == 409 and r[0]["error"] == "last_line" and r[0]["message"] == T.MSG_HI["last_line"])(
            T.act(con, "darpan", "darpan", dict(do="tick", on=False, supplier_norm=ob["supplier_norm"], item=oi)))
              and any(l["item"] == oi for b in P()["suppliers"] if b["supplier_norm"] == ob["supplier_norm"] for l in b["lines"]),
              "Darpan's untick of the dealer's only line is refused (a row is never emptied) -- the line stays")
    else:
        guard("W16", lambda: T.act(con, "darpan", "darpan", dict(do="tick", on=False, supplier_norm=ob["supplier_norm"], item=oi))[1] == 200
              and any(l["item"] == oi for b in P()["suppliers"] if b["supplier_norm"] == ob["supplier_norm"] for l in b["optional"]),
              "Darpan's untick puts it back")
else:
    na("W15", "no optional line today")
    na("W16", "no optional line today")
# ---- D add (a medicine of a dealer on today's list, not already on it)
cand = None
if T:
    try:
        import darpan_kal as DK
        onlist = {(b["supplier_norm"], l["item"]) for b in P()["suppliers"] for l in b["lines"] + b["optional"]}
        sns = {b["supplier_norm"] for b in P()["suppliers"] if b["lines"]}
        for q in ("PAN", "CAL", "DOL", "ZER", "VIT", "RAB", "MON", "AZI", "LIV", "NEU"):
            for h in T._items_hits(con, q):
                if h["supplier_norm"] in sns and (h["supplier_norm"], h["item"]) not in onlist:
                    cand = h
                    break
            if cand:
                break
    except Exception as e:                                    # noqa: BLE001
        print("add candidate search failed: %r" % (e,))
if cand:
    guard("W17", lambda: T.act(con, "owner", "manoj", dict(do="add", item=cand["item"], supplier_norm=cand["supplier_norm"]))[1] == 200
          and any(l["item"] == cand["item"] and any(t["t"] == "added" for t in l["tags"]) for b in P()["suppliers"] for l in b["lines"]),
          "Add a medicine: %s" % cand["item"])
else:
    na("W17", "no add candidate found on this day")
# ---- E pushes before final
if T:
    open(STUB, "w").close()
if T:
    _real_push = o._push
    o._push = lambda u, pl: (0, 1)                             # no phone took it (the web service's case, F-767)
guard("W18f", lambda: T.tick(con, dt.datetime(D.year, D.month, D.day, 9, 4)) == "sent ready-undelivered" and not T._sent(con, DAY, "ready"),
      "a push no phone took is not marked sent")
if T:
    o._push = _real_push
guard("W18", lambda: T.tick(con, dt.datetime(D.year, D.month, D.day, 9, 5)).startswith("sent ready")
      and T.tick(con, dt.datetime(D.year, D.month, D.day, 9, 10)) == "nothing due", "09:05 'ready' once, not twice")
guard("W19", lambda: "remind" in T.tick(con, dt.datetime(D.year, D.month, D.day, 11, 5)), "11:05 'not final yet'")
guard("W20", lambda: [json.loads(x)["payload"]["url"] for x in open(STUB)] == ["/finance/porders#today"] * 2
      and all(json.loads(x)["user"] == "manoj" for x in open(STUB)), "two pushes, to him only, opening his page")
# ---- F F-1804: a row the re-make did not make again
if T:
    rws = con.execute("SELECT id, supplier_norm FROM order_proposal WHERE day=? AND status='open' AND kind='fixed' ORDER BY id", (DAY,)).fetchall()
    tgt = rws[-1] if rws else None
    con.execute("UPDATE order_proposal SET prepared_at=? WHERE day=?", (DAY + "T12:50:23", DAY))
    if tgt:
        con.execute("UPDATE order_proposal SET prepared_at=? WHERE id=?", (DAY + "T09:00:05", tgt[0]))
    con.execute("INSERT OR REPLACE INTO order_notice (day, slot, text, sent, at) VALUES (?,?,?,?,?)", (DAY, "relist", "walk", None, DAY + "T12:50:23"))
    con.commit()
    st = [b["supplier_norm"] for b in P()["suppliers"] if b["stale"]]
    ck("W21", tgt is not None and st == [tgt[1]], "only the row not made again is 'not on the newest list' (%d)" % len(st))
    guard("W22", lambda: T.act(con, "darpan", "darpan", dict(do="drop", supplier_norm=tgt[1]))[1] == 403, "Darpan cannot drop a dealer")
    guard("W23", lambda: T.act(con, "owner", "manoj", dict(do="drop", supplier_norm=tgt[1]))[1] == 200
          and con.execute("SELECT status, lines FROM order_proposal WHERE id=?", (tgt[0],)).fetchone()[0] == "held"
          and len(json.loads(con.execute("SELECT lines FROM order_proposal WHERE id=?", (tgt[0],)).fetchone()[0])) > 0
          and con.execute("SELECT COUNT(*) FROM order_sysorder_act WHERE day=? AND action='drop'", (DAY,)).fetchone()[0] == 1,
          "his drop: held WITH its lines, audited (no empty row)")
    held_n = len([l for l in json.loads(con.execute("SELECT lines FROM order_proposal WHERE id=?", (tgt[0],)).fetchone()[0]) if not l.get("held")]) if tgt else 0
    q = P()
    hb = next((b for b in q["suppliers"] if b["supplier_norm"] == tgt[1]), None) if tgt else None
    ck("W23c", hb is not None and all(l["ro"] for b in [hb] for l in b["lines"] if l["kind"] == "fixed") and q["n_lines"] == sum(1 for _s, _k, _st, ls in rows_now() for l in ls if not l.get("held"))
       and T.count(con)["n"] == q["n_lines"], "the dropped lines counted nowhere (%d lines out), drawn read only" % held_n)
    hl = next((l for l in hb["lines"] if l["ro"]), None) if hb else None
    guard("W23d", lambda: T.act(con, "darpan", "darpan", dict(do="qty", dir=1, supplier_norm=tgt[1], item=hl["item"], kind=hl["kind"]))[1] in (404, 409),
          "a held row takes no − / +")
else:
    for n in ("W21", "W22", "W23"):
        ck(n, False, "no module")
# ---- G the list shut / final
if T:
    o.darpan_list_open = lambda c, now=None: False
guard("W24", lambda: T.act(con, "darpan", "darpan", dict(do="final"))[1] == 409, "before the list time Darpan's taps wait")
if T:
    o.darpan_list_open = lambda c, now=None: True
guard("W25", lambda: T.act(con, "darpan", "darpan", dict(do="final"))[1] == 200 and T._final(con, DAY)["by"] == "darpan", "Darpan makes it final (shadow)")
guard("W26", lambda: not any(json.loads(x)["payload"]["tag"] == "s1005_final" for x in open(STUB))
      and "final" in T.tick(con, dt.datetime(D.year, D.month, D.day, 11, 15)) and any(json.loads(x)["payload"]["tag"] == "s1005_final" for x in open(STUB)),
      "his push 'final by Darpan' goes from the cron's tick, not the web")
guard("W26s", lambda: all(l["item"] for b in T._final(con, DAY)["snapshot"] for l in b["lines"]) and
      not any(b["supplier_norm"] == tgt[1] and any(l["kind"] == "fixed" for l in b["lines"]) for b in T._final(con, DAY)["snapshot"]) if tgt else False,
      "the final's snapshot leaves out the dropped lines")
guard("W27", lambda: T.act(con, "owner", "manoj", dict(do="qty", dir=1, supplier_norm=blk["supplier_norm"], item=L["item"], kind=L["kind"]))[1] == 409,
      "after the final no edit")
guard("W28", lambda: (lambda q: q["final"]["by_label"] == "Darpan" and q["final"]["source"] == "marg_sheet" and q["can_edit"] is False)(P()),
      "his page: final by Darpan, a comparison (marg_sheet)")
guard("W29", lambda: T.count(con)["final"] is True and T.needs_you_lines(con) == [], "the box says final; no Needs-you line")
# ---- H the switch off
if T:
    con.execute("UPDATE setting SET value='0' WHERE key='sysorder.on'"); con.commit()
guard("W30", lambda: P()["on"] is False and T.act(con, "owner", "manoj", dict(do="final"))[1] == 409 and T.count(con)["show"] is False,
      "sysorder.on 0: nothing drawn, every door 409")
if T:
    con.execute("UPDATE setting SET value='1' WHERE key='sysorder.on'"); con.commit()
# ---- I the doors over HTTP (Flask test client) and his page
try:
    from flask import Flask
    FL = True
except Exception:                                             # noqa: BLE001
    FL = False
ck("W31", FL, "flask present for the door checks")
if FL and T:
    class U(dict):
        pass
    who = {"kind": "owner"}

    def fauth():
        c = sqlite3.connect(DB)
        return U(user="manoj" if who["kind"] == "owner" else "shavez"), c, who["kind"], None
    app = Flask("w")
    T.init(app, fauth)
    cl = app.test_client()
    guard("W32", lambda: cl.get("/finance/porders/api/today").get_json()["ok"] and cl.get("/finance/porders/api/today/count").get_json()["ok"],
          "GET today + count 200")
    who["kind"] = "sender"
    guard("W33", lambda: cl.get("/finance/porders/api/today").status_code == 403 and cl.post("/finance/porders/api/today/act", json=dict(do="final")).status_code == 403,
          "another login: 403")
    who["kind"] = "owner"
    # his page: order_flow's init wraps the flow page
    try:
        try:
            import porders_s454                               # noqa: F401 -- its S940 wrap of owner_body in place before either read
        except Exception:                                     # noqa: BLE001
            pass
        import order_flow as OF
        app2 = Flask("w2")
        OF.init(app2, fauth)
        c2 = app2.test_client()
        ep = "order_flow_s920.flow_page"
        new = c2.get("/finance/porders/flow").get_data(as_text=True)
        vf = app2.view_functions[ep]
        cells = [c.cell_contents for c in (vf.__closure__ or ()) if callable(getattr(c, "cell_contents", None))]
        orig = next((f for f in cells if getattr(f, "__name__", "") == "flow_page"), None)
        with app2.test_request_context("/finance/porders/flow"):
            old = orig()[0] if orig else ""
        ck("W34", new.count('id="s1005"') == 1 and new.index('id="s1005"') > new.index('id="s937sheet"'), "his page: the section once, under the top bar")
        ck("W35", bool(old) and new.replace(T.OWNER_HTML, "", 1) == old, "his page: everything else byte for byte as before")
        rec = c2.get("/finance/porders/flow?rec=1").get_data(as_text=True)
        ck("W36", 's1005' not in rec, "reception's preview untouched")
    except Exception as e:                                    # noqa: BLE001
        for n in ("W34", "W35", "W36"):
            ck(n, False, "order_flow: %r" % (e,))
    # Darpan's tab
    try:
        import darpan_kal as DK
        DK._db = lambda: sqlite3.connect(DB)
        dk_who = {"w": ("staff", None)}
        DK._auth = lambda: (dict(user="darpan"), sqlite3.connect(DB), dk_who["w"], None)
        c3 = sqlite3.connect(DB)
        c3.row_factory = sqlite3.Row
        pay = DK._s485_payload(c3, ("staff", None))
        ck("W37", "d1053" in pay and "sysorder" in pay and pay["sysorder"]["viewer"] == "darpan", "Darpan's tab payload carries the system list")
        app3 = Flask("w3")
        app3.register_blueprint(DK.bp)
        c4 = app3.test_client()
        r = c4.post("/finance/darpan/kal/api/order/sys", json=dict(do="qty", dir=1, supplier_norm="x", item="y"))
        ck("W38", r.status_code == 409 and r.get_json()["error"] == "final" and r.get_json()["message"] == T.MSG_HI["final"],
           "his door answers in Hindi (final already)")
        DK._auth = lambda: (dict(user="reception"), sqlite3.connect(DB), ("staff", None), None)
        ck("W39r", c4.post("/finance/darpan/kal/api/order/sys", json=dict(do="final")).status_code == 403, "another staff login cannot work Darpan's list")
        DK._auth = lambda: (dict(user="darpan"), sqlite3.connect(DB), dk_who["w"], None)
        dk_who["w"] = ("owner", None)
        ck("W39", c4.post("/finance/darpan/kal/api/order/sys", json=dict(do="final")).status_code == 403, "the owner is sent to his own page")
    except Exception as e:                                    # noqa: BLE001
        for n in ("W37", "W38", "W39", "W39r"):
            ck(n, False, "darpan_kal: %r" % (e,))
else:
    for n in ("W32", "W33", "W34", "W35", "W36", "W37", "W38", "W39", "W39r"):
        ck(n, False, "no flask / no module")
# ---- J the files' own words (static -- no node needed)
html = open(os.path.join(APP, "darpan_kal.html"), encoding="utf-8").read()
ck("W40", html.count("h+=s1005Html(j.sysorder);") == 1 and html.count("function s1005Html(") == 1 and html.count("/finance/darpan/kal/api/order") >= 1,
   "Darpan's page: the section drawn in the one list")
hub = open(os.path.join(APP, "finance_ui", "finance_approvals.html"), encoding="utf-8").read()
ck("W41", hub.count('href="/finance/porders#today"') == 1, "the Hub's Go to opens his section")
sa = open(os.path.join(APP, "sanjeevni_approvals.py"), encoding="utf-8").read()
ck("W42", sa.count("order_today.needs_you_lines(con)") == 1, "the Hub's Needs-you asks order_today")
if T:
    con.execute("DELETE FROM order_sysfinal WHERE day=?", (DAY,))
    con.execute("UPDATE setting SET value='00:00' WHERE key='sysorder.remind_at'"); con.commit()
guard("W43", lambda: len(T.needs_you_lines(con)) == 1 and T.needs_you_lines(con)[0]["href"] == "/finance/porders#today", "not final after the remind time: one Needs-you line")
if PORTAL:
    pt = open(os.path.join(PORTAL, "portal.py"), encoding="utf-8").read()
    ck("W44", pt.count('id="chipSysBox"') == 1 and pt.count("window.s1005relayout=function") == 1 and pt.count(".strip.c5") == 2
       and pt.count("if(window.s1005relayout){window.s1005relayout();return;}") == 1, "the portal box, its relayout, its columns")
PT_TPL = ""
if PORTAL:
    try:
        import ast
        tree = ast.parse(open(os.path.join(PORTAL, "portal.py"), encoding="utf-8").read())
        PT_TPL = next(n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and 'id="chipSysBox"' in n.value)
        import jinja2
        jinja2.Environment().parse(PT_TPL)
        ck("W48", True, "the portal home template still parses with the box (jinja2)")
    except Exception as e:                                    # noqa: BLE001
        ck("W48", False, "the portal home template: %r" % (e,))
# ---- K the scripts run (node, when present)
NODE = shutil.which("node")
if NODE and T:
    js_owner = T.OWNER_HTML.split("<script>", 1)[1].split("</script>", 1)[0]
    payj = json.dumps(dict(P(), final=None, can_edit=True))
    stub = ("var EL={};var document={getElementById:function(i){if(!EL[i])EL[i]={innerHTML:'',focus:function(){},scrollIntoView:function(){}};return EL[i];}};"
            "var location={hash:''};var window={};function setTimeout(f){};"
            "var PAY=%s;function fetch(u){return Promise.resolve({ok:true,status:200,json:function(){return Promise.resolve(PAY);}});}\n" % payj)
    tail = ("\nsetImmediate(function(){var h=EL['s1005'].innerHTML;var ok=h.indexOf('Make final')>0&&h.indexOf('System medicine order — dated')>0&&"
            "PAY.suppliers.every(function(b){return h.indexOf(b.vendor.replace(/&/g,'&amp;'))>=0;});console.log(ok?'RENDER_OK':'RENDER_BAD');});")
    f1 = os.path.join(TMP, "o.js")
    open(f1, "w", encoding="utf-8").write(stub + js_owner + tail)
    out = subprocess.run([NODE, f1], capture_output=True, text=True, timeout=60)
    ck("W45", "RENDER_OK" in out.stdout, "his section draws every dealer and Make final (node) %s" % out.stderr[:120])
    js_d = html.split("/* ---- S1005 (D1150, K-B2)", 1)[1].split("/* ---- S1005 end ---- */", 1)[0]
    dp = json.dumps(dict(P("darpan"), final=None, can_edit=True, opened=True))
    stub2 = ("function esc(s){return String(s==null?'':s).replace(/&/g,'&amp;').replace(/</g,'&lt;');}const oesc=s=>esc(s).replace(/'/g,'&#39;');"
             "function oqty(q,u){return q+' '+(u==='strip'?'पत्ता':'नग');}function sec(h){return '<div class=\"sec\">'+h+'</div>';}"
             "var OWNER_RO=false,OJ={me:'staff'},OU='';function oaddOpen(){}function oaddClose(){}async function oaddPick(){}function post(){}function renderOrder(){}"
             "function loadOrder(){}function toast(){}\n")
    f2 = os.path.join(TMP, "d.js")
    open(f2, "w", encoding="utf-8").write(stub2 + "/* ---- S1005 (D1150, K-B2)" + js_d +
                                          "\nvar S=%s;var h=s1005Html(S);console.log(h.indexOf('सिस्टम सूची पक्की करो')>0&&S.suppliers.every(function(b){return h.indexOf(esc(b.display))>=0;})?'RENDER_OK':'RENDER_BAD');" % dp)
    out2 = subprocess.run([NODE, f2], capture_output=True, text=True, timeout=60)
    ck("W46", "RENDER_OK" in out2.stdout, "Darpan's section draws every dealer and पक्की (node) %s" % out2.stderr[:160])
    full = html.split("<script>", 1)[1].rsplit("</script>", 1)[0]
    f3 = os.path.join(TMP, "full.js")
    open(f3, "w", encoding="utf-8").write(full)
    ck("W47", subprocess.run([NODE, "--check", f3], capture_output=True, text=True).returncode == 0, "Darpan's whole page script parses (node)")
    if PT_TPL:
        js_p = "/* S1005 (D1150, K-B2): the System medicine order box" + PT_TPL.split("/* S1005 (D1150, K-B2): the System medicine order box", 1)[1].split("/* S487:", 1)[0]
        stub3 = ("function mk(h){return {hidden:h,textContent:'',classList:{s:{},toggle:function(k,v){this.s[k]=!!v},add:function(){for(var i=0;i<arguments.length;i++)this.s[arguments[i]]=1},remove:function(){for(var i=0;i<arguments.length;i++)delete this.s[arguments[i]]}}};}"
                 "var strip=mk(false);var boxes=[mk(false),mk(false),mk(false),mk(false)];var sb=mk(true);sb.parentNode=strip;boxes.push(sb);"
                 "strip.querySelectorAll=function(){return boxes;};var EL={chipSysBox:sb,chipSys:mk(false),chipSysL:mk(false)};"
                 "var document={getElementById:function(i){return EL[i]||null;}};var window={};"
                 "function fetch(){return Promise.resolve({ok:true,json:function(){return Promise.resolve({ok:true,show:true,n:27,final:false,due:true});}});}\n")
        f4 = os.path.join(TMP, "p.js")
        open(f4, "w", encoding="utf-8").write(stub3 + js_p + "\nsetImmediate(function(){console.log(!sb.hidden&&EL.chipSys.textContent===27&&sb.classList.s.due&&strip.classList.s.c5&&EL.chipSysL.textContent.indexOf('not final')>0?'RENDER_OK':'RENDER_BAD');});")
        out4 = subprocess.run([NODE, f4], capture_output=True, text=True, timeout=60)
        ck("W49", "RENDER_OK" in out4.stdout, "the portal box shows 27 · not final · five columns (node) %s" % out4.stderr[:120])
else:
    print("NOTE node absent -- W45-W47 (the drawn page) not run here; the static checks W40-W44 decide")
shutil.rmtree(TMP, ignore_errors=True)
n_ok = sum(1 for _n, ok in RES if ok)
print("N/A on this day: %s" % (" ".join(NA) or "none"))
print("S1005 walk %d/%d%s" % (n_ok, len(RES), "" if n_ok == len(RES) else " FAILED: " + " ".join(n for n, ok in RES if not ok)))
sys.exit(0 if n_ok == len(RES) else 1)
