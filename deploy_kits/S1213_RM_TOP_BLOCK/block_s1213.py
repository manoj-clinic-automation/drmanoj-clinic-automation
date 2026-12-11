# ====================================================================================================== S1213_RM_TOP_BLOCK
# The owner's word 10:11 IST 11-Dec-2026 ('mockup looks okay') on https://claude.ai/artifact/WfAjKm2kLBeRTZPTqaEfgv (Scooty,
# Genset and Bike boards = the specification), F-2101 / A-D271: EVERY repair / service of a machine and its next due date at the TOP
# of that machine's own page -- each vehicle's page (/rm/vehicles/<key>) and each machine page (/assets/<id>) -- one setup for all.
# The cause (read live 10:0x): his scooty repair of 09-Dec was saved in the machine page's older Service log (service_logs), which
# R&M never read; its 'next due' reached no list. Now the block reads BOTH: R&M jobs (rm_job) and service-log rows; a service log's
# next due (the newest log of a machine that names one, from 01-12-2026) becomes ONE item on the Renewals list (source 'rm_log',
# group Vehicle for a vehicle, else Clinic), moved by the next log, closed when no log names one; a person's Done on Renewals is
# followed, never overruled. The old 'Service & repairs' section at the bottom of both pages goes (the block replaces it); the
# vehicle page's wrong 'every 6 months' line goes with it. The Vehicles list card and his table read the logs too.
# Bike meter (his 10:13-10:16): a lower reading stays REFUSED; its message in Devanagari. Same reading = 0 km (as today).
# Everything RE-BOUND at load (F-2038): VONE_TPL and FOLDS_TPL on counted anchors (absent -> as before), vsummary / machine_folds /
# sync_safe / _job_form_defaults / _vctx / init wrapped, asset_machine.sections wrapped at init; nothing above this line changes.
K11 = "S1213"
S1213_FROM = "2026-12-01"
S1213_DDL = ("CREATE TABLE IF NOT EXISTS rm_logrenewal(id INTEGER PRIMARY KEY, asset_id INTEGER NOT NULL, log_id INTEGER NOT NULL, "
             "item_id INTEGER NOT NULL, made_at TEXT, voided_at TEXT NOT NULL DEFAULT '')",)
TABLES = TABLES + ("rm_logrenewal",)
_ensure_pre1213 = ensure


def ensure(db):
    """S1059's and S1120's tables, then S1213's link table (additive, idempotent)."""
    _ensure_pre1213(db)
    for d in S1213_DDL:
        try:
            db.execute(d)
        except sqlite3.OperationalError as ex:
            if "already exists" not in str(ex).lower():
                raise
    db.commit()


STAFF_WORDS["hi"]["e_low"] = "रीडिंग %s पिछली %s (%s) से कम है — सही रीडिंग लिखें।"


def _s1213_iso(s):
    s = str(s or "").strip()[:10]
    try:
        datetime.date.fromisoformat(s)
        return s
    except ValueError:
        return ""


def _s1213_months(d0, d1):
    try:
        a, b = datetime.date.fromisoformat(d0), datetime.date.fromisoformat(d1)
    except ValueError:
        return 0
    return max(1, int(round((b - a).days / 30.44)))


def _s1213_logs(db, aid):
    try:
        return db.execute("SELECT * FROM service_logs WHERE asset_id=? ORDER BY log_date DESC, id DESC", (aid,)).fetchall()
    except sqlite3.Error:
        return []


def _s1213_log_due(logs):
    """(log row, due) of the newest log that names a next due date; (None, '') when none does."""
    for s in logs:
        d = _s1213_iso(s["next_due"])
        if d:
            return s, d
    return None, ""


def _s1213_log_what(s):
    w = (s["work"] or "").strip() or "Service"
    k = (s["svc_type"] or "").strip() if "svc_type" in s.keys() else ""
    p = (s["part_replaced"] or "").strip() if "part_replaced" in s.keys() else ""
    return w + ((" — " + k.lower()) if k and k.lower() not in w.lower() else "") + ((" · part: " + p.lower()) if p else "")


def _s1213_group(db, aid):
    try:
        v = db.execute("SELECT for_whom FROM rm_vehicle WHERE asset_id=? AND active=1", (aid,)).fetchone()
    except sqlite3.Error:
        v = None
    return "Vehicle" if v is not None else "Clinic"


