#!/usr/bin/env python3
"""walk_s1754.py -- S1754_DARPAN_ONE_ORDER on a COPY of finance.db. usage: walk_s1754.py --fin <finance with the new files> --db <copy> [--dump <folder>]
A made-up morning at 10:15 on the newest day that has the system's order; every tap goes through the tab's own two routes and the owner's door.
The control: the same walk on the live files goes red. No name, no number is printed. Last line RESULT n/n."""
import datetime as _d, json, os, sqlite3, sys, types
A = dict(zip(sys.argv[1::2], sys.argv[2::2])); FIN, DB = A["--fin"], A["--db"]; sys.dont_write_bytecode = True
c0 = sqlite3.connect(DB)
DAYS = [r[0] for r in c0.execute("SELECT day FROM order_proposal p WHERE kind IN ('fixed','interim') AND status IN ('open','merged','darpan_ok','sent') AND day<=? "
                                 "AND NOT EXISTS (SELECT 1 FROM order_sheet s WHERE substr(s.newest_date,1,10)=p.day) GROUP BY day HAVING COUNT(*)>=5 ORDER BY day DESC LIMIT 12", (A.get("--max", "9999"),))]
DAY = DAYS[0]
c0.close()
CLK = [_d.datetime.fromisoformat(DAY + "T10:15:00")]
class DT(_d.datetime):
    @classmethod
    def now(cls, tz=None):
        x = CLK[0]; CLK[0] = x + _d.timedelta(seconds=1); return cls(x.year, x.month, x.day, x.hour, x.minute, x.second, tzinfo=tz)
    @classmethod
    def today(cls): return cls.now()
class DD(_d.date):
    @classmethod
    def today(cls): x = CLK[0]; return cls(x.year, x.month, x.day)
_d.datetime, _d.date = DT, DD
os.environ["ORDER_TODAY"] = DAY
def go(day, hm="10:15"): os.environ["ORDER_TODAY"] = day; CLK[0] = _d.datetime.fromisoformat("%sT%s:00" % (day, hm))
sys.path.insert(0, FIN)
from flask import Flask
con = sqlite3.connect(DB, timeout=60); con.row_factory = sqlite3.Row
ok = n = 0
def T(name, f):
    global ok, n
    n += 1
    try: v, why = f(), ""
    except Exception as e:                                                                        # noqa: BLE001
        import traceback; tb = traceback.extract_tb(e.__traceback__)[-1]
        v, why = False, "  [%s: %s @%s:%s]" % (type(e).__name__, str(e)[:120], os.path.basename(tb.filename), tb.lineno)
    ok += bool(v); print(("ok    " if v else "FAIL  ") + name + why)
