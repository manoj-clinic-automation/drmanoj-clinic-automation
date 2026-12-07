#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1167.py -- kit S1167_RESCAN_ON_BOOK, proven on a COPY of finance.db (never the live one). Run under PYTHONHASHSEED=0.
usage: python3 walk_s1167.py NEW_DIR OLD_DIR COPY.db [--control]
  NEW_DIR holds the kit's order_track_page.py beside the live files; OLD_DIR the live files. --control runs the same checks on OLD_DIR
  and prints how many went red. Every check takes its own copy (the book's newest run set 10 minutes before now). The oracle is the
  order list's own 'never scanned' (model()['nosc'], S1165's reader) and light_all raw; paper asks are made on the copy only.
  Prints 'S1167 walk n/m' or 'CONTROL: k/m went red as they must'."""
import datetime as dt, json, os, re, shutil, sqlite3, sys, tempfile

args = [x for x in sys.argv[1:] if not x.startswith("--")]
CONTROL = "--control" in sys.argv
NEW, OLD, DB = args[0], args[1], args[2]
sys.path.insert(0, OLD if CONTROL else NEW)
NOW = dt.datetime.now().replace(second=0, microsecond=0)
TMP = tempfile.mkdtemp(prefix="w1167_")
REF = os.environ.get("S1167_REF") or ""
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
import order_track as OT                                          # noqa: E402
import porders_s454                                               # noqa: E402 -- the live routes and wraps as on the server
from flask import Flask                                           # noqa: E402
APP = Flask("w1167")
APP.register_blueprint(porders_s454.bp)
P4 = OTP._w()
OWNER = next(iter(P4._s618_owner_logins(sqlite3.connect(DB))), "manoj")

c0 = sqlite3.connect(DB)
PAGES0 = ",".join(p.strip() for p in str((c0.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone() or [""])[0] or "").split(",")
                  if p.strip() and p.strip().lower() != "track")
free(c0)
ON = PAGES0 + ",track"


def ask(c, oid):
    with APP.test_request_context("/finance/porders/api/s454/s708/paper"):
        d, code = OTP.api_paper(c, {"name": OWNER, "_en": True}, "owner", OWNER, {"order": oid})
    return code, (d.get("error") if isinstance(d, dict) else None)


def rsig(items):
    return json.dumps([(i["kind"], i["id"], (i.get("s") or {}).get("id"), (i.get("s") or {}).get("key"), (i.get("s") or {}).get("bills"),
                        (i.get("s") or {}).get("vendor")) for i in items], sort_keys=True, default=str)


def scen(pages, **kw):
    """One copy: ask every order the raw list or the book calls never scanned; return (decisions, reception_items sig, items, the copy)."""
    c = copy(pages, **kw)
    dec = {oid: ask(c, oid) for oid in CAND}
    items = OTP.reception_items(c)
    return dec, rsig(items), items, c


# ---- the oracle: the order list's own 'never scanned' (book) and the raw one, on one 'track' copy
co = copy(ON)
RAW = sorted(s["id"] for s in OTP.never_scanned(OT.light_all(co, NOW), NOW))
MOD = OTP.model(co, True, NOW)
BOOKN = sorted(s["id"] for s in MOD["nosc"])
BROWS = {s["id"]: s for s in MOD["rows"]}
free(co)
CAND = sorted(set(RAW) | set(BOOKN))
ONLY_RAW = sorted(set(RAW) - set(BOOKN))
print("never scanned: raw %s . book %s" % (RAW, BOOKN))

D0, SIG0, I0, c1 = scen(PAGES0)                                   # 'track' not named
free(c1)
OLD0 = json.dumps(D0, sort_keys=True) + SIG0
REFSIG = None
if REF and CONTROL:
    open(REF, "w").write(OLD0)
elif REF and os.path.exists(REF):
    REFSIG = open(REF).read()
ok("W1 'track' not named -> the door's answers and reception's list identical to the live files' (the control's)",
   CONTROL or (REFSIG is not None and OLD0 == REFSIG), "this run is the reference" if CONTROL else ("no reference" if REFSIG is None else ""))
ok("W2 the scene has work: orders the book calls never scanned, and orders only the raw list calls so", BOOKN and ONLY_RAW, (BOOKN, ONLY_RAW))

D1, SIG1, I1, c2 = scen(ON)
ok("W3 'track' on: the door takes a paper ask for every order the order list shows never scanned",
   all(D1[o][0] == 200 for o in BOOKN), {o: D1[o] for o in BOOKN})
ok("W4 'track' on: the door refuses ('not_needed') an order only the raw list calls never scanned",
   all(D1[o] == (409, "not_needed") for o in ONLY_RAW), {o: D1[o] for o in ONLY_RAW})
papers = [i for i in I1 if i["kind"] == "paper"]
ok("W5 reception's list holds one paper card per ask taken", sorted(i["s"]["id"] for i in papers) == sorted(o for o in CAND if D1[o][0] == 200),
   [i["s"]["id"] for i in papers])
diff = [(i["s"]["id"], i["s"].get("bills"), BROWS[i["s"]["id"]].get("bills")) for i in papers
        if i["s"]["id"] in BROWS and (i["s"].get("key"), i["s"].get("bills"), i["s"].get("vendor")) !=
        (BROWS[i["s"]["id"]].get("key"), BROWS[i["s"]["id"]].get("bills"), BROWS[i["s"]["id"]].get("vendor"))]
ok("W6 each reception card's order row = the order list's row (state, bills, dealer)", papers and not diff, diff[:5])
rs0 = [x for x in json.loads(SIG0) if x[0] == "rescan"]
rs1 = [x for x in json.loads(SIG1) if x[0] == "rescan"]
ok("W7 the rescan asks unchanged", rs0 == rs1, (len(rs0), len(rs1)))
drawn = {}
for en, kind, login in ((False, "staff", "reception"), (True, "owner", OWNER)):
    try:
        with APP.test_request_context("/finance/porders/s454/rescan"):
            h = OTP.reception(c2, {"name": login, "_en": en}, kind, login, en)
        h = h[0] if isinstance(h, tuple) else h
        h = h if isinstance(h, str) else h.get_data(as_text=True)
        cards = sorted(int(x) for x in re.findall(r'data-paper="(\d+)"', h))
        drawn[en] = cards
        ok("W8%s the page draws for %s with one card per paper ask" % ("b" if en else "a", "the owner" if en else "reception"),
           cards == sorted(i["id"] for i in papers), cards)
    except Exception as e:                                    # noqa: BLE001
        ok("W8%s the page draws" % ("b" if en else "a"), False, repr(e))
free(c2)
D3, SIG3, I3, c3 = scen(ON, book_at=(NOW - dt.timedelta(hours=9, minutes=5)).isoformat())
ok("W9 a book older than 9 h -> the old answers exactly", json.dumps(D3, sort_keys=True) + SIG3 == OLD0)
free(c3)
D4, SIG4, I4, c4 = scen(ON, drop_book=True)
ok("W10 no book -> the old answers exactly", json.dumps(D4, sort_keys=True) + SIG4 == OLD0)
free(c4)
c5 = copy(ON)
c5.execute("UPDATE setting SET value=? WHERE key='book.pages'", (ON,))
ok("W11 the order list itself unchanged by this kit (model's never scanned = the book's)", sorted(s["id"] for s in OTP.model(c5, True, NOW)["nosc"]) == BOOKN)
free(c5)
shutil.rmtree(TMP, ignore_errors=True)
n = sum(1 for _, x in res if x)
if CONTROL:
    print("CONTROL: %d/%d went red as they must" % (len(res) - n, len(res)))
else:
    print("S1167 walk %d/%d" % (n, len(res)))
sys.exit(0)
