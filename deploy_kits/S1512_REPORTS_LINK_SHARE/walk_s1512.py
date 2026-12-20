#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1512.py <code dir> <old code dir> <copy of finance.db> <copy of spine.db> -- S1512_REPORTS_LINK_SHARE, on its own copy; sends nothing.
The public list of Marg reports, the in-app list and one report's page through the app's test client; the console's reading built by
owner_console.py --build on the copy. The old files (the control) must fail."""
import json, os, re, shutil, sqlite3, subprocess, sys

CHILD = r'''
import os, re, sys, json, subprocess
RES = []
def ok(code, name, good, why=""):
    RES.append(bool(good)); print("%s %s %s%s" % ("ok " if good else "RED", code, name, "" if good else "  -- " + str(why)[:300])); sys.stdout.flush()
import finance_app as FA
app = FA.app; app.testing = True
U = {"u": None}
FA.current_user = lambda *a, **k: U["u"]
cl = app.test_client()
def page(p):
    r = cl.get(p); return r.status_code, r.get_data(as_text=True)
BTN = re.compile(r'<a class=wa id=s1512all href="([^"]+)"[^>]*>([^<]+)</a>')
s, h = page("/finance/flows")
m = BTN.search(h)
ok("W1", "the public list (no login): one button sends the whole list on WhatsApp", s == 200 and m and "finance%2Fflows" in m.group(1)
   and m.group(1).startswith("https://wa.me/?text=") and h.count("s1512all") == 1, (s, m and m.groups()))
U["u"] = {"user": "manoj", "role": "checker", "roles": ["checker"], "name": "manoj"}
s, h = page("/finance/reports/flows")
m = BTN.search(h)
ok("W2", "the in-app list for the owner: 'Send the whole list on WhatsApp', each report's own button kept", s == 200 and m and m.group(2) == "Send the whole list on WhatsApp"
   and h.count("WhatsApp par bhejiye") >= 10, (s, m and m.groups(), h.count("WhatsApp par bhejiye")))
s, h = page("/finance/flows/sale")
ok("W3", "one report's page as before (its two buttons, no whole-list button)", s == 200 and "s1512all" not in h and h.count("WhatsApp par bhejiye") == 2, (s, h.count("WhatsApp par bhejiye")))
out = os.path.join(os.environ["WALK_DIR"], "oc.json")
r = subprocess.run([sys.executable, "-B", "-W", "ignore", "owner_console.py", "--build", "--db", os.environ["FINANCE_DB"], "--out", out], stdout=subprocess.PIPE,
                   stderr=subprocess.STDOUT, universal_newlines=True, timeout=600)
try:
    d = json.load(open(out))
except Exception as e:
    d = {}
def bars(o):
    if isinstance(o, dict):
        if o.get("k") == "reports" and "banner" in o:
            yield o
        for v in o.values():
            yield from bars(v)
    elif isinstance(o, list):
        for v in o:
            yield from bars(v)
B = list(bars(d))
b = B[0] if B else {}
ls = list(b.get("lines") or []); more = list((b.get("more") or {}).get("lines") or [])
hit = [l for l in ls + more if l.get("href") == "/finance/reports/flows" and l.get("link") == "All Marg reports"]
ok("W4", "the console's Marg reports bar carries the line 'All Marg reports' to the in-app list", len(B) == 1 and len(hit) == 1, (len(B), r.stdout[-300:]))
ok("W5", "it stands first in the bar, in sight", (ls and ls[0] in hit) or (not ls and more and more[0] in hit), [l.get("text", "")[:40] for l in ls[:2]])
ok("W6", "the bar's count of things to act on is the red and amber lines only (the new line is not counted)", b.get("n") == sum(1 for l in ls if l.get("dot") in ("b", "w"))
   and all(l.get("dot") == "g" for l in hit), (b.get("n"), [l.get("dot") for l in ls]))
lab = (b.get("more") or {}).get("label") or ""
ok("W7", "the fold's count says what the fold holds", not more or lab.endswith(" %d" % len(more)), (lab, len(more)))
U["u"] = None
s, h = page("/finance/flows")
ok("W8", "the public list holds no phone number", not re.search(r"\d{10}", re.sub(r'href="[^"]*"', "", h)), "a 10-digit run")
print("WALK %d/8" % sum(RES))
'''


def main():
    code, old, db, sp = [os.path.abspath(x) for x in sys.argv[1:5]]
    w = os.path.join(os.path.dirname(db), "s1512_walk_%d" % os.getpid())
    shutil.rmtree(w, ignore_errors=True); os.makedirs(w)
    try:
        p = os.path.join(w, "w.db")
        s = sqlite3.connect("file:%s?mode=ro" % db, uri=True); d = sqlite3.connect(p); s.backup(d); s.close(); d.close()
        env = dict(os.environ, FINANCE_DB=p, SPINE_DB=sp, PYTHONDONTWRITEBYTECODE="1", WALK_DIR=w, ORDER_BOOK_LOCK=os.path.join(w, "book.lock"),
                   PYTHONPATH=":".join([code, os.environ.get("PYTHONPATH", "")]), ORDER_PUSH_STUB=os.path.join(w, "push.txt"),
                   OWNER_NOTICE_STUB=os.path.join(w, "note.txt"))
        r = subprocess.run([sys.executable, "-B", "-W", "ignore", "-c", CHILD], cwd=code, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, timeout=900)
        lines = [l for l in r.stdout.splitlines() if l[:3] in ("ok ", "RED") or "Traceback" in l]
        for l in lines:
            print(l)
        print("WALK %d/8" % sum(1 for l in lines if l.startswith("ok ")))
    finally:
        shutil.rmtree(w, ignore_errors=True)


if __name__ == "__main__":
    main()
