#!/usr/bin/env python3
"""walk_s1187.py -- S1187_PACK_NEW_NAME walked on COPIES of finance.db (never the live file).
usage: walk_s1187.py <copy.db> <kit to dir> <finance code dir (the live files)> [mutant]
Prints one line per check and 'WALK n/m'. Exit 0 only when every check is green."""
import datetime as dt, json, os, shutil, sqlite3, subprocess, sys, tempfile
db, kd, fin = sys.argv[1:4]
MUT = sys.argv[4] if len(sys.argv) > 4 else ""
res = []
def ok(name, cond, info=""):
    res.append(bool(cond)); print("%s %s %s" % ("ok  " if cond else "RED ", name, str(info)[:300]))

# N4 first, on fresh copies: the cards today from the live order_sheet.py and from the kit's, side by side (no link -> nothing to convert;
# with the link made -> still identical, as today's sheet carries no line of the old name)
SIDE = r'''
import json, sqlite3, sys
sys.path[:0] = [sys.argv[2], sys.argv[3]]
import pharm_alert as PA
import order_sheet as OS
c = sqlite3.connect(sys.argv[1]); c.row_factory = sqlite3.Row; PA.ensure(c)
if sys.argv[4] == "link":
    import pack_newname as PN
    PN.ensure(c); c.execute("UPDATE setting SET value='1' WHERE key='alert.on'"); c.commit(); PN.scan(c)
print(json.dumps(OS.entries(c), sort_keys=True, default=str))
'''
def cards(d, link):
    tmp = tempfile.mkdtemp(); cp = os.path.join(tmp, "c.db"); shutil.copy(db, cp)
    p = subprocess.run([sys.executable, "-B", "-c", SIDE, cp, d, fin, link], capture_output=True, text=True, timeout=300)
    shutil.rmtree(tmp, ignore_errors=True)
    return p.stdout.strip().splitlines()[-1] if p.stdout.strip() else "ERR " + p.stderr[-300:]
live_cards = cards(fin, "none")
kit_none = cards(kd, "none")
kit_link = cards(kd, "link")
ok("N4 the cards today: the kit's order_sheet = the live one (no link)", live_cards == kit_none and not live_cards.startswith("ERR"), live_cards[:120])
ok("N4b with the LINVIZ link made: identical too (today's sheet carries LINVIZ 600 6T)", live_cards == kit_link, kit_link[:120])

sys.path[:0] = [kd, fin]
import pharm_alert as PA, pack_newname as PN, order_sheet as OS   # noqa: E402
PA.CLOCK = PN.CLOCK = dt.datetime(2026, 12, 9, 10, 0, 0)
if MUT == "floor":
    import math; math.ceil = math.floor
if MUT == "draft":
    _cv = PN.convert
    def _c2(con, cards, edits=None):
        return _cv(con, [dict(c, lines=[dict(l, src="sheet") for l in c["lines"]]) for c in cards], edits)
    PN.convert = _c2
if MUT == "noedit":
    _cv3 = PN.convert; PN.convert = lambda con, cards, edits=None: _cv3(con, cards, None)
if MUT == "noundo":
    PN.links = (lambda f: (lambda con: {r["old_item"]: r for r in PA._rows(con, "SELECT * FROM pack_link")} if PN.on(con) else {}))(PN.links)
con = sqlite3.connect(db)
con.row_factory = sqlite3.Row                                   # as the service opens it
PA.ensure(con); PN.ensure(con)
con.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('alert.on','1','walk')")
con.execute("UPDATE setting SET value='1' WHERE key='packname.on'"); con.commit()
q = lambda s, a=(): [tuple(r) for r in con.execute(s, a).fetchall()]
LIVE = " AND key NOT LIKE '%:undone:%'"

ps = PN.pairs(con)
ok("N1 the pair: LINVIZ 600 (10) -> LINVIZ 600 6T (6), Kedar bill 216 17-10, no old stock",
   [(p["old_item"], p["new_item"], p["old_n"], p["new_n"], p["bill_no"], p["bill_date"]) for p in ps] ==
   [("LINVIZ 600", "LINVIZ 600 6T", 10, 6, "216", "2026-10-17")] and float(ps[0]["old_stock"] or 0) <= 0, ps)
r = PN.scan(con)
a = q("SELECT id, head_en, body_en, owner_buttons FROM pharm_alert WHERE kind='pack_new_name'" + LIVE)
ok("N2 one information alert", r["linked"] == 1 and len(a) == 1 and "strip changed 10 → 6 from bill 216 (17-10)" in a[0][1] and "Kedar" in a[0][1], a)
aid = a[0][0] if a else 0
ok("N2b words: linked, no old packs left, Amir nothing", a and "now use LINVIZ 600 6T" in a[0][2] and "No old 10-packs left in Marg" in a[0][2] and "Amir: nothing" in a[0][2])
ok("N2c his Undo button, no staff step, no phone push", a and "undo" in a[0][3] and not q("SELECT 1 FROM pharm_alert_step WHERE alert_id=?", (aid,))
   and not (PA._table(con, "owner_notice") and q("SELECT 1 FROM owner_notice WHERE key=?", ("pharm_alert:%d" % aid,))))
