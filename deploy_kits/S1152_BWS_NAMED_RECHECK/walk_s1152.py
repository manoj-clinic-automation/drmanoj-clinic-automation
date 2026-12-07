#!/usr/bin/env python3
# walk_s1152.py NEWDIR OLDDIR COPYDB [--control] -- kit S1152_BWS_NAMED_RECHECK. Each check on a fresh copy of COPYDB (a copy of the live
# database), each side in its own python: NEWDIR (the kit laid over) beside OLDDIR (the live files). --control: NEWDIR is the live folder;
# the kit's own checks must go red. W_ONLY=W1,W2 runs those only. Last line "S1152 walk N/M" or "CONTROL: R/M went red as they must".
import json, os, sqlite3, subprocess, sys, tempfile
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1152_")
ONLY = [x for x in os.environ.get("W_ONLY", "").split(",") if x]
PROBE = r'''
import json, os, sys, sqlite3
sys.path.insert(0, os.getcwd())
import purchase_statement as P
con = sqlite3.connect(os.environ["FINANCE_DB"]); con.row_factory = sqlite3.Row
want = sys.argv[1].split(",")
o = {}
K = ("print_open", "print_text", "mark_open", "mark_text", "status_open", "status_text", "darpan_open", "darpan_text", "amir_open", "amir_text", "month")
for lg in ("shivani", "alisha", "darpan", "amir", "manoj"):
    if lg in want:
        if "boom" in want and hasattr(P, "s1152_changed"):
            def _b(*a, **k): raise RuntimeError("forced")
            P.s1152_changed = _b
        r = P.s1041_line(con, lg); o[lg] = {k: r.get(k) for k in K}
if "page" in want:
    o["page"] = [P.STAFF_HTML.count("if(S.stage==='reception'&&S.back_by==='server'&&nAgain())ONLY=true;"), P.STAFF_HTML.count("S=j;M=j.month;draw();"),
                 "function nAgain()" in P.STAFF_HTML]
if "text" in want:
    rows = [dict(id=i, date="2026-11-%02d" % i, bill_no="B%d" % i, supplier="DEALER %d" % i, amount_p=100 * i) for i in range(1, 6)]
    o["text"] = [P.s1152_text("November", rows[:4], rows[4:]), P.s1152_text("November", [], []), P.s1152_text("November", rows[:1], [])]
if "self" in want:
    o["self"] = P.selftest()
print("JSON" + json.dumps(o, default=str, ensure_ascii=False))
'''
n = [0, 0]; red = []
def dbcopy(tag, sql=()):
    p = os.path.join(TMP, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); d = sqlite3.connect(p); s.backup(d); s.close()
    for q in sql:
        d.execute(q)
    d.commit(); d.close(); return p
def run(folder, db, want):
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", PROBE, want], cwd=folder, env=dict(os.environ, FINANCE_DB=db, PYTHONHASHSEED="0"),
                       capture_output=True, text=True, timeout=300)
    j = [x for x in r.stdout.splitlines() if x.startswith("JSON")]
    if not j:
        raise RuntimeError((r.stderr or r.stdout)[-300:])
    return json.loads(j[-1][4:])
def chk(name, fn):
    if ONLY and name.split()[0] not in ONLY:
        return
    n[1] += 1
    try:
        ok, why = fn()
    except Exception as e:                                    # noqa: BLE001
        ok, why = False, "error %r" % (e,)
    if ok: n[0] += 1
    else: red.append(name)
    print("%s %s%s" % ("ok  " if ok else "FAIL", name, "" if ok else "  -- " + str(why)[:300]))
LIVE = dbcopy("live")
NOT_BACK = ("UPDATE bws_month SET back_by=NULL, back_note=NULL, back_at=NULL, recheck_json=NULL WHERE month='2026-11'",)
BY_DARPAN = ("UPDATE bws_month SET back_by='darpan', back_note='do bill dobara dekhiye', recheck_json=NULL WHERE month='2026-11'",)
EMPTY = ("UPDATE bws_month SET recheck_json='[]' WHERE month='2026-11'",)

def w1():
    a = run(NEW, LIVE, "shivani,alisha")["shivani"]
    t = a["mark_text"] or ""
    return (a["print_open"] == 0 and a["print_text"] == "" and a["mark_open"] == 1 and "sirf yeh 1 bill" in t and "SAISUN PHARMA PVT. LTD IP009290" in t
            and "27-11" in t and "4,774" in t and "78" not in t, a)
