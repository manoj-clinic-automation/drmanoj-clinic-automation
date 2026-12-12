#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1242.py <from folder> <out folder> -- kit S1242_GAADIYAN_LINES: builds the three new files from the LIVE ones (md5-pinned) by exact,
counted edits. Refuses if a file is not at its pin or an anchor is not found exactly once.
  finance/month_jobs.py c8200bff : the line door answers n=0 while OFF (a door that says nothing is a fault on the list) and a 'text';
                                   the old Kaagaz door says 0 while the card is ON (its work is on the card).
  finance/aaj_duties.json 5c3247bc: darpan.vehicle_check silent while the card is ON; + darpan.gaadiyan (fetch) + manoj.gaadiyan (sql).
  finance/aaj_seed.py 91c9d3ef   : one block -- Darpan's 'गाड़ियाँ' line right after his Gaadi ki jaanch line."""
import hashlib, os, sys
SRC, DST = sys.argv[1], sys.argv[2]
ON_SQL = "COALESCE((SELECT s9.value FROM mj_setting s9 WHERE s9.key = 'gaadiyan.on' ORDER BY s9.id DESC LIMIT 1), '0')"


def rd(name, pin):
    b = open(os.path.join(SRC, name), "rb").read()
    if hashlib.md5(b).hexdigest()[:8] != pin:
        sys.exit("REFUSED: %s is %s, not the pinned %s" % (name, hashlib.md5(b).hexdigest()[:8], pin))
    return b.decode("utf-8")


def ed(t, a, b, name):
    if t.count(a) != 1:
        sys.exit("REFUSED: %s anchor found %d times: %r" % (name, t.count(a), a[:70]))
    return t.replace(a, b)


def wr(name, t):
    open(os.path.join(DST, name), "w", encoding="utf-8", newline="").write(t)
    print("made %s -> %s" % (name, hashlib.md5(t.encode("utf-8")).hexdigest()[:8]))


# ---- month_jobs.py
t = rd("month_jobs.py", "c8200bff")
t = ed(t, '            return _json_resp({"ok": True, "on": False})',
       '            return _json_resp({"ok": True, "on": False, "n": 0})          # S1242: a door that names no figure is a fault on the list', "month_jobs")
t = ed(t, '''                           "lines": lines, "url": GV})''',
       '''                           "lines": lines, "url": GV, "text": "गाड़ियाँ — " + " · ".join(lines) if lines else "गाड़ियाँ — सब हो गया"})''', "month_jobs")
t = ed(t, '''    due = [r for r in rows if r["due"]]
    n = len(due)''', '''    if gv_on(con):                                                     # S1242: with the vehicles card ON its PUCs are on the card
        return _json_resp({"ok": True, "open": 0, "text": "Kaagaz ki yaad: ab 'गाड़ियाँ' card par"})
    due = [r for r in rows if r["due"]]
    n = len(due)''', "month_jobs")
t += '''

# ================================================================ S1242_GAADIYAN_LINES (the Scan App's S679, 12-Dec-2026; K3 of the gaadiyan plan): the lines on the lists.
# Darpan's one 'गाड़ियाँ' line is aaj_duties.json's darpan.gaadiyan (kind fetch, this file's /gaadiyan/api/line: n and text); while the card
# is OFF the door says n=0 and the line stays hidden, and the old Gaadi ki jaanch / Kaagaz ki yaad lines carry on; once he switches it ON
# the old two go quiet (darpan.vehicle_check's SQL and the Kaagaz door read the same switch). His console: manoj.gaadiyan (kind sql on
# mj_gaadi_issue + the check not saved by the 3rd). Three counted edits above; nothing else in this file changed.
K_S1242 = "S1242"
'''
wr("month_jobs.py", t)

# ---- aaj_duties.json
t = rd("aaj_duties.json", "5c3247bc")
t = ed(t, "NOT EXISTS (SELECT 1 FROM mj_vehicle_check c WHERE c.month = (SELECT m FROM x)) THEN 1",
       "NOT EXISTS (SELECT 1 FROM mj_vehicle_check c WHERE c.month = (SELECT m FROM x)) AND %s <> '1' THEN 1" % ON_SQL, "aaj_duties")
