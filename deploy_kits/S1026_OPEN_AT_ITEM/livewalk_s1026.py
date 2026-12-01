#!/usr/bin/env python3
"""livewalk_s1026.py -- S1026's LIVE-SHAPE walk: the real finance modules on a COPY of the database (device VM only, D656).
    python3 livewalk_s1026.py <dir: /root/finance's *.py with the kit's files in it> <finance.db copy> [--control]
Nothing real is written (the dir and the database are copied to a temp folder; no push is sent -- a made-up pusher records the link).
Prints counts only -- never a name, a phone number or a clinic ID. The last line: "RESULT <passed>/<all> GREEN|RED"."""
import os, re, shutil, sqlite3, sys, tempfile
A = sys.argv[1:]; SRC, DB0 = os.path.abspath(A[0]), os.path.abspath(A[1]); CONTROL = "--control" in A
os.environ["TZ"] = "Asia/Kolkata"
import time; time.tzset()                                   # noqa: E702
T = tempfile.mkdtemp(prefix="lw1026."); CODE = os.path.join(T, "finance")
shutil.copytree(SRC, CODE, ignore=shutil.ignore_patterns("*.db", "__pycache__", "*.bak*", "*.gz", "*.log"))
DB = os.path.join(T, "finance.db"); shutil.copy(DB0, DB)
os.environ["FINANCE_DB"] = DB; os.environ["XD_FIN_DIR"] = CODE; os.environ["XD_STATE"] = os.path.join(T, "xd_state.json")
sys.path.insert(0, CODE)
res = []
def ok(n, c, why=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + (("  [%s]" % why) if why != "" else ""))
def end():
    shutil.rmtree(T, ignore_errors=True); bad = res.count(False)
    print("RESULT %d/%d %s" % (len(res) - bad, len(res), "GREEN" if not bad else "RED")); sys.exit(1 if bad else 0)
try:
    import records as R                                     # attaches check_screens (records' own _s757.attach)
    import slip_log as SL
    import check_screens as CS
    from flask import Flask
    con = sqlite3.connect(DB, check_same_thread=False); con.row_factory = sqlite3.Row
    R.ensure(con); SL.ensure(con); SL.pend_ensure(con)
    R.drive_list = lambda fid: (None, "walk: no Drive")
    USER = {"u": {"user": "shavez", "roles": ["maker"]}}
    app = Flask("lw1026"); app.secret_key = "walk"
    R.init(app, lambda: con, lambda *a, **k: (USER["u"], None), None)
    SL.init(app, lambda: con, lambda *a, **k: (USER["u"], None), None)
    c = app.test_client()
    GO = '<script src="/finance/checks/go.js" defer></script>'
    WHO = {"shavez": ["maker"], "reception": ["maker"], "alisha": ["maker"], "manoj": ["checker"]}
    for who, roles in WHO.items():
        USER["u"] = {"user": who, "roles": roles}
        r = c.get("/finance/checks?go=first"); h = r.get_data(as_text=True)
        m = re.search(r"var B=(\{.*?\}), IT=B\.items", h, re.S)
        n_it = h.count('"key":') if m else -1
        ok("L01 %s: Check karein ?go=first -- 200, the go tag once, before </body>" % who,
           r.status_code == 200 and h.count(GO) == 1 and h.rfind(GO) < h.rfind("</body>"), "items %d" % n_it)
        ok("L02 %s: the page's own script still draws what go.js looks for (its class names in the live page)" % who,
           all(s in h for s in ("<button class=\"qi", "card xc", "class=\"lc\"", "data-f=\"old\"", "card kal", "class=\"ck\"")))
        r0 = c.get("/finance/checks"); ok("L03 %s: without go, Check karein exactly as before (no go tag)" % who, r0.status_code == 200 and GO not in r0.get_data(as_text=True))
        d = c.get("/finance/checks/api/bar").get_json() or {}
        ok("L04 %s: api/bar answers; staff: its button opens at the item; the owner: no bar" % who,
           (d.get("bar") is False and d.get("open") == 0) if who == "manoj" else d.get("go") == "/finance/checks?go=first",
           "bar %s open %s" % (d.get("bar"), d.get("open")))
    USER["u"] = {"user": "reception", "roles": ["maker"]}
    r = c.get("/finance/slips/pending?t=xray&go=first"); h = r.get_data(as_text=True)
    rows = h.count('<div class="lrow'); late = h.count('<div class="lrow miss')
    ok("L05 Report baaki X-ray ?go=first -- 200, the go tag once, the list open", r.status_code == 200 and h.count(GO) == 1 and '<details class="sec" open' in h,
       "rows %d late %d" % (rows, late))
    ok("L06 Report baaki without go: no go tag", GO not in c.get("/finance/slips/pending?t=xray").get_data(as_text=True))
    ok("L07 go.js is served", c.get("/finance/checks/go.js").status_code == 200)
    # the pushes on the real copy: the link each would carry (a made-up pusher, nothing sent)
    import xray_photo_nudge as XN
    got = []
    XN.send(XN.cards(*XN.counts(sqlite3.connect(DB), "2026-11-30", "2026-11-30 18:00:00")), pusher=lambda w, p: (got.append(p["url"]), (1, 0))[1])
    ok("L08 the 18:00 push: Report baaki's X-ray list at the item", got and set(got) == {"/finance/slips/pending?t=xray&go=first"})
    import xray_day_messages as XD
    seen = {}
    for mo in ("morning", "evening"):
        XD.run(mo, pusher=lambda w, p, mo=mo: (seen.setdefault((mo, w), p["url"]), (1, 0))[1])
    st = [u for (mo, w), u in seen.items() if w in XD.RECEPTION]; ow = [u for (mo, w), u in seen.items() if w in XD.OWNER]
    ok("L09 the day messages on the real copy: staff at the item, his as before",
       set(u for (mo, w), u in seen.items() if mo == "morning" and w in XD.RECEPTION) == {"/finance/checks?go=kal"} and
       set(u for (mo, w), u in seen.items() if mo == "evening" and w in XD.RECEPTION) <= {"/finance/slips/pending?t=xray&go=first"} and
       set(ow) <= {"/finance/records/xray-check"} and (st or ow), "staff %d owner %d" % (len(st), len(ow)))
    ok("L10 no digit in any link a push would carry", not any(re.search(r"\d", u) for u in got + list(seen.values())))
except Exception as e:                                       # noqa: BLE001
    import traceback; tb = traceback.extract_tb(sys.exc_info()[2])[-1]
    ok("L99 the walk ran to its end", False, "%s at %s:%s" % (type(e).__name__, os.path.basename(tb.filename), tb.lineno))
end()
