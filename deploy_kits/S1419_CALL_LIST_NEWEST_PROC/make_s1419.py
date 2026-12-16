#!/usr/bin/env python3
"""make_s1419.py <old dir> <new dir> -- S1419: processor.py 64824680 and calls_staff.py 5845d03b, patched by counted anchors (each exactly once)."""
import hashlib, sys
O, N = sys.argv[1:3]
FROM = {"processor.py": "6482468094101fc6e15fdf4af6662544", "calls_staff.py": "5845d03bf2522f4a71fcd6ca4b6f2b71"}
def load(n):
    b = open(O + "/" + n, "rb").read(); assert hashlib.md5(b).hexdigest() == FROM[n], n; return b.decode("utf-8")
def rep(s, a, b):
    nl = "\r\n" if "\r\n" in s else "\n"; a, b = a.replace("\n", nl), b.replace("\n", nl); assert s.count(a) == 1, (s.count(a), a[:90]); return s.replace(a, b)
p = load("processor.py")
p = rep(p, """    #     room is left under 120 is back-filled with the OLDEST Probable Dropouts
    #     (drip). When winnable alone >= 120, dropouts get zero room and the
""", """    #     room is left under 120 is back-filled with the NEWEST Probable Dropouts
    #     (S1419, the owner 16-Dec-2026 17:20: the recent ones were never called --
    #     it was the OLDEST until then); a patient sent back to staff (reinstated)
    #     keeps his place before them. When winnable alone >= 120, dropouts get zero room and the
""")
p = rep(p, """                    # room left after winnable → drip in OLDEST dropouts (most overdue)
""", """                    # room left after winnable → the patients sent back to staff, then the NEWEST dropouts (S1419)
""")
p = rep(p, """                            return int(float(str(v or 0).strip() or 0))
                        except Exception:
                            return 0
                    if len(_drop):
                        _drop = _drop.assign(_od=_drop["Days_Overdue"].map(_od)) \\
                                     .sort_values("_od", ascending=False, kind="stable") \\
                                     .drop(columns=["_od"])
""", """                            return int(float(str(v).strip()))
                        except Exception:
                            return 10 ** 6          # S1419: no days written = last, never first
                    if len(_drop):
                        _drop = _drop.assign(_od=_drop["Days_Overdue"].map(_od),
                                             _owed=[0 if str(f) in _reins_ids else 1 for f in _drop["Followup_ID"]]) \\
                                     .sort_values(["_owed", "_od"], ascending=[True, True], kind="stable") \\
                                     .drop(columns=["_od", "_owed"])
""")
open(N + "/processor.py", "wb").write(p.encode("utf-8"))

