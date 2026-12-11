#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1217.py -- S1217_PHARM_SCANS_IST (F-2107): exact, counted edits on scanapp_home.py's FROM bytes -> the TO file.

    python3 -B make_s1217.py <from dir (the live assetapp)> <to dir>

FROM pin: scanapp_home.py (S1216's TO). created_at is SQLite UTC: the Sanjeevni scans page and the All-scans tile now read it +330 minutes
(asset_register S737's rule, clinic_papers.MONTH_OF's): the time shown, the day it is listed under, the month it falls in, 'today'.
E1 the marker . E2 the IST today . E3 the tile's count . E4 the page's today . E5 the query . E6 the month . E7 the day and the time.
"""
import hashlib
import os
import sys

FROM, TO = sys.argv[1], sys.argv[2]
PINS = {"scanapp_home.py": "9b10768b"}                              # S1216's TO, live 17:43 IST 11-Dec
EDITS = (
    ("E1", 'VERSION = "S1216"\n', 'VERSION = "S1216"\nFIX = "S1217"                                                         # S1217 (F-2107): created_at read +330 minutes (IST)\n'),
    ("E2", '\n\ndef _role(u):\n', '''\n\ndef _ist_today(db):
    """IST's today (S1217): the walk's made-up day, else SQLite's own clock + 330 minutes (S737's rule; the box runs in UTC)."""
    if TODAY:
        return TODAY
    try:
        return datetime.date.fromisoformat(db.execute("SELECT date('now','+330 minutes')").fetchone()[0])
    except (sqlite3.Error, TypeError, ValueError):
        return datetime.date.today()


def _role(u):\n'''),
    ("E3", '''db.execute("SELECT COUNT(*) FROM bills WHERE substr(created_at,1,10)=? AND dup_of IS NULL", (_today().isoformat(),))''',
           '''db.execute("SELECT COUNT(*) FROM bills WHERE date(created_at,'+330 minutes')=? AND dup_of IS NULL", (_ist_today(db).isoformat(),))'''),
    ("E4", '''def pharm_view(db, span="this", only=""):\n    today = _today()\n''', '''def pharm_view(db, span="this", only=""):\n    today = _ist_today(db)\n'''),
    ("E5", '''db.execute("SELECT * FROM bills WHERE lane='pharmacy' ORDER BY created_at DESC, id DESC")''',
           '''db.execute("SELECT *, datetime(created_at,'+330 minutes') AS s1217_ist FROM bills WHERE lane='pharmacy' ORDER BY created_at DESC, id DESC")'''),
    ("E6", '''if want and (r.get("created_at") or "")[:7] != want:''', '''if want and (r.get("s1217_ist") or "")[:7] != want:'''),
    ("E7", '''out.append({"id": r["id"], "day": (r.get("created_at") or "")[:10], "hm": (r.get("created_at") or "")[11:16],''',
           '''out.append({"id": r["id"], "day": (r.get("s1217_ist") or "")[:10], "hm": (r.get("s1217_ist") or "")[11:16],'''),
)
raw = open(os.path.join(FROM, "scanapp_home.py"), "rb").read()
if hashlib.md5(raw).hexdigest()[:8] != PINS["scanapp_home.py"]:
    sys.exit("STOP: scanapp_home.py is %s, not its FROM pin %s" % (hashlib.md5(raw).hexdigest()[:8], PINS["scanapp_home.py"]))
s = raw.decode("utf-8")
for name, old, new in EDITS:
    c = s.count(old)
    if c != 1:
        sys.exit("STOP: %s: %r found %d times" % (name, old[:70], c))
    s = s.replace(old, new)
os.makedirs(TO, exist_ok=True)
open(os.path.join(TO, "scanapp_home.py"), "wb").write(s.encode("utf-8"))
print("scanapp_home.py %s -> %s" % (PINS["scanapp_home.py"], hashlib.md5(s.encode("utf-8")).hexdigest()[:8]))
