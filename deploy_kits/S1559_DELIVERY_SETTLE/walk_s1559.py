#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# walk_s1559.py -- kit S1559_DELIVERY_SETTLE (Sanjeevni S751, 23-Dec-2026). Usage: walk_s1559.py CODE_DIR CTL_DIR FINANCE_DB
#  Runs every check on a COPY of the given database with the files of CODE_DIR (the new files, or the old ones as the control).
#  The order engine needs spine.db; the walk stands it in (ENGINE below), the same answer for every file set. Prints 'ok  Wn ...' /
#  'RED Wn ...' and 'WALK green/total'. No phone number, no patient detail is printed.
import datetime as dt
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import traceback

CODE, CTL, SRC = sys.argv[1], sys.argv[2], sys.argv[3]
TMP = tempfile.mkdtemp(prefix="w1559_")
DB = os.path.join(TMP, "w.db")
shutil.copyfile(SRC, DB)
os.environ["FINANCE_DB"] = DB
sys.path.insert(0, CODE)
_c0 = sqlite3.connect(DB)
_b = (_c0.execute("SELECT MAX(at) FROM order_book_run").fetchone() or [None])[0]
_c0.close()
NOW = (dt.datetime.fromisoformat(str(_b)[:19]) + dt.timedelta(minutes=3)) if _b else dt.datetime(2026, 12, 23, 0, 15)   # the copy's book, fresh
TODAY = NOW.date()
ENGINE = {"CHEXID D": 20, "TRUECEPROL OD": 10, "CALBERT K27": 30, "LONAC SP": 20}
RES = []


def check(name, fn):
    try:
        ok, words = fn()
    except Exception as e:                                        # noqa: BLE001
        ok, words = False, "raised %s: %s" % (e.__class__.__name__, str(e)[:160])
        if os.environ.get("WALK_TB"):
            traceback.print_exc()
    RES.append(ok)
    print("%s %s %s" % ("ok " if ok else "RED", name, words))


def con():
    c = sqlite3.connect(DB, timeout=30)
    c.row_factory = sqlite3.Row                                   # as the app's own connection
    return c


import order_short as SH                                          # noqa: E402
import order_sheet as OSH                                         # noqa: E402


def _stub(c, sn, item, today):
    q = ENGINE.get(item)
    return dict(item=item, qty=q, unit="strip", pack_size=10, packing="10", rate_p=100) if q else None


SH.engine_line = _stub
OSH.today = lambda: TODAY
C = con()
try:
    SH.s1559_ensure(C)
    C.commit()
except Exception:                                                 # noqa: BLE001
    pass


def by_item(P):
    out = {}
    for d in P:
        out.setdefault(d["item"], d)
    return out


def w1():
    c = con()
    r = c.execute("SELECT value FROM setting WHERE key='settle.on'").fetchone()
    s = c.execute("SELECT value FROM setting WHERE key='settle.since'").fetchone()
    t = c.execute("SELECT name FROM sqlite_master WHERE name='order_short_settle'").fetchone()
    return (r is not None and r[0] == "1" and s is not None and s[0] == "2026-12-01" and t is not None,
            "settle.on %s, settle.since %s, table %s" % (r and r[0], s and s[0], bool(t)))


P0 = {}


def later(c, item):
    """True when the medicine has an order line after its newest dropped one -- its case changed since this kit was built (data drift
    between the build and the install): its fixed expectation is then left out."""
    r = c.execute("SELECT MAX(at) FROM order_book_line WHERE item=? AND state='dropped'", (item,)).fetchone()
    if not r or not r[0]:
        return True
    return c.execute("SELECT 1 FROM order_book_line WHERE item=? AND at>? LIMIT 1", (item, r[0])).fetchone() is not None


WANT = {"OLMETIME H 20": "typo", "DFO 4X GEL": "ask", "DFO MR": "ask", "PANSPED L": "ask", "TRAMATEE P TAB 15T": "done",
        "CHEXID D": "order", "TRUECEPROL OD": "order", "ONKET DT": "not_needed", "LONAC SP": "order"}


def _fixed(c, kinds):
    want = {k: v for k, v in WANT.items() if v in kinds and not later(c, k)}
    bad = ["%s=%s" % (k, (P0.get(k) or {}).get("action")) for k, v in want.items() if (P0.get(k) or {}).get("action") != v]
    return want, bad