c = load("calls_staff.py")
c = rep(c, """
ONE PAGE, SIX TABS, for the phone staff""", """
S1419_CALL_LIST_NEWEST_PROC (the parent, S726, 16-Dec-2026; the owner 17:11: "Shavez also calls the procedure patients, the procedures which were done
yesterday", 17:20: fix it): the logins of PORTAL_STAFF_CALLS_PROCEDURE (default "shavez") see yesterday's procedure patients as a group of their own, first
among the follow-ups. They are read from patient_visit (had_procedure, the last day with visits before today, at most 3 days back: Saturday's on Monday).
The follow-up feed could not give them: it counted the procedure's own visit as 'came', and an afternoon export put today's procedures in their place.

ONE PAGE, SIX TABS, for the phone staff""")
c = rep(c, """CALL_AGAIN_H_DEFAULT = 2.0
""", """KIT_S1419 = "S1419_CALL_LIST_NEWEST_PROC"
PROC_DEFAULT = "shavez"           # S1419: the logins that call yesterday's procedure patients
PROC_GROUP = "Procedure call-back"
PROC_BACK_DAYS = 3
CALL_AGAIN_H_DEFAULT = 2.0
""")
c = rep(c, """    rr.update({"band": CC.fu_band(int(r.get("age") or 0)), "group\"""", """    rr.update({"band": r.get("band") or CC.fu_band(int(r.get("age") or 0)), "group\"""")
c = rep(c, """GROUP_NAMES = {"probable dropout\"""", """def calls_proc(key):
    \"\"\"Does this login call yesterday's procedure patients? (PORTAL_STAFF_CALLS_PROCEDURE, a comma list of first names)\"\"\"
    v = str(_cfg("PORTAL_STAFF_CALLS_PROCEDURE", PROC_DEFAULT) or "")
    return bool(key) and key in [re.sub(r"[^a-z]", "", x.strip().lower()) for x in v.split(",")]


def proc_rows(today, pats, fin_db=None):
    \"\"\"S1419: the patients of the last day with visits before today (at most PROC_BACK_DAYS back) who had a procedure, as follow-up rows; one who is
    back in the clinic today is left out. finance.db read only. Raises when it cannot be read -- the caller says so, never an empty list in its place.\"\"\"
    c = sqlite3.connect("file:%s?mode=ro" % (fin_db or CC._ro().rc.FINANCE_DB), uri=True, timeout=3)
    try:
        day = (c.execute("SELECT MAX(substr(visit_date,1,10)) FROM patient_visit WHERE substr(visit_date,1,10)>=? AND substr(visit_date,1,10)<?",
                         ((today - _dt.timedelta(days=PROC_BACK_DAYS)).isoformat(), today.isoformat())).fetchone() or [None])[0]
        ids = [r[0] for r in c.execute("SELECT DISTINCT clinic_id FROM patient_visit WHERE substr(visit_date,1,10)=? AND UPPER(TRIM(COALESCE(had_procedure,''))) "
                                       "IN ('Y','YES','TRUE','1') ORDER BY clinic_id", (day or "",))]
        back = {CC._cid_key(r[0]) for r in c.execute("SELECT clinic_id FROM patient_visit WHERE substr(visit_date,1,10)=?", (today.isoformat(),))}
    finally:
        c.close()
    by = {}
    for ph, p in sorted(pats.items(), key=lambda x: x[1].get("last_visit") or ""):
        if p.get("cid"):
            by[CC._cid_key(p["cid"])] = (ph, p)         # a clinic ID on two numbers: the one seen last
    out, dd = [], _dt.date.fromisoformat(day) if day else None
    for i in ids:
        k = CC._cid_key(str(i or "").strip())
        if not k or k in back:
            continue
        ph, p = by.get(k) or ("", {})
        out.append({"band": "proc", "section": PROC_GROUP, "dd": dd, "age": (today - dd).days, "phone": ph, "name": p.get("name") or "Patient",
                    "dx": p.get("dx") or "", "cid": str(i).strip()})
    return out


GROUP_NAMES = {"probable dropout\"""")
c = rep(c, """    fu = [r for r in fu if r not in back]
""", """    fu = [r for r in fu if r not in back]
    proc = [r for r in fu if r.get("band") == "proc"]    # S1419
    fu = [r for r in fu if r.get("band") != "proc"]
    if proc or d.get("proc_ok") is False:
        pd_ = proc[0].get("due") if proc else ""
        add("proc", "Procedures — yesterday" if not pd_ or (_dt.date.fromisoformat(today) - _dt.date.fromisoformat(pd_)).days == 1 else "Procedures — " + _day_h(pd_), "vi", proc,
            fig.get("proc"), warn="" if d.get("proc_ok") is not False else "Yesterday's procedure patients could not be read just now - try again in a few minutes.")
""")
c = rep(c, """    out["fig"] = s1405_figures(fu)
    for band in fu.get("bands") or []:
""", """    out["fig"] = s1405_figures(fu)
    bands = list(fu.get("bands") or [])
    if calls_proc(key):                                  # S1419: before the rest, so a patient on both lists is called once, for his procedure
        try:
            pr = proc_rows(today, pats, fin_db)
            bands.insert(0, ("proc", "", "", pr))
            cs = [calls_of(r["phone"])[0] if r["phone"] else [] for r in pr]
            rt = [any(x["answered"] for x in y) for y in cs]
            out["fig"]["proc"] = [sum(rt), sum(1 for y, a in zip(cs, rt) if a or any(x["direction"] == "Out" for x in y)), len(pr)]
        except Exception as _e_s1419:                    # noqa: BLE001
            out["proc_ok"] = False
            print("calls_staff: yesterday's procedures failed: %r" % (_e_s1419,), file=sys.stderr)
    for band in bands:
""")
c = rep(c, """                if evening and CC.fu_band(age) == "grace":
""", """                if evening and rr["band"] == "grace":
""")
c = rep(c, """import re
import sys
import time
""", """import re
import sqlite3
import sys
import time
""")
open(N + "/calls_staff.py", "wb").write(c.encode("utf-8"))
print({n: hashlib.md5(open(N + "/" + n, "rb").read()).hexdigest() for n in FROM})
