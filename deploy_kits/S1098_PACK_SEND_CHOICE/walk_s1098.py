"""walk_s1098 -- kit S1098_PACK_SEND_CHOICE. A COPY of the database, November 2026's real pack rows built by packs.py's own
functions; the mail goes to a stub folder (nothing is sent; a made-up address); the ticks through the real route in a test request.
Prints pass / fail and counts only. Usage: walk_s1098.py <finance code dir> <db> <side> <scratch dir>"""
import email
import glob
import os
import re
import sqlite3
import subprocess
import sys

code, dbsrc, side, tmpd = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3], os.path.abspath(sys.argv[4])
stub = os.path.join(tmpd, "mail1098_%s" % side)
os.makedirs(stub, exist_ok=True)
for f in glob.glob(os.path.join(stub, "*")):
    os.remove(f)
os.environ.update(PACKS_MAIL_STUB=stub, TZ="Asia/Kolkata")
sys.path.insert(0, code)
os.chdir(code)
work = os.path.join(tmpd, "walk1098_%s.db" % side)
_s = sqlite3.connect("file:%s?mode=ro" % dbsrc, uri=True)
con = sqlite3.connect(work)
_s.backup(con)
_s.close()
con.row_factory = sqlite3.Row
res = []
M = "2026-11"


def ok(name, cond):
    res.append(bool(cond))
    print("%s  %s" % ("PASS" if cond else "FAIL", name))


try:
    from flask import Flask
    import packs as P
    P.ensure(con)
    con.execute("DELETE FROM pack_tick WHERE month=? AND (item LIKE 'send:%' OR item LIKE 'send8:%')", (M,))
    con.execute("DELETE FROM pack_send WHERE month=?", (M,))
    con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('packs.accountant_to', 'walk@example.invalid')")
    con.commit()
    P._db = lambda: con
    P._owner = lambda: ({"user": "walk"}, None)
    app = Flask("walk1098")

    def opt(**b):
        P._db = lambda: con                # pack_rows mounts the app, whose init() resets packs._db to the live getter
        with app.test_request_context(json=dict(b, month=M)):
            r = P.api_sendopt() if hasattr(P, "api_sendopt") else None
        if r is None:
            return {}
        r = r[0] if isinstance(r, tuple) else r
        return r.get_json()

    rows, att = P.pack_rows(con, M)
    by = {r["key"]: r for r in rows}
    ready = [r for r in rows if r.get("status") == "ready" and r.get("files") and not r.get("tick")]
    ok("W01 the month has ready items with files (%d)" % len(ready), len(ready) >= 1)
    ok("W02 nothing ticked: no attachment, every ready item carries an unticked send box",
       not att and all((r.get("optin") or {}).get("can") and not (r.get("optin") or {}).get("on") for r in ready))
    body, code_ = P.send_pack(con, {"user": "walk"}, M)
    ok("W03 Send with nothing ticked sends nothing and says so (%s)" % body.get("error"), code_ == 409 and body.get("error") == "nothing_ticked"
       and not os.listdir(stub))
    first = ready[0]
    j = opt(key=first["key"], on=True)
    rows, att = P.pack_rows(con, M)
    names = {a[0] for a in att}
    ok("W04 one tick: exactly that item's files go", j.get("ok") and names == set(first["files"]))
    body, code_ = P.send_pack(con, {"user": "walk"}, M)
    emls = sorted(glob.glob(os.path.join(stub, "*.eml")))
    att_names, text = set(), ""
    if emls:
        msg = email.message_from_bytes(open(emls[0], "rb").read())
        for part in msg.walk():
            fn = part.get_filename()
            if fn:
                att_names.add(fn)
            elif part.get_content_type() == "text/plain":
                text = part.get_payload(decode=True).decode("utf-8", "replace")
    others = [r["title"] for r in ready[1:]]
    ok("W05 the mail carries that item only, and names only it (%s)" % code_, code_ == 200 and att_names == set(first["files"])
       and first["title"] in text and not any(t in text for t in others))
    j = opt(all=True, on=True)
    rows, att = P.pack_rows(con, M)
    ok("W06 'tick every ready item' ticks each ready one (%s)" % j.get("n"), j.get("ok") and all((r.get("optin") or {}).get("on")
       for r in rows if r.get("status") == "ready" and r.get("files") and not r.get("tick")))
    j = opt(key="bundle:lab_purchase", on=True)
    t8 = con.execute("SELECT COUNT(*) FROM pack_tick WHERE month=? AND item='send8:lab_purchase'", (M,)).fetchone()[0]
    ok("W07 a bundle's tick is S875's own (send8)", j.get("ok") and t8 == 1)
    j = opt(all=True, on=False)
    left = con.execute("SELECT COUNT(*) FROM pack_tick WHERE month=? AND (item LIKE 'send:%' OR item LIKE 'send8:%')", (M,)).fetchone()[0]
    rows, att = P.pack_rows(con, M)
    ok("W08 'clear all ticks' clears every tick, bundles too", j.get("ok") and left == 0 and not att)
    j = opt(key="bad key; drop", on=True)
    ok("W09 a key of another shape is refused", j.get("ok") is False)
    ok("W10 the physical hand-over lines carry no send box", all(not r.get("optin") for r in rows if r.get("tick")))
    ok("W11 S1097's 'Not needed' is still the set_aside in use", "slot_id IS NULL" in P.set_aside.__code__.co_consts.__repr__()
       or "_s1097_set_aside" in P.set_aside.__code__.co_names)
    h = open(os.path.join(code, "packs.html"), encoding="utf-8").read()
    ok("W12 the page: a send box per item, tick-all and clear-all, the old keep-back button gone",
       "onchange=\"sendOpt(" in h and "sendAll(true)" in h and "sendAll(false)" in h and "Kept back — send with the pack" not in h)
    js = "\n".join(re.findall(r"<script>(.*?)</script>", h, re.S))
    if js and subprocess.run(["sh", "-c", "command -v node"], capture_output=True).returncode == 0:
        p = os.path.join(tmpd, "packs1098_%s.js" % side)
        open(p, "w").write(js)
        ok("W13 the page's script parses", subprocess.run(["node", "--check", p], capture_output=True).returncode == 0)
except Exception as ex:                                    # noqa: BLE001
    import traceback
    traceback.print_exc()
    ok("the walk ran to its end (%s)" % type(ex).__name__, False)
print("RESULT %s %d/%d" % (side, sum(res), len(res)))
