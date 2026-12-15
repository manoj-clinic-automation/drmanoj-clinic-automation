#!/usr/bin/env python3
"""walk_s1394.py <portal code dir> <dir with shavez_home.py> [<dir with portal_console.py>] -- S948/S951's made-up console.db + inbox.db and a
made-up calls.db (numbers 500000xxxx). 'RESULT S1394 n/12'. CONTROL (the files before) -> 4/12."""
import datetime as dt, hashlib, importlib.util, json, os, shutil, sqlite3, sys, tempfile
sys.dont_write_bytecode = True
K = os.path.dirname(os.path.abspath(__file__)); P, HM = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
WA = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 else ""
root = tempfile.mkdtemp(prefix="s1394w_"); CDB = os.path.join(root, "calls.db")
os.environ.update(CALLS_FRESH_DB=CDB, CALLS_FRESH_OFF=os.path.join(root, "S1394_OFF"), RING_PORTAL_DIR=P)
sys.argv = [sys.argv[0], "walk", P]; sys.path.insert(0, K)
RES = []
def ok(n, f):
    try:
        c = f(); c, why = c if isinstance(c, tuple) else (c, "")
    except Exception as ex:                              # noqa: BLE001
        c, why = False, repr(ex)
    RES.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else " -- " + str(why)[:260]))
import walk_s951 as Y
W = Y.W; W.CODE = P; ph, TD = W.ph, W.TODAY
con_p, inbox_p = Y.fixture(root)
H = ["client_ref_id", "ref_id", "session_id", "category", "status", "total_duration", "customer_result", "customer_talk_duration", "customer_ring_duration",
     "recording_filename", "ended_at_ist", "captured_at_ist", "source_event", "phone10"]
def calls_db():
    if os.path.exists(CDB): os.remove(CDB)
    c = sqlite3.connect(CDB); c.execute("CREATE TABLE call_log_raw (client_ref_id TEXT PRIMARY KEY, ref_id, session_id, category, status, total_duration, customer_result,"
        " customer_talk_duration, customer_ring_duration, recording_filename, ended_at_ist, captured_at_ist, source_event, phone10, events INTEGER, first_written_at TEXT, written_at TEXT)")
    c.commit(); c.close()
N = [0]
def add(n, cat, status, hm, ref="", rec="", dur=40):
    """A call as the webhook writes it: an outgoing call carries its number only in its reference."""
    N[0] += 1; end = "%sT%s:30+05:30" % (TD, hm); cid = ("%s_%d" % (ph(n), N[0])) if cat == "obd" else "IN-%d" % N[0]
    c = sqlite3.connect(CDB); c.execute("INSERT INTO call_log_raw VALUES (%s)" % ",".join("?" * 17), (cid, ref or "u%d" % N[0], "s%d" % N[0], cat, status, dur, "", 30 if status == "bridged" else 0, 8,
        rec, end, end, "call.summary", "" if cat == "obd" else "91" + ph(n), 1, end, end)); c.commit(); c.close()
c = sqlite3.connect(con_p); c.execute("INSERT OR REPLACE INTO meta VALUES ('built_at', ?)", (TD + "T11:25:00",))
c.execute("INSERT INTO calls (client_ref_id,ref_id,session_id,category,status,direction,answered,total_duration,ended_at_ist,phone10,join_key) VALUES ('IN-held','held1','hs1','incoming','missed','In',0,'9',?,?,NULL)", (TD + "T11:05:30+05:30", ph(2200)))
c.execute("INSERT INTO calls (client_ref_id,ref_id,session_id,category,status,direction,answered,total_duration,ended_at_ist,phone10,join_key) VALUES (?,'turn1','hs2','obd','missed','Out',0,'9',?,'',NULL)", (ph(2001) + "_t", TD + "T11:06:30+05:30"))
c.commit(); c.close()
calls_db(); app, cc = Y.setup(root, con_p, inbox_p, W.NOW); cl = app.test_client()
def lists(): return Y.lists(cl)[1]
def where(n, d=None): return sorted(k for k, v in (d or lists())["tabs"].items() for r in v if r["phone"] == ph(n) and k != "mine")
def md(p): return hashlib.md5(open(p, "rb").read()).hexdigest()
L0 = lists(); M0 = md(con_p)
ok("01 before anything new: the lists as the reading has them, a missed caller on Incoming missed", lambda: (where(2002, L0) == ["again"] and where(7, L0) == ["missed"] and where(2001, L0) == ["again"], (where(2002, L0), where(7, L0), where(2001, L0))))
add(7, "obd", "bridged", "11:28")
ok("02 HIS CASE: called back and spoken to after the reading -> off the list at once", lambda: (where(7) == [], where(7)))
add(2300, "incoming", "missed", "11:27")
ok("03 a call missed after the reading is on the list at once, as a new number", lambda: (where(2300) == ["missed"], where(2300)))
add(2300, "obd", "missed", "11:29")
ok("04 ... tried once without an answer -> Call again", lambda: (where(2300) == ["again"], where(2300)))
def held():
    add(2200, "incoming", "missed", "11:05", ref="held1"); r = [x for x in lists()["tabs"]["missed"] if x["phone"] == ph(2200)]
    return len(r) == 1 and len(r[0]["line"]["chain"]) == 1 and r[0]["line"]["n"] == 1, r