def q1(s, *a): r = con.execute(s, a).fetchone(); return r[0] if r else None
for k, v in (("sysorder.on", "1"), ("sysorder.push", "0"), ("sysorder.road_on", "1"), ("order.source", "marg_sheet"), ("order.freeze", ""), ("s1033.on", "1")):
    con.execute("INSERT INTO setting (key, value) VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (k, v))
def fresh(day):
    for t, col in (("order_sysfinal", "day"), ("order_day_road", "day"), ("order_d1053_final", "day"), ("order_s1033_closed", "day"), ("order_proposal_edit", "day")):
        con.execute("DELETE FROM %s WHERE %s>=?" % (t, col), (day,))
    con.execute("UPDATE order_proposal SET status='open' WHERE day=? AND kind IN ('fixed','interim') AND status IN ('merged','darpan_ok','sent')", (day,))
    con.commit()
def prepare(day):
    """the copy as it stood that morning: nothing of a later day in it"""
    has = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    con.execute("DELETE FROM order_proposal WHERE day>?", (day,))
    late = [r[0] for r in con.execute("SELECT id FROM order_sheet WHERE substr(taken_at,1,10)>=? OR substr(newest_date,1,10)>=?", (day, day))]
    for i in late: con.execute("DELETE FROM order_sheet_line WHERE first_sheet=?", (i,)); con.execute("DELETE FROM order_sheet WHERE id=?", (i,))
    con.execute("UPDATE purchase_order SET status='cancelled' WHERE substr(created_at,1,10)>=?", (day,))
    for x in ("order_one_skip", "order_one_line", "order_one_ask", "order_s1033_extra", "order_s1033_answer", "order_s1033_judge", "order_s1033_sheet", "order_look", "order_look_sheet"):   # a made-up sheet reuses ids
        if x in has: con.execute("DELETE FROM " + x)
    try:                                                       # a medicine hidden SINCE that day would be on its list and on no card: hindsight, off the list
        import order_s778 as S7
        hid = {S7.norm(x) if hasattr(S7, "norm") else str(x).upper() for x in S7.hidden(con)}
        for i, ls in con.execute("SELECT id, lines FROM order_proposal WHERE day=?", (day,)).fetchall():
            L = json.loads(ls or "[]"); M = [l for l in L if (S7.norm(l["item"]) if hasattr(S7, "norm") else str(l["item"]).upper()) not in hid]
            if len(M) != len(L): con.execute("UPDATE order_proposal SET lines=? WHERE id=?", (json.dumps(M, ensure_ascii=False), i))
    except Exception as e: print("      hidden: %r" % (e,))     # noqa: BLE001
    fresh(day); go(day)
prepare(DAY)
USER = ["darpan"]
app = Flask("walk")
RQ = lambda *r: (dict(user=USER[0], roles=["maker"] if USER[0] == "darpan" else ["checker"]), None)      # noqa: E731
import porders                                                    # as finance_app mounts it: reception's cards carry the added lines (S778)
try: porders.init(app, lambda: con, RQ)
except Exception as e: print("      porders.init: %r" % (e,))       # noqa: BLE001
import porders_s454
import darpan_kal as K
K.init(app, lambda: con, RQ)
C = app.test_client()
U = "/finance/darpan/kal/api/order/one"
def get(u="darpan"): USER[0] = u; r = C.get(U); return r.get_json() if r.is_json else dict(bad=r.status_code)
def tap(**b): USER[0] = "darpan"; r = C.post(U, json=b); j = r.get_json() or {}; j["_s"] = r.status_code; return j
import order_today as OT
def own(**b): r, s = OT.act(con, "owner", "manoj", b); return dict(r or {}, _s=s)
def view(): return OT.payload(con, "owner", "manoj")
def names(j): return {l["item"] for d in j["dealers"] for l in d["lines"]}
def dump(name, j):
    if A.get("--dump"): open(os.path.join(A["--dump"], name + ".json"), "w", encoding="utf-8").write(json.dumps(j, ensure_ascii=False))
for DAY in DAYS:                                                  # the newest morning that has questions and enough medicines to walk
    prepare(DAY); _j = get()
    if len(_j.get("asks") or []) >= 2 and _j.get("n", 0) >= 5: break
else: DAY = DAYS[0]; prepare(DAY)
S = {}
def odump(name):
    if A.get("--dump"):
        import order_owner as OW
        dump(name, OW.view(con, "manoj"))
def a1():
    j = S["a"] = get(); dump("sys", j); odump("o_sys"); print("      %s: %s · %d medicines · %d dealers · %d asked" % (DAY, j.get("state"), j.get("n", 0), j.get("nd", 0), len(j.get("asks") or [])))
    return j["state"] == "order" and j["road"] == "sys" and j["can"] and j["can_skip"] and j["n"] == sum(len(d["lines"]) for d in j["dealers"]) and j["n"] > 0
T("A1 a morning with no Marg sheet: his tab draws the system's order", a1)
T("A2 each question carries its real sales; no asked medicine stands on a dealer's list", lambda: S["a"]["asks"] and all(a["text"] and not a["answer"] for a in S["a"]["asks"]) and not {a["item"] for a in S["a"]["asks"]} & names(S["a"]) and S["a"]["left"] == len(S["a"]["asks"]))
T("A3 his OK waits for the answers", lambda: (lambda r: r["_s"] == 409 and r["error"] == "ask")(tap(do="ok")))
T("A4 the owner's list: the same questions, the same count", lambda: (lambda v: [a["item"] for a in v["asks"]] == [a["item"] for a in S["a"]["asks"]] and v["n_lines"] == S["a"]["n"])(view()))
def a5():
    a = S["a"]["asks"][0]; u = tap(do="ask", item=a["item"], act="qty", dir=1); y = tap(do="ask", item=a["item"], act="yes"); x = next(z for z in y["asks"] if z["item"] == a["item"])
    b = tap(do="ask", item=a["item"], act="undo"); z = tap(do="ask", item=a["item"], act="yes")
    S["yes"] = (a["item"], x["qty"]); return u["_s"] == 200 and x["answer"] == "yes" and x["qty"] > a["qty"] and y["n"] == S["a"]["n"] + 1 and b["n"] == S["a"]["n"] and z["n"] == y["n"]
T("A5 + then 'order it': in at his quantity; 'change' takes it back", a5)
def a6():
    for a in S["a"]["asks"][1:]: j = tap(do="ask", item=a["item"], act="no")
    S["no"] = [a["item"] for a in S["a"]["asks"][1:]]
    j = get(); return j["left"] == 0
T("A6 'not now' on the rest: nothing left to answer", a6)
def a7():
    j = get(); d = max(j["dealers"], key=lambda d: len(d["lines"])); l = d["lines"][0]; S["q"] = l["item"]
    p = tap(do="sys", act="qty", dir=1, item=l["item"], sn=l["sn"], kind=l["kind"]); g = next(x for y in p["dealers"] for x in y["lines"] if x["item"] == l["item"]); S["qv"] = g["qty"]
    r = d["lines"][1] if len(d["lines"]) > 1 else None
    if r: p = tap(do="sys", act="remove", item=r["item"], sn=r["sn"], kind=r["kind"]); S["rm"] = r["item"]
    return g["qty"] > l["qty"] and (not r or r["item"] not in names(p))
T("A7 − / + and the cross on a dealer's line", a7)
def a8():
    import darpan_book as DBK
    on = names(get()) | {a["item"] for a in S["a"]["asks"]}
    for (i,) in con.execute("SELECT item FROM stock_of_record ORDER BY item").fetchall():
        if i in on or i == S.get("rm"): continue
        r = tap(do="add", item=i)
        if r.get("error") == "need_dealer": r = tap(do="add", item=i, sn=DBK._chips(con)[0]["sn"])
        if r["_s"] == 200 and i in names(r): S["add"] = i; return next(x for d in r["dealers"] for x in d["lines"] if x["item"] == i)["tags"] == ["जोड़ी"]
    return False
T("A8 a medicine added: on its own dealer's card", a8)
def a9():
    before = get(); r = tap(do="ok"); S["okn"] = before["n"]; dump("done", get()); f = q1("SELECT n_lines FROM order_sysfinal WHERE day=?", DAY)
    sent = {}
    for (ls,) in con.execute("SELECT lines FROM order_proposal WHERE day=? AND status='darpan_ok'", (DAY,)).fetchall():
        for l in json.loads(ls):
            if not l.get("held"): sent[l["item"]] = l["qty"]
    S["sent"] = sent
    return r["_s"] == 200 and r["state"] == "done" and f == before["n"] == len(sent) and sent.get(S["yes"][0]) == S["yes"][1] and sent.get(S["q"]) == S["qv"] and S["add"] in sent and not set(S["no"]) & set(sent) and S.get("rm") not in sent
T("A9 one OK: reception gets exactly the list he saw -- the yes at his quantity, the added one; no 'not now', no removed one", a9)
import order_sheet as OS
T("A10 reception's cards carry the same medicines", lambda: {l["item"] for e in OS.entries(con) for l in e["lines"]} >= set(S["sent"]))
def a11():
    r = own(do="undo"); j = get(); S["back"] = j
    return r["_s"] == 200 and j["state"] == "order" and {a["item"]: a["answer"] for a in j["asks"]} == {**{S["yes"][0]: "yes"}, **{i: "no" for i in S["no"]}} and j["n"] == S["okn"]
T("A11 the owner takes the OK back: the list and the answers stand as they were", a11)
def b1():
    con.execute("DELETE FROM order_one_ask WHERE day=?", (DAY,)); con.commit(); j = get(); S["skn"] = names(j); S["asked"] = {a["item"] for a in j["asks"]}
    r = tap(do="skip"); g = get(); dump("skip", g); odump("o_skip"); import order_day_watch as W
    v = OT.payload(con, "owner", "manoj"); return r["_s"] == 200 and g["state"] == "skip" and v.get("skip", {}).get("n") == g["skip"]["n"] == len(S["skn"]) + len(S["asked"]) and W.state(con, DAY)["order_day"] is False
T("B1 'no order today': the day closes, the owner's page says so, nobody is reminded", b1)
T("B2 the cron pass sends nothing on such a day", lambda: "no list" in OT.tick(con) or "off" in OT.tick(con))
T("B3 opened again by him, and closed again", lambda: tap(do="unskip")["state"] == "order" and tap(do="skip")["state"] == "skip")
def nextday(d):
    import order_one as O
    x = _d.date.fromisoformat(d) + _d.timedelta(days=1)
    while O._blocked(con, x): x += _d.timedelta(days=1)
    return x.isoformat()
def b4():
    N = S["N"] = nextday(DAY); go(N); j = get(); S["n1"] = j; dump("carried", j)
    print("      next ordering day %s: %d medicines, %d asked" % (N, j["n"], len(j["asks"])))
    return j["state"] == "order" and names(j) == S["skn"] and {a["item"] for a in j["asks"]} == S["asked"] and any("की" in t for d in j["dealers"] for l in d["lines"] for t in l["tags"])
T("B4 the next ordering day: yesterday's list stands there, its questions still questions", b4)
def b5():
    r = own(do="final"); sent = {l["item"] for (ls,) in con.execute("SELECT lines FROM order_proposal WHERE day=? AND status='darpan_ok'", (S["N"],)).fetchall() for l in json.loads(ls) if not l.get("held")}
    return r["_s"] == 200 and sent == S["skn"]
T("B5 the owner's OK needs no answers: the unanswered stay out, the moved ones go", b5)
def sheet(rows, hm):
    """a Marg order sheet of DAY as the loader keeps it. rows: (item, sn, vendor, pack, packing, strip, qty)"""
    s = dict(con.execute("SELECT * FROM order_sheet ORDER BY id DESC LIMIT 1").fetchone()); s.pop("id")
    s.update(md5="walk" + hm, name="walk", stamp=DAY.replace("-", "") + "-" + hm.replace(":", "") + "00", taken_at="%sT%s:00" % (DAY, hm), newest_date=DAY, n_lines=len(rows), n_new=len(rows), n_old=0, n_known=0, cmp=None, cmp_at=None, as_ordered=0)
    sid = con.execute("INSERT INTO order_sheet (%s) VALUES (%s)" % (",".join(s), ",".join("?" * len(s))), list(s.values())).lastrowid
    for i, (it, sn, v, ps, pk, st, q) in enumerate(rows, 1):
        con.execute("INSERT INTO order_sheet_line (entry_no, item_printed, item, resolved, supplier, supplier_norm, packing, pack_size, line_date, qty_raw, qty, loose, strip, units, rate_p, value_p, kind, state, "
                    "first_sheet, last_sheet, created_at, marg_recv_raw, marg_pend_raw) VALUES (?,?,?,1,?,?,?,?,?,?,?,0,?,?,1000,?,'new','to_order',?,?,?,'-',?)",
                    ("W%s-%d" % (hm, i), it, it, v, sn, pk, ps, DAY, str(q), q, st, q * ps, q * 1000, sid, sid, "%sT%s:00" % (DAY, hm), str(q)))
    con.commit(); return sid
def eng(day):
    out = {}
    for sn, v, ls in con.execute("SELECT supplier_norm, vendor, lines FROM order_proposal WHERE day=? AND kind IN ('fixed','interim') AND status='open'", (day,)).fetchall():
        for l in json.loads(ls):
            if not l.get("held"): out[l["item"]] = (l["item"], sn, v, int(l.get("pack_size") or 1), l.get("packing") or "", int(int(l.get("pack_size") or 1) > 1), int(l["qty"]))
    return out
def c1():
    go(DAY); fresh(DAY)
    for t in ("order_one_skip", "order_one_line", "order_one_ask", "order_s1033_extra", "order_s1033_answer"): con.execute("DELETE FROM " + t)
    con.execute("UPDATE order_sheet_line SET state='ordered' WHERE state IN ('to_order','old')"); con.commit()
    j = get(); L = sorted(names(j)); S["mine"] = L[::2]; S["rest"] = set(L[1::2]); S["ask"] = {a["item"] for a in j["asks"]}
    en = eng(DAY); own_ = con.execute("SELECT item FROM stock_of_record WHERE item NOT IN (%s) ORDER BY item DESC LIMIT 1" % ",".join("?" * len(en)), list(en)).fetchone()[0]; S["own"] = own_
    f = en[S["mine"][0]]; rows = [en[i][:6] + (en[i][6] + 5,) for i in S["mine"]] + [(own_,) + f[1:6] + (3,)]
    S["sid"] = sheet(rows, "10:30"); CLK[0] = _d.datetime.fromisoformat(DAY + "T10:35:00"); j = S["c"] = get(); dump("sheet", j)
    print("      his sheet %d lines: %s · %d on dealers · %d to look at · %d only the system's · %d asked · OK counts %d" % (len(rows), j.get("state"), len(names(j)), len(j["look"]), len(j["only"]), len(j["asks"]), j["n"]))
    lk = {l["item"] for l in j["look"]}
    return j["state"] == "order" and j["road"] == "sheet" and "10:30" in j["sheet_at"] and (names(j) | lk) == set(S["mine"]) | {own_} and not names(j) & lk
T("C1 his Marg sheet comes: one list, each medicine of the sheet once", c1)
T("C2 only the system's: a short group beside it, none of his own in it", lambda: {x["item"] for x in S["c"]["only"]} == S["rest"] and {a["item"] for a in S["c"]["asks"]} == S["ask"])
T("C3 his quantity stands; the system's beside it where it differs", lambda: all(l["sysq"] for d in S["c"]["dealers"] for l in d["lines"] if l["item"] in S["mine"]))
def c4():
    for a in S["c"]["asks"]: j = tap(do="ask", item=a["item"], act="yes" if a is S["c"]["asks"][0] else "no")
    for l in S["c"]["look"]: j = tap(do="look", act="keep", line_id=l["line_id"])
    x = S["c"]["only"][0]; a = tap(do="only", item=x["item"], act="out" if x["inn"] else "in"); b = tap(do="only", item=x["item"], act="in"); c = tap(do="only", item=x["item"], act="qty", dir=1)
    g = lambda j: next(z for z in j["only"] if z["item"] == x["item"])
    S["x"] = (x["item"], g(c)["qty"]); return g(a)["inn"] is (not x["inn"]) and g(b)["inn"] and g(c)["qty"] > x["qty"] and c["left"] == 0
T("C4 the questions, the look list and the system's group answer their taps", c4)
def c5():
    j = get(); S["want"] = names(j) | {l["item"] for l in j["look"] if l["answer"] != "remove"} | {x["item"] for x in j["only"] if x["inn"]} | {a["item"] for a in j["asks"] if a["answer"] == "yes"}
    r = tap(do="ok"); g = {l["item"]: l["qty"] for e in OS.entries(con) for l in e["lines"]}; dump("done2", get())
    print("      %d said on the button · %d on reception's cards" % (j["n"], len(set(g) & S["want"])))
    return r["_s"] == 200 and r["state"] == "done" and j["n"] == len(S["want"]) and set(g) >= S["want"] and g[S["x"][0]] == S["x"][1] and not (S["ask"] - S["want"]) & set(g)
T("C5 one OK: reception's cards = everything on his list, at the quantities he saw", c5)
def d1():
    """the system's list OK'd first, a sheet after it: only the new medicine asks for one more OK."""
    go(DAY); fresh(DAY)
    for t in ("order_one_skip", "order_one_line", "order_one_ask", "order_s1033_extra", "order_s1033_answer", "order_s1033_judge"): con.execute("DELETE FROM " + t)
    con.execute("DELETE FROM order_sheet_line WHERE last_sheet=?", (S["sid"],)); con.execute("DELETE FROM order_sheet WHERE id=?", (S["sid"],)); con.commit()
    j = get()
    for a in j["asks"]: tap(do="ask", item=a["item"], act="no")
    en = eng(DAY); r = tap(do="ok"); up = sorted(names(j)); f = en[up[0]]
    sheet([en[up[0]], (S["own"],) + f[1:6] + (3,)], "12:10"); CLK[0] = _d.datetime.fromisoformat(DAY + "T12:15:00"); g = get(); dump("fresh", g)
    print("      after the OK: %s · new %s" % (g["state"], [l["item"] for l in (g["fresh"] or dict(lines=[]))["lines"]]))
    k = tap(do="ok2"); return r["state"] == "done" and g["state"] == "done" and [l["item"] for l in g["fresh"]["lines"]] == [S["own"]] and k["_s"] == 200 and not k["fresh"] and S["own"] in {l["item"] for e in OS.entries(con) for l in e["lines"]}
T("D1 a sheet after the OK: only the new medicine, one more OK", d1)
def z1():
    con.execute("UPDATE setting SET value='0' WHERE key='one.on'"); go(DAY); fresh(DAY); con.execute("DELETE FROM order_sheet_line WHERE entry_no LIKE 'W%'"); con.execute("DELETE FROM order_sheet WHERE name='walk'"); con.commit()
    j = get(); return j["state"] == "order" and not j["asks"] and not j["can_skip"] and names(j) == set(eng(DAY)) and tap(do="ok")["state"] == "done"
T("Z1 switched off (one.on 0): the plain list, nothing asked, the OK as before", z1)
print("RESULT %d/%d" % (ok, n)); sys.exit(0 if ok == n else 1)
