#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""lab_alerts.py -- S1348_LAB_ALERTS (NK Pathology, session 708, 15-Dec-2026). His FINAL 05:21 on the canvas
CgpvQQ6Zwk4vbozw6ua4vq ("Dr Bhawna's alerts"):

  * Her alerts in one list (not only on the lab desk): the off-time DTH results to check, the DTH laptop closed early,
    and her lab_alert rows (report given on balance, overdue, differences, urgent).
      GET  /finance/lab/alerts             the list (English), Seen on each amber line      -- Dr Bhawna, the owner
      GET  /finance/lab/api/alerts         the same as JSON {n, red_n, items[], url}          -- module lab.alerts
      POST /finance/lab/api/alerts {id}    Seen (her lab_alert rows)
  * An off-time DTH result: its values from the DTH laptop's copy (read only) with out-of-range in red, and
    OK / Change (what to change) / Retest (which tests).
      GET  /finance/lab/offtime?e=<id>     her page (English)
      POST /finance/lab/api/offtime_review {e, decision: ok|change|retest, note, tests[]}   -- her or the owner
      GET  /finance/lab/offtime/do?e=<id>  Sukhveer's page (Hindi): her answer + his one tap
      POST /finance/lab/api/offtime_review {e, a: 'done'}   -- the off-time logins (lab.offtime.logins) or the owner
    Sukhveer keeps the laptop open until she answers: on his off-time box a printed report now says so; OK says close.
    After his 'done' the result comes back to her to check again.
  * Her home tile's data (lab_bhawna.home_data) gains "alerts": {n, red_n, items[:5], url}; his off-time rows
    (lab_bhawna.offtime_rows) carry her answer and a "url" to his page. Module lab.alerts goes live (version 5).
  * Phone alerts, by cron every 2 minutes (python3 lab_alerts.py push, from /root/wa/venv): the parent's
    /root/portal/ring_common.push_user (read only, not changed). Every push carries url = the exact page.
      result ready to check -> Dr Bhawna (lab.desk.logins) . her Change / Retest -> Sukhveer (lab.offtime.logins)
      laptop closed early -> Sukhveer, Dr Bhawna and the owner. Once each; the first run only marks what is there.
    Switch: /root/labdata/_off/PUSH_OFF.
Writes ONLY its own two tables in lab.db: lab_offtime_review, lab_push_sent (and lab_alert.seen_* through
lab_journey.alert_seen). DTH data is only READ from /root/labdata/dth/lab.db. Labmate is never written.
"""
import datetime as dt
import json
import os
import sqlite3
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import lab_journey as J                                                    # noqa: E402
import lab_critical as CR                                                 # noqa: E402 -- S1408
import lab_look as LK                                                     # noqa: E402 -- S1408

KIT = "S1348_LAB_ALERTS"
KIT_S1351 = "S1351_LAB_FAST_BACK"      # her pages' back link in English
PAGE_ALERTS = "/finance/lab/alerts"
API_ALERTS = "/finance/lab/api/alerts"
PAGE_CHECK = "/finance/lab/offtime"
PAGE_DO = "/finance/lab/offtime/do"
API_REVIEW = "/finance/lab/api/offtime_review"
OFF_DAYS = 2
BEAT_STALE = 15 * 60
EARLY_AFTER_MIN = 10
PORTAL_DIR = os.environ.get("PORTAL_DIR", "/root/portal")
PUSH_OFF = os.path.join(J.LAB_HOME, "_off", "PUSH_OFF")
DECISIONS = ("ok", "change", "retest")
SCHEMA = (
    "CREATE TABLE IF NOT EXISTS lab_offtime_review (id INTEGER PRIMARY KEY AUTOINCREMENT, eid INTEGER NOT NULL,"
    " ipd TEXT, decision TEXT NOT NULL, note TEXT, tests TEXT, who TEXT, at TEXT, done_by TEXT, done_at TEXT)",
    "CREATE INDEX IF NOT EXISTS lab_offtime_review_eid ON lab_offtime_review (eid)",
    "CREATE TABLE IF NOT EXISTS lab_push_sent (pkey TEXT PRIMARY KEY, who TEXT, at TEXT, sent INTEGER, failed INTEGER)",
)


def ensure(c):
    for s in SCHEMA:
        c.execute(s)
    c.commit()


# ------------------------------------------------------------------------------------------------ logins (no flask)
def _words(v):
    out = []
    for w in str(v or "").split(","):
        w = w.strip().lower()
        if w and w not in out:
            out.append(w)
    return out


def desk_logins():
    return _words(J.setting_fin("lab.desk.logins", "") or J.setting_fin("lab.masters.logins", "") or "bhawna")


def off_logins():
    return _words(J.setting_fin("lab.offtime.logins", "") or "sukhveer")


def owner_logins():
    return _words(J.setting_fin("darpan.owners", "") or "manoj")


# ------------------------------------------------------------------------------------------------ the DTH copy (read only)
def dth_db():
    return os.environ.get("LAB_DTH_DB", os.path.join(J.LAB_HOME, "dth", "lab.db"))


def beat_age():
    p = os.environ.get("LAB_BEAT_DTH", os.path.join(J.LAB_HOME, "lab_heartbeat_dth.json"))
    try:
        with open(p, "r", encoding="utf-8") as fh:
            ts = int(json.load(fh).get("received_ts") or 0)
        return dt.datetime.now().timestamp() - ts if ts else None
    except Exception:                                                      # noqa: BLE001
        return None


def _dro():
    p = dth_db()
    if not os.path.isfile(p):
        return None
    try:
        return sqlite3.connect("file:%s?mode=ro" % p, uri=True, timeout=10)
    except Exception:                                                      # noqa: BLE001
        return None


def _has(d, t):
    return d.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (t,)).fetchone() is not None


def dth_bill(d, ipd, since_day):
    """The DTH laptop's newest bill for this IPD from the day it was saved: dict or None."""
    if d is None or not _has(d, "bills"):
        return None
    cols = [r[1] for r in d.execute("PRAGMA table_info(bills)")]
    if "ipd_no" not in cols:
        return None
    want = [x for x in ("source", "refno", "bill_date", "oth_refno", "ipd_no", "name", "age", "sex", "refby") if x in cols]
    rows = d.execute("SELECT %s FROM bills WHERE cancelled=0 AND bill_date>=? ORDER BY bill_date DESC" % ", ".join(want),
                     (since_day,)).fetchall()
    for r in rows:
        b = dict(zip(want, r))
        if J.norm_num(b.get("ipd_no")) == ipd or J.ipd_of(b.get("oth_refno")) == ipd:
            b["printed"], b["printed_at"] = False, None
            if _has(d, "lm_report"):
                p = d.execute("SELECT printed, first_print FROM lm_report WHERE source=? AND refno=?",
                              (b["source"], b["refno"])).fetchone()
                if p and (p[1] or str(p[0] or "").strip().upper() in ("Y", "YES", "1", "TRUE")):
                    b["printed"], b["printed_at"] = True, p[1]
            return b
    return None


