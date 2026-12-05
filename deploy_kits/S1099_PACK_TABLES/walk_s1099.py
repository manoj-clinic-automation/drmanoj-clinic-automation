"""walk_s1099 -- kit S1099_PACK_TABLES. A COPY of the database, November 2026's real pack rows built by packs.py's own functions;
the mail goes to a stub folder (nothing is sent; a made-up address); the ticks through the real route in a test request; the page's
new table drawn by node from the same rows. Prints pass / fail and counts only.
Usage: walk_s1099.py <finance code dir> <db> <side> <scratch dir>"""
import email
import glob
import json
import os
import re
import sqlite3
import subprocess
import sys

code, dbsrc, side, tmpd = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3], os.path.abspath(sys.argv[4])
stub = os.path.join(tmpd, "mail1099_%s" % side)
os.makedirs(stub, exist_ok=True)
for f in glob.glob(os.path.join(stub, "*")):
    os.remove(f)
os.environ.update(PACKS_MAIL_STUB=stub, TZ="Asia/Kolkata")
sys.path.insert(0, code)
os.chdir(code)
work = os.path.join(tmpd, "walk1099_%s.db" % side)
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


def dflt(k):
    return k.startswith(("stmt:", "card:")) or k == "cards"


try:
    from flask import Flask
    import packs as P
    P.ensure(con)
    con.execute("DELETE FROM pack_tick WHERE month=? AND (item LIKE 'send:%' OR item LIKE 'send8:%' OR item LIKE 'nosend:%')", (M,))
    con.execute("DELETE FROM pack_send WHERE month=?", (M,))
    con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('packs.accountant_to', 'walk@example.invalid')")
    con.commit()
    P._owner = lambda: ({"user": "walk"}, None)
    app = Flask("walk1099")

    def pick(**b):
        P._db = lambda: con                # pack_rows mounts the app, whose init() resets packs._db to the live getter
        with app.test_request_context(json=dict(b, month=M)):
            r = P.api_sendpick() if hasattr(P, "api_sendpick") else None
        if r is None:
            return {}
        r = r[0] if isinstance(r, tuple) else r
        return r.get_json()

    def mine(rows):
        return [r for r in rows if not r.get("tick") and r.get("status") != "tick" and not str(r.get("key")).startswith("bundle:")]

    rows, att = P.pack_rows(con, M)
    ready = [r for r in mine(rows) if r.get("status") == "ready" and r.get("files")]
    ok("W01 the month has ready items with files (%d)" % len(ready), len(ready) >= 1)
    want = set()
    for r in mine(rows):
        if dflt(r["key"]):
            want.update(r.get("files") or [])
    ok("W02 a fresh month: bank + card statements ticked, every other item not; only their files go",
       all((r.get("optin") or {}).get("on") is dflt(r["key"]) for r in mine(rows)) and {a[0] for a in att} == want)
    j = pick(all=True, on=False)
    rows, att = P.pack_rows(con, M)
    body, code_ = P.send_pack(con, {"user": "walk"}, M)
    ok("W03 'clear all ticks' unticks the statements too; Send then refuses and sends nothing (%s)" % body.get("error"),
       j.get("ok") and not att and not any((r.get("optin") or {}).get("on") for r in rows) and code_ == 409 and body.get("error") == "nothing_ticked" and not os.listdir(stub))
    first = ready[0]
    j = pick(keys=[first["key"]], on=True)
    rows, att = P.pack_rows(con, M)
    ok("W04 one tick: exactly that item's files go", j.get("ok") and {a[0] for a in att} == set(first["files"]))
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
    ok("W05 the mail carries that item only, and names only it (%s)" % code_, code_ == 200 and att_names == set(first["files"])
       and first["title"] in text and not any(r["title"] in text for r in ready[1:]))
    con.execute("DELETE FROM pack_tick WHERE month=? AND (item LIKE 'send:%' OR item LIKE 'nosend:%')", (M,))
    con.commit()
    sk = [r["key"] for r in mine(rows) if r["key"].startswith("stmt:")]
    j = pick(keys=[sk[0]], on=False)
    rows, att = P.pack_rows(con, M)
    by = {r["key"]: r for r in rows}
    ok("W06 an untick of one statement holds for the month; the others stay ticked",
       j.get("ok") and by[sk[0]]["optin"]["on"] is False and all(by[k]["optin"]["on"] for k in sk[1:])
       and con.execute("SELECT COUNT(*) FROM pack_tick WHERE month=? AND item=?", (M, "nosend:" + sk[0])).fetchone()[0] == 1)
    j = pick(keys=[sk[0]], on=True)
    rows, att = P.pack_rows(con, M)
    ok("W07 ticked again, it goes again", j.get("ok") and {r["key"]: r for r in rows}[sk[0]]["optin"]["on"] is True)
    j = pick(keys=["bundle:lab_purchase"], on=True)
    t8 = con.execute("SELECT COUNT(*) FROM pack_tick WHERE month=? AND item='send8:lab_purchase'", (M,)).fetchone()[0]
    ok("W08 a bundle's tick is S875's own (send8)", j.get("ok") and t8 == 1)
    j = pick(all=True, on=True)
    rows, att = P.pack_rows(con, M)
    ok("W09 'tick every ready item' ticks each ready one (%s)" % j.get("n"), j.get("ok") and all((r.get("optin") or {}).get("on")
       for r in mine(rows) if r.get("status") == "ready"))
    ok("W10 a key of another shape is refused", pick(keys=["bad key; drop"], on=True).get("ok") is False
       and pick(keys="income", on=True).get("ok") is False)
    ok("W11 the physical hand-over lines carry no send box", all(not r.get("optin") for r in rows if r.get("tick")))
    ok("W12 S1097's 'Not needed' still the set_aside in use", "_s1097_set_aside" in P.set_aside.__code__.co_names)
    h = open(os.path.join(code, "packs.html"), encoding="utf-8").read()
    ok("W13 the page: the table, the colours, the section open, the old one-row-per-item table gone",
       "$(\"rows\").innerHTML=s1099Rows(j);" in h and "tr.r-miss>td" in h and 'id="d_pack" open>' in h
       and "<th>Why / detail</th><th>Preview</th>" not in h and "sendPickAll(true)" in h)
    js = "\n".join(re.findall(r"<script>(.*?)</script>", h, re.S))
    if js and subprocess.run(["sh", "-c", "command -v node"], capture_output=True).returncode == 0:
        p = os.path.join(tmpd, "packs1099_%s.js" % side)
        open(p, "w").write(js)
        ok("W14 the page's script parses", subprocess.run(["node", "--check", p], capture_output=True).returncode == 0)
        fn = re.search(r"\nfunction s1099Rows\(j\)\{.*?\n  return h\}", js, re.S)
        if fn:
            data = dict(rows=json.loads(json.dumps(rows, default=str)), month=M, attachments=[{"bytes": len(a[1])} for a in att], limit_mb=20)
            q = os.path.join(tmpd, "draw1099_%s.js" % side)
            open(q, "w").write(
                "function esc(s){return (s==null?'':String(s)).replace(/[&<>\"]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;'}[c]})}\n"
                "function dlink(h,t){return '<a href=\"'+esc(h)+'\">'+t+'</a>'}\n" + fn.group(0) +
                "\nvar j=" + json.dumps(data) + ";\nprocess.stdout.write(s1099Rows(j));\n")
            pr = subprocess.run(["node", q], capture_output=True, text=True)
            out = pr.stdout
            outer = re.sub(r"<details>.*?</details>", "", out, flags=re.S)
            trs = re.findall(r'<tr class="([^"]*)"><td class="mut">([^<]*)</td>', outer.split('<table class="t99">', 1)[-1].split("</table><div", 1)[0])
            top = [t for t in trs]
            ks = [c for c, _n in top]
            ok("W15 the table draws: pending lines first, the 12 bank statements one line with 'Show the 12', no error",
               pr.returncode == 0 and "Bank statements" in out and "Show the 12" in out and ks == sorted(ks, key=lambda c: ["r-miss", "r-wait", ""].index(c))
               and out.count("onchange=\"sendPick([") >= 3)
        else:
            ok("W15 the table function found in the page", False)
except Exception as ex:                                    # noqa: BLE001
    import traceback
    traceback.print_exc()
    ok("the walk ran to its end (%s)" % type(ex).__name__, False)
print("RESULT %s %d/%d" % (side, sum(res), len(res)))