def sync_logs(db):
    """A machine's newest service log naming a next due date (on or after 01-12-2026) = ONE open item on the Renewals list, source
    'rm_log'. A newer log moves it (renewals_one.renew_item); a person's Done on the Renewals page is followed; no log naming a date
    any more -> the item it made closed. Idempotent; no commit (the caller's). Returns the number of items made, moved or closed."""
    ro = _ro()
    if ro is None:
        return 0
    n = 0
    links = {r["asset_id"]: r for r in db.execute("SELECT * FROM rm_logrenewal WHERE voided_at=''").fetchall()}
    aids = {r[0] for r in db.execute("SELECT DISTINCT asset_id FROM service_logs WHERE COALESCE(next_due,'')<>''")} | set(links)
    for aid in sorted(aids):
        a = db.execute("SELECT id, name FROM assets WHERE id=?", (aid,)).fetchone()
        s, due = _s1213_log_due(_s1213_logs(db, aid)) if a is not None else (None, "")
        l = links.get(aid)
        it = _open_item(db, l["item_id"]) if l is not None else None
        if s is None or due < S1213_FROM:                            # nothing wanted: the item this made is closed
            if it is not None and (it["source"] or "") == "rm_log":
                _close_item(ro, db, it, "machine %s: no service log names a next due date" % aid)
                n += 1
            if l is not None:
                db.execute("UPDATE rm_logrenewal SET voided_at=? WHERE id=?", (_now(), l["id"]))
            continue
        every = _s1213_months(s["log_date"], due)
        what = "%s — %s" % (a["name"], _s1213_log_what(s))
        try:
            what_m = ro.mask(what)[:ro.WHAT_MAX]
        except Exception:                                            # noqa: BLE001
            what_m = what[:120]
        grp = _s1213_group(db, aid)
        if l is not None and it is not None:
            if it["id"] != l["item_id"]:                             # a person's Done on the Renewals page: follow it
                db.execute("UPDATE rm_logrenewal SET item_id=? WHERE id=?", (it["id"], l["id"]))
            if l["log_id"] == s["id"]:
                if (it["source"] or "") == "rm_log" and (it["expires_on"], it["what"]) != (due, what_m):
                    db.execute("UPDATE renewal_item SET expires_on=?, what=?, every_months=? WHERE id=? AND closed=0", (due, what_m, every, it["id"]))
                    _audit(db, None, "logrenewal_changed", {"item": it["id"], "asset": aid, "log": s["id"], "expires_on": due})
                    n += 1
                continue
            if due >= ro.today().isoformat() and due > (it["expires_on"] or ""):   # a newer log: the item moves on
                nid = ro.renew_item(db, it["id"], due, who="Service log", source="rm_log", renewed_on=s["log_date"])
                db.execute("UPDATE renewal_item SET what=?, every_months=? WHERE id=?", (what_m, every, nid))
                db.execute("UPDATE rm_logrenewal SET log_id=?, item_id=? WHERE id=?", (s["id"], nid, l["id"]))
                _audit(db, None, "logrenewal_renewed", {"item": nid, "asset": aid, "log": s["id"], "expires_on": due})
                n += 1
                continue
            if (it["source"] or "") == "rm_log":
                _close_item(ro, db, it, "machine %s: a newer service log" % aid)
        if l is not None:
            db.execute("UPDATE rm_logrenewal SET voided_at=? WHERE id=?", (_now(), l["id"]))
        nid = ro.add_item(db, what, grp, due, every_months=every, note="Service log · %s" % a["name"], source="rm_log", who="Service log")
        db.execute("INSERT INTO rm_logrenewal(asset_id, log_id, item_id, made_at) VALUES(?,?,?,?)", (aid, s["id"], nid, _now()))
        _audit(db, None, "logrenewal_added", {"item": nid, "asset": aid, "log": s["id"], "expires_on": due, "grp": grp})
        n += 1
    return n


_sync_safe_pre1213 = sync_safe


def sync_safe(db):
    """S1068's job sync, then the service logs' (S1213) in its own savepoint: a failure undoes only its own writes."""
    n = _sync_safe_pre1213(db)
    try:
        db.execute("SAVEPOINT rm_s1213")
    except sqlite3.Error:
        return n
    try:
        k = sync_logs(db)
        db.execute("RELEASE SAVEPOINT rm_s1213")
        return n + k
    except Exception as ex:                                          # noqa: BLE001
        try:
            db.execute("ROLLBACK TO SAVEPOINT rm_s1213")
            db.execute("RELEASE SAVEPOINT rm_s1213")
        except sqlite3.Error:
            pass
        print("S1213 renewals sync: %s" % ex, file=sys.stderr)
        return n


