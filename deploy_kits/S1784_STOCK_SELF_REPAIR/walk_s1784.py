"""walk_s1784.py -- kit S1784_STOCK_SELF_REPAIR (the parent S831, 1-Jan-2027, F-2566).

    python walk_s1784.py CODE_DIR READINGS FINANCE_DB SCRATCH [CASES]

CODE_DIR: doctor_core.py, stock_ask.py and spine/ as on the server.  READINGS and FINANCE_DB are COPIES.  Nothing outside SCRATCH is written;
no message leaves (a made-up number, a made-up pusher).  The store is read as it stood at 12:00 on 31-Dec; the bad reports are made up from it.
  A  nothing wrong: the whole store is built, nothing aside; its digest is printed (old file = new file)
  B  a bill list with one bill missing arrives: it is set aside, the gate passes, the stock equals A's, the last FULL build does not move
  C  ten minutes later: still aside, the same 'since'; then a fitting list arrives: the whole store is built, nothing aside
  D  two bad reports at once (a bill list and an item list): both aside
  E  the gate fails for another reason (the count baseline): nothing aside, nothing swapped, 'failing since' set and kept
  F  the same bad list, but it was there at the last full build: not set aside -- it is not the new thing
  G  the doctor: a treated line on the card, Amir asked once a day between 08:00 and 21:00, off by the setting, no one asked for a sale report
  H  half an hour still = no ring; over an hour = one ring, once; going again = the lines close
  I  aside for more than a day = an open line that says what is needed
"""
import copy
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys

ASOF = "20261231-120000"
GOOD_BW = "20261231-091405"
ITEM = "20261231-091423"
FULL = "2026-12-31T11:59:00+05:30"
INFO = "S1784, information"
code, store0, findb, scr = [os.path.abspath(x) for x in sys.argv[1:5]]
CASES = sys.argv[5] if len(sys.argv) > 5 else "ABCDEFGHI"
os.makedirs(scr, exist_ok=True)
fails = 0


def verdict(c, ok, why):
    global fails
    print("%s %s  %s" % ("PASS" if ok else "FAIL", c, str(why)[:330]))
    fails += 0 if ok else 1


def jload(p):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def put(folder, r):
    with open(os.path.join(folder, r["md5"] + ".json"), "w", encoding="utf-8") as fh:
        json.dump(r, fh)


def store(name, extra=()):
    d = os.path.join(scr, name)
    shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(BASE, d)
    for r in extra:
        put(d, r)
    return d


def run(out, readings, db=None, state=None):
    od = os.path.join(scr, out)
    os.makedirs(od, exist_ok=True)
    if state is not None:
        with open(os.path.join(od, "spine_state.json"), "w") as fh:
            json.dump(state, fh)
    p = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.join(code, "spine", "spine_build.py"), "--readings", readings, "--out",
                        os.path.join(od, "spine.db"), "--finance-db", db or findb], cwd=os.path.join(code, "spine"),
                       env=dict(os.environ, PYTHONHASHSEED="0", TZ="Asia/Kolkata"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=900)
    return p.returncode, jload(os.path.join(od, "spine_state.json")), p.stdout.decode("utf-8", "replace")


def q(db, sql):
    c = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
    r = sorted(c.execute(sql).fetchall(), key=repr)
    c.close()
    return r


def content(out, info=True):
    db, h, res = os.path.join(scr, out, "spine.db"), hashlib.md5(), {}
    for (t,) in q(db, "SELECT name FROM sqlite_master WHERE type='table'"):
        if t in ("sp_meta", "sp_gate", "sp_export"):
            continue
        res[t] = q(db, "SELECT * FROM %s" % t)
        h.update(repr((t, res[t])).encode())
    return h.hexdigest(), res


def names(st):
    return [a.get("name") for a in st.get("aside") or []]


BASE = os.path.join(scr, "base")
shutil.rmtree(BASE, ignore_errors=True)
os.makedirs(BASE)
src = {}
for fn in os.listdir(store0):
    if fn.endswith(".json"):
        r = jload(os.path.join(store0, fn))
        if r and str(r.get("stamp") or "") < ASOF:
            if str(r.get("read_at") or "") >= "2026-12-31 11:59":
                r["read_at"] = "2026-12-31 11:00:00"            # the walk's own clock: everything of the store was there at the last full build
            put(BASE, r)
            if r.get("stamp") in (GOOD_BW, ITEM) and str(r.get("family")).startswith("PURCHASE_"):
                src[r["stamp"]] = r
if len(src) != 2:
    print("FAIL setup  the two 31-Dec reports are not in the store: %s" % sorted(src))
    print("FAILS 99")
    sys.exit(0)


def made(base, md, stamp, name, read_at="2026-12-31 12:05:00"):
    r = copy.deepcopy(base)
    r.update(md5=md * 32, stamp=stamp, name=name, read_at=read_at)
    return r