MANOJ_SQL = ("WITH t(d) AS (SELECT date('now','localtime')), x(m) AS (SELECT strftime('%Y-%m', date((SELECT d FROM t), '+1 day', 'start of month', '-1 day'))) "
             "SELECT CASE WHEN " + ON_SQL + " = '1' THEN (SELECT COUNT(*) FROM mj_gaadi_issue WHERE fixed_at = '') + (CASE WHEN (SELECT d FROM t) >= "
             "date((SELECT m FROM x) || '-01', '+1 month', '+3 days') AND NOT EXISTS (SELECT 1 FROM mj_vehicle_check c WHERE c.month = (SELECT m FROM x)) "
             "THEN 1 ELSE 0 END) ELSE 0 END AS n, (SELECT MIN(substr(raised_at, 1, 10)) FROM mj_gaadi_issue WHERE fixed_at = '') AS since")
ROWS = ''',
  {
   "id": "darpan.gaadiyan",
   "person": "darpan",
   "kind": "fetch",
   "group": "open",
   "hi": "गाड़ियाँ",
   "en": "Darpan: his vehicles card -- the month's check, PUCs ending, services due, repairs and shortfalls (S1242; read from the card's own door; shown only while the card is ON)",
   "tile": "Gaadi ki jaanch",
   "door": "/finance/monthjobs/gaadiyan",
   "fetch": {"url": "/finance/monthjobs/gaadiyan/api/line", "field": "n", "text_field": "text"}
  },
  {
   "id": "manoj.gaadiyan",
   "person": "manoj",
   "kind": "sql",
   "group": "open",
   "allowed_days": 1,
   "hi": "Gaadiyan",
   "en": "Darpan's vehicles: {n} open -- repairs and shortfalls he reported, or the month's check not saved by the 3rd (since {since}). Opens his card; Fixed there (S1242)",
   "tile": "Gaadi ki jaanch",
   "door": "/finance/monthjobs/gaadiyan",
   "sql": %s,
   "ok_hi": "Gaadiyan: kuch nahi"
  }
 ]
}
''' % __import__("json").dumps(MANOJ_SQL, ensure_ascii=False)
t = ed(t, "\n  }\n ]\n}\n", "\n  }" + ROWS, "aaj_duties")
__import__("json").loads(t)
wr("aaj_duties.json", t)

# ---- aaj_seed.py
t = rd("aaj_seed.py", "91c9d3ef")
t = ed(t, "\n_s1185_place()\n# ---- S1185 end ---------------------------------------------------------------------------------------------------------------------------\n",
       "\n_s1185_place()\n# ---- S1185 end ---------------------------------------------------------------------------------------------------------------------------\n" + '''

# ---- S1242 (12-Dec-2026, the Scan App's session 679, kit S1242_GAADIYAN_LINES; D1370 -- PLANNED on board/_numbers planned_S678_gaadiyan) --
#  Darpan's one 'गाड़ियाँ' line, right after his Gaadi ki jaanch line. Decided by its duty in aaj_duties.json (kind 'fetch', the card's own door
#  /finance/monthjobs/gaadiyan/api/line, field n): hidden while the card is switched OFF; once ON, Gaadi ki jaanch and Kaagaz ki yaad go quiet.
def _s1242_place():
    p = next((x for x in PEOPLE if x.get("key") == "darpan"), None)
    if p is None:
        return
    ids = [ln.get("id") for ln in p["lines"]]
    if "darpan.gaadiyan" in ids:
        return
    p["lines"].insert(ids.index("darpan.vehicle_check") + 1 if "darpan.vehicle_check" in ids else len(ids),
                      {"id": "darpan.gaadiyan", "hi": "गाड़ियाँ",
                       "en": "One card for the vehicles: the month's check, PUCs ending, services due, repairs -- shown once the owner switches it on.",
                       "when": "comeup", "on": True, "opens": "Gaadi ki jaanch"})


_s1242_place()
# ---- S1242 end ---------------------------------------------------------------------------------------------------------------------------
''', "aaj_seed")
wr("aaj_seed.py", t)