def s1213_model(db, a, owner):
    """The block's facts for machine a: every entry (R&M jobs + service logs) newest first, the next due, the last entry, open jobs."""
    jl = [x for x in jobs(db, owner) if x["j"]["asset_id"] == a["id"] and (x["j"]["asset_created_at"] or "") == (a["created_at"] or "")]
    ups = {u["j"]["id"]: u for u in upkeep(db, owner, jl)}
    rows, dues = [], []
    for x in jl:
        j = x["j"]
        u = ups.get(j["id"])
        on = renewal_of(db, j["id"]) is not None if u else False
        rows.append({"day": j["work_date"] or (j["made_at"] or "")[:10], "k": (0, j["id"]), "what": x["title"],
                     "href": url_for("s1059_job", jid=j["id"]), "stamps": [b["stamp_no"] or ("#%d" % b["id"]) for _l, b in x["papers"]],
                     "who": x["person"]["name"] if x["person"] else "", "amount": x["spend"], "paid": "Paid" if x["paid"] else "Unpaid",
                     "due": u["due"] if u else "", "every": int(j["repeat_months"] or 0) if u else 0, "src": "R&M job", "open": not x["paid"]})
        if u:
            dues.append((u["due"], x["title"], int(j["repeat_months"] or 0), on))
    logs = _s1213_logs(db, a["id"])
    s0, d0 = _s1213_log_due(logs)
    if s0 is not None:
        l = db.execute("SELECT item_id FROM rm_logrenewal WHERE asset_id=? AND log_id=? AND voided_at=''", (a["id"], s0["id"])).fetchone()
        on = l is not None and _open_item(db, l[0]) is not None
        dues.append((d0, _s1213_log_what(s0), _s1213_months(s0["log_date"], d0), on))
    for s in logs:
        mine = s0 is not None and s["id"] == s0["id"]
        rows.append({"day": s["log_date"] or "", "k": (1, s["id"]), "what": _s1213_log_what(s), "href": "", "stamps": [],
                     "who": s["done_by"] or "", "amount": float(s["cost"]) if s["cost"] is not None else None, "paid": "—",
                     "due": d0 if mine else "", "every": _s1213_months(s["log_date"], d0) if mine else 0,
                     "src": "service log", "open": False})
    rows.sort(key=lambda r: (r["day"], r["k"]), reverse=True)
    t = _today()
    fy = datetime.date(t.year if t.month >= 4 else t.year - 1, 4, 1).isoformat()
    nxt = min(dues, key=lambda d: d[0]) if dues else None
    days = (datetime.date.fromisoformat(nxt[0]) - t).days if nxt else None
    return {"rows": rows, "next": nxt, "days": days, "state": ("" if days is None else ("red" if days < 0 else ("amber" if days <= 30 else ""))),
            "last": rows[0] if rows else None, "open_n": len([r for r in rows if r["open"]]),
            "year": sum(r["amount"] or 0 for r in rows if r["day"] >= fy), "year_n": len([r for r in rows if r["day"] >= fy]),
            "all_href": url_for("s1059_rm", machine=a["id"]), "new_href": url_for("s1059_job_new", machine=a["id"])}


