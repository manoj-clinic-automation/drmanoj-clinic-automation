# fix_k2.py -- S1068_RM_UPKEEP: exact counted edits on rm.py (FROM = S1059's 360c5de8, live since 10:05 IST 02-Dec)
import hashlib, sys
p = sys.argv[1]
raw = open(p, "rb").read()
if hashlib.md5(raw).hexdigest()[:8] != "360c5de8":
    sys.exit("STOP: rm.py is not S1059's 360c5de8")
s = raw.decode("utf-8")
def ed(a, b):
    global s
    c = s.count(a)
    if c != 1:
        sys.exit("STOP: %r x%d" % (a[:70], c))
    s = s.replace(a, b)

ed('''VERSION = "S1059"
''', '''VERSION = "S1059"
K2 = "S1068"                  # S1068_RM_UPKEEP: a repeating job is ONE item on the Renewals list (renewals_one's own functions)
''')
ed('''    "CREATE TABLE IF NOT EXISTS rm_audit(id INTEGER PRIMARY KEY, at TEXT NOT NULL, who TEXT, job_id INTEGER, action TEXT NOT NULL, detail TEXT)",
)
TABLES = ("rm_job", "rm_job_paper", "rm_person", "rm_contact", "rm_msg", "rm_audit")''',
'''    "CREATE TABLE IF NOT EXISTS rm_audit(id INTEGER PRIMARY KEY, at TEXT NOT NULL, who TEXT, job_id INTEGER, action TEXT NOT NULL, detail TEXT)",
    # S1068: a repeating job <-> its item on the Renewals list (renewal_item); one live link per job; a link moves when the item is renewed
    "CREATE TABLE IF NOT EXISTS rm_renewal(id INTEGER PRIMARY KEY, job_id INTEGER NOT NULL, item_id INTEGER NOT NULL, made_at TEXT, "
    "voided_at TEXT NOT NULL DEFAULT '')",
    "CREATE UNIQUE INDEX IF NOT EXISTS rm_renewal_live ON rm_renewal(job_id) WHERE voided_at=''",
)
TABLES = ("rm_job", "rm_job_paper", "rm_person", "rm_contact", "rm_msg", "rm_audit", "rm_renewal")''')
# the machine list: real machines only (no licence / document record, no consumable)
ed('''    try:
        if owner:
            rows = db.execute("SELECT a.id, a.name FROM assets a WHERE COALESCE(a.status,'Active')<>'Retired' ORDER BY lower(a.name)").fetchall()
        else:
            rows = db.execute("SELECT a.id, a.name FROM assets a JOIN locations l ON l.id=a.location_id WHERE a.hidden=0 "
                              "AND l.visibility='general' AND COALESCE(a.status,'Active')<>'Retired' ORDER BY lower(a.name)").fetchall()
        return [(r[0], r[1]) for r in rows]
    except sqlite3.Error:
        return []''', '''    real = ("COALESCE(a.status,'Active') NOT IN ('Retired','Sold') AND COALESCE(a.category,'')<>'Document / Licence' "
            "AND COALESCE(a.kind,'Asset')<>'Consumable'")                  # S1068: real machines only (his 10:0x read: licences were offered)
    try:
        if owner:
            rows = db.execute("SELECT a.id, a.name FROM assets a WHERE " + real + " ORDER BY lower(a.name)").fetchall()
        else:
            rows = db.execute("SELECT a.id, a.name FROM assets a JOIN locations l ON l.id=a.location_id WHERE a.hidden=0 "
                              "AND l.visibility='general' AND " + real + " ORDER BY lower(a.name)").fetchall()
        return [(r[0], r[1]) for r in rows]
    except sqlite3.Error:
        return []''')
