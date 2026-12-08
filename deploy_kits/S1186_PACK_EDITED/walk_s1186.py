#!/usr/bin/env python3
"""walk_s1186.py -- S1186_PACK_EDITED: the pack-edit kind walked on a COPY of finance.db (never the live file).
usage: walk_s1186.py <copy.db> <dir with pack_edit.py> <dir with pharm_alert.py> <finance code dir> [mutant]
Prints one line per check and 'WALK n/m'. Exit 0 only when every check is green."""
import datetime as dt, json, os, sqlite3, sys
db, kd, pad, fin = sys.argv[1:5]
MUT = sys.argv[5] if len(sys.argv) > 5 else ""
sys.path[:0] = [kd, pad, fin]
import pharm_alert as PA, pack_edit as PE, marg_hand_change as MH   # noqa: E402
PA.CLOCK = PE.CLOCK = dt.datetime(2026, 12, 9, 10, 0, 0)
PA.PUSHER = lambda *a: True
if MUT == "always2":
    _c = PE.classify; PE.classify = lambda con, ev: (2,) + _c(con, ev)[1:]
if MUT == "nosince":
    _st = PE.setting; PE.setting = lambda con, k, d="": "2026-01-01" if k == "pack_edit.since" else _st(con, k, d)
if MUT == "nocheck":
    PE.check = lambda con, a, s: True; PA.register(PE.KIND, check=PE.check, on_owner=PE.on_owner)
con = sqlite3.connect(db)
PA.ensure(con); PE.ensure(con)
con.execute("INSERT OR REPLACE INTO setting (key, value, note) VALUES ('alert.on','1','walk')")
con.execute("UPDATE setting SET value='1' WHERE key='pack_edit.on'")
con.commit()
res = []
def ok(name, cond, info=""):
    res.append(bool(cond)); print("%s %s %s" % ("ok  " if cond else "RED ", name, info))
q = lambda s, a=(): con.execute(s, a).fetchall()
LIVE = " AND key NOT LIKE '%:undone:%'"                            # an earlier install taken back by undo_s1186 leaves its alerts as the record
ACT0 = con.execute("SELECT COALESCE(MAX(id), 0) FROM billwatch_act").fetchone()[0]

# W1 the live copy, dry: POWERGESIC 200 alone, a first-entry correction, its stock jump 5
r = PE.scan(con, dry=True)
ok("W1 dry: POWERGESIC 200 a first-entry correction with move 5", ("POWERGESIC 200 PATCH", 1, [5]) in [(c["item"], c["case"], c["moves"]) for c in r["cases"]], r["cases"])
NREAL = len(r["cases"])
print("     the live copy's cases: %s" % "; ".join("%s case %d %d>%d %s" % (c["item"], c["case"], c["old"], c["new"], c["day"]) for c in r["cases"]))
ok("W1b LINTIDE (03-09) is an event but before since; no label-only change is an event",
   "LINTIDE 145 MCG 1*1" in [e["item"] for e in PE.events(con)] and "LINTIDE 145 MCG 1*1" not in [c["item"] for c in r["cases"]]
   and all(e["old_n"] != e["new_n"] for e in PE.events(con)))
