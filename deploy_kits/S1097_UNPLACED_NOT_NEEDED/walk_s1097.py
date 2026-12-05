"""walk_s1097 -- kit S1097_UNPLACED_NOT_NEEDED. Made-up statement files (names invented, no account numbers) on a COPY of the database;
packs.py's own functions; packs.html's script parsed by node when node is there. Prints pass / fail only.
Usage: walk_s1097.py <finance code dir> <db> <side> <scratch dir>"""
import os
import re
import sqlite3
import subprocess
import sys

code, dbsrc, side, tmpd = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3], os.path.abspath(sys.argv[4])
sys.path.insert(0, code)
os.chdir(code)
work = os.path.join(tmpd, "walk1097_%s.db" % side)
_s = sqlite3.connect("file:%s?mode=ro" % dbsrc, uri=True)
con = sqlite3.connect(work)
_s.backup(con)
_s.close()
con.row_factory = sqlite3.Row
res = []


def ok(name, cond):
    res.append(bool(cond))
    print("%s  %s" % ("PASS" if cond else "FAIL", name))


try:
    import packs as P
    P.ensure(con)
    slot = con.execute("SELECT id FROM stmt_slot ORDER BY id LIMIT 1").fetchone()[0]

    def add(name, slot_id=None, locked=0, unlocked="", rs=None):
        return con.execute("INSERT INTO stmt_file (drive_id, name, folder, subfolder, slot_id, read_status, fetched_at, locked, unlocked_path, note) "
                           "VALUES (?,?,?,?,?,?,?,?,?,?)", ("walk1097_" + name, "walk1097 %s.pdf" % name, "bank", "", slot_id, rs,
                                                            "2026-12-05 21:00:00", locked, unlocked, "walk: unplaced")).lastrowid
    a = add("open")
    b = add("placed", slot_id=slot, rs="read")
    c = add("closed", locked=1)
    d = add("opened", locked=1, unlocked="/tmp/walk1097.pdf")
    con.commit()
    ids = lambda: {u["id"] for u in P.unplaced(con)}          # noqa: E731
    ok("W01 the open file is offered before the tap", a in ids())
    body, code_ = P.set_aside(con, a, False, "walk", "not needed (unplaced)")
    rs = con.execute("SELECT read_status FROM stmt_file WHERE id=?", (a,)).fetchone()[0]
    ok("W02 'Not needed' sets an open unplaced file aside (%s)" % code_, code_ == 200 and rs == P.SET_ASIDE)
    ok("W03 it is no longer offered", a not in ids())
    files, aside = P._locked_list(con)
    ok("W04 it is listed with the set-aside files, not with the locked ones", a in {x["id"] for x in aside} and a not in {x["id"] for x in files})
    body, code_ = P.set_aside(con, a, True, "walk")
    rs = con.execute("SELECT read_status FROM stmt_file WHERE id=?", (a,)).fetchone()[0]
    ok("W05 one tap puts it back: offered again, read again on the next run", code_ == 200 and rs is None and a in ids())
    body, code_ = P.set_aside(con, b, False, "walk")
    rs = con.execute("SELECT read_status FROM stmt_file WHERE id=?", (b,)).fetchone()[0]
    ok("W06 a file on the shelf is never set aside (%s)" % code_, code_ == 400 and rs == "read")
    body, code_ = P.set_aside(con, c, False, "walk")
    rs = con.execute("SELECT read_status FROM stmt_file WHERE id=?", (c,)).fetchone()[0]
    ok("W07 a closed locked file: S503's set-aside as before", code_ == 200 and rs == P.SET_ASIDE)
    files, aside = P._locked_list(con)
    ok("W08 the closed locked file is listed once", [x["id"] for x in aside].count(c) == 1)
    body, code_ = P.set_aside(con, d, False, "walk")
    files, aside = P._locked_list(con)
    ok("W09 an opened locked file, unplaced: set aside and listed (%s)" % code_, code_ == 200 and d in {x["id"] for x in aside})
    ok("W10 no name in the list carries six digits", not any(re.search(r"\d{6,}", x["name"]) for x in aside))
    h = open(os.path.join(code, "packs.html"), encoding="utf-8").read()
    ok("W11 the page: 'Not needed' on each unplaced row and its two-tap function", "notNeeded('+x.id+',this)" in h and "function notNeeded(fid,b)" in h
       and "confirm(" not in h.split("function notNeeded", 1)[-1].split("function assign", 1)[0])
    js = "\n".join(re.findall(r"<script>(.*?)</script>", h, re.S))
    if js and subprocess.run(["sh", "-c", "command -v node"], capture_output=True).returncode == 0:
        p = os.path.join(tmpd, "packs1097_%s.js" % side)
        open(p, "w").write(js)
        r = subprocess.run(["node", "--check", p], capture_output=True, text=True)
        ok("W12 the page's script parses", r.returncode == 0)
except Exception as ex:                                    # noqa: BLE001
    import traceback
    traceback.print_exc()
    ok("the walk ran to its end (%s)" % type(ex).__name__, False)
print("RESULT %s %d/%d" % (side, sum(res), len(res)))