def _num(v):
    try:
        return float(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def out_of_range(value, nfrom, nto):
    x, a, b = _num(value), _num(nfrom), _num(nto)
    if x is None:
        return None
    if a is not None and x < a:
        return "low"
    if b is not None and x > b:
        return "high"
    return None


def dth_results(d, b, names=None):
    """[{name, code, value, unit, nfrom, nto, flag}] of the DTH bill, as the laptop's Labmate holds them."""
    if d is None or not b or not _has(d, "lm_results"):
        return []
    names = names or {}
    out = []
    for rid, code, val, unit, a, z in d.execute(
            "SELECT rid, code, value, unit, nfrom, nto FROM lm_results WHERE source=? AND refno=?"
            " ORDER BY CAST(rid AS INTEGER), rid", (b["source"], b["refno"])):
        if not ("%s" % (val or "")).strip():
            continue
        out.append({"rid": rid, "code": code, "name": names.get(code) or code, "value": val, "unit": unit or "",
                    "nfrom": a, "nto": z, "flag": out_of_range(val, a, z)})
    return out


# ------------------------------------------------------------------------------------------------ the off-time items
def reviews(c, eid):
    return [dict(zip(("id", "eid", "ipd", "decision", "note", "tests", "who", "at", "done_by", "done_at"), r))
            for r in c.execute("SELECT id, eid, ipd, decision, note, tests, who, at, done_by, done_at FROM"
                               " lab_offtime_review WHERE eid=? ORDER BY id", (eid,))]


def items(c, d=None):
    """Every off-time sample of the last OFF_DAYS days (newest event per IPD) with its state:
    waiting (no final report yet) . early_close (laptop stopped before it) . to_check (final report, her answer due)
    . ok . change / retest (her answer, Sukhveer to do)."""
    ensure(c)
    since = (dt.date.fromisoformat(J.today()) - dt.timedelta(days=OFF_DAYS)).isoformat()
    evs = c.execute("SELECT id, value, who, at FROM lab_event WHERE kind='offtime' AND at>=? ORDER BY id DESC",
                    (since,)).fetchall()
    own = d is None
    d = _dro() if own else d
    age = beat_age()
    out, seen = [], set()
    try:
        for eid, ipd, who, at in evs:
            if ipd in seen:
                continue
            seen.add(ipd)
            b = dth_bill(d, ipd, (at or "")[:10])
            rv = reviews(c, eid)
            last = rv[-1] if rv else None
            t = J.parse_t(at)
            m = J.mins(J.now(), t) if t else 0
            if b and b["printed"]:
                if last is None or last["done_at"]:
                    st = "to_check"
                else:
                    st = last["decision"]
            elif age is not None and age > BEAT_STALE and m > EARLY_AFTER_MIN:
                st = "early_close"
            else:
                st = "waiting"
            out.append({"eid": eid, "ipd": ipd, "who": who, "at": at, "state": st, "bill": b, "last": last,
                        "n_reviews": len(rv), "check_url": "%s?e=%d" % (PAGE_CHECK, eid),
                        "do_url": "%s?e=%d" % (PAGE_DO, eid)})
    finally:
        if own and d is not None:
            d.close()
    return out


def _hm(at):
    return (at or "")[11:16]


def _tests_text(t):
    try:
        x = json.loads(t or "[]")
        return ", ".join(str(v) for v in x)
    except (TypeError, ValueError):
        return ""


def alert_list(c, login, owner=False):
    """Her (or his) alerts, red first then newest: [{id, kind, level, title, text, at, url, seen}]."""
    out = []
    for it in items(c):
        if it["state"] == "to_check":
            again = " (again)" if it["n_reviews"] else ""
            out.append({"id": "off%d" % it["eid"], "kind": "offtime_check", "level": "red",
                        "title": "Off-time result to check" + again,
                        "text": "DTH IPD %s · saved %s by %s · final report on the server" % (
                            it["ipd"], _hm(it["at"]), (it["who"] or "").capitalize()),
                        "at": (it["bill"] or {}).get("printed_at") or it["at"], "url": it["check_url"], "seen": False})
        elif it["state"] == "early_close":
            out.append({"id": "early%d" % it["eid"], "kind": "early_close", "level": "red",
                        "title": "DTH laptop closed early",
                        "text": "IPD %s · the final report has not reached the server. %s told." % (
                            it["ipd"], (it["who"] or "Sukhveer").capitalize()),
                        "at": it["at"], "url": it["check_url"], "seen": False})
    tos = ["owner"] if owner else ["bhawna"]
    for to in tos:
        for a in J.alerts(c, to):
            x = _about(c, a)
            if x and x.get("gone"):
                continue                                   # over already: the 2-minute tick writes it off
            out.append({"id": a["id"], "kind": "lab_alert", "level": "red" if a["level"] == "red" else "amber",
                        "title": _alert_title(a), "text": (x or {}).get("text") or a["text"], "at": a["at"], "url": None,
                        "seen": True, "group": _group(a), "item": x})
    crit = [{"id": "crit|" + x["id"], "kind": "critical", "level": "red", "title": "Critical value", "text": " · ".join(
        v for v in (x["name"], x["strip_line"], CR.line(x)) if v), "at": x["since"], "url": x["report_url"], "seen": False,
        "item": x} for x in CR.open_list(c)]
    out.sort(key=lambda x: (0 if x["level"] == "red" else 1, "" if x["at"] is None else x["at"]), reverse=False)
    red = [x for x in out if x["level"] == "red"]
    amb = [x for x in out if x["level"] != "red"]
    red.sort(key=lambda x: x["at"] or "", reverse=True)
    amb.sort(key=lambda x: x["at"] or "", reverse=True)
    return crit + red + amb                                # S1408: the critical values first, always


def _group(a):
    k = a["akey"] or ""
    return "late" if "|late" in k else ("notest" if "|notest|" in k else "other")


def _about(c, a):
    """The patient an alert is about, as the sample stands NOW: {name, strip, tests, promised, late, text}; {gone: True}
    when its matter is already over; None when it is about no single sample (a balance, a home job)."""
    k = a["akey"] or ""
    if k.startswith(("bal|", "pre|", "home|")):
        return {"gone": True} if J.alert_done(c, a) else None
    if J.alert_done(c, a):
        return {"gone": True}
    d = J.item_of(c, a["sample_id"], a["bkey"])
    if d is None:
        return {"gone": True}
    return {"name": d["name"] or "—", "strip": LK.strip_of(d), "tests": LK.tests(d), "promised": LK.promised(d),
            "late": d["late_min"], "finding": d["finding"],
            "text": J.alert_line(d) if _group(a) != "other" or "|urgent|" in k else a["text"]}


def _alert_title(a):
    k = a["akey"] or ""
    if "|notest|" in k:
        return "Test not entered in Labmate"
    if "|waive|" in k:
        return "Old balance: staff says not to take"
    if k.startswith("pre|"):
        return "Sample taken, no bill"
    if k.startswith("home|"):
        return "Home collection"
    if "|release|" in k:
        return "Report given on balance"
    if "|late1h|" in k:
        return "An hour over"
    if "|late|" in k:
        return "Late"
    if "|differs|" in k:
        return "Entry differs"
    if "|wrong|" in k:
        return "Wrong entry"
    if "|urgent|" in k:
        return "Urgent sample"
    return "Lab alert"


def alerts_json(c, login, owner=False):
    al = alert_list(c, login, owner)
    return {"ok": True, "kit": KIT, "n": len(al), "red_n": len([x for x in al if x["level"] == "red"]),
            "items": [{k: v for k, v in a.items() if k != "item"} for a in al], "url": PAGE_ALERTS}


def review(c, eid, who, decision, note="", tests=None):
    """Her answer on one off-time result. Returns the row id."""
    if decision not in DECISIONS:
        raise ValueError("decision must be ok, change or retest")
    ev = c.execute("SELECT id, value FROM lab_event WHERE id=? AND kind='offtime'", (eid,)).fetchone()
    if not ev:
        raise ValueError("No such off-time sample")
    note = ("%s" % (note or "")).strip()[:300]
    tests = [str(t)[:60] for t in (tests or []) if str(t).strip()][:20]
    if decision == "change" and not note:
        raise ValueError("Write what to change")
    if decision == "retest" and not tests:
        raise ValueError("Tick at least one test")
    rv = reviews(c, eid)
    if rv and not rv[-1]["done_at"]:
        raise ValueError("Already answered: %s" % rv[-1]["decision"])
    cur = c.execute("INSERT INTO lab_offtime_review (eid, ipd, decision, note, tests, who, at) VALUES (?,?,?,?,?,?,?)",
                    (eid, ev[1], decision, note, json.dumps(tests, ensure_ascii=False), who, J.stamp()))
    J.add_event(c, "offtime_review", who, None, None, value=decision, detail=json.dumps({"eid": eid, "ipd": ev[1]}))
    c.commit()
    return cur.lastrowid


def mark_done(c, eid, who):
    rv = reviews(c, eid)
    if not rv or rv[-1]["done_at"] or rv[-1]["decision"] == "ok":
        raise ValueError("Nothing to mark done")
    c.execute("UPDATE lab_offtime_review SET done_by=?, done_at=? WHERE id=?", (who, J.stamp(), rv[-1]["id"]))
    c.commit()
    return rv[-1]["id"]


# ------------------------------------------------------------------------------------------------ the push tick (cron)
def _push(user, payload):
    stub = os.environ.get("LAB_PUSH_STUB", "")
    if stub:
        with open(stub, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"user": user, "payload": payload}, ensure_ascii=False) + "\n")
        return 1, 0
    if PORTAL_DIR not in sys.path:
        sys.path.insert(0, PORTAL_DIR)
    import ring_common as rc                                               # noqa: PLC0415
    return rc.push_user(user, payload)


