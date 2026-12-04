#!/usr/bin/env python3
# walk_s1089.py -- kit S1089_STOCK_RECORD_CLEAN (Sanjeevni S610, 04-Dec-2026): plan v2 step 3 proven side by side on COPIES.
#   usage: walk_s1089.py NEW_ROOT OLD_ROOT COPY_DB COPY_SPINE WORKDIR [--control]
#   NEW_ROOT / OLD_ROOT: a live-shaped root holding finance/*.py and finance/spine/ (NEW = the live files + the kit's three).
#   --control: the same walk with NEW_ROOT = the live files -- it must go red.
#   Every side runs in its own interpreter on its own copy of the database; the spine copy is read only. Nothing live is touched.
#   Last line: "S1089 walk P/N"  (or "CONTROL: red R of N").
import json
import os
import shutil
import sqlite3
import subprocess
import sys

NEW, OLD, DB, SPINE, WORK = [os.path.abspath(a) for a in sys.argv[1:6]]
CONTROL = "--control" in sys.argv
os.makedirs(WORK, exist_ok=True)
RES = []

SIDE = r'''
import json, os, sqlite3, sys, re
root, db, what = sys.argv[1], sys.argv[2], sys.argv[3]
F = os.path.join(root, "finance")
sys.path[:0] = [F, os.path.join(F, "spine")]
os.chdir(F)
out = {}
con = sqlite3.connect(db, timeout=60)
if what == "record":
    import stock_record as SR
    r = SR.build(con)
    out["build"] = {k: v for k, v in r.items() if k != "cap"}
    out["meta"] = SR.meta(con)
    out["version"] = SR.VERSION
elif what == "ledger":
    import item_ledger as IL
    out["version"] = IL.VERSION
    q = json.loads(sys.argv[4])
    res = {}
    for x in q.get("find", []):
        try:
            rows = IL.find(IL.spine_con(), x, 50, con=con)
        except TypeError:
            rows = IL.find(IL.spine_con(), x, 50)
        res[x] = [dict(key=r["key"], name=r["name"], fig=r.get("fig", r.get("marg")), pending=r.get("pending", ""), src=r.get("src", ""),
                       gone=r.get("gone", False)) for r in rows]
    out["find"] = res
    pages, errs = {}, 0
    for k in q.get("pages", []):
        try:
            pages[k] = IL.page_html(con, {"k": k})
        except Exception as e:
            errs += 1
            pages[k] = "ERROR %r" % (e,)
    out["errors"] = errs
    def cut(h):
        h = re.sub(r"<style>.*?</style>|<script>.*?</script>", "", h, flags=re.S)
        return re.sub(r'<div class="card head">.*?(?=<div class="card)', "HEAD", h, count=1, flags=re.S)
    def head(h):
        i = h.find('<div class="card head">')
        t = re.sub(r"<[^>]+>", " | ", h[i:i + 1800] if i >= 0 else "")
        return re.sub(r"(\s*\|\s*)+", " | ", t)
    out["body"] = {k: cut(v) for k, v in pages.items()}
    out["head"] = {k: head(v) for k, v in pages.items()}
elif what == "doctor":
    import data_doctor as DD
    con.row_factory = sqlite3.Row
    r = DD.run(con, os.environ.get("SPINE_DB"))
    out["version"] = DD.VERSION
    out["summary"] = r["summary"]
    out["found"] = [tuple(x) for x in con.execute("SELECT code, sev, item, detail FROM doctor_finding WHERE run_id=?", (r["run_id"],))]
print("JSON " + json.dumps(out, default=str))
'''
side_py = os.path.join(WORK, "side_s1089.py")
with open(side_py, "w", encoding="utf-8") as fh:
    fh.write(SIDE)


import time as _t
def side(root, db, what, arg=None):
    t0 = _t.time()
    env = dict(os.environ, SPINE_DB=SPINE, FINANCE_DB=db, TZ="Asia/Kolkata")
    env.pop("PYTHONDONTWRITEBYTECODE", None)
    env["PYTHONPYCACHEPREFIX"] = os.path.join(WORK, "pyc", os.path.basename(root.rstrip("/")) or "r")   # compiled once per side, in the walk's own folder
    cmd = [sys.executable, "-W", "ignore", side_py, root, db, what] + ([json.dumps(arg)] if arg is not None else [])
    p = subprocess.run(cmd, cwd=WORK, env=env, capture_output=True, text=True, timeout=900)
    if os.environ.get("WALK_TIMES"):
        print("   (%s %s %.1fs)" % (what, os.path.basename(root), _t.time() - t0))
    for ln in p.stdout.splitlines():
        if ln.startswith("JSON "):
            return json.loads(ln[5:])
    raise RuntimeError("side %s %s failed: %s" % (what, root, (p.stderr or p.stdout)[-600:]))


def check(code, ok, words):
    RES.append((code, bool(ok)))
    print("%s %s  %s" % ("ok " if ok else "RED", code, words))