# the bill list without its first purchase bill whose lines the item list prints
bw = made(src[GOOD_BW], "a", "20261231-120400", "BAD_BILLWISE.XLS")
it = {(l["supplier"][:8], l["bill"]) for l in src[ITEM]["data"]["lines"]}
k = next(i for i, b in enumerate(bw["data"]["bills"]) if b["direction"] != "RETURN" and (b["supplier"][:8], b["bill"]) in it)
bw["data"]["bills"].pop(k)
iw = made(src[ITEM], "b", "20261231-120410", "BAD_ITEMWISE.XLS")
iw["data"]["lines"][0]["amount_p"] += 999900
iw["checks"] = [[c[0], False if c[0].startswith("closing total AMOUNT") else c[1], "1.00 vs 2.00" if c[0].startswith("closing total AMOUNT") else c[2]] for c in iw["checks"]]
good = made(src[GOOD_BW], "c", "20261231-121400", "GOOD_BILLWISE.XLS", "2026-12-31 12:15:00")
S0 = dict(passed=True, last_success_iso=FULL, last_failure_iso="", gate="13/13")

if set("ABCD") & set(CASES):
    rc, st, log = run("A", store("rA"), state=S0)
    okA = rc == 0 and st.get("passed") is True
    dA, tA = content("A") if okA else ("-", {})
    if "A" in CASES:
        print("DIGEST_A %s" % dA)
        verdict("A", okA and not st.get("aside"), "gate %s, aside %s" % (st.get("gate"), names(st)))
if set("BC") & set(CASES):
    rc, st, log = run("B", store("rB", [bw]), state=S0)
    okB = rc == 0 and st.get("passed") is True and names(st) == ["BAD_BILLWISE.XLS"]
    if "B" in CASES:
        verdict("B", okB and content("B")[0] == dA and st.get("full_success_iso") == FULL and st.get("last_success_iso") > FULL and "SET ASIDE 1" in st.get("status", "")
                and (st["aside"][0]["date_from"], st["aside"][0]["family"]) == ("2026-12-01", "PURCHASE_BILLWISE"),
                "gate %s, aside %s, full build %s" % (st.get("gate"), names(st), st.get("full_success_iso")))
if "C" in CASES:
    s1 = (st.get("aside") or [{}])[0].get("since")
    rc, st2, log = run("B", os.path.join(scr, "rB"))
    same = rc == 0 and names(st2) == ["BAD_BILLWISE.XLS"] and st2["aside"][0]["since"] == s1
    put(os.path.join(scr, "rB"), good)
    rc, st3, log = run("B", os.path.join(scr, "rB"))
    verdict("C", same and rc == 0 and st3.get("aside") == [] and st3.get("full_success_iso", "") > FULL and st3.get("passed") is True,
            "second run aside %s (same since: %s); after a fitting list: aside %s, full build moved: %s" % (names(st2), same, st3.get("aside"), st3.get("full_success_iso", "") > FULL))
if "D" in CASES:
    rc, st, log = run("D", store("rD", [bw, iw]), state=S0)
    verdict("D", rc == 0 and sorted(names(st)) == ["BAD_BILLWISE.XLS", "BAD_ITEMWISE.XLS"] and content("D")[0] == dA, "gate %s, aside %s" % (st.get("gate"), names(st)))
if "E" in CASES:
    bad = os.path.join(scr, "bad.db")
    shutil.copyfile(findb, bad)
    c = sqlite3.connect(bad)
    c.execute("DELETE FROM stock_count_item WHERE rowid=(SELECT MIN(rowid) FROM stock_count_item)")
    c.commit()
    c.close()
    shutil.rmtree(os.path.join(scr, "E"), ignore_errors=True)
    rc, st, log = run("E", store("rE"), db=bad, state=S0)
    f1 = st.get("failing_since")
    rc2, st2, log = run("E", os.path.join(scr, "rE"), db=bad)
    verdict("E", rc == rc2 == 3 and st.get("passed") is False and not st.get("aside") and f1 and st2.get("failing_since") == f1
            and not os.path.exists(os.path.join(scr, "E", "spine.db")) and st2.get("last_success_iso") == FULL, "gate %s, aside %s, failing since %s, kept %s" % (
                st.get("gate"), names(st), f1, st2.get("failing_since") == f1))
if "F" in CASES:
    old = dict(bw, read_at="2026-12-31 11:00:00")
    shutil.rmtree(os.path.join(scr, "F"), ignore_errors=True)
    rc, st, log = run("F", store("rF", [old]), state=S0)
    verdict("F", rc == 3 and not st.get("aside") and "failing_since" in st, "gate %s, aside %s" % (st.get("gate"), names(st)))

