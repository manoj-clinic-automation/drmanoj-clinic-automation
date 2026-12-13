#!/usr/bin/env python3
"""walk_s1289.py -- kit S1289_PACKS_WA_LINES (the parent, S693, 13-Dec-2026). usage: walk_s1289.py <dir> <door.py>
<dir> holds packs.py and packs.html as they would be after the kit. The walk copies them into its own scratch beside a copy of
Sanjeevni's S1261 door (<door.py>) and a stub reports_watch, and runs the REAL packs module on a made-up finance.db (the tables the
send and the door touch, made by the module itself) with a made-up login gate and PACKS_MAIL_STUB (no mail leaves): the page and its
card, the number door, Send -> the accountants' WhatsApp (refused by the door before the data step, queued after it, held at night
and sent by the next hourly run), the bank asks on the 1st (once a month), the make-up to the 5th. No clinic data, no network.
The control: the same walk on today's files must go RED. Prints PASS/FAIL lines and 'RESULT S1289 k/N'."""
import datetime as dt
import json
import os
import shutil
import sqlite3
import sys
import tempfile

RES = []
N_A1 = "".join(("90", "000", "00", "001"))           # made-up numbers, built at run time (the repository's F-185 gate)
N_A2 = "".join(("91", "111", "11", "112"))
N_Y = "".join(("92", "222", "22", "223"))
N_I = "".join(("93", "333", "33", "334"))


def check(name, cond, why=""):
    RES.append(bool(cond))
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, ("-- " + str(why)[:240]) if not cond else ""))