ok("05 a call the reading already holds is never counted twice", held)
def turned():
    add(2001, "obd", "bridged", "11:06", ref="turn1"); return where(2001) == [], where(2001)
ok("06 a call read as not answered, answered in the newer record -> the newer stands", turned)
def probe():
    a = lists()["counts"]; add(2400, "incoming", "probe", "11:28"); return lists()["counts"] == a and where(2400) == []
ok("07 a test ring (probe) is no call", probe)
def clock():
    s = importlib.util.spec_from_file_location("clk94", os.path.join(P, "callback_clock.py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    b, by, pats = m.read_console(con_p, TD, TD); op = {x["phone"] for x in m.open_callers(by, pats, set(), dt.datetime(2026, 11, 24, 0, 0))}
    return b is not None and ph(7) not in op and ph(11) in op and ph(2300) in op, sorted(x[-4:] for x in op)
ok("08 the callback clock (the 30 / 60 minute alarm) sees the call back too", clock)
def page():
    d1, d2 = lists(), lists(); add(2500, "incoming", "missed", "11:29"); d3 = lists()
    h = cl.get("/portal/console/staff", headers=W.H("shivani")).get_data(as_text=True)
    return d1["sig"] == d2["sig"] != d3["sig"] and d3["live"] is True and d3["built_h"] == "11:30" and ('SIG="%s"' % d3["sig"]) in h and "setInterval(look,30000)" in h and 'AV=""' in h, (d1.get("sig"), d3.get("sig"), d3.get("built_h"))
ok("09 the staff page says now, and knows when a line has come or gone", page)
def home():
    s = importlib.util.spec_from_file_location("sh94", os.path.join(HM, "shavez_home.py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); h = m.page_html("", "/portal", "/portal?tiles=1")
    return m.VERSION == "S1394" and "v==='S1394'" in h and "calls();},30000)" in h and h.rstrip().endswith("</html>"), m.VERSION
ok("10 his home looks at the calls every 30 seconds", home)
def soft():
    K_ = ("tabs", "counts"); out = []
    open(os.environ["CALLS_FRESH_OFF"], "w").close(); out.append(lists()); os.remove(os.environ["CALLS_FRESH_OFF"])
    keep = open(CDB, "rb").read(); open(CDB, "wb").write(b"not a database at all" * 60); out.append(lists()); os.remove(CDB); out.append(lists()); open(CDB, "wb").write(keep)
    st = lambda d: {k: [r["phone"] for r in v] for k, v in d["tabs"].items()}
    return all(st(x) == st(L0) and x.get("ok") for x in out), [x.get("counts") for x in out]
ok("11 switched off, the record damaged or not there: the reading alone, as before", soft)
def rules():
    if md(con_p) != M0: return False, "console.db was written"
    if not os.path.exists(os.path.join(P, "calls_fresh.py")): return False, "no calls_fresh"
    import calls_fresh as F
    if WA:
        sys.path.insert(0, WA); import portal_console as B
        for x in ("incoming", "OBD", "oneway", "zz", "", None):
            if F.direction(x) != B.derive_direction(x): return False, x
        for x in ("bridged", "Missed", "probe", "", None):
            if F.answered(x) != B.derive_answered(x): return False, x
        e = dict(ref_id="r", recording_filename="f", session_id="s", client_ref_id="IN-1", category="Incoming", ended_at_ist="t", phone10="91" + ph(1))
        if not set(B.fold_keys(e)) <= set(F.keys(e)): return False, "keys"
    return True
ok("12 console.db never written; direction / answered / the same-call keys as the builder's own", rules)
shutil.rmtree(root, ignore_errors=True)
print("RESULT S1394 %d/12" % sum(RES))
