#!/usr/bin/env python3
"""live_s1210.py <lab.db> -- kit S1210 [5/6]: after the first reader pass, the clinic-ID column and today's counts against
the live lab.db -- COUNTS ONLY, never an ID or a name. Exit 0 = every line holds. MIN_CID (env, default 20: the owner's
check page showed bracketed clinic IDs on many of the last 14 days' names)."""
import json
import os
import sqlite3
import sys

c = sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True, timeout=60)
one = lambda sql: c.execute(sql).fetchone()[0]                                         # noqa: E731
bad = []
if "clinic_id" not in [r[1] for r in c.execute("PRAGMA table_info(bills)")]:
    print("RED bills has no clinic_id column")
    sys.exit(1)
n = one("SELECT COUNT(*) FROM bills")
cid = one("SELECT COUNT(*) FROM bills WHERE clinic_id IS NOT NULL")
odd = one("SELECT COUNT(*) FROM bills WHERE clinic_id IS NOT NULL AND (clinic_id GLOB '*[^0-9]*' OR clinic_id='')")
miss = one("SELECT COUNT(*) FROM bills WHERE clinic_id IS NULL AND name GLOB '*([0-9]*)*'")
err = one("SELECT COUNT(*) FROM copies WHERE status='error'")
idx = one("SELECT COUNT(*) FROM sqlite_master WHERE type='index' AND name='bills_cid'")
if cid < int(os.environ.get("MIN_CID", 20)):
    bad.append("clinic IDs found %d" % cid)
if odd:
    bad.append("%d clinic IDs that are not plain numbers" % odd)
if err:
    bad.append("copies in error %d" % err)
if not idx:
    bad.append("no index bills_cid")
hp = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "reader_health.json")
try:
    t = json.load(open(hp)).get("today") or {}
except (OSError, ValueError):
    t = {}
if not t or "patients" not in t:
    bad.append("reader_health.json has no 'today' block")
print("LIVE bills %d . clinic ID %d . a bracket with digits but no ID taken %d . copies in error %d . today %s" % (
    n, cid, miss, err, json.dumps(t, sort_keys=True)))
if bad:
    print("RED " + " . ".join(bad))
    sys.exit(1)
print("GREEN")