S1213_TPL = """<section id=s1213top style="background:#fff;border:2px solid #1f3864;border-radius:10px;padding:14px 16px;margin:0 0 16px">
<div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:8px"><h3 style="margin:0;font-size:18px;color:#1f3864">Repairs &amp; upkeep</h3>
<div style="display:flex;gap:10px;flex-wrap:wrap;align-items:center"><a class="btn small" href="{{m.new_href}}" style="background:#1f3864;color:#fff">+ Repair / service</a><a href="{{m.all_href}}" style="font-size:14px">All repairs of this {{noun}} ›</a></div></div>
<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px;margin:12px 0">
<div style="border-radius:8px;padding:9px 12px;background:{{'#FDE8E1' if m.state=='red' else ('#FFF4E5' if m.state=='amber' else '#F1F3F6')}}"><div style="font-size:13px">Next due</div>
{% if m.next %}<div style="font-size:19px;font-weight:700">{{dmy(m.next[0])}}</div><div style="font-size:13px">{{m.next[1]}}{% if m.next[2] %} · every {{m.next[2]}} month{{'' if m.next[2]==1 else 's'}}{% endif %} · {% if m.days < 0 %}{{-m.days}} day{{'' if m.days==-1 else 's'}} ago{% else %}{{m.days}} day{{'' if m.days==1 else 's'}}{% endif %}{% if m.next[3] %} · on Renewals{% endif %}</div>
{% else %}<div style="font-size:19px;font-weight:700">—</div><div style="font-size:13px">No repeat set</div>{% endif %}</div>
<div style="border-radius:8px;padding:9px 12px;background:#F1F3F6"><div style="font-size:13px">Last repair / service</div>
{% if m.last %}<div style="font-size:19px;font-weight:700">{{dmy(m.last.day) or '—'}}</div><div style="font-size:13px">{{m.last.what}}{% if m.last.who %} · {{m.last.who}}{% endif %}{% if m.last.amount is not none %} · {{rs(m.last.amount)}}{% endif %}</div>
{% else %}<div style="font-size:19px;font-weight:700">—</div><div style="font-size:13px">None recorded</div>{% endif %}</div>
<div style="border-radius:8px;padding:9px 12px;background:#F1F3F6"><div style="font-size:13px">Open jobs</div><div style="font-size:19px;font-weight:700">{{m.open_n}}</div>
<div style="font-size:13px">This year {{rs(m.year)}} · {{m.year_n}} entr{{'y' if m.year_n==1 else 'ies'}}</div></div></div>
<div class=scroll><table style="width:100%;border-collapse:collapse;font-size:14px"><tr><th style="text-align:left">Date</th><th style="text-align:left">What</th><th style="text-align:left">Who</th><th style="text-align:left">Amount</th><th style="text-align:left">Paid</th><th style="text-align:left">Next due</th></tr>
{% for r in m.rows[:8] %}<tr><td>{{dmy(r.day) or '—'}}</td><td>{% if r.href %}<a href="{{r.href}}">{{r.what}}</a>{% else %}{{r.what}}{% endif %}{% for st in r.stamps %} · {{st}}{% endfor %}<div style="font-size:12px;color:#5A5A55">{{r.src}}</div></td>
<td>{{r.who or '—'}}</td><td>{{rs(r.amount) if r.amount is not none else '—'}}</td><td>{{r.paid}}</td><td>{% if r.due %}<b>{{dmy(r.due)}}</b>{% if r.every %} · every {{r.every}} month{{'' if r.every==1 else 's'}}{% endif %}{% else %}—{% endif %}</td></tr>
{% else %}<tr><td colspan=6 class=muted>No repair or service recorded yet.</td></tr>{% endfor %}</table></div>
{% if m.rows|length > 8 %}<p style="font-size:13px;margin:6px 0 0"><a href="{{m.all_href}}">{{m.rows|length - 8}} older ›</a></p>{% endif %}</section>"""


def s1213_top(a, noun="machine"):
    """The block for machine a ('' for anyone who may not see R&M, or on any fault -- the page as before)."""
    try:
        db = AR.get_db()
        if a is None or not may_see(db):
            return Markup("")
        return Markup(render_template_string(S1213_TPL, m=s1213_model(db, a, _owner()), noun=noun, rs=rs, dmy=dmy))
    except Exception as ex:                                          # noqa: BLE001
        print("S1213 block: %s" % ex, file=sys.stderr)
        return Markup("")


def s1213_vtop(v):
    try:
        return s1213_top(vmachine(AR.get_db(), v), "vehicle")
    except Exception as ex:                                          # noqa: BLE001
        print("S1213 vehicle block: %s" % ex, file=sys.stderr)
        return Markup("")


# the vehicle page: the block under the title, the old bottom section out (two counted anchors; either absent -> the page as before)
S1213_V_AT = '<form class=filters method=get><span>Month:</span>'
S1213_V_CUT0 = '<section><div class=gh><h3>Service &amp; repairs</h3>'
S1213_V_PLACED = VONE_TPL.count(S1213_V_AT) == 1 and VONE_TPL.count(S1213_V_CUT0) == 1 and VONE_TPL.rstrip().endswith("</section>\n</div>")
if S1213_V_PLACED:
    _c0 = VONE_TPL.index(S1213_V_CUT0)
    VONE_TPL = (VONE_TPL[:_c0].replace(S1213_V_AT, "{{ s1213_vtop(v) }}\n" + S1213_V_AT) + "</div>")