if set("GHI") & set(CASES):
    os.environ.update(DOCTOR_SPINE_STATE=os.path.join(scr, "state.json"), DOCTOR_SPINE_CMP=os.path.join(scr, "none.txt"), DOCTOR_DB=os.path.join(scr, "doc.db"),
                      DOCTOR_RING_OFF=os.path.join(scr, "none"), STOCK_ASK_OFF=os.path.join(scr, "nooff"))
    sys.path.insert(0, code)
    shutil.copyfile(findb, os.environ["DOCTOR_DB"])
    import doctor_core as D
    try:
        import stock_ask as K
    except ImportError:
        K = None
    con = sqlite3.connect(os.environ["DOCTOR_DB"])
    D.ensure(con)
    con.execute("DELETE FROM clinic_finding")
    con.execute("DELETE FROM supplier_msg WHERE vendor_norm='AMIRAGAIN'")
    con.execute("INSERT INTO setting (key, value, note) VALUES ('amir_visit.amir_to','0000000000','walk') ON CONFLICT(key) DO UPDATE SET value=excluded.value")
    con.execute("DELETE FROM setting WHERE key='stock_ask.on'")
    con.commit()
    T = lambda s: D.parse("2026-12-31 " + s)

    def state(**kw):
        s = dict(at="2026-12-31T10:20:00+05:30", gate="13/13", passed=True, failed=[], status="x", aside=[], last_success_iso="2026-12-31T10:20:00+05:30",
                 full_success_iso="2026-12-31T09:42:00+05:30", failing_since="", last_failure_iso="")
        s.update(kw)
        with open(os.environ["DOCTOR_SPINE_STATE"], "w") as fh:
            json.dump(s, fh)

    def look(hm):
        D.run_all(con, T(hm), only=("spine-compare",))
        return {r["key"]: r for r in D.rows(con, "\"check\"='spine-compare' AND state IN ('open','treated')")}
    asked = lambda: con.execute("SELECT month, kind, ref, status, body FROM supplier_msg WHERE vendor_norm='AMIRAGAIN' ORDER BY id").fetchall()
    A1 = dict(md5="a" * 32, name="BAD_BILLWISE.XLS", family="PURCHASE_BILLWISE", date_from="2026-12-01", date_to="2026-12-31", since="2026-12-31T09:52:00+05:30", why=["x"])
if "G" in CASES:
    why, ok = "no stock_ask.py", False
    if K:
        state(aside=[dict(A1, family="SALE_BILLWISE")])
        w0 = K.tick(con, T("10:05:00"))
        n0 = len(asked())
        state(aside=[A1])
        w1, w2, w3 = K.tick(con, T("07:50:00")), K.tick(con, T("10:07:00")), K.tick(con, T("10:22:00"))
        rows = asked()
        f = look("10:22:00").get("aside") or {}
        con.execute("INSERT INTO setting (key, value, note) VALUES ('stock_ask.on','off','walk')")
        con.execute("DELETE FROM supplier_msg WHERE vendor_norm='AMIRAGAIN'")
        w4 = K.tick(con, T("10:30:00"))
        con.execute("DELETE FROM setting WHERE key='stock_ask.on'")
        con.commit()
        ok = (n0 == 0 and "waits" in w1 and w2 == "stock_ask: Amir asked" and "asked today" in w3 and w4 == "stock_ask: off" and len(rows) == 1
              and rows[0][:4] == ("2026-12-31", "amir_visit", 1, "queued") and "FROM 01-12-2026 TO 31-12-2026" in rows[0][4] and "Bill-wise purchase" in rows[0][4]
              and f.get("state") == "treated" and f.get("severity") == "S2" and "Amir asked 12-31 10:07" in f.get("evidence", ""))
        why = "%s | %s | %s | %s | card: %s %s" % (w0, w1, w2, w3, f.get("state"), f.get("evidence"))
    verdict("G", ok, why)
if "H" in CASES:
    sent = []
    push = lambda a, b: sent.append((a, b)) or 1
    bad = dict(gate="11/13", passed=False, failed=["x"], last_success_iso="2026-12-31T09:42:00+05:30", last_failure_iso="2026-12-31T10:20:00+05:30", failing_since="2026-12-31T09:52:00+05:30")
    con.execute("DELETE FROM clinic_finding")
    state(**bad)
    a = look("10:22:00").get("gate") or {}
    D.ring(con, T("10:22:00"), pusher=push, ntfy=push)
    n1 = len(sent)
    b = look("10:52:00").get("gate") or {}
    D.ring(con, T("10:52:00"), pusher=push, ntfy=push)
    look("11:07:00")
    D.ring(con, T("11:07:00"), pusher=push, ntfy=push)
    n2, body = len(sent), (sent or [("", "")])[0][1]
    state()
    left = look("11:22:00")
    verdict("H", a.get("severity") == "S2" and n1 == 0 and b.get("severity") == "S1" and n2 == 1 and "stood still since 09:42" in body and not left,
            "at 30 min %s, rings %d; at 60 min %s, rings %d: %s; after: %s left" % (a.get("severity"), n1, b.get("severity"), n2, body[:70], len(left)))
if "I" in CASES:
    state(at="2026-12-31T10:20:00+05:30", aside=[dict(A1, since="2026-12-30T09:00:00+05:30")])
    f = look("10:22:00").get("aside") or {}
    verdict("I", f.get("state") == "open" and "Amir to export" in f.get("need", ""), "%s, need: %s" % (f.get("state"), f.get("need")))
for d in os.listdir(scr):
    if d != "state.json":
        p = os.path.join(scr, d)
        shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)
print("FAILS %d" % fails)