# W2 the scan
r = PE.scan(con)
a = q("SELECT id, kind, head_en, body_en, owner_buttons FROM pharm_alert WHERE kind='pack_edit' AND item='POWERGESIC 200 PATCH'" + LIVE)
ok("W2 every case raised once", r["raised"] == NREAL and len(q("SELECT 1 FROM pharm_alert WHERE kind='pack_edit'" + LIVE)) == NREAL and len(a) == 1, r)
aid = a[0][0] if a else 0
ok("W2b words: 1 to 2, Janta, Rs 355.68, not a loss", a and "corrected from 1 to 2" in a[0][2] and "Janta" in a[0][2] and "05–07 Oct (Rs 355.68)" in a[0][3] and "not a loss" in a[0][3], a and a[0][2:4])
ok("W2c no staff step, no owner button", not q("SELECT 1 FROM pharm_alert_step WHERE alert_id=?", (aid,)) and a and a[0][4] == "[]")
ok("W2d no phone push for an information line", not q("SELECT 1 FROM owner_notice WHERE key=?", ("pharm_alert:%d" % aid,)) if PA._table(con, "owner_notice") else True)
ok("W2e move 5 closed through the Marg watch", q("SELECT action, decision FROM billwatch_act WHERE fkey='hand:5' AND id>?", (ACT0,)) == [("close", "pack_correction")])
ok("W2f Expiry watch list leaves 5; Marg watch keeps it", 5 not in [x["id"] for x in MH.rows_for_page(con)] and 5 in [x["id"] for x in MH.rows_for_page(con, all_rows=True)])
# W3 his three places
ok("W3 his red box + Hub line", "POWERGESIC 200 PATCH" in PA.box_html(con) and len([x for x in PA.needs_lines(con) if "POWERGESIC" in x["text"]]) == 1)
ok("W3b console count = the cases raised", con.execute(PA.CONSOLE_SQL).fetchone()[0] == NREAL)
# W4 once
r = PE.scan(con)
ok("W4 a second scan raises nothing", r["raised"] == 0 and len(q("SELECT 1 FROM pharm_alert WHERE kind='pack_edit'" + LIVE)) == NREAL and len(q("SELECT 1 FROM pack_edit_case")) == NREAL, r)
ok("W4b no second close of move 5", len(q("SELECT 1 FROM billwatch_act WHERE fkey='hand:5' AND id>?", (ACT0,))) == 1)
# W5 Noted settles
for (x,) in q("SELECT id FROM pharm_alert WHERE kind='pack_edit'" + LIVE):
    PA.note(con, x, "manoj")
ok("W5 Noted: gone from his places, settled", not PA.owner_open(con) and q("SELECT settled_how FROM pharm_alert WHERE id=?", (aid,)) == [("noted",)])

def snap(day, item, pk, n, qty=5):
    con.execute("INSERT OR REPLACE INTO stock_snapshot (as_on, item, qty, packing, pack_size, loaded_at, source) VALUES (?,?,?,?,?,?,?)",
                (day, item, qty, pk, n, "2026-12-09T10:00:00", "walk"))
def buy(day, item, sup="KEDAR PHARMA"):
    cols = {r[1]: (r[3], r[4]) for r in con.execute("PRAGMA table_info(purchase_line)")}
    v = dict(supplier_norm=sup, bill_no="W" + day, bill_date=day, month=day[:7], item=item, packing="1*10", qty=5, direction="PURCHASE",
             source_md5="walk_s1186")
    for c, (nn, dflt) in cols.items():
        if nn and dflt is None and c not in v and c != "id":
            v[c] = 0
    con.execute("INSERT INTO purchase_line (%s) VALUES (%s)" % (",".join(v), ",".join("?" * len(v))), tuple(v.values()))
# W6 an established medicine (made up), case 2
it2 = "ZZWALK CAPS"
buy("2026-09-20", it2); snap("07-12-2026", it2, "1*10", 10); snap("08-12-2026", it2, "1*15", 15)
r = PE.scan(con)
a2 = q("SELECT id, head_en FROM pharm_alert WHERE item=?", (it2,))
ok("W6 case 2 raised for him", r["raised"] == 1 and a2 and "established" in a2[0][1] and "10 → 15" in a2[0][1] and "Kedar" in a2[0][1], a2)
a2 = a2[0][0] if a2 else 0
st = PA.open_for(con, "amir")
ok("W6b Amir's Marg step, no button", len(st) == 1 and st[0]["need"] == "marg" and st[0]["btns"] == [] and "wapas 10" in st[0]["body_hi"])
ok("W6c his phone queued", bool(q("SELECT 1 FROM owner_notice WHERE key=?", ("pharm_alert:%d" % a2,))))
PA.load_kinds(con); t = PA.tick(con)
ok("W6d Marg not right yet: step stays", t["closed"] == 0 and len(PA.open_for(con, "amir")) == 1, t)
snap("09-12-2026", it2, "1*10", 10); snap("09-12-2026", it2 + " 15S", "1*15", 15)
t = PA.tick(con)
ok("W6e Marg right: Amir's step closed, alert settled", t["closed"] == 1 and q("SELECT settled_how FROM pharm_alert WHERE id=?", (a2,)) == [("all done",)], t)
r = PE.scan(con)
ok("W6f the old pack put back: recorded, no new alert", r["raised"] == 0 and len(q("SELECT 1 FROM pharm_alert WHERE item=?", (it2,))) == 1
   and q("SELECT case_no FROM pack_edit_case WHERE item=? AND day_to='2026-12-09'", (it2,)) == [(0,)], r["cases"])
