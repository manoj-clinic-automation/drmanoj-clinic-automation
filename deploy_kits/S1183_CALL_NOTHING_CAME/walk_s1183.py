#!/usr/bin/env python3
# walk_s1183.py NEWDIR OLDDIR COPYDB [--control] -- kit S1183_CALL_NOTHING_CAME. Each probe in its own python on its own copy of the data,
# at a clock set after every order's due time (NOW = the newest order's day + 3, 19:00 IST; the book's newest run 10 minutes before it):
# order_track.late_orders / late_count / owner_line, reception's call page (Hinglish and English) and home count, the Maal aaya list, Shavez's
# order-list link, the purchase flow's Late -- from NEWDIR (the kit laid over) beside OLDDIR (the live files). ORACLE: the purchase flow's
# own Late group and the duty reception.order_arrival's ids (order_flow_due.calc) -- the call page lists exactly those. Last line
# "S1183 walk N/M" or "CONTROL: R/M went red as they must". Prints no phone number.
import json, os, re, sqlite3, subprocess, sys, tempfile, shutil, datetime as dt
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1183_")
PROBE = r'''
import json, os, sys, sqlite3, re, datetime as dt
sys.path.insert(0, os.getcwd())
a = sys.argv[1:]
NOW = dt.datetime.fromisoformat(os.environ["W_NOW"])
c = sqlite3.connect(os.environ["FINANCE_DB"], timeout=60)
c.execute("UPDATE setting SET value=? WHERE key='book.pages'", (os.environ["W_PAGES"],))
c.execute("UPDATE order_book_run SET at=? WHERE id=(SELECT MAX(id) FROM order_book_run)", ((NOW - dt.timedelta(minutes=10)).isoformat(),))
c.commit()
import flask
import order_sheet as OS
OS.now = lambda: NOW
import order_track as OT, porders_s454 as P4, order_flow as OF, order_flow_due as FD
P4.OS.now = lambda: NOW
if "boom" in a and hasattr(OT, "_s1183_on"):
    def _b(*x, **k): raise RuntimeError("forced")
    OT._s1183_on = _b
APP = flask.Flask("w1183"); APP.register_blueprint(P4.bp)
def page(en):
    login = "manoj" if en else "reception"
    P4._auth_page = lambda: ({"name": login, "login": login, "_en": en}, c, "owner" if en else "sender", login, None)
    with APP.test_request_context("/finance/porders/s454/late"):
        h = P4.late_page()
    h = h[0] if isinstance(h, tuple) else h
    return h if isinstance(h, str) else h.get_data(as_text=True)
out = {}
c.row_factory = None
out["late"] = sorted(s["id"] for s in OT.late_orders(c, NOW))
out["part"] = sorted(s["id"] for s in OT._late_orders_before_s1183(c, NOW) if s.get("arrived")) if hasattr(OT, "_late_orders_before_s1183") else []
out["late_count"] = OT.late_count(c, NOW)
out["owner"] = (OT.owner_line(c, NOW) or {}).get("text")
out["late_n"] = P4._s619_late_n(c)
out["awaited"] = sorted(s["id"] for s in OT.awaited(c, NOW))
for en in (False, True):
    h = page(en)
    out["page_" + ("en" if en else "hi")] = h
    out["cards_" + ("en" if en else "hi")] = sorted(int(x) for x in re.findall(r'data-order="(\d+)" data-late="1"', h))
c.row_factory = sqlite3.Row
out["flow_late"] = sorted(int(r["id"]) for r in OF.groups(c, NOW, with_bills=False)["late"])
out["duty"] = sorted(int(x) for x in (FD.calc(c, NOW)["reception.order_arrival"].get("ids") or []))
c.row_factory = None
out["track_link"] = P4._s619_track_card(c, True)
print("JSON" + json.dumps(out))
'''
def run(d, db, now, pages, *args):
    e = dict(os.environ, FINANCE_DB=db, PYTHONHASHSEED="0", TZ="Asia/Kolkata", PYTHONDONTWRITEBYTECODE="1", W_NOW=now, W_PAGES=pages)
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", PROBE] + list(args), cwd=d, env=e, capture_output=True, text=True, timeout=900)
    for ln in p.stdout.splitlines():
        if ln.startswith("JSON"):
            return json.loads(ln[4:])
    return {"ERR": (p.stderr or p.stdout)[-500:]}