def _payload(title, body, url, tag):
    return {"kind": "lab", "title": title, "body": body, "url": url, "tag": tag, "ttl": 3600, "renotify": True,
            "requireInteraction": True, "ts": int(dt.datetime.now().timestamp() * 1000)}


def wanted(c):
    """[(pkey, login, payload)] -- every push the present state calls for."""
    out = []
    for it in items(c):
        ipd = it["ipd"]
        if it["state"] == "to_check":
            k = "chk|%d|%d" % (it["eid"], it["n_reviews"])
            for u in desk_logins():
                out.append((k + "|" + u, u, _payload("Off-time result to check", "DTH IPD %s · tap for OK / Change / Retest"
                                                     % ipd, it["check_url"], "lab-off-%d" % it["eid"])))
        elif it["state"] in ("change", "retest") and it["last"]:
            k = "rev|%d" % it["last"]["id"]
            if it["state"] == "change":
                t, b = "डॉ भावना: बदलाव", "IPD %s · %s" % (ipd, (it["last"]["note"] or "")[:90])
            else:
                t, b = "डॉ भावना: दोबारा टेस्ट", "IPD %s · %s — नया सैंपल लें" % (ipd, _tests_text(it["last"]["tests"])[:80])
            for u in off_logins():
                out.append((k + "|" + u, u, _payload(t, b, it["do_url"], "lab-off-%d" % it["eid"])))
        elif it["state"] == "early_close":
            k = "early|%d" % it["eid"]
            for u in off_logins():
                out.append((k + "|" + u, u, _payload("DTH लैपटॉप जल्दी बंद", "IPD %s · final रिपोर्ट सर्वर पर नहीं — लैपटॉप और"
                                                     " Labmate फिर खोलें" % ipd, it["do_url"], "lab-off-%d" % it["eid"])))
            for u in desk_logins() + owner_logins():
                out.append((k + "|" + u, u, _payload("DTH laptop closed early", "IPD %s · final report not on the server"
                                                     % ipd, it["check_url"], "lab-off-%d" % it["eid"])))
    for key, u, t, b, url, tag in CR.pushes(c):            # S1408: a critical value -> Dr Bhawna, Ranjit, Sukhveer
        out.insert(0, (key, u, _payload(t, b, url, tag)))
    try:                                                   # S1452: a home collection outside the area -> the two doctors; the answer -> who asked
        import lab_home_rule as HR                         # noqa: PLC0415
        for key, u, t, b, url, tag in HR.pushes(c):
            out.append((key, u, _payload(t, b, url, tag)))
    except Exception as ex:                                # noqa: BLE001 -- the other alerts go out as ever
        print("%s push: the home collections not read: %s" % (J.stamp(), type(ex).__name__))
    k = LK.link()                                          # S1408: the lab PC silent in lab hours -> his phone, once
    if k and k["off"]:
        for u in owner_logins():
            out.append(("link|%d|%s" % (k["ts"], u), u, _payload(
                "Lab PC is not online", "Nothing from the lab PC since %s. The lab's screens say so too." % (
                    LK.t12(k["last"]) if k["last"].date() == J.now().date() else LK.when(k["last"])),
                "/finance/lab/check", "lab-link")))
    seen, uniq = set(), []
    for w in out:
        if w[0] not in seen:
            seen.add(w[0])
            uniq.append(w)
    return uniq


