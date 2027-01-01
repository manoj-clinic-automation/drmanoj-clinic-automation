#!/usr/bin/env python3
"""walk_s1791.py <finance folder> <a COPY of finance.db> -- S1791 on made-up scans. RESULT n/n; without the kit it is red."""
import datetime as dt, json, os, shutil, sqlite3, sys, tempfile
R = os.path.abspath(sys.argv[1]); T = tempfile.mkdtemp(); D, A = T + "/f.db", T + "/assets.db"; shutil.copy(sys.argv[2], D); os.environ["ASSETS_DB"] = A
sys.path.insert(0, R); os.chdir(R); sys.dont_write_bytecode = True
bad = tot = 0
def ck(w, ok, x=""):
    global bad, tot
    tot += 1; bad += not ok; print("%s  %s%s" % ("ok  " if ok else "FAIL", w, "" if ok else " -- %s" % (x,)))
try:
    import purchase_app as pa; pa._assets_db = A
    import scan_register as S, staff_jobs as J, wrong_paper as W, purchase_statement as PS
    con = sqlite3.connect(D); con.row_factory = sqlite3.Row; PS.ensure(con); con.commit()
    con.execute("DROP TABLE IF EXISTS wrong_paper"); con.execute("DELETE FROM purchase_scan_link WHERE asset_bill_id>=800001"); con.commit()
    ac = sqlite3.connect(A); ac.execute("CREATE TABLE bills (id INTEGER PRIMARY KEY, stamp_no,vendor,bill_no,bill_date,total_amount,submitted_by,scanned_by,submitted_at,created_at,ocr_status,dup_of,bill_month,lane,status,kind,doc_kind,page_of,rescan_of)")
    ac.execute("CREATE TABLE claude_reading (bill_id INTEGER PRIMARY KEY, at, ok, doc_kind, data)"); ac.execute("CREATE TABLE settings (key, value)")
    d0 = dt.date.today(); Y = (d0 - dt.timedelta(days=1)).isoformat(); con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('wrong_paper.since', ?)", (Y,)); con.commit()
    BILL = dict(doc_kind="bill", total_amount=500, items=[dict(name="X", qty=1, amount=500)]); OTHER = dict(doc_kind="other", total_amount=None, items=[])
    def scan(i, data, by="Darpan", **k):
        r = dict(id=i, stamp_no="B-%d" % i, vendor="SHIVAAZ FORMULATIONS", bill_no="", submitted_by=by, submitted_at=Y + " 19:13", created_at=Y + " 13:43:00", ocr_status="read", lane="pharmacy", status="captured", kind="Pharmacy"); r.update(k)
        ac.execute("INSERT OR REPLACE INTO bills (%s) VALUES (%s)" % (",".join(r), ",".join("?" * len(r))), list(r.values()))
        ac.execute("INSERT OR REPLACE INTO claude_reading VALUES (?,?,?,?,?)", (i, Y, 1 if data else 0, "", json.dumps(data or {}))); ac.commit()
    look = lambda: W.find(con, True)
    keys = lambda who: sorted(j["key"] for j in J.jobs(con, who) if j["key"].startswith("wrong"))
    scan(800001, OTHER); scan(800002, BILL); scan(800003, OTHER, by="Reception (Alisha)"); scan(800004, None); scan(800005, OTHER); scan(800006, OTHER, kind="Summary")
    bid = con.execute("SELECT id FROM purchase_bill ORDER BY id DESC LIMIT 1").fetchone()[0]; lc = dict(con.execute("SELECT * FROM purchase_scan_link LIMIT 1").fetchone()); lc.update(asset_bill_id=800005, bill_id=bid)
    con.execute("DELETE FROM purchase_scan_link WHERE bill_id=?", (bid,)); con.execute("INSERT INTO purchase_scan_link (%s) VALUES (%s)" % (",".join(lc), ",".join("?" * len(lc))), list(lc.values())); con.commit()
    before = set(S.asset_scans(con)); look(); after = set(S.asset_scans(con))
    ck("the two papers that are no bill leave the purchase lists; a bill, an unread scan and one paired in Marg stay", before - after == {800001, 800003} and {800002, 800004, 800005} <= after, before - after)
    import scan_ask
    ck("and Amir's list", {800001, 800003} <= scan_ask.aside_ids(con) and 800002 not in scan_ask.aside_ids(con), scan_ask.aside_ids(con))
    ck("reception and Shavez have both in the red line, Darpan his own, Amir and the owner none", keys("shivani") == keys("shavez") == ["wrong:800001", "wrong:800003"] and keys("darpan") == ["wrong:800001"] and keys("amir") == keys("manoj") == [], (keys("shivani"), keys("darpan")))
    b = J.bar(dict(ok=True, bar=False, open=0, small="", big=""), [j for j in J.jobs(con, "shivani") if j["key"].startswith("wrong")])
    ck("the line names it once, with the count", b["small"] == "Galat scan 2" and b["open"] == 2, b)
    p = W.page(con, "darpan", "/x"); ck("the page: the picture and three ways to close it", "bills/800001/thumb" in p and "rescan_of=800001" in p and p.count("<button") == 2 and "800003" not in p)
    m = Y[:7]; ck("the owner sees it from the next morning, not on the day", "2 wrong papers" in W.owner_html(con, m, d0) and W.owner_html(con, m, dt.date.fromisoformat(Y)) == "", W.owner_html(con, m, d0)[:200])
    ck("it is on his purchase check", 'id="s1791"' in S.check_body(con, m, "/finance/purchase", [m]))
    ck("Darpan cannot answer one he did not scan", W.answer(con, "darpan", "darpan", 800003, "mistake")[2] == 404)
    ck("by mistake, no bill: off both lines, and it stays aside", W.answer(con, "darpan", "darpan", 800001, "mistake")[0] and keys("shivani") == ["wrong:800003"] and keys("darpan") == [] and 800001 not in S.asset_scans(con))
    a = con.execute("SELECT withdrawn_by FROM scan_rescan_ask WHERE asset_bill_id=800001").fetchone(); ck("the server's own question closes with it and is not raised later", a and a[0] == "darpan", a and tuple(a))
    ck("it is a bill: back in the lists, never asked again", W.answer(con, "Alisha (Reception)", "reception", 800003, "is_bill")[0] and 800003 in S.asset_scans(con) and (look() or keys("shivani") == []))
    h = W.owner_html(con, m, d0); ck("his page keeps who said what", "Scanned by mistake, no bill · darpan" in h and "It is a bill · Alisha" in h and "not scanned</b>" not in h, h)
    scan(800010, OTHER); scan(800011, OTHER); scan(800012, OTHER); scan(800013, OTHER); look()
    scan(800010, OTHER, status="rejected"); scan(800020, BILL, rescan_of=800010); scan(800011, BILL); ac.execute("DELETE FROM bills WHERE id=800012"); ac.commit(); look()
    g = {r["scan"]: (r["answer"], r["real_stamp"]) for r in W._all(con)}
    ck("the real bill scanned from the page closes it, by its number", g[800010] == ("scanned", "B-800020") and "Real bill scanned as B-800020" in W.owner_html(con, m, d0), g)
    ck("a later reading that finds a bill, or a deleted scan, closes it too", g[800011][0] == "reread" and g[800012][0] == "deleted" and g[800013][0] is None and 800011 in S.asset_scans(con), g)
    con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('wrong_paper.on','0')"); con.commit(); ck("the switch off: every list as before", 800013 in S.asset_scans(con) and keys("shivani") == [])
except Exception as e:
    import traceback; traceback.print_exc(); ck("the walk ran to its end: %r" % (e,), False)
print("RESULT %d/%d" % (tot - bad, tot)); sys.stdout.flush(); os._exit(1 if bad else 0)