# the sync
ed('''# ---------------------------------------------------------------------------------------------- writing a job''', '''# ---------------------------------------------------------------------------------------------- S1068: upkeep on the Renewals list
RGROUP = {"clinic": "Clinic", "mk": "Personal", "nk": "NK Pathology"}


def _ro():
    m = sys.modules.get("renewals_one")
    return m if (m is not None and hasattr(m, "add_item") and hasattr(m, "renew_item")) else None


def _open_item(db, iid):
    """The open item a link leads to: itself, or the one a person's 'Mark renewed' replaced it with (followed, never overruled)."""
    for _i in range(60):
        if not iid:
            return None
        r = db.execute("SELECT * FROM renewal_item WHERE id=?", (iid,)).fetchone()
        if r is None:
            return None
        if not r["closed"]:
            return r
        iid = r["replaced_by"]
    return None


def _close_item(ro, db, it, why):
    db.execute("UPDATE renewal_item SET closed=1, closed_at=? WHERE id=? AND closed=0", (ro.now_s(), it["id"]))
    _audit(db, None, "renewal_closed", {"item": it["id"], "why": why})


def sync_renewals(db):
    """A job with 'repeat every N months', a date of work and no live 'Done again' job after it = ONE open item on the Renewals list:
    what = the job's name, group Clinic / Personal (Dr MK) / NK Pathology, expires on the next due date, every N months, source 'rm'.
    A 'Done again' job renews its predecessor's item (renewals_one.renew_item: the old row closed as history, a new one opened). A
    'Mark renewed' a person taps on the Renewals page is followed -- its date stands. Repeat removed, or the job voided -> the item
    R&M made is closed. Idempotent; no commit (the caller's transaction). Returns the number of items made or renewed."""
    ro = _ro()
    if ro is None:
        return 0
    n = 0
    live = {j["id"]: j for j in db.execute("SELECT * FROM rm_job WHERE voided_at=''").fetchall()}
    succ = {}
    for j in live.values():
        if j["again_of"]:
            succ.setdefault(j["again_of"], []).append(j["id"])
    want = {jid: j for jid, j in live.items() if j["repeat_months"] and j["work_date"] and jid not in succ}
    links = {r["job_id"]: r for r in db.execute("SELECT * FROM rm_renewal WHERE voided_at=''").fetchall()}
    for jid, l in links.items():                                     # 1. a link no longer wanted
        if jid in want or any(x in want for x in succ.get(jid, [])):
            continue                                                 #    (a 'Done again' job wanted after it takes the item over)
        it = _open_item(db, l["item_id"])
        if it is not None and (it["source"] or "") == "rm":
            _close_item(ro, db, it, "%s: no repeat now, voided, or done again without repeat" % job_no(jid))
        db.execute("UPDATE rm_renewal SET voided_at=? WHERE id=?", (_now(), l["id"]))
    for jid, j in want.items():                                      # 2. every wanted job has its one open item
        due = add_months(j["work_date"], j["repeat_months"])
        grp = RGROUP.get(j["for_whom"] or "", "Clinic")
        l = links.get(jid)
        if l is not None:
            it = _open_item(db, l["item_id"])
            if it is not None:
                if it["id"] != l["item_id"]:                         # a person's 'Mark renewed' on the Renewals page: follow it
                    db.execute("UPDATE rm_renewal SET item_id=? WHERE id=?", (it["id"], l["id"]))
                elif (it["source"] or "") == "rm" and (it["expires_on"], int(it["every_months"] or 0), it["grp"]) != (due, int(j["repeat_months"]), grp):
                    db.execute("UPDATE renewal_item SET expires_on=?, every_months=?, grp=? WHERE id=? AND closed=0",
                               (due, int(j["repeat_months"]), grp, it["id"]))      # the job card's own date / repeat / For whom changed
                    _audit(db, jid, "renewal_changed", {"item": it["id"], "expires_on": due, "every": j["repeat_months"], "grp": grp})
                continue
            db.execute("UPDATE rm_renewal SET voided_at=? WHERE id=?", (_now(), l["id"]))
        prev = links.get(j["again_of"]) if j["again_of"] else None
        pit = _open_item(db, prev["item_id"]) if prev is not None else None
        who = "R&M %s" % job_no(jid)
        if pit is not None and due >= ro.today().isoformat():
            nid = ro.renew_item(db, pit["id"], due, who=who, source="rm", renewed_on=j["work_date"])
            if (pit["grp"], int(pit["every_months"] or 0)) != (grp, int(j["repeat_months"])):
                db.execute("UPDATE renewal_item SET grp=?, every_months=? WHERE id=?", (grp, int(j["repeat_months"]), nid))
            what = "renewed"
        else:
            if pit is not None:                                      # the next due is already past: the old row closed, a new one opened
                _close_item(ro, db, pit, "%s done again (its next due already past)" % job_no(jid))
            nid = ro.add_item(db, j["title"] or j["what"] or TRADE_WORD.get(j["trade"], "") or "Upkeep", grp, due,
                              every_months=int(j["repeat_months"]),
                              note="Repair & maintenance %s%s" % (job_no(jid), (" · " + j["place"]) if j["place"] else ""), source="rm", who=who)
            if pit is not None:
                db.execute("UPDATE renewal_item SET replaced_by=? WHERE id=?", (nid, pit["id"]))
            what = "added"
        if prev is not None:
            db.execute("UPDATE rm_renewal SET voided_at=? WHERE id=? AND voided_at=''", (_now(), prev["id"]))
        db.execute("INSERT INTO rm_renewal(job_id, item_id, made_at) VALUES(?,?,?)", (jid, nid, _now()))
        _audit(db, jid, "renewal_" + what, {"item": nid, "expires_on": due, "grp": grp})
        n += 1
    return n


def sync_safe(db):
    """sync_renewals inside a savepoint: a failure undoes only its own writes and never refuses the save around it."""
    try:
        db.execute("SAVEPOINT rm_s1068")
    except sqlite3.Error:
        return 0
    try:
        n = sync_renewals(db)
        db.execute("RELEASE SAVEPOINT rm_s1068")
        return n
    except Exception as ex:                                          # noqa: BLE001
        try:
            db.execute("ROLLBACK TO SAVEPOINT rm_s1068")
            db.execute("RELEASE SAVEPOINT rm_s1068")
        except sqlite3.Error:
            pass
        print("S1068 renewals sync: %s" % ex, file=sys.stderr)
        return 0


def _state(db):
    """After a commit: the health page's renewals file refreshed, as renewals_one does at every change (best effort)."""
    ro = _ro()
    try:
        if ro is not None and hasattr(ro, "write_state"):
            ro.write_state(db)
    except Exception as ex:                                          # noqa: BLE001
        print("S1068 renewals state: %s" % ex, file=sys.stderr)


def renewal_of(db, jid):
    l = db.execute("SELECT item_id FROM rm_renewal WHERE job_id=? AND voided_at=''", (jid,)).fetchone()
    return _open_item(db, l[0]) if l else None


# ---------------------------------------------------------------------------------------------- writing a job''')
# hooks: desk (inside its transaction), new job, card save, void, first entries, mount
ed('''    conf = _confirm_line(db, jid, None, fields, owner)
    if conf:
        db.execute("UPDATE rm_job SET confirm=? WHERE id=?", (conf, jid))
    return "Job %s made." % job_no(jid), jid''', '''    conf = _confirm_line(db, jid, None, fields, owner)
    if conf:
        db.execute("UPDATE rm_job SET confirm=? WHERE id=?", (conf, jid))
    sync_safe(db)                                                     # S1068
    return "Job %s made." % job_no(jid), jid''')