# the machine page's R&M fold: only Fuel stays (the block at the top replaces 'Service & repairs')
S1213_F_CUT1 = '{% if fuel_shown %}'
S1213_F_PLACED = FOLDS_TPL.startswith('<details class=card id=s1072service open>') and FOLDS_TPL.count(S1213_F_CUT1) == 1
if S1213_F_PLACED:
    FOLDS_TPL = FOLDS_TPL[FOLDS_TPL.index(S1213_F_CUT1):]
_vctx_pre1213 = _vctx


def _vctx():
    c = _vctx_pre1213()
    c["s1213_vtop"] = s1213_vtop
    return c


_vsummary_pre1213 = vsummary


def vsummary(db, v, ym, owner):
    """S1120's summary, with the machine's service-log rows counted: last service, next due, this month's and this year's spend."""
    s = _vsummary_pre1213(db, v, ym, owner)
    a = s.get("machine")
    if a is None:
        return s
    logs = _s1213_logs(db, a["id"])
    if not logs:
        return s
    start, end = _ym_bounds(ym)
    t = _today()
    fy = datetime.date(t.year if t.month >= 4 else t.year - 1, 4, 1).isoformat()
    cost = lambda r: float(r["cost"]) if r["cost"] is not None else 0.0                # noqa: E731
    s["month_jobs"] = s["month_jobs"] + sum(cost(r) for r in logs if start <= (r["log_date"] or "") < end)
    s["year_jobs"] = s["year_jobs"] + sum(cost(r) for r in logs if (r["log_date"] or "") >= fy)
    s["last_service"] = max([s["last_service"] or ""] + [r["log_date"] or "" for r in logs])
    s0, d0 = _s1213_log_due(logs)
    if s0 is not None and (s["up"] is None or d0 < s["up"]["due"]):
        s["up"] = {"due": d0, "title": _s1213_log_what(s0)}
    return s


_machine_folds_pre1213 = machine_folds


def machine_folds(a):
    """S1072's folds without 'Service & repairs' (the block at the top shows it); the genset's Fuel stays."""
    if not S1213_F_PLACED:
        return _machine_folds_pre1213(a)
    db = AR.get_db()
    if not may_see(db):
        return ""
    g0 = genset(db)
    if not fuel_rows(db, a["id"]) and not (g0 is not None and g0["id"] == a["id"]):
        return ""
    return _machine_folds_pre1213(a)


_job_form_defaults_pre1213 = _job_form_defaults


def _job_form_defaults(db, owner):
    """S1059's defaults, plus ?machine=<id> from a machine's or a vehicle's block: that machine chosen, trade Machines & equipment."""
    d, again, paper = _job_form_defaults_pre1213(db, owner)
    mid = _int(request.args.get("machine") or "", 1)
    if mid and not again and not d.get("asset_id") and any(x == mid for x, _n in machines(db, owner)):
        d["asset_id"] = mid
        d["trade"] = d["trade"] or "machine"
    return d, again, paper


def _s1213_sections(orig):
    def sections(a):
        top, folds = orig(a)
        return Markup(s1213_top(a)) + top, folds
    sections.s1213 = True
    return sections


def _s1213_after(resp):
    """After the machine page's own Service-log save (or a machine deleted): the Renewals list brought level, in its own connection."""
    try:
        if request.endpoint in ("service_add", "asset_delete") and request.method == "POST" and resp.status_code < 400:
            c = sqlite3.connect(AR.DB_PATH, timeout=5)
            c.row_factory = sqlite3.Row
            try:
                if sync_safe(c):
                    c.commit()
                    _state(c)
            finally:
                c.close()
    except Exception as ex:                                          # noqa: BLE001
        print("S1213 after save: %s" % ex, file=sys.stderr)
    return resp


_init_pre1213 = init


def init(ar):
    """S1059's init (its start sync now carries the service logs too), then the machine page's block and the after-save sync."""
    v = _init_pre1213(ar)
    if not MOUNTED:
        return v
    try:
        am = sys.modules.get("asset_machine")
        if am is not None and getattr(am, "MOUNTED", False) and hasattr(am, "sections") and not getattr(am.sections, "s1213", False):
            am.sections = _s1213_sections(am.sections)
        ar.app.after_request(_s1213_after)
    except Exception as ex:                                          # noqa: BLE001
        print("S1213 mount: %s" % ex, file=sys.stderr)
    return v
# ==================================================================================================== S1213 end


