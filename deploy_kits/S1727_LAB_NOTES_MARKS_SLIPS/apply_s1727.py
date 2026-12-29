#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""apply_s1727.py <finance folder> <lab.db> <notes_s1727.json> [--write] -- the data step of S1727_LAB_NOTES_MARKS_SLIPS.
1. lab_note_fix: each of the 17 wordings saved on 24-Dec-2026 is replaced by the one of notes_s1727.json, as a PROPOSAL (Dr Bhawna's OK is asked afresh). A row is replaced only when
   the saved wording is the very one this kit was made from (md5); a wording changed since by hand is left alone and said. The old row stays, state 'replaced'.
2. the open centre / DTH entries joined by their slip (lab_collect.bill_links, the pages' own function): said here, with those left open.
--undo: the wordings of this kit that nobody has OK'd are taken back and the ones before them stand again (joined slips stay joined).
Nothing is written without --write. Run again: nothing more to do."""
import json
import os
import sqlite3
import sys

FIN, DB, SRC = sys.argv[1], sys.argv[2], sys.argv[3]
WRITE = "--write" in sys.argv
os.environ["LAB_DB"] = DB
sys.dont_write_bytecode = True
sys.path.insert(0, FIN)
import lab_journey as J                                                    # noqa: E402
import lab_report_check as RC                                              # noqa: E402

J.LAB_DB = DB
if WRITE:
    c = sqlite3.connect(DB, timeout=30)
else:
    a = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    c = sqlite3.connect(":memory:")
    a.backup(c)
    a.close()
if "--undo" in sys.argv:
    c.execute("BEGIN IMMEDIATE")
    n = 0
    for i, code, cid in c.execute("SELECT id, code, cid FROM lab_note_fix WHERE by_whom='S1727' AND state='proposed'").fetchall():
        o = c.execute("SELECT id, ok_by FROM lab_note_fix WHERE code=? AND cid=? AND id<? AND state='replaced' ORDER BY id DESC LIMIT 1", (code, cid, i)).fetchone()
        c.execute("UPDATE lab_note_fix SET state='dropped' WHERE id=?", (i,))
        if o:
            c.execute("UPDATE lab_note_fix SET state=? WHERE id=?", ("approved" if o[1] else "proposed", o[0]))
        n += 1
    c.commit()
    print("NOTES %d put back to the wording before" % n)
    raise SystemExit(0)
want = json.load(open(SRC, encoding="utf-8"))
now = dict(((n["code"], n["cid"]), n) for n in RC.notes(c))
done = same = left = 0
c.execute(RC.SCHEMA)
c.commit()
c.execute("BEGIN IMMEDIATE")
for w in want:
    k = (w["code"], w["cid"])
    cur = c.execute("SELECT id, proposed, state, by_whom FROM lab_note_fix WHERE code=? AND cid=? AND state IN ('proposed','approved') ORDER BY id DESC LIMIT 1", k).fetchone()
    if k not in now or cur is None:
        left += 1
        print("  left alone: %s %s (not in Labmate's list, or no saved wording)" % k)
    elif cur[1] == w["text"] and cur[3] == "S1727":
        same += 1
    elif RC.md5(cur[1]) != w["was"]:
        left += 1
        print("  left alone: %s %s (its wording was changed since)" % k)
    else:
        c.execute("UPDATE lab_note_fix SET state='replaced' WHERE id=?", (cur[0],))
        c.execute("INSERT INTO lab_note_fix (code, cid, cname, now_md5, proposed, by_whom, at, state) VALUES (?,?,?,?,?,?,?,'proposed')",
                  (k[0], k[1], now[k]["name"], RC.md5(now[k]["text"]), w["text"], "S1727", J.stamp()))
        done += 1
c.commit()
print("NOTES %d replaced, %d as wanted already, %d left alone" % (done, same, left))
import lab_collect as LC                                                   # noqa: E402
q = "SELECT id, kind, day, slip_no FROM lab_collect WHERE kind<>'home' AND state IN ('here','sent') AND cancelled_at IS NULL"
was = c.execute(q).fetchall()
LC.bill_links(c)
open_now = c.execute(q).fetchall()
for r in was:
    if r not in open_now:
        s = c.execute("SELECT s.day, s.lab_no FROM lab_collect k JOIN lab_sample s ON s.id=k.sample_id WHERE k.id=?", (r[0],)).fetchone()
        print("  joined: entry %d, slip %s -> %s" % (r[0], r[3], "Lab No. %s of %s" % (s[1], s[0]) if s else "its bill"))
print("SLIPS %d joined, %d still open: %s" % (len(was) - len(open_now), len(open_now), ", ".join("%d (%s, %s)" % (r[0], r[1], r[2]) for r in open_now) or "none"))
c.close()