ed('''            conf = _confirm_line(db, jid, None, fields, owner)
            if conf:
                db.execute("UPDATE rm_job SET confirm=? WHERE id=?", (conf, jid))
            db.commit()
            flash("Job %s made." % job_no(jid))''', '''            conf = _confirm_line(db, jid, None, fields, owner)
            if conf:
                db.execute("UPDATE rm_job SET confirm=? WHERE id=?", (conf, jid))
            sync_safe(db)                                             # S1068
            db.commit()
            _state(db)
            flash("Job %s made." % job_no(jid))''')
ed('''            if "for_whom" in ch:
                for _l, b in here:
                    _place_paper(db, b, ch["for_whom"])
            db.commit()''', '''            if "for_whom" in ch:
                for _l, b in here:
                    _place_paper(db, b, ch["for_whom"])
            sync_safe(db)                                             # S1068
            db.commit()
            _state(db)''')
ed('''    _audit(db, jid, "job_voided", {})
    db.commit()''', '''    _audit(db, jid, "job_voided", {})
    sync_safe(db)                                                     # S1068: its Renewals item closed
    db.commit()
    _state(db)''')
ed('''                update_job(ar_db, jid, {"title": FIRST["title"], "what": FIRST["what"], "repeat_months": int(FIRST["repeat"]), "note": FIRST["note"]}, True)''',
   '''                update_job(ar_db, jid, {"title": FIRST["title"], "what": FIRST["what"], "repeat_months": int(FIRST["repeat"]), "note": FIRST["note"]}, True)
                sync_safe(ar_db)                                      # S1068 (when its kit is live): Genset service on the Renewals list''')