def tick(lab_path=None):
    """One pass: send what is new. The very first pass (no row in lab_push_sent) only marks what is there."""
    if os.path.exists(PUSH_OFF):
        print("%s push: OFF (%s)" % (J.stamp(), PUSH_OFF))
        return {"ok": True, "off": True}
    c = J.con(lab_path)
    try:
        ensure(c)
        first = c.execute("SELECT COUNT(*) FROM lab_push_sent").fetchone()[0] == 0
        sent = marked = 0
        for k, u, p in wanted(c):
            if c.execute("SELECT 1 FROM lab_push_sent WHERE pkey=?", (k,)).fetchone():
                continue
            if first:
                c.execute("INSERT INTO lab_push_sent (pkey, who, at, sent, failed) VALUES (?,?,?,0,0)", (k, u, J.stamp()))
                marked += 1
                continue
            try:
                a, b = _push(u, p)
            except Exception as ex:                                        # noqa: BLE001
                print("%s push to %s failed: %s" % (J.stamp(), u, type(ex).__name__))
                continue
            c.execute("INSERT INTO lab_push_sent (pkey, who, at, sent, failed) VALUES (?,?,?,?,?)",
                      (k, u, J.stamp(), int(a or 0), int(b or 0)))
            c.commit()                                     # S1408: never hold the database while the next phone is rung
            sent += 1
        if first:
            c.execute("INSERT OR IGNORE INTO lab_push_sent (pkey, who, at, sent, failed) VALUES ('seed', 'cron', ?, 0, 0)",
                      (J.stamp(),))
        c.commit()
        if sent or marked or first:
            print("%s push: sent %d, marked %d (first run %s)" % (J.stamp(), sent, marked, first))
        return {"ok": True, "sent": sent, "marked": marked, "first": first}
    finally:
        c.close()


