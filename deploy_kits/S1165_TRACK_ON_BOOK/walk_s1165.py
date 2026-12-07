#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1165.py -- kit S1165_TRACK_ON_BOOK, proven on a COPY of finance.db (never the live one). Run under PYTHONHASHSEED=0.
usage: python3 walk_s1165.py NEW_DIR OLD_DIR COPY.db [--control]
  NEW_DIR holds the kit's order_track_page.py + order_s778.py + order_track_book.py beside the live files; OLD_DIR the live files.
  --control runs the same checks on OLD_DIR and prints how many went red. Every check takes its own copy (the book's newest run set
  10 minutes before now); the oracle reads order_book_line by its own SQL, never through the kit.
  Prints 'S1165 walk n/m' or 'CONTROL: k/m went red as they must'."""
import datetime as dt, json, os, re, shutil, sqlite3, sys, tempfile

args = [x for x in sys.argv[1:] if not x.startswith("--")]
CONTROL = "--control" in sys.argv
NEW, OLD, DB = args[0], args[1], args[2]
sys.path.insert(0, OLD if CONTROL else NEW)
NOW = dt.datetime.now().replace(second=0, microsecond=0)
TMP = tempfile.mkdtemp(prefix="w1165_")
res = []


def ok(name, cond, info=""):
    res.append((name, bool(cond)))
    print("%s %s %s" % ("PASS" if cond else "FAIL", name, str(info)[:300]))


def copy(pages, book_at=None, drop_book=False):
    p = os.path.join(TMP, "c%d.db" % len(os.listdir(TMP)))
    shutil.copy(DB, p)
    c = sqlite3.connect(p)
    c.execute("UPDATE setting SET value=? WHERE key='book.pages'", (pages,))
    if drop_book:
        c.execute("DROP TABLE IF EXISTS order_book_line")
    else:
        c.execute("UPDATE order_book_run SET at=? WHERE id=(SELECT MAX(id) FROM order_book_run)",
                  (book_at or (NOW - dt.timedelta(minutes=10)).isoformat(),))
    c.commit()
    c.row_factory = sqlite3.Row
    return c


def free(c):
    try:
        c.close()
    except Exception:                                         # noqa: BLE001
        pass


import order_track_page as OTP                                    # noqa: E402
import order_s778 as S                                            # noqa: E402
import porders_s454                                               # noqa: E402,F401 -- the live wraps (S1053's red_lines filter) as on the server
from flask import Flask                                           # noqa: E402
APP = Flask("w1165")
APP.register_blueprint(porders_s454.bp)
REF = os.environ.get("S1165_REF") or ""                         # the control (live files) writes the old reading here; the walk compares


def sig(m):
    return json.dumps({k: [(s["id"], s["key"], s["late"], [(x["id"], x["state"]) for x in s["lines"]]) for s in m[k]] for k in ("na", "nm", "sh", "done", "nosc")},
                      sort_keys=True, default=str)


def rsig(rl):
    return json.dumps([(c["kind"], c["ref"], c["age"], c["item"]) for c in rl], sort_keys=True, default=str)


c0 = sqlite3.connect(DB)
PAGES0 = ",".join(p.strip() for p in str((c0.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone() or [""])[0] or "").split(",")
                  if p.strip() and p.strip().lower() != "track")
DAY07 = bool(c0.execute("SELECT 1 FROM order_book_run WHERE at='2026-12-07T00:12:02'").fetchone()) and \
    not c0.execute("SELECT 1 FROM order_book_run WHERE at>'2026-12-07T00:12:02'").fetchone()
free(c0)
ON = PAGES0 + ",track"

ca = copy(PAGES0)
M0 = OTP.model(ca, False, NOW)                                    # 'track' not named: the old reading (the control: the live files' own)
R0 = S.red_lines(ca, False)
free(ca)
OLDSIG = sig(M0) + rsig(R0)
REFSIG = None
if REF and CONTROL:
    open(REF, "w").write(OLDSIG)
elif REF and os.path.exists(REF):
    REFSIG = open(REF).read()
# ---- the oracle: the book's own table, by its own SQL
co = copy(ON)
BK = {}
for lid, oid, st, cp, pk, why, day in co.execute("SELECT line_id, order_id, state, came_packs, packs, reason, day FROM order_book_line"):
    BK[int(lid)] = dict(oid=int(oid), st=str(st), cp=float(cp or 0), packs=int(pk or 0), why=str(why or ""), day=str(day or "")[:10])
CAME_ANY = {}
for lid, b in BK.items():
    CAME_ANY[b["oid"]] = CAME_ANY.get(b["oid"], False) or b["cp"] > 0 or b["st"] == "came"


def want(lid):
    b = BK[lid]
    if b["st"] == "came" or (b["st"] in ("dropped", "out_of_stock") and b["packs"] > 0 and b["cp"] >= b["packs"]):
        return "came"
    if b["st"] == "on_the_way":
        return "open"
    if b["st"] == "still_to_come":
        return "part" if b["cp"] > 0 else "open"
    return "short" if CAME_ANY[b["oid"]] else "settled"


O_OPEN = sorted({b["oid"] for b in BK.values() if b["st"] in ("on_the_way", "still_to_come")})
O_SHORT = sorted({b["oid"] for lid, b in BK.items() if want(lid) == "short"})
OPEN_LINES = {lid: b for lid, b in BK.items() if b["st"] in ("on_the_way", "still_to_come")}
free(co)

ok("W1 'track' not named -> the order list and the red box identical to the live files' reading (the control's)",
   CONTROL or (REFSIG is not None and OLDSIG == REFSIG), "this run is the reference" if CONTROL else ("no reference from the control" if REFSIG is None else ""))
c2 = copy(ON)
M2 = OTP.model(c2, False, NOW)
booked = [(s["id"], x) for s in M2["rows"] for x in s["lines"] if int(x["id"]) in BK]
bad = [(i, x["item"], x["state"], want(int(x["id"]))) for i, x in booked if x["state"] != want(int(x["id"]))]
ok("W2 every booked line's state = the book's (oracle)", booked and not bad, "%d lines; %s" % (len(booked), bad[:5]))
scope = {s["id"] for s in M2["rows"]}
na = sorted(s["id"] for s in M2["na"])
ok("W3 'Not arrived / part' = the orders the book reads open", na == [o for o in O_OPEN if o in scope], "%s vs %s" % (na, [o for o in O_OPEN if o in scope]))
wrongc = [(s["id"], x["item"]) for s in M2["rows"] for x in s["lines"] if x["state"] in ("short", "open", "part") and BK.get(int(x["id"]), {}).get("st") == "came"]
ok("W4 no line shown missing that the book reads came", not wrongc, wrongc[:6])
sh = sorted(s["id"] for s in M2["sh"])
ok("W5 'Came short' = the orders with a line the book closed after goods came", sh == [o for o in O_SHORT if o in scope], "%s vs %s" % (sh, O_SHORT))
R2 = S.red_lines(c2, False)
refs = {c["ref"] for c in R2}
want_refs = {"%d:%d" % (b["oid"], lid) for lid, b in OPEN_LINES.items()}
ok("W6 every red-box line is a line the book reads open", refs <= want_refs and all(c["kind"] == "late" for c in R2), sorted(refs - want_refs)[:6])
miss = []
for lid, b in OPEN_LINES.items():
    r = "%d:%d" % (b["oid"], lid)
    if r in refs or S.workdays(b["day"], S.today()) < S.OLD_AFTER:
        continue
    it = c2.execute("SELECT item, supplier_norm FROM order_book_line l JOIN purchase_order o ON o.id=l.order_id WHERE line_id=?", (lid,)).fetchone()
    fs = S.forms(c2, it[0], it[1])
    if S.na_since(c2, fs, b["day"]) or c2.execute("SELECT 1 FROM order_s778_again WHERE kind='late' AND ref=? AND cleared_at IS NULL", (r,)).fetchone():
        continue
    if any(c["sn"] == it[1] and S.norm(c["item"]) == S.norm(it[0]) for c in R2):
        continue
    miss.append((r, it[0]))
ok("W7 every open line 3 working days old is in the box (or its own filter says why not)", not miss, miss[:6])
ages = {}
for c in R2:
    for f in c["fs"]:
        ages.setdefault(c["sn"], {})[f] = c["age"]
ok("W8 the cards' PURANA tags (old_of) read the same lines", all(all(S.old_of(c2, sn).get(f) == a for f, a in fa.items()) for sn, fa in ages.items()), ages)
ids0, ids2 = sorted(s["id"] for s in M0["rows"]), sorted(s["id"] for s in M2["rows"])
ok("W9 no order lost or doubled", ids0 == ids2, (len(ids0), len(ids2)))
same = all(json.dumps(M2[k], sort_keys=True, default=str) == json.dumps(M0[k], sort_keys=True, default=str) for k in ("pairs", "kept", "changed", "pask", "lost"))
ok("W10 the scan half (pairs, picks, dealer changes, paper asks, lost) unchanged", same and len(M2["wd"]) == len(M0["wd"]))
free(c2)
c3 = copy(ON, book_at=(NOW - dt.timedelta(hours=9, minutes=5)).isoformat())
ok("W11 a book older than 9 h -> the old reading exactly", sig(OTP.model(c3, False, NOW)) == sig(M0) and rsig(S.red_lines(c3, False)) == rsig(R0))
free(c3)
c4 = copy(ON, drop_book=True)
ok("W12 no book -> the old reading exactly", sig(OTP.model(c4, False, NOW)) == sig(M0) and rsig(S.red_lines(c4, False)) == rsig(R0))
free(c4)
pages = {}
for en in (False, True):
    c5 = copy(ON)
    try:
        with APP.test_request_context("/finance/porders/s454/track"):
            h = OTP.page(c5, {"_en": en, "name": "w"}, "owner" if en else "staff", "manoj" if en else "shavez", en)
        h = h[0] if isinstance(h, tuple) else h
        m = OTP.model(c5, en, NOW)
        tiles = dict((k, int(v)) for k, v in re.findall(r'data-tile="(\w+)"[^>]*><b[^>]*>(\d+)', h))
        good = tiles.get("sec_na") == len(m["na"]) and tiles.get("sec_short") == len(m["sh"]) and tiles.get("sec_marg") == len(m["nm"])
        pages[en] = (h, m)
        ok("W13%s the page draws for %s; its tiles = the sections" % ("b" if en else "a", "the owner" if en else "Shavez"), good, tiles)
    except Exception as e:                                        # noqa: BLE001
        ok("W13%s the page draws" % ("b" if en else "a"), False, repr(e))
    free(c5)
try:
    import html as _h
    import order_track_book as TB
    lost_w = []
    for en in (False, True):
        h, m = pages[en]
        t = _h.unescape(h)
        for s in m["sh"]:
            for x in s["lines"]:
                if x["state"] == "short" and x.get("book_why") and TB.why_words(x["book_why"], en) not in t:
                    lost_w.append((en, s["id"], x["item"]))
    ok("W14 a short line says the book's reason (Shavez in Roman Hindi, the owner in English)", not lost_w, lost_w[:5])
except Exception as e:                                            # noqa: BLE001
    ok("W14 a short line says the book's reason", False, repr(e))
if DAY07:
    ok("W15 (07-Dec copy) Not arrived [152 GUNINA DFO 4X GEL, 153 KEDAR TYRO BR]; the red box the same two lines",
       na == [152, 153] and refs == {"152:370", "153:371"}, (na, sorted(refs)))
shutil.rmtree(TMP, ignore_errors=True)
n = sum(1 for _, x in res if x)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (len(res) - n, len(res)))
else:
    print("S1165 walk %d/%d" % (n, len(res)))
sys.exit(0)