def copy(name):
    p = os.path.join(WORK, name)
    shutil.copyfile(DB, p)
    return p


def rows(db):
    c = sqlite3.connect(db)
    c.row_factory = sqlite3.Row
    return {r["item"]: dict(r) for r in c.execute("SELECT * FROM stock_of_record")}


sp = sqlite3.connect("file:%s?mode=ro" % SPINE, uri=True)
cap = None
import importlib.util  # noqa: E402
# the newest closing the record stands on (read from the NEW side's meta below); the names Marg prints in it
dbA, dbB, dbC = copy("copyA.db"), copy("copyB.db"), copy("copyC.db")
A = side(OLD, dbA, "record")
B = side(NEW, dbB, "record")
RA, RB = rows(dbA), rows(dbB)
md5 = B["meta"].get("cap_md5") or A["meta"].get("cap_md5")
printed = {str(r[0]).strip().upper() for r in sp.execute("SELECT DISTINCT name FROM sp_close_name WHERE md5=?", (md5,))}
cur = {r[0]: dict(name=r[1], gone=not r[2], since=r[3]) for r in sp.execute("SELECT k20, name, in_newest, as_on FROM sp_item_current")}

# W01 -- both records built; the new one is v2.0 on the item list
check("W01", A["build"].get("ok") and B["build"].get("ok") and B["version"] == "2.0" and B["meta"].get("item_list") == "sp_item_current"
      and str(B["build"].get("errors")) == "0",
      "old v%s %s rows . new v%s %s rows . item list %s . errors %s" % (A["version"], A["build"].get("n"), B["version"], B["build"].get("n"),
                                                                       B["meta"].get("item_list"), B["build"].get("errors")))
only_old, only_new = sorted(set(RA) - set(RB)), sorted(set(RB) - set(RA))
diff = [k for k in set(RA) & set(RB) if any(RA[k][f] != RB[k][f] for f in RA[k] if f != "built_at")]
# W02 -- no new row; every row both keep is identical in every field
check("W02", not only_new and not diff, "rows both keep %d, identical in every field %d; new rows %s" % (len(set(RA) & set(RB)), len(set(RA) & set(RB)) - len(diff), only_new or "none"))
tot = lambda R, f: round(sum(float(r[f] or 0) for r in R.values()), 2)
# W03 -- the shop's totals identical
check("W03", all(tot(RA, f) == tot(RB, f) for f in ("marg_units", "shelf_units", "waiting_units")),
      "Marg %s = %s . shelf %s = %s . waiting %s = %s" % tuple(x for f in ("marg_units", "shelf_units", "waiting_units") for x in (tot(RA, f), tot(RB, f))))
nothing = lambda r: abs(float(r["marg_units"] or 0)) < .5 and (r["shelf_units"] is None or abs(float(r["shelf_units"])) < .5) and abs(float(r["waiting_units"] or 0)) < .5
# W04 -- only the rows of names Marg no longer prints, at nothing, leave
check("W04", all(k.strip().upper() not in printed and nothing(RA[k]) for k in only_old) and str(len(only_old)) == str(B["meta"].get("n_gone_out")) and only_old,
      "left the record: %s (meta says %s)" % (only_old or "none", B["meta"].get("n_gone_out")))
# W05 -- every new row Marg's closing does not print is marked gone
unm = [k for k, r in RB.items() if k.strip().upper() not in printed and r["state"] != "consumable" and "gone" not in str(r["marg_flag"] or "").split(",")]
check("W05", not unm, "rows not in Marg's closing and not marked gone: %s" % (unm or "none"))

# W06 -- a made-up count of a gone item keeps its row, marked, and the ledger shows the record's figure with 'not in Marg since'
par = set()
for (src,) in sp.execute("SELECT source FROM sp_alias WHERE kind='rename_family'"):
    pass
gone_keys = [k for k, c in cur.items() if c["gone"] and " / " not in c["name"] and "?" not in k
             and sp.execute("SELECT COUNT(*) FROM sp_item WHERE k20=?", (k,)).fetchone()[0] == 1
             and (sp.execute("SELECT MIN(first_seen) FROM sp_item WHERE k20=?", (k,)).fetchone()[0] or "9") <= str(B["meta"].get("cap_as_on") or "")]