# ------------------------------------------------------------------------------------------------ the pages (flask)
def _web():
    import lab_staff as LS                                                 # noqa: PLC0415
    import lab_journey_web as W                                            # noqa: PLC0415
    return LS, W


def may_desk(u):
    LS, W = _web()
    return LS.is_owner(u) or (W.on() and bool(u) and u in desk_logins())


def may_off(u):
    LS, W = _web()
    return LS.is_owner(u) or (W.on() and bool(u) and u in off_logins())


CSS = (".al{display:flex;flex-direction:column;gap:4px;border-radius:10px;padding:9px 10px;margin:8px 0;text-decoration:none;"
       "color:inherit}.al.red{background:#FDF1EF;border:1px solid #E8C9C4}.al.amber{background:#FBF5E8;border:1px solid #EEDDB8}"
       ".al .t{display:flex;justify-content:space-between;gap:8px}.al.red b.h{color:#9E2318}.al.amber b.h{color:#6B4200}"
       ".al .s{font-size:12px;color:#2C3A36}.al button,.bt2{min-height:42px;border-radius:8px;padding:0 14px;font-weight:600;"
       "font-size:14px;border:1px solid #CDBF9E;background:#fff;color:#6B4200;align-self:flex-start}"
       ".rt{width:100%;border-collapse:collapse;font-size:14px}.rt td,.rt th{padding:7px 4px;border-bottom:1px solid #EEF1EF;"
       "text-align:left}.rt th{font-size:11px;text-transform:uppercase;color:#2C3A36}.rt tr.hi td{background:#FDF1EF}"
       ".rt tr.hi b{color:#9E2318}.three{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:12px 0}"
       ".three button,.go{min-height:52px;border:0;border-radius:10px;color:#fff;font-size:16px;font-weight:700}"
       ".b-ok{background:#2E7D3A}.b-ch{background:#1D4F91}.b-rt{background:#9E2318}.box{background:#fff;border:1px solid"
       " #E2E8E5;border-radius:12px;padding:10px 12px;margin:10px 0}.box input[type=text]{width:100%;min-height:44px;"
       "box-sizing:border-box;border:1px solid #C9D7EC;border-radius:8px;padding:0 10px;font-size:14px}"
       ".tk{display:flex;align-items:center;gap:8px;min-height:38px;font-size:14px}.tk input{width:20px;height:20px}"
       ".ans{border-radius:12px;padding:10px 12px;margin:10px 0;font-size:15px;line-height:1.45}.ans.ok{background:#E9F5EC;"
       "border:1px solid #CDE5D3}.ans.change{background:#EEF3FB;border:1px solid #C9D7EC}.ans.retest{background:#FDF1EF;"
       "border:1px solid #E8C9C4}.msg{font-size:14px;margin:8px 0;min-height:20px}.mu{color:#2C3A36;font-size:13px}")

JS = ("function rpost(b,el,ok){var m=document.getElementById('msg');if(el){el.disabled=true}"
      "fetch('%s',{method:'POST',headers:{'Content-Type':'application/json'},credentials:'same-origin',"
      "body:JSON.stringify(b)}).then(function(r){return r.json().then(function(j){return [r.status,j]})})"
      ".then(function(x){if(x[0]==200&&x[1].ok){if(m){m.textContent=ok||'Saved'}setTimeout(function(){location.reload()},700)}"
      "else{if(m){m.textContent=(x[1].message||'Not saved')}if(el){el.disabled=false}}})"
      ".catch(function(){if(m){m.textContent='Not saved — no connection'}if(el){el.disabled=false}})}"
      "function seen(id,el){el.disabled=true;fetch('%s',{method:'POST',headers:{'Content-Type':'application/json'},"
      "credentials:'same-origin',body:JSON.stringify({id:id})}).then(function(r){if(r.status==200){var a=el.closest('.al,.kr');"
      "if(a){a.remove()}}else{el.disabled=false}}).catch(function(){el.disabled=false})}"
      "function crit(id,el){if(el.dataset.s!=='1'){el.dataset.s='1';el.textContent='Sure? Approve';return}el.disabled=true;"
      "fetch('/finance/lab/api/bhawna_called',{method:'POST',headers:{'Content-Type':'application/json'},credentials:"
      "'same-origin',body:JSON.stringify({id:id})}).then(function(r){if(r.status==200){location.reload()}else{el.disabled=false;"
      "el.textContent='Not saved'}}).catch(function(){el.disabled=false;el.textContent='Not saved'})}"
      % (API_REVIEW, API_ALERTS))


def _page(title, body, lang="en", code=200, back=None, sub=""):
    LS, _W = _web()
    hd = LS.header(title, sub, back=back)                   # S1408: the back link is a bare '‹' in both languages
    r = LS.shell(title, hd + "<div class='bd'>%s</div>" % body, code, lang)
    r.set_data(r.get_data(as_text=True).replace("</style>", CSS + "</style>", 1)
               .replace("</script>", JS + "</script>", 1))
    return r


def _closed(title, lang="en"):
    return _page(title, "<div class='err'>%s</div>" % (
        "This page is not open for this login." if lang == "en" else "ये पेज अभी आपके लिए चालू नहीं है।"), lang, 403)


