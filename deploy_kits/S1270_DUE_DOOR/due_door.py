#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""due_door.py -- S1270_DUE_DOOR (Scan App S689, 13-Dec-2026).
The owner's pick 16:4x IST 13-Dec ('Due list for console'), answering the parent's ask messages/parent_S682_K3_scanapp (K3 of the
console build, session 688): 'a READ-ONLY door (JSON) of your due items and any staff-handed lines (who, what, due, page URL)'.

WHAT IT IS
    A NEW file. Nothing imports it; the scan app's running pages do not change and the service is not restarted. It is read the
    S1079 way (as owner_console.py already reads rm.py and staff_jobs.py): loaded by path under a private name, the asset database
    opened READ-ONLY (sqlite mode=ro), no Flask request. It never writes the database: a write on a mode=ro connection fails,
    and is reported as that source's fault, never hidden. (SQLite itself keeps the database's own -wal / -shm beside it, as every
    reader of a WAL database does; the files it loads are loaded with bytecode writing off. A caller loading THIS file by path
    turns bytecode writing off itself, as S1079 does.)
    It answers with the Scan App's OWN rules, never a copy of them: renewals_one.py, licences.py and staff_jobs.py are loaded by
    path (private names, no .pyc) and their own functions decide -- is_licence, meta, due_rows, state_of, groups_for, pending,
    nopaper_map, open_followups, staff_jobs.summary / switch_on / open_problems.