def w2():
    c = con()
    P = SH.plan(c, NOW.date(), NOW)
    P0.update(by_item(P))
    want, bad = _fixed(c, ("typo", "done"))
    for k, d in P0.items():                                       # every decision is one of the kit's own, whatever the data
        if d.get("action") not in ("order", "not_needed", "done", "typo", "ask", "asked_again", "asked_no"):
            bad.append("%s=%s" % (k, d.get("action")))
    if "PREGABA D 50/20" in P0:
        bad.append("PREGABA (ordered again since) decided")
    if not want:
        bad.append("no fixed typing-error case stands")
    return (not bad, "plan: %d lines; the typing error closed, a re-ordered short line done; %s" % (len(P), "; ".join(bad) or "as expected"))


def w16():
    c = con()
    want, bad = _fixed(c, ("ask",))
    if "DFO 4X GEL" in want:
        nm = (P0.get("DFO 4X GEL") or {}).get("n_miss"), (P0.get("DFO 4X GEL") or {}).get("miss_since")
        if nm != (4, "2026-11-13"):
            bad.append("DFO 4X GEL misses %s" % (nm,))
    if len(want) < 2:
        bad.append("fewer than two fixed questions stand")
    return not bad, "missed twice running -> asked: %s" % ("; ".join(bad) or ", ".join(sorted(want)) + " (DFO 4X GEL 4 misses since 13-Nov)")


def w17():
    c = con()
    want, bad = _fixed(c, ("order", "not_needed"))
    if len(want) < 2:
        bad.append("fewer than two fixed lines not supplied stand")
    return not bad, "not supplied once -> the engine: %s" % ("; ".join(bad) or ", ".join("%s %s" % (k, v) for k, v in sorted(want.items())))


def w3():
    c = con()
    n0 = c.execute("SELECT COUNT(*) FROM order_s778_again").fetchone()[0]
    SH.run(c, NOW)
    n1 = c.execute("SELECT COUNT(*) FROM order_s778_again").fetchone()[0]
    again = {r[0] for r in c.execute("SELECT item FROM order_s778_again WHERE by='system:short' AND at>=?", (dt.date.today().isoformat(),))}
    want = {k for k, d in P0.items() if d.get("action") == "order"}
    done2 = SH.run(c, NOW)
    n2 = c.execute("SELECT COUNT(*) FROM order_s778_again").fetchone()[0]
    typo = {k for k, d in P0.items() if d.get("action") == "typo"}
    ok = (n1 - n0 == len(want) and want <= set(ENGINE) and again == want and n2 == n1 and not done2 and not (typo & again) and want)
    return bool(ok), "run wrote %d again rows (%s), a second run %d" % (n1 - n0, ", ".join(sorted(again)), n2 - n1)


def w18():
    c = con()
    st = {r[0]: r[1] for r in c.execute("SELECT item, kind FROM order_short_settle")}
    kinds = {"order": "again", "done": "again", "typo": "typo", "not_needed": "not_needed", "ask": "ask"}
    bad = [k for k, d in P0.items() if d.get("action") in kinds and st.get(k) != kinds[d["action"]]]
    return not bad and bool(st), "every decision of the pass kept (%d rows)%s" % (len(st), (" -- not: " + ", ".join(bad[:5])) if bad else "")


ASK = {}