def alerts_page():
    LS, _W = _web()
    u = LS.user()
    if not may_desk(u):
        return _closed("Lab alerts")
    owner = LS.is_owner(u)
    c = J.con()
    try:
        al = alert_list(c, u, owner=owner)
        done = J.cleared_today(c, "owner" if owner else "bhawna")
        gone = [(x, J.item_of(c, x["sample_id"], x["bkey"]) if (x["sample_id"] or x["bkey"]) and "bal|" not in x["akey"]
                 else None) for x in done]
    finally:
        c.close()
    e = LS.esc

    def seen(a):
        return LK.btn("Seen", "seen(%d,this)" % int(a["id"]))
    cr = [a["item"] for a in al if a["kind"] == "critical"]
    al = [a for a in al if a["kind"] != "critical"]

    def crow(x):
        return LK.row(x["name"], x["strip_line"], CR.line(x), "r", below=(
            "<a class='kbt' href='%s'>Report</a>%s" % (e(x["report_url"]), LK.btn("Approve", "crit(%s,this)" % json.dumps(x["id"]),
                                                                                  "go"))))
    parts, rows = [], {"late": [], "notest": [], "other": []}
    for a in al:
        if a["url"]:
            parts.append("<a class='al %s' href='%s'><div class='t'><b class='h'>%s</b><span class='s'>%s</span></div><div>%s"
                         "</div><b class='h'>Open →</b></a>" % (a["level"], e(a["url"]), e(a["title"]),
                                                                  e(LK.when(J.parse_t(a["at"]))), e(a["text"])))
            continue
        x, g = a.get("item"), a["group"]
        if x and g == "late":
            rows[g].append(LK.row(x["name"], x["strip"], "%s · promised %s" % (x["tests"], x["promised"]), "r",
                                  LK.chip("%s late" % _W.late_s(x["late"] or 0), "R"), right=seen(a)))
        elif x and g == "notest":
            rows[g].append(LK.row(x["name"], x["strip"], x["tests"], right=seen(a)))
        elif x:
            rows["other"].append(LK.row(x["name"], x["strip"], "%s · %s" % (a["title"], x["tests"] if a["title"] ==
                                                                            "Urgent sample" else x["finding"]), "a",
                                        right=seen(a)))
        else:
            rows["other"].append(LK.row(a["title"], LK.when(J.parse_t(a["at"])), a["text"], "a", right=seen(a)))
    if cr:
        parts.insert(0, LK.sec("Critical values · %d" % len(cr), LK.box([crow(x) for x in cr], "r"), "rd"))
    for g, ttl, cls, tone in (("late", "Late", "rd", "r"), ("notest", "Test not entered in Labmate", "am", "a"),
                              ("other", "To know", "gr", "")):
        if rows[g]:
            parts.append(LK.sec("%s · %d" % (ttl, len(rows[g])), LK.box(rows[g], tone), cls))
    if not al and not cr:
        parts.append("<div class='knone'>No alerts now.</div>")
    if gone:
        parts.append(LK.fold("Cleared by itself today · %d" % len(gone), LK.box([
            LK.row(d["name"], LK.strip_of(d), "%s · %s" % (_alert_title(x), ("printed %s" % LK.t12(d["first_print"]))
                                                          if d["first_print"] else "done %s" % LK.t12(x["seen_at"])))
            if d else LK.row(_alert_title(x), "done %s" % LK.t12(x["seen_at"]), x["text"]) for x, d in gone])))
    parts.append(LK.foot())
    return _page("Lab alerts", "".join(parts), back="/finance/lab/desk", sub="%s · %s" % (
        J.dm(J.today()), e(LS.who_name(u))))


def api_alerts():
    from flask import jsonify, request                                     # noqa: PLC0415
    LS, _W = _web()
    u = LS.user()
    if not may_desk(u):
        return jsonify({"ok": False, "status": "REFUSED"}), 403
    c = J.con()
    try:
        if request.method == "POST":
            j = request.get_json(silent=True) or {}
            try:
                aid = int(j.get("id"))
            except (TypeError, ValueError):
                return jsonify({"ok": False, "message": "id needed"}), 400
            J.alert_seen(c, aid, u)
            return jsonify({"ok": True})
        r = jsonify(alerts_json(c, u, owner=LS.is_owner(u)))
        r.headers["Cache-Control"] = "no-store"
        return r
    finally:
        c.close()


def _item(c, eid):
    for it in items(c):
        if it["eid"] == eid:
            return it
    return None


def _eid():
    from flask import request                                              # noqa: PLC0415
    try:
        return int(request.args.get("e") or 0)
    except (TypeError, ValueError):
        return 0