chk("W1 the 07-Dec copy (Nov sent back by the server, 1 bill): reception's print line gone; the milan line names SAISUN IP009290 27-11 Rs 4,774, count 1", w1)
def w2():
    a, b = run(NEW, LIVE, "darpan,amir,manoj"), run(OLD, LIVE, "darpan,amir,manoj")
    return (a == b, (a, b))
chk("W2 Darpan's, Amir's and the owner's lines identical to the live file", w2)
def same(tag, sql):
    p = dbcopy(tag, sql)
    a, b = run(NEW, p, "shivani,darpan,amir"), run(OLD, p, "shivani,darpan,amir")
    return (a == b and b["shivani"]["print_open"] > 1, (a["shivani"], b["shivani"]))
chk("W3 a month not sent back (the first check): every line identical to the live file (print 78 . milan 78)", lambda: same("nb", NOT_BACK))
chk("W4 a month sent back by Darpan: every line identical to the live file", lambda: same("bd", BY_DARPAN))
def w5():
    a = run(NEW, dbcopy("em", EMPTY), "shivani")["shivani"]
    return (a["print_open"] == 0 and a["mark_open"] == 1 and "ab koi bill alag nahi" in (a["mark_text"] or ""), a)
chk("W5 sent back by the server but nothing differs any more: one line 'ab koi bill alag nahi -- sirf Milan poora dabaiye'", w5)
def w6():
    con = sqlite3.connect(DB); vr = json.loads(con.execute("SELECT rows_json FROM bws_version WHERE month='2026-11' AND ver=2").fetchone()[0])
    marked = {r[0] for r in con.execute("SELECT bill_id FROM bws_mark WHERE month='2026-11' AND bill_id IS NOT NULL")}
    con.close()
    pick = [r for r in vr if r["id"] not in marked and r["id"] != 710 and r["amount_p"] > 0][0]
    p = dbcopy("gone", ("DELETE FROM purchase_bill WHERE id=%d" % pick["id"],))
    a = run(NEW, p, "shivani")["shivani"]; t = a["mark_text"] or ""
    return (a["mark_open"] == 2 and "sirf yeh 2 bill" in t and "IP009290" in t and ("Marg se hata: " in t and str(pick["bill_no"]) in t) and a["print_open"] == 0, (pick["bill_no"], a))
chk("W6 a bill gone from Marg after reception finished: named 'Marg se hata: ...' beside the changed one, count 2", w6)
def w7():
    a = run(NEW, LIVE, "text")["text"]
    return ("sirf yeh 5 bill" in a[0] and a[0].count(" ; ") == 2 and "+2 aur" in a[0] and "ab koi bill alag nahi" in a[1] and "sirf yeh 1 bill" in a[2]
            and "Marg se hata" not in a[0], a)
chk("W7 the words: up to three bills named, then '+N aur'; none -> 'ab koi bill alag nahi'", w7)
def w8():
    a = run(NEW, LIVE, "page")["page"]
    return (a == [1, 0, True], a)
chk("W8 the statement page opens on the changed bills alone (its own 'sirf' view) when sent back by the server -- the load line replaced once", w8)
def w9():
    a, b = run(NEW, LIVE, "shivani,boom"), run(OLD, LIVE, "shivani")
    return (a["shivani"] == b["shivani"] and b["shivani"]["print_open"] > 1, a)
chk("W9 any fault in the new reading: reception's lines exactly as before (fail-soft)", w9)
def w10():
    return (run(NEW, LIVE, "self")["self"] is True, "selftest")
chk("W10 the module's own selftest passes with the block", w10)
def w11():
    r = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", "import purchase_statement as P, amir_day; print(P.KIT_S1152, callable(amir_day.__dict__.get('init')))"],
                       cwd=NEW, capture_output=True, text=True, timeout=120, env=dict(os.environ, FINANCE_DB=LIVE))
    return (r.stdout.strip().endswith("S1152_BWS_NAMED_RECHECK True"), (r.stdout + r.stderr)[-200:])
chk("W11 the modules load beside it (purchase_statement, amir_day -- Amir's door reads the same line)", w11)

if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (len(red), n[1]))
else:
    print("S1152 walk %d/%d" % (n[0], n[1]))