# W7 no bill behind it, case 3 -- Ask Amir, then Accept on another
it3 = "ZZWALK GEL"
snap("07-12-2026", it3, "1*1", 1); snap("08-12-2026", it3, "1*2", 2)
it4 = "ZZWALK SYP"
snap("07-12-2026", it4, "1*1", 1); snap("08-12-2026", it4, "1*3", 3)
r = PE.scan(con)
a3 = q("SELECT id, owner_buttons FROM pharm_alert WHERE item=?", (it3,))
ok("W7 case 3: Accept / Ask Amir, no step", r["raised"] == 2 and a3 and "ask_amir" in a3[0][1] and not q("SELECT 1 FROM pharm_alert_step WHERE alert_id=?", (a3[0][0],)))
a3 = a3[0][0] if a3 else 0
okk, msg = PA.owner_action(con, a3, "ask_amir", "manoj")
okk2, msg2 = PA.owner_action(con, a3, "ask_amir", "manoj")
st = [s for s in PA.open_for(con, "amir") if s["alert_id"] == a3]
ok("W7b Ask Amir: one tap step for Amir, never two", okk and len(st) == 1 and st[0]["need"] == "tap" and msg2 == "Amir has it already.", (msg, msg2))
code, m = PA.tap(con, st[0]["id"] if st else 0, "checked", "amir", "amir")
ok("W7c Amir's tap settles it", code == 200 and q("SELECT settled_how FROM pharm_alert WHERE id=?", (a3,)) == [("all done",)])
a4 = q("SELECT id FROM pharm_alert WHERE item=?", (it4,))[0][0]
PA.owner_action(con, a4, "accept", "manoj")
ok("W7d Accept: settled, Amir never told", q("SELECT settled_how FROM pharm_alert WHERE id=?", (a4,)) == [("noted",)] and not q("SELECT 1 FROM pharm_alert_step WHERE alert_id=?", (a4,)))
# W8 switches
it5 = "ZZWALK DROPS"
snap("07-12-2026", it5, "1*1", 1); snap("08-12-2026", it5, "1*5", 5)
con.execute("UPDATE setting SET value='0' WHERE key='pack_edit.on'"); con.commit()
r0 = PE.scan(con)
con.execute("UPDATE setting SET value='1' WHERE key='pack_edit.on'"); con.execute("UPDATE setting SET value='0' WHERE key='alert.on'"); con.commit()
r1 = PE.scan(con)
held = not q("SELECT 1 FROM pack_edit_case WHERE item=?", (it5,))
con.execute("UPDATE setting SET value='1' WHERE key='alert.on'"); con.commit()
r2 = PE.scan(con)
ok("W8 off: nothing; road off: held, not recorded; on: raised", r0["seen"] == 0 and r1["raised"] == 0 and held and r2["raised"] == 1, (r0, r1, r2))
# W9 a label-only change, W10 before since
snap("07-12-2026", "ZZWALK LABEL", "200ML", 1); snap("08-12-2026", "ZZWALK LABEL", "200ML.", 1)
snap("10-09-2026", "ZZWALK OLD", "1*1", 1); snap("11-09-2026", "ZZWALK OLD", "1*4", 4)
r = PE.scan(con)
ok("W9 a label change and an edit before since raise nothing", r["raised"] == 0 and not q("SELECT 1 FROM pharm_alert WHERE item IN ('ZZWALK LABEL','ZZWALK OLD')"), r)
# W10 the road's other places untouched by the kind: the Hub and Aaj line read only open alerts
ok("W10 left open: only ZZWALK DROPS for him; nothing for the staff", [x["item"] for x in PA.owner_open(con)] == [it5] and not PA.open_for(con, "amir") and PA.line(con, "amir")["mine_open"] == 0)
n = sum(res); print("WALK %d/%d%s" % (n, len(res), (" (mutant %s)" % MUT) if MUT else ""))
sys.exit(0 if n == len(res) else 1)