def check_page():
    LS, _W = _web()
    u = LS.user()
    if not may_desk(u):
        return _closed("Off-time result")
    e = LS.esc
    c = J.con()
    d = _dro()
    try:
        it = _item(c, _eid())
        if not it:
            return _page("Off-time result", "<div class='box'>Not found — an off-time sample is kept here for %d days."
                         "</div>" % OFF_DAYS, back=PAGE_ALERTS)
        names = J.test_master(c)[0]
        res = dth_results(d, it["bill"], names)
        rv = reviews(c, it["eid"])
    finally:
        c.close()
        if d is not None:
            d.close()
    b = it["bill"] or {}
    who = " · ".join(x for x in (e(b.get("name") or ""), e(" ".join(str(b.get(k) or "") for k in ("age", "sex")).strip()),
                                 "DTH IPD " + e(it["ipd"]), e(b.get("refby") or "")) if x)
    info = ("<div style='font-size:15px;font-weight:600'>%s</div><div class='mu'>Saved by %s %s%s</div>" % (
        who, e((it["who"] or "").capitalize()), e(_hm(it["at"])),
        (" · final report on the server %s" % e(_hm(b.get("printed_at")))) if b.get("printed") else ""))
    if res:
        tr = "".join("<tr class='%s'><td>%s</td><td><b>%s%s</b></td><td class='mu'>%s%s%s</td></tr>" % (
            "hi" if r["flag"] else "", e(r["name"]), e(r["value"]), " ▲" if r["flag"] == "high" else (
                " ▼" if r["flag"] == "low" else ""), e(r["nfrom"] or ""), "–" if (r["nfrom"] or r["nto"]) else "",
            e(("%s %s" % (r["nto"] or "", r["unit"])).strip())) for r in res)
        table = "<div class='box'><table class='rt'><tr><th>Test</th><th>Value</th><th>Normal</th></tr>%s</table></div>" % tr
    else:
        table = "<div class='box mu'>The values have not reached the server yet.</div>"
    hist = "".join("<div class='mu'>%s %s: <b>%s</b>%s%s</div>" % (
        e(J.dm((r["at"] or "")[:10])), e(_hm(r["at"])), e(r["decision"].upper()), (" — " + e(r["note"])) if r["note"] else "",
        (" — " + e(_tests_text(r["tests"]))) if _tests_text(r["tests"]) else "") + (
        "<div class='mu'>&nbsp;&nbsp;done by %s %s</div>" % (e((r["done_by"] or "").capitalize()), e(_hm(r["done_at"])))
        if r["done_at"] else "") for r in rv)
    if it["state"] == "to_check":
        ticks = "".join("<label class='tk'><input type='checkbox' name='t' value='%s'%s> %s</label>" % (
            e(r["name"]), " checked" if r["flag"] else "", e(r["name"])) for r in res) or \
            "<label class='tk'><input type='checkbox' name='t' value='All tests' checked> All tests</label>"
        act = ("<div class='three'><button class='b-ok' onclick=\"rpost({e:%d,decision:'ok'},this,'Saved — Sukhveer told')\">"
               "OK</button><button class='b-ch' onclick=\"document.getElementById('chg').style.display='block'\">Change"
               "</button><button class='b-rt' onclick=\"document.getElementById('rt').style.display='block'\">Retest</button>"
               "</div><div class='box' id='chg' style='display:none'><label class='mu' for='chgn'>What to change (goes to "
               "Sukhveer)</label><input type='text' id='chgn' maxlength='300'><button class='go b-ch' style='width:100%%;"
               "margin-top:8px' onclick=\"rpost({e:%d,decision:'change',note:document.getElementById('chgn').value},this,"
               "'Sent to Sukhveer')\">Send to Sukhveer</button></div><div class='box' id='rt' style='display:none'><div "
               "class='mu'>Tick the tests to run again</div>%s<button class='go b-rt' style='width:100%%;margin-top:8px' "
               "onclick=\"var t=[].map.call(document.querySelectorAll('input[name=t]:checked'),function(x){return x.value});"
               "rpost({e:%d,decision:'retest',tests:t},this,'Sent to Sukhveer')\">Ask for a fresh sample</button></div>"
               % (it["eid"], it["eid"], ticks, it["eid"]))
    elif it["state"] in DECISIONS:
        act = "<div class='ans %s'>Answered: <b>%s</b> — %s</div>" % (
            it["state"], e(it["state"].upper()), "Sukhveer closes the laptop." if it["state"] == "ok" else
            "waiting for Sukhveer; it comes back to you when he has done it.")
    elif it["state"] == "early_close":
        act = "<div class='ans retest'>The DTH laptop stopped sending before the final report reached the server. " \
              "Sukhveer has been told to open it again.</div>"
    else:
        act = "<div class='ans change'>The final report is not on the server yet.</div>"
    body = info + table + act + "<div class='msg' id='msg'></div>" + hist
    return _page("Off-time result", body, back=PAGE_ALERTS)


def do_page():
    LS, _W = _web()
    u = LS.user()
    if not may_off(u):
        return _closed("ऑफ-टाइम सैंपल", "hi")
    e = LS.esc
    c = J.con()
    try:
        it = _item(c, _eid())
    finally:
        c.close()
    if not it:
        return _page("ऑफ-टाइम सैंपल", "<div class='box'>ये सैंपल यहाँ नहीं मिला।</div>", "hi", back="/finance/mine")
    last = it["last"]
    st = it["state"]
    head = "<div style='font-size:16px;font-weight:700'>IPD %s · %s</div>" % (e(it["ipd"]), e(_hm(it["at"])))
    if st == "change":
        body = ("<div class='ans change'>डॉ भावना %s: <b>बदलाव</b><br>%s</div><button class='go b-ch' style='width:100%%' "
                "onclick=\"rpost({e:%d,a:'done'},this,'हो गया ✓')\">बदल दिया</button>" % (
                    e(_hm(last["at"])), e(last["note"]), it["eid"]))
    elif st == "retest":
        body = ("<div class='ans retest'>डॉ भावना %s: <b>दोबारा टेस्ट</b><br>%s — नया सैंपल लें, फिर Labmate में दोबारा "
                "रिपोर्ट।</div><button class='go b-rt' style='width:100%%' onclick=\"rpost({e:%d,a:'done'},this,'हो गया ✓')\">"
                "नया सैंपल ले लिया</button>" % (e(_hm(last["at"])), e(_tests_text(last["tests"])), it["eid"]))
    elif st == "ok":
        body = "<div class='ans ok'>डॉ भावना %s: <b>OK ✓</b><br>अब Labmate और लैपटॉप बंद करें।</div>" % e(_hm(last["at"]))
    elif st == "to_check":
        body = "<div class='ans change'>Final रिपोर्ट सर्वर पर ✓ — डॉ भावना देख रही हैं। उनके जवाब तक लैपटॉप खुला रखें।</div>"
    elif st == "early_close":
        body = "<div class='ans retest'>लैपटॉप बंद है — final रिपोर्ट अभी सर्वर पर नहीं। लैपटॉप और Labmate फिर खोलें।</div>"
    else:
        body = "<div class='ans change'>DTH लैब पहुँचते ही लैपटॉप और Labmate खोलें। रिपोर्ट बन रही है।</div>"
    return _page("ऑफ-टाइम सैंपल", head + body + "<div class='msg' id='msg'></div>", "hi", back="/finance/mine")