def w4():
    c = con()
    refs = [r[0] for r in c.execute("SELECT ref FROM order_short_settle WHERE kind='ask' ORDER BY day, line_id")]
    if len(refs) < 2:
        return False, "fewer than two questions on the copy (%d)" % len(refs)
    ref, ref2 = refs[0], refs[1]
    ASK.update(again=ref, no=ref2)
    pk = c.execute("SELECT item, packs FROM order_short_settle WHERE ref=?", (ref,)).fetchone()
    b1, s1 = SH.answer(c, "darpan", ref, "again", NOW)
    a = c.execute("SELECT by, qty, kind FROM order_s778_again WHERE ref=?", (ref,)).fetchone()
    b2, s2 = SH.answer(c, "darpan", ref, "again", NOW)
    b3, s3 = SH.answer(c, "darpan", ref2, "no", NOW)
    a2 = c.execute("SELECT 1 FROM order_s778_again WHERE ref=?", (ref2,)).fetchone()
    b4, s4 = SH.answer(c, "darpan", "1:1", "again", NOW)
    n = c.execute("SELECT COUNT(*) FROM order_s778_again WHERE ref=?", (ref,)).fetchone()[0]
    P = {d["ref"]: d for d in SH.plan(c, NOW.date(), NOW)}
    q = ENGINE.get(pk[0]) or int(pk[1])
    ok = (s1 == 200 and a is not None and tuple(a) == ("darpan", q, "short") and b2.get("already") and s3 == 200 and a2 is None and s4 == 409
          and n == 1 and P[ref]["action"] == "done" and P[ref2]["action"] == "asked_no")
    return ok, "फिर मंगाओ: again row (darpan, %s); again twice: one row; अभी नहीं: no row; a line not asked 409; next plan %s / %s" % (
        a[1] if a else None, P[ref]["action"], P[ref2]["action"])


def w5():
    c = con()
    A = {a["ref"]: a for a in SH.asks(c, TODAY)}
    g, m = A.get(ASK.get("again")), A.get(ASK.get("no"))
    op = [a for a in A.values() if not a["answer"]]
    ok = (g is not None and g["answer"] == "again" and re.match(r"^.+ के अगले order में · .+", g["text"]) and m is not None and m["answer"] == "no"
          and m["text"] == "बंद · अब नहीं मंगेगी" and op and all(re.match(r"^(Mon|Tue|Wed|Thu|Fri|Sat|Sun) \d\d-[A-Z][a-z]{2}$", a["since"]) and a["n_miss"] >= 2
                                                                 for a in A.values()))
    return bool(ok), "asks: %s" % "; ".join("%s %s %s" % (v["item"], v["answer"] or "open", v["since"]) for v in A.values())


def w6():
    c = con()
    rows = [dict(r) for r in c.execute("SELECT item, line_id, kind FROM order_short_settle")]
    W = SH.words_hi(c, [r["line_id"] for r in rows])
    want = {"typo": "→ इतना ही चाहिए था · बंद", "not_needed": "→ अभी ज़रूरत नहीं · बंद", "asked_no": "→ बंद · अब नहीं मंगेगी", "ask": "→ आपका जवाब चाहिए"}
    bad = ["%s '%s'" % (r["item"], W.get(r["line_id"])) for r in rows if r["kind"] in want and W.get(r["line_id"]) != want[r["kind"]]]
    bad += ["%s '%s'" % (r["item"], W.get(r["line_id"])) for r in rows if r["kind"] in ("again", "asked_again")
            and not re.match(r"^→ फिर मंगाई: .+ · (Mon|Tue|Wed|Thu|Fri|Sat|Sun) \d\d-[A-Z][a-z]{2}$", W.get(r["line_id"]) or "")]
    kinds = {r["kind"] for r in rows}
    if not {"typo", "not_needed", "again"} <= kinds:
        bad.append("kinds on the copy: %s" % sorted(kinds))
    return not bad, "words for %d lines: %s" % (len(rows), "; ".join(bad[:4]) or "typo, not needed, closed, asked, re-ordered (with its day)")


def w7():
    c = con()
    R = SH.settled(c, 30, TODAY)
    st = {(r["item"]): r["kind"] for r in c.execute("SELECT item, kind FROM order_short_settle")}
    tag = {"ask": "With Darpan", "asked_no": "Closed", "asked_again": "Ordered again", "again": "Ordered again", "typo": "Closed", "not_needed": "Closed"}
    first = {}
    for r in R:
        first.setdefault(r["item"], r)
    bad = ["%s=%s" % (k, (first.get(k) or {}).get("tag")) for k, v in st.items() if k in first and first[k]["tag"] != tag[v]]
    if any(r["tag"] == "Closed" and st.get(r["item"]) == "typo" and "typing error" not in r["words"] for r in first.values()):
        bad.append("typo words")
    if not R or any(not r["tag"] or not r["words"] for r in R):
        bad.append("an empty row")
    return not bad, "his page: %d rows; %s" % (len(R), "; ".join(bad) or "every tag as its decision, as on screen 2")