def main(d, door_src):
    scr = tempfile.mkdtemp(prefix="s1289walk_")
    try:
        for n in ("packs.py", "packs.html"):
            shutil.copy(os.path.join(d, n), os.path.join(scr, n))
        shutil.copy(door_src, os.path.join(scr, "reception_phone_queue.py"))
        with open(os.path.join(scr, "reports_watch.py"), "w") as fh:
            fh.write("def _conf_url():\n    return ''\n")
        db = os.path.join(scr, "f.db")
        con = sqlite3.connect(db)
        con.executescript("""
CREATE TABLE setting (key TEXT PRIMARY KEY, value TEXT NOT NULL, note TEXT);
CREATE TABLE supplier_msg ( id INTEGER PRIMARY KEY, month TEXT NOT NULL, vendor_norm TEXT NOT NULL, vendor TEXT NOT NULL, kind TEXT NOT NULL DEFAULT 'neft', ref INTEGER, channel TEXT NOT NULL DEFAULT 'whatsapp', to_number TEXT, body TEXT NOT NULL, status TEXT NOT NULL CHECK (status IN ('queued','sent','failed','skipped')), queued_at TEXT NOT NULL, sent_at TEXT, sent_by TEXT, attempts INTEGER NOT NULL DEFAULT 0, last_error TEXT);
CREATE TABLE purchase_audit (id INTEGER PRIMARY KEY, at TEXT, who TEXT, action TEXT, ref TEXT, detail TEXT);
""")
        con.execute("INSERT INTO setting (key, value) VALUES ('gst.hemant_wa', ?)", (N_A1,))
        con.execute("INSERT INTO setting (key, value) VALUES ('packs.accountant_to', 'a@example.invalid, b@example.invalid')")
        con.execute("INSERT INTO setting (key, value) VALUES ('supplier_msg.local_kinds', 'renewal,tax')")
        con.commit()
        con.close()
        os.environ.update({"FINANCE_DB": db, "PACKS_MAIL_STUB": os.path.join(scr, "mail"), "PACKS_TODAY": "2026-12-13",
                           "PACKS_WA_NOW": "2026-12-13T21:30:00", "PACKS_ENV": os.path.join(scr, "none.env"),
                           "STMT_INBOX": os.path.join(scr, "inbox"), "PACKS_DIR": os.path.join(scr, "packs"),
                           "ASSETS_UPLOADS": os.path.join(scr, "uploads")})
        sys.path.insert(0, scr)
        from flask import Flask, g, jsonify                            # noqa: PLC0415
        import packs as P                                              # noqa: PLC0415
        check("W00 the packs module loaded from the scratch copy and carries S1289", os.path.dirname(os.path.abspath(P.__file__)) == scr
              and hasattr(P, "s1289_run") and hasattr(P, "s1289_after_send"), P.__file__)
        if not hasattr(P, "s1289_run"):
            for i in range(1, 19):
                check("W%02d (not run: no S1289)" % i, False)
            return
        app = Flask("walk")
        CUR = {"user": "manoj"}

        def dbg():
            if "db" not in g:
                g.db = sqlite3.connect(db, timeout=30)
                g.db.row_factory = sqlite3.Row
            return g.db

        @app.teardown_appcontext
        def _c(_e):
            c = g.pop("db", None)
            if c:
                c.close()

        def require(*roles, unit="packs"):
            ok = ("checker" in roles and CUR["user"] in ("manoj",)) or ("maker" in roles and CUR["user"] == "shavez")
            if not ok:
                return None, (jsonify(ok=False, error="not_permitted"), 403)
            return dict(CUR, roles=["checker"]), None

        P.init(app, dbg, require, unit="packs")
        app.testing = True
        c = app.test_client()
        r = c.get("/finance/packs")
        h = r.get_data(as_text=True)
        check("W01 the packs page answers with the WhatsApp card after the GST card, s1289Load beside s1103Load, the GST card unchanged",
              r.status_code == 200 and 'id="d_wa"' in h and h.index('id="d_gst"') < h.index('id="d_wa"') < h.index('id="d_lanes"')
              and "s1103Load(); s1289Load();" in h and h.count("function s1289Load") == 1 and "Hemant Maurya and you are reminded" in h, r.status_code)
        CUR["user"] = "shavez"
        a1 = c.get("/finance/packs/api/wa").status_code
        a2 = c.post("/finance/packs/api/wa/number", json={"code": "yes", "number": N_Y}).status_code
        CUR["user"] = "manoj"
        check("W02 the doors are the owner's: a staff login gets 403 on both", (a1, a2) == (403, 403), (a1, a2))
        j = c.get("/finance/packs/api/wa").get_json()
        cs = {x["code"]: x for x in j["contacts"]}
        check("W03 the card: accountant 1 from Hemant's GST number (last 4), accountant 2 / Vikrant / Shadab not set; no full number anywhere",
              j["ok"] and cs["acct1"]["set"] and cs["acct1"]["source"] == "gst" and cs["acct1"]["ends"] == N_A1[-4:] and not cs["acct2"]["set"]
              and not cs["yes"]["set"] and not cs["icici"]["set"] and cs["yes"]["name"] == "Vikrant (Yes Bank)" and N_A1 not in json.dumps(j), cs)
        s1 = c.post("/finance/packs/api/wa/number", json={"code": "acct2", "name": "Shyam (accountant)", "number": N_A2[:5] + " " + N_A2[5:]}).get_json()
        s2 = c.post("/finance/packs/api/wa/number", json={"code": "yes", "name": "Vikrant", "number": N_Y}).get_json()
        s3 = c.post("/finance/packs/api/wa/number", json={"code": "icici", "number": N_I}).get_json()
        s4 = c.post("/finance/packs/api/wa/number", json={"code": "yes", "name": "Vikrant (Yes Bank)"}).get_json()      # a name alone keeps the number
        bad = c.post("/finance/packs/api/wa/number", json={"code": "yes", "number": "12345"}).status_code
        bad2 = c.post("/finance/packs/api/wa/number", json={"code": "ca", "number": N_Y}).status_code
        con = sqlite3.connect(db)
        tv = dict(con.execute("SELECT key, value FROM setting WHERE key IN ('tax.acct2_wa','tax.acct2_name','packs.wa_yes','packs.wa_yes_name','packs.wa_icici')").fetchall())
        con.close()
        check("W04 the numbers: accountant 2 kept where the income tax page keeps it (tax.acct2_*), Vikrant and Shadab as packs.wa_*; a name alone keeps the number; a short number and an unknown code refused; answers carry the last 4 only",
              s1.get("ends") == N_A2[-4:] and s2.get("ends") == N_Y[-4:] and s3.get("ends") == N_I[-4:] and s4.get("ends") == N_Y[-4:]
              and bad == 400 and bad2 == 400 and tv.get("tax.acct2_wa") == "91" + N_A2 and tv.get("tax.acct2_name") == "Shyam (accountant)"
              and tv.get("packs.wa_yes") == "91" + N_Y and tv.get("packs.wa_yes_name") == "Vikrant (Yes Bank)" and N_Y not in json.dumps([s1, s2, s3, s4]),
              (s1, s2, s3, s4, bad, bad2, tv))
        # Send: the real api_send -> send_pack (S1099 > S1098 > S408) needs a ticked item; nothing is on this made-up shelf, so the
        # mail refuses as it does today -- and no WhatsApp goes for a send that did not happen
        r = c.post("/finance/packs/api/send", json={"month": "2026-11"})
        jb = r.get_json()
        con = sqlite3.connect(db)
        n_wa = con.execute("SELECT COUNT(*) FROM sqlite_master WHERE name='pack_wa'").fetchone()[0] and con.execute("SELECT COUNT(*) FROM pack_wa").fetchone()[0]
        con.close()
        check("W05 a Send that sends nothing (nothing ready) is refused as today, and no WhatsApp is made for it",
              r.status_code == 409 and not jb.get("ok") and "whatsapp" not in jb and not n_wa, (r.status_code, jb, n_wa))
        # the wrapper on a send that went: the inner send stubbed to succeed (the mail half is S408's, unchanged and not walked here)
        P._s1289_send_pack = lambda con_, u_, m_: (dict(ok=True, parts=1, attachments=3, bytes=100, resend=False, message_ids=["x"]), 200)
        r = c.post("/finance/packs/api/send", json={"month": "2026-11"})
        jb = r.get_json()
        con = sqlite3.connect(db)
        rows = [tuple(x) for x in con.execute("SELECT who, what, status, substr(note,1,22) FROM pack_wa ORDER BY id")]
        q = con.execute("SELECT COUNT(*) FROM supplier_msg").fetchone()[0]
        con.close()
        check("W06 a Send that went, at 21:30 before the data step: one row per accountant; the door refuses the kind ('pack' not allowed yet) -> refused, nothing queued; the answer carries the two statuses",
              r.status_code == 200 and jb.get("ok") and [w["who"] for w in jb.get("whatsapp", [])] == ["acct1", "acct2"]
              and [x[:3] for x in rows] == [("acct1", "pack_sent", "refused"), ("acct2", "pack_sent", "refused")] and q == 0, (jb, rows, q))
        con = sqlite3.connect(db)
        con.execute("UPDATE setting SET value='renewal,tax,pack' WHERE key='supplier_msg.local_kinds'")
        con.execute("INSERT INTO setting (key, value) VALUES ('supplier_msg.local_callers', 'renewals_one,income_tax,packs')")
        con.commit()
        con.close()
        r = c.post("/finance/packs/api/send", json={"month": "2026-11"})
        jb = r.get_json()
        con = sqlite3.connect(db)
        rows = [tuple(x) for x in con.execute("SELECT id, who, status, note FROM pack_wa ORDER BY id")][2:]
        q = con.execute("SELECT COUNT(*) FROM supplier_msg").fetchone()[0]
        con.close()
        check("W07 the same Send after the data step at 21:30: the door says 'hours' -> both rows WAITING, nothing queued yet",
              [x[2] for x in rows] == ["waiting", "waiting"] and q == 0 and "next hourly run" in rows[0][3], (rows, q))
        os.environ["PACKS_WA_NOW"] = "2026-12-14T09:05:00"
        out = P.s1289_run(today=dt.date(2026, 12, 14))
        con = sqlite3.connect(db)
        con.row_factory = sqlite3.Row
        ms = [dict(x) for x in con.execute("SELECT kind, vendor, to_number, status, body FROM supplier_msg ORDER BY id")]
        st = [x[0] for x in con.execute("SELECT status FROM pack_wa ORDER BY id")]
        con.close()
        check("W08 the 09:05 run next morning: the two waiting rows go to the reception phone (kind pack, 91 + each number, 'November 2026 ... emailed ... check your mail'); no bank ask on the 14th",
              out["error"] is None and out["asked"] == [] and [x[1] for x in out["retried"]] == ["queued", "queued"] and len(ms) == 2
              and [m["to_number"] for m in ms] == ["91" + N_A1, "91" + N_A2] and all(m["kind"] == "pack" and m["status"] == "queued" for m in ms)
              and "accounts pack for November 2026" in ms[0]["body"] and "check your mail" in ms[0]["body"] and st[-2:] == ["queued", "queued"], (out, ms, st))
        out2 = P.s1289_run(today=dt.date(2026, 12, 14))
        con = sqlite3.connect(db)
        q2 = con.execute("SELECT COUNT(*) FROM supplier_msg").fetchone()[0]
        con.close()
        check("W09 the next hour: nothing new (sent rows are not retried; the refused ones of 21:30 stay refused)", out2["retried"] == [] and q2 == 2, (out2, q2))
        os.environ["PACKS_WA_NOW"] = "2027-01-01T09:05:00"
        out3 = P.s1289_run(today=dt.date(2027, 1, 1))
        con = sqlite3.connect(db)
        con.row_factory = sqlite3.Row
        ms = [dict(x) for x in con.execute("SELECT vendor, to_number, body FROM supplier_msg WHERE id>2 ORDER BY id")]
        con.close()
        check("W10 the 1st of January at 09:05: Vikrant and Shadab each asked for the December 2026 statements of the bank's accounts, by name",
              [a for a in out3["asked"]] == [("yes", "queued"), ("icici", "queued")] and len(ms) == 2 and ms[0]["vendor"] == "Vikrant (Yes Bank)"
              and ms[0]["to_number"] == "91" + N_Y and "December 2026 statements of all my Yes Bank accounts" in ms[0]["body"]
              and ms[1]["to_number"] == "91" + N_I and "all my ICICI Bank accounts" in ms[1]["body"], (out3, ms))
        os.environ["PACKS_WA_NOW"] = "2027-01-01T10:05:00"
        out4 = P.s1289_run(today=dt.date(2027, 1, 1))
        os.environ["PACKS_WA_NOW"] = "2027-01-03T09:05:00"
        out5 = P.s1289_run(today=dt.date(2027, 1, 3))
        con = sqlite3.connect(db)
        q4 = con.execute("SELECT COUNT(*) FROM supplier_msg").fetchone()[0]
        con.close()
        check("W11 the next hour and the 3rd: not asked again for December", out4["asked"] == [] and out5["asked"] == [] and q4 == 4, (out4, out5, q4))
        os.environ["PACKS_WA_NOW"] = "2027-02-04T11:05:00"
        out6 = P.s1289_run(today=dt.date(2027, 2, 4))
        os.environ["PACKS_WA_NOW"] = "2027-03-06T09:05:00"
        out7 = P.s1289_run(today=dt.date(2027, 3, 6))
        check("W12 a box that was down on the 1st makes the ask up on the 4th; on the 6th it is too late and nothing is asked",
              out6["asked"] == [("yes", "queued"), ("icici", "queued")] and out7["asked"] == [], (out6, out7))
        c.post("/finance/packs/api/wa/number", json={"code": "icici", "clear": True})
        os.environ["PACKS_WA_NOW"] = "2027-04-01T09:05:00"
        out8 = P.s1289_run(today=dt.date(2027, 4, 1))
        check("W13 a cleared number: Shadab's ask is recorded 'skipped -- number not set', nothing goes to him; Vikrant's goes",
              out8["asked"] == [("yes", "queued"), ("icici", "skipped")], out8)
        j = c.get("/finance/packs/api/wa").get_json()
        check("W14 the card's last messages: newest first, each with its month, what, status and note; no full number",
              j["ok"] and j["rows"][0]["what"] == "bank_ask" and j["rows"][0]["status"] in ("queued", "skipped") and len(j["rows"]) <= 12
              and all(n not in json.dumps(j) for n in (N_A1, N_A2, N_Y, N_I)), j["rows"][:3])
        # the run never raises: a broken database answers an error line
        ro = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
        out9 = P.s1289_run(con=ro, today=dt.date(2027, 5, 1))
        ro.close()
        check("W15 the run on a database it cannot write still answers: the error named, nothing raised", out9.get("error") == "OperationalError", out9)
        # review 2: a door that raises -> 'error', never retried (it may have queued)
        class Boom:
            @staticmethod
            def queue(**_k):
                raise RuntimeError("x")
        os.environ["PACKS_WA_NOW"] = "2027-05-01T09:05:00"
        con = sqlite3.connect(db)
        o1 = P.s1289_run(con=con, today=dt.date(2027, 5, 1), door=Boom())
        o2 = P.s1289_run(con=con, today=dt.date(2027, 5, 1), door=Boom())
        os.environ["PACKS_WA_NOW"] = "2027-05-02T09:05:00"
        o3 = P.s1289_run(con=con, today=dt.date(2027, 5, 2), door=Boom())
        con.close()
        check("W16 a door that raises: Vikrant's ask is 'error' (named on the card, never retried, not asked again that month); Shadab (no number) is 'skipped' and tried once a day only",
              o1["asked"] == [("yes", "error"), ("icici", "skipped")] and o1["retried"] == [] and o2["asked"] == [] and o2["retried"] == []
              and o3["asked"] == [("icici", "skipped")] and o3["retried"] == [], (o1, o2, o3))
        # review 1: the accountants' rows go on their OWN connection; a database held by another writer costs 5 s and no message, never the send
        os.environ["PACKS_WA_NOW"] = "2027-05-02T11:00:00"
        hold = sqlite3.connect(db, isolation_level=None)
        import time as _t                                              # noqa: PLC0415

        def sent_then_held(con_, u_, m_):                              # the mail went; then another writer takes the database
            hold.execute("BEGIN IMMEDIATE")
            return dict(ok=True, parts=1, attachments=3, bytes=100, resend=False, message_ids=["x"]), 200
        P._s1289_send_pack = sent_then_held
        t0 = _t.time()
        r = c.post("/finance/packs/api/send", json={"month": "2027-04"})
        took = _t.time() - t0
        hold.execute("ROLLBACK")
        hold.close()
        jb = r.get_json()
        check("W17 a database held by another writer at Send: the send's answer still ok (200), the WhatsApp step says it could not record, in about 5 s",
              r.status_code == 200 and jb.get("ok") and jb.get("whatsapp") == [dict(who="error", status="OperationalError")] and took < 12, (jb, round(took, 1)))
        # review 3: clearing accountant 1's typed number -> Hemant's GST number again, and the answer says so
        c.post("/finance/packs/api/wa/number", json={"code": "acct1", "number": N_A2})
        jc = c.post("/finance/packs/api/wa/number", json={"code": "acct1", "clear": True}).get_json()
        check("W18 accountant 1's number cleared: the answer says it now uses Hemant's GST number (source gst, its last 4)",
              jc.get("ok") and jc.get("source") == "gst" and jc.get("ends") == N_A1[-4:], jc)
    finally:
        shutil.rmtree(scr, ignore_errors=True)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
    print("RESULT S1289 %d/%d" % (sum(RES), len(RES)))