def api_review():
    from flask import jsonify, request                                     # noqa: PLC0415
    LS, _W = _web()
    u = LS.user()
    j = request.get_json(silent=True) or {}
    try:
        eid = int(j.get("e") or 0)
    except (TypeError, ValueError):
        eid = 0
    done = str(j.get("a") or "") == "done"
    if done and not may_off(u):
        return jsonify({"ok": False, "message": "Not for this login"}), 403
    if not done and not may_desk(u):
        return jsonify({"ok": False, "message": "Only Dr Bhawna or Dr Manoj"}), 403
    c = J.con()
    try:
        ensure(c)
        if done:
            rid = mark_done(c, eid, u)
        else:
            rid = review(c, eid, u, str(j.get("decision") or ""), j.get("note") or "", j.get("tests") or [])
        return jsonify({"ok": True, "id": rid})
    except ValueError as ex:
        return jsonify({"ok": False, "message": str(ex)}), 400
    finally:
        c.close()


# ------------------------------------------------------------------------------------------------ her tile + his box
SAY = {"to_check": ("amber", "Final रिपोर्ट सर्वर पर ✓ — डॉ भावना के जवाब तक लैपटॉप खुला रखें"),
       "ok": ("green", "डॉ भावना: OK ✓ — अब Labmate और लैपटॉप बंद करें"),
       "change": ("blue", "डॉ भावना: बदलाव — %s"),
       "retest": ("red", "डॉ भावना: दोबारा टेस्ट — %s — नया सैंपल लें")}


def _wrap_offtime(fn):
    def offtime_rows(c):
        rows = fn(c)
        try:
            by = dict((it["ipd"], it) for it in items(c))
            for r in rows:
                it = by.get(r.get("ipd"))
                if not it:
                    continue
                r["url"] = it["do_url"]
                st = it["state"]
                if st in SAY:
                    tone, say = SAY[st]
                    if st == "change":
                        say = say % (it["last"]["note"] or "")
                    elif st == "retest":
                        say = say % _tests_text(it["last"]["tests"])
                    r["tone"], r["say"] = tone, say
                    r["review"] = {"state": st, "at": (it["last"] or {}).get("at")}
        except Exception:                                                  # noqa: BLE001 -- his box as before
            pass
        return rows
    offtime_rows._s1348 = True
    return offtime_rows


def _wrap_home(fn):
    def home_data(c):
        d = fn(c)
        try:
            j = alerts_json(c, "bhawna")
            nc = len([a for a in j["items"] if a["kind"] == "critical"])
            d["alerts"] = {"n": j["n"] - nc, "red_n": j["red_n"] - nc, "items": [
                {k: a[k] for k in ("kind", "level", "title", "text", "at", "url")} for a in j["items"] if a["kind"] !=
                "critical"][:5],                          # S1408: the critical values have their own place on her home
                "url": PAGE_ALERTS}
        except Exception:                                                  # noqa: BLE001 -- the key is simply absent
            pass
        return d
    home_data._s1348 = True
    return home_data


def _wrap_modules(W):
    old = W.modules

    def modules(u):
        mods = old(u)
        for m in mods:
            if m["id"] == "lab.alerts":
                m.update(state="live", door=API_ALERTS, method="GET", page=PAGE_ALERTS,
                         what="Doctor alerts: off-time results to check (OK / Change / Retest), DTH laptop closed early, "
                              "report given on balance, overdue, differences (n, red_n, items[{kind, level, title, text,"
                              " at, url}]); POST {id} = Seen")
        return mods
    return modules


def attach(bp, fin_db_getter=None):
    """Called by lab_door.py at import time, after lab_bhawna has put its routes on bp."""
    import lab_bhawna as LB                                                # noqa: PLC0415
    LS, W = _web()
    if LS._fin_db is None and fin_db_getter is not None:
        LS._fin_db = fin_db_getter
    if not getattr(LB.offtime_rows, "_s1348", False):
        LB.offtime_rows = _wrap_offtime(LB.offtime_rows)
    if not getattr(LB.home_data, "_s1348", False):
        LB.home_data = _wrap_home(LB.home_data)
    if not getattr(W.modules, "_s1348", False):
        W.modules = _wrap_modules(W)
        W.modules._s1348 = True
        W.MODULES_VERSION = 5
    bp.add_url_rule(PAGE_ALERTS, "s1348_alerts", alerts_page)
    bp.add_url_rule(API_ALERTS, "s1348_api_alerts", api_alerts, methods=["GET", "POST"])
    bp.add_url_rule(PAGE_CHECK, "s1348_check", check_page)
    bp.add_url_rule(PAGE_DO, "s1348_do", do_page)
    bp.add_url_rule(API_REVIEW, "s1348_review", api_review, methods=["POST"])
    return bp


def main(argv):
    if len(argv) > 1 and argv[1] == "push":
        r = tick()
        return 0 if r.get("ok") else 1
    print("usage: lab_alerts.py push")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
