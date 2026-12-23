#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# walk_s1565.py -- kit S1565_SYSORDER_PREVIEW (Sanjeevni S751, 23-Dec-2026). Usage: walk_s1565.py CODE_DIR CTL_DIR FINANCE_DB
#  On a COPY of the given database, with the files of CODE_DIR: the preview draws the system's newest day's list (ORDER_TODAY = that
#  day), the database it was given is unchanged byte for byte, the hold stays, the copy is gone, the route is the owner's only and mounted
#  once by owner_book.init. Prints 'ok  Wn ...' / 'RED Wn ...' and 'WALK green/total'. No phone number, no patient detail is printed.
import glob
import hashlib
import os
import re
import shutil
import sqlite3
import sys
import tempfile

CODE, CTL, SRC = sys.argv[1], sys.argv[2], sys.argv[3]
TMP = tempfile.mkdtemp(prefix="w1565_")
DB = os.path.join(TMP, "w.db")
shutil.copyfile(SRC, DB)
_c = sqlite3.connect(DB)
_d = (_c.execute("SELECT MAX(day) FROM order_proposal").fetchone() or [None])[0]
_c.close()
if _d:
    os.environ["ORDER_TODAY"] = str(_d)
os.environ["FINANCE_DB"] = DB
sys.path.insert(0, CODE)
RES = []


def check(name, fn):
    try:
        ok, words = fn()
    except Exception as e:                                        # noqa: BLE001
        ok, words = False, "raised %s: %s" % (e.__class__.__name__, str(e)[:160])
    RES.append(bool(ok))
    print("%s %s %s" % ("ok " if ok else "RED", name, words))


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


BEFORE = md5(DB)
LEFT0 = set(glob.glob(os.path.join(tempfile.gettempdir(), "s1565_*")))
H = {}


def w1():
    import sys_preview as SP                                      # noqa: PLC0415
    c = sqlite3.connect(DB)
    h = SP.page(c)
    c.close()
    H["h"] = h
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<style[\s\S]*?</style>", "", h)))
    m = re.search(r"(\d+) dealers · (\d+) medicines", t)
    n = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
    ok = ("Preview — the system's own order for today" in t and "nothing here has been sent" in t and n[0] > 0 and n[1] > 0
          and "switched off" not in t)
    return ok, "the preview of %s: %d dealers, %d medicines, the banner on top" % (_d, n[0], n[1])


def w2():
    c = sqlite3.connect(DB)
    on = c.execute("SELECT value FROM setting WHERE key='sysorder.on'").fetchone()
    c.close()
    return md5(DB) == BEFORE and on is not None and on[0] == "0", "the database given is unchanged byte for byte; sysorder.on stays %s" % (on and on[0])


def w3():
    left = set(glob.glob(os.path.join(tempfile.gettempdir(), "s1565_*"))) - LEFT0
    return not left, "the throw-away copy is gone (%d left)" % len(left)


def w4():
    import flask                                                  # noqa: PLC0415
    import owner_book as OB                                       # noqa: PLC0415
    app = flask.Flask("w1565")
    app.add_url_rule("/finance/porders/flow", "order_flow_s920.flow_page", lambda: ("<html><body>flow</body></html>", 200))
    who = {"kind": "owner"}

    def auth():
        c = sqlite3.connect(DB)
        return {"user": "manoj"}, c, who["kind"], None
    OB.init(app, auth)
    OB.init(app, auth)
    rules = [r.rule for r in app.url_map.iter_rules() if r.rule == "/finance/porders/system-preview"]
    cl = app.test_client()
    r1 = cl.get("/finance/porders/system-preview")
    who["kind"] = "sender"
    r2 = cl.get("/finance/porders/system-preview")
    body = r1.get_data(as_text=True)
    ok = len(rules) == 1 and r1.status_code == 200 and "Preview — the system" in body and r2.status_code == 403 and md5(DB) == BEFORE
    return ok, "mounted once by owner_book.init; the owner 200, reception 403; the database still unchanged"


def w5():
    h = H.get("h") or ""
    return bool(re.search(r"\d{10}", re.sub(r"<[^>]+>", " ", h))) is False and "Traceback" not in h, "no ten-digit number and no Traceback on the page"


for n, f in (("W1", w1), ("W2", w2), ("W3", w3), ("W4", w4), ("W5", w5)):
    check(n, f)
print("WALK %d/%d" % (sum(1 for x in RES if x), len(RES)))
shutil.rmtree(TMP, ignore_errors=True)