ed('''    app, cr = ar.app, ar.checker_required
    app.add_url_rule("/rm", "s1059_rm", cr(_gate(page_main)))''', '''    app, cr = ar.app, ar.checker_required
    try:                                                              # S1068: at start, the Renewals list brought level (idempotent)
        _c = sqlite3.connect(ar.DB_PATH, timeout=3)
        _c.row_factory = sqlite3.Row
        try:
            if _ro() is not None and sync_safe(_c):
                _c.commit()
        finally:
            _c.close()
    except Exception as _ex:                                          # noqa: BLE001 -- 'locked' at a busy start: the next save levels it
        print("S1068 start sync: %s" % _ex, file=sys.stderr)
    app.add_url_rule("/rm", "s1059_rm", cr(_gate(page_main)))''')
# the main page: each upkeep line says it is on Renewals; the add-upkeep line
ed('''<td>{{dmy(u.last)}} ({% for l, b in u.papers %}{{b.stamp_no}}{% endfor %})</td><td><b>{{dmy(u.due)}}</b>{% if u.due < today %} <span class="bdg amber">overdue</span>{% endif %}</td>''',
   '''<td>{{dmy(u.last)}} ({% for l, b in u.papers %}{{b.stamp_no}}{% endfor %})</td><td><b>{{dmy(u.due)}}</b>{% if u.due < today %} <span class="bdg amber">overdue</span>{% endif %}{% if ren.get(u.j.id) %}<div class=sub>on Renewals{% if ren[u.j.id].expires_on != u.due %} — Mark renewed there: {{dmy(ren[u.j.id].expires_on)}}{% endif %}</div>{% endif %}</td>''')
ed('''{% else %}<p class=muted style="margin:10px 16px">None yet. Set “Repeat every N months” on a job card.</p>{% endif %}</section>''',
   '''{% else %}<p class=muted style="margin:10px 16px">None yet. Set “Repeat every N months” on a job card.</p>{% endif %}
<p class=sub style="margin:8px 16px">Each line is also one item on the <a href="{{url_for('renewals')}}">Renewals</a> list; a new job of the same kind moves its date forward. Add upkeep (water-tank cleaning, AC service, fire-extinguisher refill …): <a href="{{url_for('s1059_job_new')}}">+ New job</a> with “Repeat every N months”.</p></section>''')
ed('''    return AR.page(MAIN_TPL, tot=tot, open=opn, months=sorted(months.values(), key=lambda m: m["ym"], reverse=True), up=up,''',
   '''    ren = {}
    for u in up:
        try:
            it = renewal_of(db, u["j"]["id"])
        except sqlite3.Error:
            it = None
        if it is not None:
            ren[u["j"]["id"]] = it
    return AR.page(MAIN_TPL, tot=tot, open=opn, months=sorted(months.values(), key=lambda m: m["ym"], reverse=True), up=up, ren=ren,''')