ok("N3 a second scan links nothing", PN.scan(con)["linked"] == 0 and len(q("SELECT 1 FROM pack_link")) == 1)

MADE = [dict(sn="KEDAR PHARMACEUTICAL", vendor="KEDAR PHARMACEUTICAL", sources=["sheet"], state="pending",
             lines=[dict(src="sheet", ref="990001", item="LINVIZ 600", qty=4, loose=0, strip=1, pack_size=10, packing="1*10", rate_p=29900, entry="", reordered=False),
                    dict(src="sheet", ref="990002", item="TYRO BR", qty=10, loose=0, strip=1, pack_size=10, packing="1*10", rate_p=5000, entry="", reordered=False)]),
        dict(sn="KEDAR X", vendor="KEDAR X", sources=["draft"], state="in_line",
             lines=[dict(src="draft", ref="77", item="LINVIZ 600", qty=2, loose=0, strip=1, pack_size=10, packing="", rate_p=29900, entry="", reordered=False)])]
cv = PN.convert(con, json.loads(json.dumps(MADE)), lambda s, r: OS._edits(con, s, r))
l0 = cv[0]["lines"][0]
ok("N5 4 strips of 10 -> 7 strips of 6 (rounded up), rate per strip of 6, the other line untouched",
   (l0["item"], l0["qty"], l0["pack_size"], l0["packing"], l0["rate_p"]) == ("LINVIZ 600 6T", 7, 6, "1*6", 17940) and cv[0]["lines"][1] == MADE[0]["lines"][1], l0)
ok("N5b a draft (an order already) never converted", cv[1] == MADE[1])
ol = OS.order_lines_of(cv[0])
ok("N5c the order's lines: LINVIZ 600 6T 7 x 6 = 42 tablets, the sheet ref kept", (ol[0]["item"], ol[0]["packs"], ol[0]["units"], ol[0]["ref"]) == ("LINVIZ 600 6T", 7, 42, "990001"), ol[0])
wb = OS.wa_body(con, ol, "KEDAR PHARMACEUTICAL")
ok("N5d the dealer's WhatsApp names LINVIZ 600 6T, never LINVIZ 600 alone", "LINVIZ 600 6T" in wb and "LINVIZ 600 —" not in wb and "LINVIZ 600 -" not in wb, wb.replace("\n", " | ")[:200])
con.execute("INSERT OR REPLACE INTO s454_line_edit (src, ref, item, qty, removed, by, at) VALUES ('sheet','990001','LINVIZ 600 6T',9,0,'walk','2026-12-09T10:00:00')"); con.commit()
cv = PN.convert(con, json.loads(json.dumps(MADE)), lambda s, r: OS._edits(con, s, r))
ok("N6 a quantity edited under the new name kept (9)", cv[0]["lines"][0]["qty"] == 9, cv[0]["lines"][0])
con.execute("UPDATE s454_line_edit SET removed=1 WHERE ref='990001'"); con.commit()
cv = PN.convert(con, json.loads(json.dumps(MADE)), lambda s, r: OS._edits(con, s, r))
ok("N6b a removal under the new name: the line off the card", [l["item"] for l in cv[0]["lines"]] == ["TYRO BR"])
con.execute("DELETE FROM s454_line_edit WHERE ref='990001'"); con.commit()
OS._s1187_entries_before = lambda c, t=None, w=True: json.loads(json.dumps(MADE))
e = OS.entries(con)
ok("N7 order_sheet.entries itself carries the conversion", e[0]["lines"][0]["item"] == "LINVIZ 600 6T" and e[0]["lines"][0]["qty"] == 7)
con.execute("UPDATE setting SET value='0' WHERE key='packname.on'"); con.commit()
ok("N7b switch off: the cards exactly as before", OS.entries(con) == MADE)
con.execute("UPDATE setting SET value='1' WHERE key='packname.on'"); con.commit()
_cvx = PN.convert; PN.convert = lambda *a, **k: 1 / 0
ok("N7c a fault: the cards exactly as before", OS.entries(con) == MADE)
PN.convert = _cvx
okk, msg = PA.owner_action(con, aid, "undo", "manoj")
ok("N8 his Undo: link undone, alert gone from his places, the cards back to LINVIZ 600",
   okk and q("SELECT undone_by FROM pack_link") == [("manoj",)] and not [x for x in PA.owner_open(con) if x["kind"] == "pack_new_name"]
   and OS.entries(con) == MADE, msg)
ok("N8b undone stays undone: a scan links nothing again", PN.scan(con)["linked"] == 0)
n = sum(res); print("WALK %d/%d%s" % (n, len(res), (" (mutant %s)" % MUT) if MUT else ""))
sys.exit(0 if n == len(res) else 1)