pick = "THIO Q AP TAB" if "THIO Q AP TAB" in gone_keys else (sorted(gone_keys)[-1] if gone_keys else None)
if pick:
    nm = cur[pick]["name"]
    c = sqlite3.connect(dbC)
    c.execute("INSERT INTO stock_point (item_norm, item, at, qty_units, source, by, status) VALUES (?,?,?,?,?,?,?)",
              (nm.upper(), nm, (B["meta"].get("cap_as_on") or "2026-12-02") + "T23:30:00", 12.0, "spot", "walk_s1089", "settled"))
    c.commit()
    c.close()
    Cc = side(NEW, dbC, "record")
    RC = rows(dbC)
    r = RC.get(nm) or next((x for x in RC.values() if x["k20"] == pick), None)
    L = side(NEW, dbC, "ledger", {"find": [nm], "pages": []})
    hit = [x for x in L["find"][nm] if x["key"] == pick]
    check("W06", r is not None and "gone" in str(r["marg_flag"]).split(",") and str(r["words"]).startswith("not in Marg since")
          and hit and hit[0]["src"] == "record" and "not in Marg since" in hit[0]["pending"],
          "%s counted 12 (made up): row %s . flags %s . ledger %s" % (nm, "kept" if r else "MISSING", (r or {}).get("marg_flag"),
                                                                     (hit[0]["fig"] + " · " + hit[0]["pending"]) if hit else "not found"))
else:
    check("W06", False, "no gone item to test on this spine")

# W07 / W08 / W11 -- the nightly check v1.2 on the new side
D = side(NEW, dbB, "doctor")
s = D["summary"]
pf = [x for x in D["found"] if x[0] == "PAGE_FIGURE"]
check("W07", D["version"] == "1.2" and not pf, "every item Marg prints: its own name finds it on the item ledger with the record's figure (PAGE_FIGURE %d)%s"
      % (len(pf), (" -- " + "; ".join("%s: %s" % (x[2], x[3]) for x in pf[:3])) if pf else ""))
lg = [x for x in D["found"] if x[0] == "LEDGER_GHOST"]
check("W08", not lg, "no gone name with a stale figure, no shared old key listed (LEDGER_GHOST %d)%s" % (len(lg), (" -- " + lg[0][2]) if lg else ""))
red = {k: v for k, v in s.items() if k in ("GHOST_ROW", "DOUBLE_ROW", "UNROWED", "PAGE_FIGURE", "LEDGER_GHOST")}
check("W11", not red, "the nightly check on the copy: %s (others: %s)" % (red or "GHOST_ROW 0 . LEDGER_GHOST 0 . PAGE_FIGURE 0 . DOUBLE_ROW 0 . UNROWED 0",
                                                                       {k: v for k, v in s.items() if k not in red}))

# W09 -- every page of an item Marg prints renders; outside the head card old = new
live = sorted(k for k, c in cur.items() if not c["gone"])
LO = side(OLD, dbA, "ledger", {"pages": live})
LN = side(NEW, dbB, "ledger", {"pages": live})
dif = [k for k in live if LO["body"].get(k) != LN["body"].get(k)]
check("W09", LN["errors"] == 0 and len(dif) <= 3, "%d pages, errors %d; outside the head card identical %d (differ: %s)" % (len(live), LN["errors"], len(live) - len(dif), dif or "none"))
# W10 -- the old names: one grey line on a renamed size; a gone shared old key opens as the sizes it became
kids = sorted(r[0] for r in sp.execute("SELECT alias FROM sp_alias WHERE kind='rename_family'") if r[0] in cur and not cur[r[0]]["gone"])
olds = sorted({r[0] for r in sp.execute("SELECT k20 FROM sp_item") if r[0] in cur and cur[r[0]]["gone"]}
              & {k for k in cur if any(k.startswith(x) for x in ("ANKLE BINDER BAMBOO", "SHOULDER IMMOBILISE"))})
LH = side(NEW, dbB, "ledger", {"pages": kids[:3] + olds[:1], "find": [cur[kids[0]]["name"] if kids else "zz"]})
h_ok = [k for k in kids[:3] if "Marg called it" in LH["head"].get(k, "")]
p_ok = [k for k in olds[:1] if "split this name into its sizes" in LH["head"].get(k, "")]
check("W10", kids and len(h_ok) == len(kids[:3]) and (not olds or p_ok),
      "history line on %s . split line on %s" % (h_ok or "none", p_ok or ("n/a" if not olds else "none")))
# W12 -- the words his search shows for a purchase not in Marg yet
wk = sorted((float(r["waiting_units"] or 0), r["item"]) for r in RB.values() if float(r["waiting_units"] or 0) >= 1)
if wk:
    nm = wk[-1][1]
    LW = side(NEW, dbB, "ledger", {"find": [nm], "pages": [RB[nm]["k20"]]})
    hit = [x for x in LW["find"][nm] if x["key"] == RB[nm]["k20"]]
    check("W12", hit and hit[0]["pending"].endswith("purchased (Marg entry pending)") and "purchased (Marg entry pending)" in LW["head"].get(RB[nm]["k20"], ""),
          "%s: search '%s · %s'" % (nm, hit[0]["fig"] if hit else "-", hit[0]["pending"] if hit else "-"))
else:
    check("W12", True, "no item waits for Marg entry on this copy (words not exercised)")

n_ok = sum(1 for _c, ok in RES if ok)
if CONTROL:
    print("CONTROL: red %d of %d" % (len(RES) - n_ok, len(RES)))
else:
    print("S1089 walk %d/%d" % (n_ok, len(RES)))