# CLI
ed('''    elif len(sys.argv) >= 3 and sys.argv[1] == "--first":''', '''    elif len(sys.argv) >= 3 and sys.argv[1] == "--sync":
        # the installer's step: run beside the app (the real app loaded, so renewals_one is mounted), the Renewals list brought level
        import os
        os.environ["ASSETS_DB"] = sys.argv[2]
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import asset_register as _a                                   # noqa: F401
        M = sys.modules.get("rm")
        if M is None or not getattr(M, "MOUNTED", False) or M._ro() is None:
            print("renewals sync NOT run: rm.py or renewals_one.py not mounted")
        else:
            c = sqlite3.connect(sys.argv[2], timeout=20)
            c.row_factory = sqlite3.Row
            try:
                M.ensure(c)
                k = M.sync_safe(c)
                c.commit()
                M._state(c)
                n = c.execute("SELECT COUNT(*) FROM rm_renewal r JOIN renewal_item i ON i.id=r.item_id WHERE r.voided_at='' AND i.closed=0").fetchone()[0]
                print("renewals sync: %d made or renewed now . %d R&M upkeep item(s) open on the Renewals list" % (k, n))
            finally:
                c.close()
    elif len(sys.argv) >= 3 and sys.argv[1] == "--first":''')
# ---- cold review (S1068) ------------------------------------------------------------------------------------------------------
# R1: a 'Done again' job supersedes only once it has a date of work (until then the upkeep stays on Renewals)
ed('''    for j in live.values():
        if j["again_of"]:
            succ.setdefault(j["again_of"], []).append(j["id"])''', '''    for j in live.values():
        if j["again_of"] and j["work_date"]:                         # a 'Done again' job not yet dated supersedes nothing (review R1)
            succ.setdefault(j["again_of"], []).append(j["id"])''')
# R3: one job's unreadable date never stops the others
ed('''    for jid, j in want.items():                                      # 2. every wanted job has its one open item
        due = add_months(j["work_date"], j["repeat_months"])''', '''    for jid, j in sorted(want.items(), key=lambda kv: (kv[1]["work_date"] or "", kv[0])):   # 2. every wanted job: its one open item
        try:
            due = add_months(j["work_date"], j["repeat_months"])
        except (ValueError, TypeError):                              # an unreadable date on one job never stops the others (review R3)
            print("S1068 note: %s has an unreadable date of work -- no Renewals item for it" % job_no(jid), file=sys.stderr)
            continue
        title = (j["title"] or j["what"] or TRADE_WORD.get(j["trade"], "") or "Upkeep")
        try:
            title_m = ro.mask(title)[:ro.WHAT_MAX]
        except Exception:                                            # noqa: BLE001
            title_m = title[:120]''')
# R7: a renamed job renames its item
ed('''                elif (it["source"] or "") == "rm" and (it["expires_on"], int(it["every_months"] or 0), it["grp"]) != (due, int(j["repeat_months"]), grp):
                    db.execute("UPDATE renewal_item SET expires_on=?, every_months=?, grp=? WHERE id=? AND closed=0",
                               (due, int(j["repeat_months"]), grp, it["id"]))      # the job card's own date / repeat / For whom changed
                    _audit(db, jid, "renewal_changed", {"item": it["id"], "expires_on": due, "every": j["repeat_months"], "grp": grp})''',
   '''                elif (it["source"] or "") == "rm" and (it["expires_on"], int(it["every_months"] or 0), it["grp"], it["what"]) != (due, int(j["repeat_months"]), grp, title_m):
                    db.execute("UPDATE renewal_item SET expires_on=?, every_months=?, grp=?, what=? WHERE id=? AND closed=0",
                               (due, int(j["repeat_months"]), grp, title_m, it["id"]))      # the job card's date / repeat / For whom / name changed
                    _audit(db, jid, "renewal_changed", {"item": it["id"], "expires_on": due, "every": j["repeat_months"], "grp": grp, "what": title_m})''')