def copy(tag):
    p = os.path.join(TMP, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); t = sqlite3.connect(p); s.backup(t); t.close(); s.close()
    return p
R = []
def check(n, ok, what):
    R.append(bool(ok)); print(("ok   " if ok else "FAIL ") + n + " " + str(what)[:400])
try:
    c0 = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    base = str(c0.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone()[0] or "")
    last = str(c0.execute("SELECT MAX(created_at) FROM purchase_order WHERE status IN ('sent','received')").fetchone()[0])[:10]
    c0.close()
    NOW = (dt.date.fromisoformat(last) + dt.timedelta(days=3)).isoformat() + "T19:00:00"
    words = [w.strip() for w in base.split(",") if w.strip()]
    on = ",".join(words if "call" in words else words + ["call"])
    off = ",".join(w for w in words if w != "call")
    newd = OLD if CONTROL else NEW
    A = run(OLD, copy("a"), NOW, on); B = run(newd, copy("b"), NOW, on)
    Ao = run(OLD, copy("ao"), NOW, off); Bo = run(newd, copy("bo"), NOW, off)
    F = run(newd, copy("f"), NOW, on, "boom")
    for X in (A, B, Ao, Bo, F):
        if "ERR" in X:
            print("     probe:", X["ERR"][-400:])
    exp = B.get("duty")
    check("C1", B.get("late") == exp == B.get("flow_late") and exp is not None,
          "at %s: late orders %d -> %d = the flow's Late = the duty's ids (%s)" % (NOW[:16], len(A.get("late") or []), len(B.get("late") or []), " ".join("o%d" % i for i in exp or [])))
    gone = sorted(set(A.get("late") or []) - set(B.get("late") or []))
    check("C2", gone and set(gone) == set(A.get("late") or []) - set(exp or []), "part orders off the call list: %s (something came; the rest is the system's)" % (" ".join("o%d" % i for i in gone) or "NONE"))
    check("C3", B.get("cards_hi") == exp and B.get("cards_en") == exp, "the call page's cards (Hinglish %d . English %d) = the duty's" % (len(B.get("cards_hi") or []), len(B.get("cards_en") or [])))
    check("C4", B.get("late_n") == len(exp or []) == B.get("late_count"), "her home count %s = late_count %s = %d" % (B.get("late_n"), B.get("late_count"), len(exp or [])))
    m = re.search(r"Orders: (\d+) late", B.get("owner") or "")
    check("C5", (int(m.group(1)) if m else 0) == len(exp or []), "his Needs-you line: %s" % (B.get("owner") or "none"))
    check("C6", A.get("awaited") == B.get("awaited") and A.get("track_link") == B.get("track_link") and A.get("flow_late") == B.get("flow_late"),
          "the Maal aaya list, Shavez's order-list link and the flow's Late unchanged")
    strip = lambda h: re.sub(r"\d\d:\d\d", "HH:MM", h or "")
    check("C7", Ao.get("late") == Bo.get("late") and strip(Ao.get("page_hi")) == strip(Bo.get("page_hi")) and strip(Ao.get("page_en")) == strip(Bo.get("page_en"))
          and Ao.get("owner") == Bo.get("owner") and Ao.get("late_n") == Bo.get("late_n"), "'call' off: the list, the page (both languages), her count and his line as the live file's")
    check("C8", F.get("late") == A.get("late") and strip(F.get("page_hi")) == strip(A.get("page_hi")), "a fault in the filter (forced): as the live file's")
    keep = [i for i in exp or []]
    check("C9", all(('data-order="%d"' % i) in (B.get("page_hi") or "") for i in keep) and "late_none" not in (B.get("page_hi") or ""),
          "each nothing-came order keeps its card (call button, the scan link)")
finally:
    shutil.rmtree(TMP, ignore_errors=True)
n = len(R); ok = sum(R)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (n - ok, n))
else:
    print("S1183 walk %d/%d" % (ok, n))