def w8():
    import look_first as LF                                       # noqa: PLC0415
    c = con()
    key, ns, fr = LF.sheet(c)
    sid = int(ns["id"])
    oid = c.execute("SELECT DISTINCT l.order_id FROM order_sheet_line l JOIN purchase_order o ON o.id=l.order_id WHERE (l.first_sheet=? OR "
                    "l.last_sheet=?) AND o.created_at>=? ORDER BY l.order_id LIMIT 1", (sid, sid, str(ns.get("taken_at") or ""))).fetchone()[0]
    l = c.execute("SELECT line_id, item, packs, sn FROM order_book_line WHERE order_id=? ORDER BY line_id LIMIT 1", (oid,)).fetchone()
    c.execute("UPDATE order_book_line SET came_packs=?, state='dropped', reason='rest not supplied -- dropped 22-12' WHERE line_id=?",
              (max(1, int(l[2]) // 2), l[0]))
    c.execute("INSERT OR REPLACE INTO order_short_settle (ref, line_id, order_id, sn, item, packs, came, pack_size, kind, qty, at) VALUES "
              "(?,?,?,?,?,?,?,?,?,?,?)", ("%d:%d" % (oid, l[0]), l[0], oid, l[3], l[1], l[2], 1, 1, "typo", 0, "2026-12-23T00:15:00"))
    c.commit()
    A = LF.after(c)
    lines = [x for d in A["dealers"] for x in d["lines"]]
    words = [d["word"] for d in A["dealers"]]
    o = [x for x in lines if x["kind"] == "s1559o"]
    k = [x for x in lines if x["kind"] == "kam"]
    latin = [w for w in words if w in ("Aa gaya", "Kuch aaya", "Nahi aaya", "Raste mein", "Bhejna baaki")]
    ok = (o and o[0]["text"] == "→ इतना ही चाहिए था · बंद" and k and k[0]["text"].startswith("कम आई: ") and " मंगाई, " in k[0]["text"]
          and not latin)
    c.close()
    shutil.copyfile(DB, DB + ".w8")
    return bool(ok), "after-OK card: %d dealers, words %s; lines %s" % (len(words), "/".join(sorted(set(words))),
                                                                        " | ".join(x["text"][:40] for x in (k[:1] + o[:1])))


def w9():
    c = con()
    r = OSH.open_order(c)
    rec = [l for g in ("old", "ordered") for l in r["groups"][g] if l.get("state") == "ordered" and l.get("o_status") == "received"]
    nc = [l for l in rec if l.get("s1559_notcame")]
    came = [l for l in rec if not l.get("s1559_notcame")]
    en = [OSH.old_word(l, True) for l in nc]
    hi = [OSH.old_word(l, False) for l in nc]
    en_c = [OSH.old_word(l, True) for l in came]
    ok = (nc and all(w.startswith("not supplied (the rest of the bill came) · ") for w in en) and all(w.startswith("दवा नहीं आई") for w in hi)
          and all("not supplied" not in w for w in en_c) and (later(c, "DFO 4X GEL") or any(l["item"] == "DFO 4X GEL" for l in nc)))
    return bool(ok), "old lines of a come order: %d not supplied (%s), %d came keep their word" % (
        len(nc), ", ".join(sorted({l["item"] for l in nc}))[:120], len(came))


def w10():
    import flask                                                  # noqa: PLC0415
    import porders_s454 as PS                                     # noqa: PLC0415
    app = flask.Flask("w")
    c = con()
    PS._auth_page = lambda: ({"user": "manoj", "_en": True}, c, "owner", "manoj", None)
    with app.test_request_context("/finance/porders/s454/short"):
        body, st, _h = PS.short_page()
    PS._auth_page = lambda: ({"user": "rec", "_en": False}, c, "sender", "rec", None)
    with app.test_request_context("/finance/porders/s454/short"):
        r2 = PS.short_page()
    rules = [str(r) for r in PS.bp.deferred_functions] if hasattr(PS.bp, "deferred_functions") else []
    n = len(SH.settled(c, 30))
    ok = (st == 200 and "Short and missed supplies" in body and body.count("<tr>") - 1 == n and n > 0
          and "Traceback" not in body and getattr(r2, "status_code", 0) == 302 and len(rules) > 0)
    return ok, "his page 200 (%d bytes, %d rows), reception redirected %s" % (len(body), body.count("<tr>") - 1, getattr(r2, "status_code", "?"))


def w11():
    import owner_book as OBK                                      # noqa: PLC0415
    c = con()
    m = OBK.model(c, TODAY)
    i = (m.get("info") or [{}])[0]
    op = c.execute("SELECT COUNT(*) FROM order_short_settle WHERE kind='ask'").fetchone()[0]
    ok = (i.get("kind") == "s1559" and "/finance/porders/s454/short" in i.get("html", "") and "medicine" in i.get("html", "")
          and ("waiting for Darpan" in i.get("html", "")) == (op > 0))
    return ok, "his page's first information line: %s" % re.sub("<[^>]+>", "", i.get("html", ""))[:120]


def w12():
    import look_first as LF                                       # noqa: PLC0415
    c = con()
    cd = LF.card(c, "staff")
    q = ((cd.get("look") or {}).get("short_ask")) or []
    b, s = LF.act(c, "darpan", {"do": "s1559_no", "ref": "9:9"})
    ok = any(not a["answer"] for a in q) and s == 409 and b.get("error") == "not_ask"
    return ok, "the tab's look carries %d question(s); a wrong ref through the look door: %s %s" % (len(q), s, b.get("error"))


def w13():
    html = open(os.path.join(CODE, "darpan_kal.html"), encoding="utf-8").read()
    n = html.count("S1559_DELIVERY_SETTLE")
    m = re.search(r"<script>\s*/\* ---- S1559_DELIVERY_SETTLE.*?</script>", html, re.S)
    ok = n == 1 and m is not None
    if ok:
        p = os.path.join(TMP, "s1559.js")
        open(p, "w", encoding="utf-8").write(m.group(0)[len("<script>"):-len("</script>")])
        r = os.system("node --check %s >/dev/null 2>&1" % p) if shutil.which("node") else 0
        ok = r == 0
        for w in (">फिर मंगाओ</button>", ">अभी नहीं</button>", ">Dealer से बार बार नहीं आ रही<", "\"s1559_again\"", "\"s1559_no\""):
            ok = ok and w in m.group(0)
    return ok, "the tab's script: one S1559 block, %s, its words in Devanagari" % ("node --check clean" if shutil.which("node") else "no node here")


def w14():
    c = sqlite3.connect(DB + ".w8")
    c.row_factory = sqlite3.Row
    c.execute("UPDATE setting SET value='0' WHERE key='settle.on'")
    c.commit()
    os.environ["FINANCE_DB"] = DB + ".w8"
    import look_first as LF                                       # noqa: PLC0415
    P = by_item(SH.plan(c, NOW.date(), NOW))
    A = LF.after(c)
    words = {d["word"] for d in A["dealers"]}
    r = OSH.open_order(c)
    nc = [l for g in ("old", "ordered") for l in r["groups"][g] if l.get("s1559_notcame")]
    cd = LF.card(c, "staff")
    ok = (all(d["action"] in ("order", "not_needed", "done") for d in P.values()) and not any(d["action"] in ("ask", "typo") for d in P.values()) and not nc
          and not words & {"आ गया", "कुछ आया", "नहीं आया"} and "short_ask" not in (cd.get("look") or {}))
    return ok, "switch settle.on 0: S1179's plan only (%d lines), the card's words as before, the old word as before" % len(P)


def w15():
    bad = [k for k, d in P0.items() if int(d.get("n_miss") or 0) >= 2 and d.get("action") in ("order", "not_needed")]
    return not bad, "no medicine missed twice running is left to the engine%s" % ((": " + ", ".join(bad)) if bad else "")


for n, f in (("W1 ", w1), ("W2 ", w2), ("W16", w16), ("W17", w17), ("W3 ", w3), ("W18", w18), ("W4 ", w4), ("W5 ", w5), ("W6 ", w6), ("W7 ", w7), ("W8 ", w8), ("W9 ", w9),
             ("W10", w10), ("W11", w11), ("W12", w12), ("W13", w13), ("W14", w14), ("W15", w15)):
    check(n, f)
print("WALK %d/%d" % (sum(1 for x in RES if x), len(RES)))
shutil.rmtree(TMP, ignore_errors=True)