# R2: a predecessor's item is taken over once (a live read, not the start-of-sync snapshot)
ed('''        prev = links.get(j["again_of"]) if j["again_of"] else None''',
   '''        prev = (db.execute("SELECT * FROM rm_renewal WHERE job_id=? AND voided_at=''", (j["again_of"],)).fetchone()
                if j["again_of"] else None)                          # read now: a second 'Done again' of the same job never shares it (R2)''')
ed('''            nid = ro.add_item(db, j["title"] or j["what"] or TRADE_WORD.get(j["trade"], "") or "Upkeep", grp, due,''',
   '''            nid = ro.add_item(db, title, grp, due,''')
# R6: no sync inside the desk's Save (the desk sets no repeat)
ed('''    sync_safe(db)                                                     # S1068
    return "Job %s made." % job_no(jid), jid''', '''    return "Job %s made." % job_no(jid), jid''')
# R5: the job card always offers the job's own machine, even one no longer on the list
ed('''    return AR.page(JOB_TPL, v=v, d=j, again=None, paper=None, pr=v["printed"], plist=people(db), mlist=machines(db, owner), next_due=nd,''',
   '''    ml = machines(db, owner)
    if j["asset_id"] and j["asset_id"] not in {a for a, _n in ml}:   # the job's own machine stays offered (review R5)
        a0 = machine(db, j["asset_id"])
        if a0 is not None and (owner or a0["id"] in {a for a, _n in machines(db, True)} and not a0["hidden"]):
            ml = ml + [(a0["id"], a0["name"])]
    return AR.page(JOB_TPL, v=v, d=j, again=None, paper=None, pr=v["printed"], plist=people(db), mlist=ml, next_due=nd,''')
# ---- an unreadable date never breaks a page (found by S1068's walk, R3) ------------------------------------------------------------
ed('''def add_months(iso_d, n):
    d = datetime.date.fromisoformat(iso_d[:10])''', '''def due_after(iso_d, n):
    \"\"\"add_months, or None for a date that cannot be read (an old paper's date): such a job shows no due date, never an error.\"\"\"
    try:
        return add_months(iso_d, n)
    except (ValueError, TypeError):
        return None


def add_months(iso_d, n):
    d = datetime.date.fromisoformat(iso_d[:10])''')
ed('''        if j["repeat_months"] and j["id"] not in again and j["work_date"]:
            out.append(dict(v, every=j["repeat_months"], last=j["work_date"], due=add_months(j["work_date"], j["repeat_months"])))''',
   '''        if j["repeat_months"] and j["id"] not in again and j["work_date"] and due_after(j["work_date"], j["repeat_months"]):
            out.append(dict(v, every=j["repeat_months"], last=j["work_date"], due=due_after(j["work_date"], j["repeat_months"])))''')
ed('''    nd = add_months(j["work_date"], j["repeat_months"]) if (j["repeat_months"] and j["work_date"]) else None''',
   '''    nd = due_after(j["work_date"], j["repeat_months"]) if (j["repeat_months"] and j["work_date"]) else None''')
ed('''        due = add_months(j["work_date"], j["repeat_months"]) if (j is not None and j["work_date"] and j["repeat_months"]) else ""''',
   '''        due = (due_after(j["work_date"], j["repeat_months"]) or "") if (j is not None and j["work_date"] and j["repeat_months"]) else ""''')
open(p, "w", encoding="utf-8").write(s)
print("ok", hashlib.md5(s.encode()).hexdigest()[:8])