THE DOOR
    import (the parent's way):   mod = <due_door.py loaded by path>;  out = mod.due_items(db)      db = assets.db opened mode=ro
                                 or simply  out = mod.read()          (opens /root/assetapp/assets.db read-only itself)
    command line:                python3 /root/assetapp/due_door.py --json            the whole answer as JSON
                                 python3 /root/assetapp/due_door.py                   one line of counts
                                 options: --db PATH . --role owner|manager . --today YYYY-MM-DD
    The answer (JSON-safe):
      {"ok": true, "door": "S1270", "today": "yyyy-mm-dd", "at": "yyyy-mm-dd HH:MM IST", "role": "owner",
       "sources": [{"key": "licences"|"renewals"|"rm"|"staff_jobs", "ok": bool, "n": int, "note": "...", "error": "..."}],
       "items": [{"source", "ref", "kind", "what", "group", "due", "days", "state", "who", "staff", "since", "url", "note"}]}
      kind   licence . renewal . upkeep . followup . papers . staff_job . battery_problem
      state  'red' (overdue, or a licence inside 30 days, or a staff job late) . 'amber' (inside its reminder time, or a staff
             job due now) . 'todo' (a follow-up or the papers line -- no date)
      who    login names: 'manoj' . 'shavez' . 'sukhveer' (whoever the scan app itself reminds; a staff job's own login)
      staff  true only for a line handed to staff (Sukhveer's jobs) -- the console's 'Waiting on staff'; the rest is 'Due soon'
      due    the expiry / deadline date (yyyy-mm-dd), '' for 'todo'; days = days left (negative = overdue), null for 'todo'
      since  a staff job: when it became due (yyyy-mm-dd HH:MM); '' otherwise
      url    this site's own page, a path ('/scanapp/...') -- the act door's own rule
      ref    stable per line ('licence:47', 'renewal:12', 'rm:30', 'followup:3', 'papers', 'sj:count:2026-12', 'battery:5')
    Each source is read on its own: one that fails says ok false with its error; the others still answer ('Sources: N of M').
    Who sees what: role 'owner' everything; 'manager' (Shavez) without the owner-only groups (Personal, Vehicle) -- the
    renewals page's own rule.
WHAT IS IN IT
    licences   every open licence (the licences page's own test) inside its reminder time; red inside 30 days or past. A row
               made by Repair & maintenance (source rm / rm_log) is never a licence unless the owner gave it licence settings
               (the page's own test misses rm_log -- review of S1270). Shown to the manager only while the licences page is
               open to him (lic.on), as the page itself; while it is off, his licence rows come as renewals, as /renewals shows.
    renewals   every other open renewal inside its reminder time, up to 45 days past (the 08:42 mail's own list)
    rm         the renewals made by Repair & maintenance (repeat upkeep, a service log's next due) -- the same list, its own source
    papers     ONE line: licences with no paper yet (the 'Papers to upload' box's count); follow-up notes, one line each
    staff_jobs Sukhveer's jobs due now or late (only while the owner's switch sj.on is ON); open battery problems for the owner
"""
import datetime
import importlib.util
import json
import os
import re
import sqlite3
import sys

VERSION = "S1270"
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS_DB = os.environ.get("DUE_DOOR_ASSETS_DB", os.path.join(HERE, "assets.db"))
SITE = "/scanapp"
SOURCES = ("licences", "renewals", "rm", "staff_jobs")
RM_SOURCES = ("rm", "rm_log")
TODAY = None                                      # the walk sets a made-up day here (yyyy-mm-dd)
_IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
_MODS = {}
_DIGITS = re.compile(r"\d{5,}")


def _load(name):
    """The Scan App's own file, loaded by path under a private name: never left in sys.modules, no .pyc written."""
    path = os.path.join(HERE, name + ".py")
    key = (name, path, os.path.getmtime(path))
    if key in _MODS:
        return _MODS[key]
    spec = importlib.util.spec_from_file_location("s1270_due_%s" % name, path)
    if spec is None or spec.loader is None:
        raise FileNotFoundError(path)
    mod = importlib.util.module_from_spec(spec)
    was = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = was
    for k in [k for k in _MODS if k[0] == name]:
        _MODS.pop(k, None)
    _MODS[key] = mod
    return mod


def _today():
    if TODAY:
        return datetime.date.fromisoformat(TODAY)
    return datetime.datetime.now(_IST).date()


def _rules(on):
    """renewals_one + licences wired as licences.init wires them (Sanjeevni a group; RN set) -- on the private copies only."""
    ro = _load("renewals_one")
    lic = _load("licences")
    if "Sanjeevni" not in ro.GROUPS:
        ro.GROUPS = tuple(ro.GROUPS) + ("Sanjeevni",)
    lic.RN = ro
    ro.TODAY = on.isoformat()
    lic.TODAY = on.isoformat()
    return ro, lic


def _is_licence(db, lic, r, role):
    """The licences page's own test, less the rows Repair & maintenance made (rm / rm_log) unless they carry licence settings."""
    if (r["source"] or "") in RM_SOURCES:
        try:
            if db.execute("SELECT 1 FROM lic_meta WHERE item_id=?", (r["id"],)).fetchone() is None:
                return False
        except sqlite3.Error:
            return False
    return lic.is_licence(db, r, role)


def _mask_all(items):
    """Every line's words through the Scan App's own mask (5+ digits -> the last 4; a vehicle number -> its last 4)."""
    try:
        m = _load("renewals_one").mask
    except Exception:                                                # noqa: BLE001
        def m(x):
            return _DIGITS.sub(lambda g: "\u2026" + g.group(0)[-4:], str(x or ""))
    for it in items:
        it["what"] = m(it["what"])
        it["note"] = m(it["note"])
    return items


def _item(**kw):
    it = {"source": "", "ref": "", "kind": "", "what": "", "group": "", "due": "", "days": None, "state": "", "who": ["manoj"],
          "staff": False, "since": "", "url": SITE + "/", "note": ""}
    it.update(kw)
    it["what"] = str(it["what"] or "")[:160]
    it["note"] = str(it["note"] or "")[:200]
    return it


def _who_licence(m, grp, ro):
    who = []
    if m.get("remind_mk"):
        who.append("manoj")
    if m.get("remind_sh") and grp not in ro.OWNER_ONLY:
        who.append("shavez")
    return who or ["manoj"]


def _who_renewal(grp, ro):
    return ["manoj"] if grp in ro.OWNER_ONLY else ["manoj", "shavez"]


def _has_paper(db, ro, r, m):
    """The licences page's own paper test (paper_state without its links): a kept paper, or a scan on the joined asset."""
    if ro.paper_of(db, r["id"]) is not None:
        return True
    if m.get("asset_id"):
        try:
            a = db.execute("SELECT id FROM attachments WHERE entity='asset' AND entity_id=? LIMIT 1", (m["asset_id"],)).fetchone()
        except sqlite3.Error:
            a = None
        return a is not None
    return False


def src_licences(db, role, on):
    ro, lic = _rules(on)
    out = []
    if role != "owner" and not lic.may_use(db, role):
        return out, set(), "the licences page is off for this login (lic.on)"
    fu = {}
    for f in lic.open_followups(db):
        fu.setdefault(f["item_id"], []).append(f)
    npi = lic.nopaper_map(db, "item")
    no_paper = 0
    seen = set()
    for r in db.execute("SELECT * FROM renewal_item WHERE closed=0 ORDER BY expires_on, what").fetchall():
        if not _is_licence(db, lic, r, role):
            continue
        seen.add(r["id"])
        m = lic.meta(db, r)
        if not _has_paper(db, ro, r, m) and r["id"] not in npi:
            no_paper += 1
        d = ro.days_left(r["expires_on"], on)
        remind = int(r["remind_days"] or 45)
        st = "red" if d <= 30 else ("amber" if d <= remind else "")
        notes = "; ".join(str(f["text"]) for f in fu.get(r["id"], []))
        if st:
            out.append(_item(source="licences", ref="licence:%d" % r["id"], kind="licence", what=r["what"], group=r["grp"],
                             due=r["expires_on"], days=d, state=st, who=_who_licence(m, r["grp"], ro),
                             url="%s/licences/%d" % (SITE, r["id"]), note=("Follow up: " + notes) if notes else ""))
        else:
            for f in fu.get(r["id"], []):
                out.append(_item(source="licences", ref="followup:%d" % f["id"], kind="followup", what="Follow up: %s" % r["what"],
                                 group=r["grp"], state="todo", url="%s/licences/%d" % (SITE, r["id"]), note=f["text"]))
    npp = lic.nopaper_map(db, "pending")
    pend = [p for p in lic.pending(db, role) if p["id"] not in npp]
    n_up = no_paper + len(pend)
    if n_up:
        out.append(_item(source="licences", ref="papers", kind="papers", state="todo", url="%s/licences" % SITE,
                         what="Licence papers to upload: %d" % n_up,
                         note="%d licence%s without a paper . %d still to add" % (no_paper, "" if no_paper == 1 else "s", len(pend))))
    return out, seen, ""


def src_renewals(db, role, on, licence_ids):
    """(renewals, rm) -- the 08:42 mail's own list (due_rows), the licences left out, each group as the renewals page allows."""
    note = ""
    try:
        ro, lic = _rules(on)
    except Exception as ex:                                          # noqa: BLE001 -- licences.py down: renewals still answer
        ro, lic = _load("renewals_one"), None
        ro.TODAY = on.isoformat()
        note = "licences.py not read (%s) -- a licence may show here as a renewal" % type(ex).__name__
    groups = set(ro.groups_for(role))
    ren, rmx = [], []
    for r, d in ro.due_rows(db, on):
        if r["grp"] not in groups or r["id"] in licence_ids:
            continue                                                 # only what the licences source listed; the rest stays a renewal
        st = ro.state_of(d, int(r["remind_days"]))
        if not st:
            continue
        is_rm = (r["source"] or "") in RM_SOURCES
        url = "%s/rm/vehicles" % SITE if r["grp"] == "Vehicle" else ("%s/rm" % SITE if is_rm else "%s/renewals" % SITE)
        it = _item(source="rm" if is_rm else "renewals", ref="%s:%d" % ("rm" if is_rm else "renewal", r["id"]),
                   kind="upkeep" if is_rm else "renewal", what=r["what"], group=r["grp"], due=r["expires_on"], days=d, state=st,
                   who=_who_renewal(r["grp"], ro), url=url)
        (rmx if is_rm else ren).append(it)
    return ren, rmx, note


def src_staff_jobs(db, role, on):
    sj = _load("staff_jobs")
    sj.TODAY = TODAY                              # the real clock unless a walk set a made-up day (a staff deadline has an hour)
    sj.NOW = None
    if not sj.switch_on(db):
        return [], "switched off (sj.on) -- nothing handed to staff yet"
    out = []
    for name in sj.staff_names(db):
        for s in sj.summary(db, name)["states"]:
            if s["state"] not in ("due", "late"):
                continue
            j = s["job"]
            out.append(_item(source="staff_jobs", ref="sj:%s:%s" % (j["key"], s["period"]), kind="staff_job",
                             what="%s: %s" % (sj.STAFF_NAME.get(name, name.title()), j.get("title_en") or j["key"]),
                             group="Clinic", due=s["deadline"].date().isoformat(), days=(s["deadline"].date() - on).days,
                             state="red" if s["state"] == "late" else "amber", who=[name], staff=True,
                             since=s["start"].strftime("%Y-%m-%d %H:%M"), url="%s/staff-jobs" % SITE))
    for p in sj.open_problems(db):
        if p.get("owner_only") and role != "owner":
            continue
        out.append(_item(source="staff_jobs", ref="battery:%d" % p["id"], kind="battery_problem",
                         what="Battery problem: %s" % p["place"], group="Clinic", state="red", who=["manoj"],
                         url="%s/staff-jobs" % SITE, note="%s (%s, %s)" % (p["note"] or "", p["by"], p["day"])))
    return out, ""


def due_items(db, role="owner", on=None):
    """The whole answer. db: the asset database (opened mode=ro by the caller, or by read()). Never raises for a source's fault."""
    on = on or _today()
    role = role if role in ("owner", "manager") else "manager"
    try:
        db.row_factory = sqlite3.Row
    except Exception:                                                # noqa: BLE001
        pass
    res = {k: {"key": k, "ok": False, "n": 0, "note": "", "error": ""} for k in SOURCES}
    items = []
    lic_ids = set()
    try:
        got, lic_ids, note = src_licences(db, role, on)
        items += got
        res["licences"].update(ok=True, n=len(got), note=note)
    except Exception as ex:                                          # noqa: BLE001
        res["licences"]["error"] = ("%s: %s" % (type(ex).__name__, ex))[:200]
    try:
        ren, rmx, note = src_renewals(db, role, on, lic_ids)
        items += ren + rmx
        res["renewals"].update(ok=True, n=len(ren), note=note)
        res["rm"].update(ok=True, n=len(rmx))
    except Exception as ex:                                          # noqa: BLE001
        for k in ("renewals", "rm"):
            res[k]["error"] = ("%s: %s" % (type(ex).__name__, ex))[:200]
    try:
        got, note = src_staff_jobs(db, role, on)
        items += got
        res["staff_jobs"].update(ok=True, n=len(got), note=note)
    except Exception as ex:                                          # noqa: BLE001
        res["staff_jobs"]["error"] = ("%s: %s" % (type(ex).__name__, ex))[:200]
    _mask_all(items)
    rank = {"red": 0, "amber": 1, "todo": 2}
    items.sort(key=lambda x: (rank.get(x["state"], 3), x["due"] or "9999-99-99", x["what"]))
    return {"ok": True, "door": VERSION, "today": on.isoformat(),
            "at": datetime.datetime.now(_IST).strftime("%Y-%m-%d %H:%M IST"), "role": role,
            "sources": [res[k] for k in SOURCES], "items": items}


def read(db_path=None, role="owner", on=None):
    """Open the asset database READ-ONLY and answer; a database that cannot be opened -> ok false, every source down."""
    path = db_path or ASSETS_DB
    try:
        db = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=5)
    except sqlite3.Error as ex:
        return {"ok": False, "door": VERSION, "error": "the asset database could not be opened: %s" % ex,
                "sources": [{"key": k, "ok": False, "n": 0, "note": "", "error": "no database"} for k in SOURCES], "items": []}
    try:
        return due_items(db, role, on)
    finally:
        db.close()


def summary_line(out):
    if not out.get("ok"):
        return "DUE DOOR: DOWN -- %s" % out.get("error", "")
    srcs = " . ".join("%s %s %d" % (s["key"], "ok" if s["ok"] else "FAULT", s["n"]) for s in out["sources"])
    up = sum(1 for s in out["sources"] if s["ok"])
    return "DUE DOOR %s: %d items (red %d . amber %d . todo %d) . sources %d of %d . %s" % (
        out["door"], len(out["items"]), sum(1 for i in out["items"] if i["state"] == "red"),
        sum(1 for i in out["items"] if i["state"] == "amber"), sum(1 for i in out["items"] if i["state"] == "todo"),
        up, len(out["sources"]), srcs)


def main(argv):
    global TODAY
    db_path, role, as_json = None, "owner", False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--json":
            as_json = True
        elif a == "--db" and i + 1 < len(argv):
            i += 1
            db_path = argv[i]
        elif a == "--role" and i + 1 < len(argv):
            i += 1
            role = argv[i]
        elif a == "--today" and i + 1 < len(argv):
            i += 1
            TODAY = argv[i]
        else:
            print("usage: due_door.py [--json] [--db PATH] [--role owner|manager] [--today YYYY-MM-DD]", file=sys.stderr)
            return 2
        i += 1
    out = read(db_path, role)
    print(json.dumps(out, ensure_ascii=False, indent=1) if as_json else summary_line(out))
    return 0 if out.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
