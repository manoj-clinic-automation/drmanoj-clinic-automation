# -*- coding: utf-8 -*-
"""call_rules.py -- S1447_CALL_RULES (the parent, S733, 18-Dec-2026; the owner's FINAL 08:16 IST, canvas FSqZrW5RBzM24KiHXMz62J). NEW.

THE WHOLE FOLLOW-UP LIST, FROM THE SERVER, AND HIS RULES FOR A FINISHED CALL -- in one place (D1497, D1517; F-2265).
Until now the list came from the evening's call sheet, cut at 120 names, through a Google Sheet. Of 344 due a call 224 stood on no screen.

THE LIST (source): every appointment of every Docterz follow-up log the server holds (docterz_export), and the tracker's own ledger beside it. Each log names
the next thirty days, so a missed evening is in the logs of the days before it. A date that a later log no longer holds was changed in Docterz and is left out.
The first log that holds an appointment gives the day it was advised (D893 then needs no Clinical data report). 60 days back; a patient of the backlog (due
from BACKLOG_FROM) who was never called stays past 60 days until he has been called once.

THE RULES (decide): what the latest settled call says -- his own review, else the caller's answer to 'was the talk clear', else call_facts.py's reading of the
transcript, else the judge's outcome, else what staff filed:
  coming                        rests 3 days, or to the day after the day he named; then back as 'said coming, not come'
  call later / not that day / out of town   the day he named, else 2 / 3 / 7 days
  already seen                  a Docterz visit found -> came; none -> by diagnosis
  on medicines, not coming because better, not coming with no reason   by diagnosis
  complete, treated elsewhere, asked not to call, wrong number   closed
  cost or distance, unhappy, has a problem   Needs you
  not clear                     the one who called is asked the same day; not answered by the end of the day: back on the list the next day
  no answer                     again the next day; on 3 days: Needs you
BY DIAGNOSIS (dx_group): soft = arthritis, degenerative spine, sciatica, rheumatoid, gout, osteoporosis: a soft call after 15 days, once more after 15, then closed .
  care = small injury, heel, tendon, simple pain; none = no diagnosis: one 'how are you' call after 7 days . keep = fracture, after surgery, infection, child:
  back after 3 days; 'not coming' = Needs you. A soft or a how-are-you call that nobody picks up on 2 days waits for the message.

Reads: finance.db, the tracker's ledger, call_facts.db, console.db -- all read-only. Writes: its own store only (PORTAL_CALL_RULES_DB, default
/root/portal/call_rules.db): the caller's answers, his Keep / Close / Put back, and each day's share (so that the twenty stay the same twenty all day).
compare() lays the new list beside the old one and gives every patient who stands on one and not on the other his reason. Counts only leave it.
Display words are English here; the staff page has its own (call_list_page.py).
S1448_CALL_LIST_LIVE (18-Dec-2026): go_live() puts this list in the old one's place for every page that reads calls_console.followup_list; a fault, or the
file OFF, gives the old list back by itself. Added: who said coming and came, the backlog's mark, who is calling a number just now."""
import csv
import datetime as _dt
import json
import os
import re
import sqlite3
import sys
import time

KIT = "S1448_CALL_LIST_LIVE"
LEDGER = os.environ.get("CALL_RULES_LEDGER", "/root/followup_tracker/data/followup_ledger.csv")
FACTS = os.environ.get("CALL_FACTS_DB", "/root/wa/call_facts.db")
STORE_DEFAULT = "/root/portal/call_rules.db"
FIN_DEFAULT = "/root/finance/finance.db"
OFF = os.environ.get("CALL_LIST_OFF", "/root/portal/_off/S1448_CALL_LIST")
CALLING_MIN = 4                     # a call placed from the page shows to the others as being made, at most so long
BACK_DAYS = 60
BACKLOG_FROM = "2026-10-19"         # the day the one-time backlog begins (his word 07:30 18-Dec: cleared in small batches, nobody dropped uncalled)
BACKLOG_TILL = 150                  # ... and no further back than this, whatever happens
EXPORT_SPAN = 30                    # a follow-up log names the next thirty days
SHARE = {"overdue": (20, 0), "lapsed": (12, 8)}                     # a day: so many of the newest, so many of the oldest
REST = {"call_later": 2, "not_that_day": 3, "out_of_town": 7}
COMING_REST = 3
SOFT_AFTER, CARE_AFTER, KEEP_AFTER = 15, 7, 3
TRIES_TO_HIM, TRIES_TO_MSG = 3, 2
PENDING_MIN = 30                    # an answered call waits this long for its reading before it is called not clear
BYDX = ("on_medicines", "already_seen", "better", "refuses")
AI_MAP = {"coming": "coming", "will_come": "coming", "appointment_booked": "coming", "out_of_town": "out_of_town", "on_medication": "on_medicines",
          "cant_communicate": "unclear", "dikha_chuke": "already_seen", "problem": "problem", "escalated": "problem", "close_followup": "complete",
          "not_interested": "refuses", "treatment_elsewhere": "elsewhere", "wrong_number": "wrong_number", "asked_not_to_call": "asked_stop",
          "needs_callback": "call_later", "unclear": "unclear", "": "",
          "resolved_on_call": "other", "info_given_will_act": "other", "enquiry_only": "other", "no_action": "other"}
FILED_MAP = {"coming": "coming", "k_coming": "coming", "in_coming": "coming", "in_will_come": "coming", "in_appointment_booked": "coming", "not_coming": "refuses",
             "k_not_coming": "refuses", "in_not_coming": "refuses", "call_again": "call_later", "k_call_again": "call_later", "in_call_again": "call_later",
             "out_of_town": "out_of_town", "on_medication": "on_medicines", "dikha_chuke": "already_seen", "close_followup": "complete", "problem": "problem"}
FINAL_MAP = {"coming": "coming", "came": "already_seen", "not coming": "refuses", "call again": "call_later"}
ANSWERS = {"coming": "coming", "later": "call_later", "medicines": "on_medicines", "notcoming": "refuses", "no": "again", "yes": ""}
WORDS = {"coming": "coming", "call_later": "call later", "not_that_day": "not that day", "out_of_town": "out of town", "on_medicines": "on medicines",
         "already_seen": "already seen", "complete": "treatment complete", "better": "feeling better", "refuses": "not coming", "cost_distance": "cost or distance",
         "cost": "cost", "distance": "distance", "abusive": "bad language",
         "unhappy": "not satisfied", "elsewhere": "treated elsewhere", "asked_stop": "asked not to call", "wrong_number": "wrong number", "problem": "has a problem", "staff_problem": "staff wrote “to the doctor”, the call could not be read",
         "other": "something else", "unclear": "call not clear", "again": "talk not clear, call again"}
_FRACT = re.compile(r"fract|#|\bfx\b|\bfr\b|disloc|\bpop\b|\bcast\b|\bplaster|\bk-?wire|\bnail|\bplate", re.I)
_SOFT = ("Degenerative Joint Disease", "Radicular Spine Disease", "Degenerative Spine", "Rheumatology", "Rheumatology / Spine", "Metabolic Bone Disease")
_KEEP = ("Infection", "Postoperative Care", "Tumor", "Pediatric Orthopedics", "Trauma / Osteoporosis")


def _d(v):
    s = str(v or "").strip()[:10]
    for f in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return _dt.datetime.strptime(s, f).date()
        except ValueError:
            continue
    return None


def _ck(v):
    s = str(v if v is not None else "").strip()
    return s[:-2] if re.match(r"^\d+\.0$", s) else s


def _m10(v):
    p = re.sub(r"\D", "", str(v or ""))[-10:]
    return p if len(p) == 10 and p != "1" * 10 else ""


def _ro(path):
    return sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=3)


# ---------------------------------------------------------------------------------------------- the list
_KEPT = {}                          # path -> (stamp, rows): a log never changes, the ledger does


def _csv(path, pick):
    st = os.stat(path)
    k, stamp = (path, pick.__name__), (st.st_mtime_ns, st.st_size)
    if k in _KEPT and _KEPT[k][0] == stamp:
        return _KEPT[k][1]
    with open(path, encoding="utf-8-sig", errors="replace", newline="") as fh:
        rows = [x for x in (pick(r) for r in csv.DictReader(fh)) if x]
    _KEPT[k] = (stamp, rows)
    return rows


def _of_log(r):
    d = _d(r.get("Followup Date"))
    a = str(r.get("Appointment ID") or "").strip()
    return (a, _m10(r.get("Mobile No")), str(r.get("Patient Name") or "").strip(), d) if a and d else None


def _of_ledger(r):
    d = _d(r.get("Due_Date"))
    a = str(r.get("Appointment_ID") or "").strip()
    return (a, _m10(r.get("FU_Mobile_Clean")), str(r.get("FU_Name_Raw") or "").strip(), d) if a and d else None


def appointments(today, fin_db=None, ledger=None, back=BACKLOG_TILL):
    """{appointment: {"phone", "name", "due", "first"}} of every follow-up due from `back` days ago on. "first" = the day of the first log that holds it (the day
    it was advised), None when the store begins later than that. Raises when no log can be read -- the caller keeps the old list."""
    con = _ro(fin_db or FIN_DEFAULT)
    try:
        logs = con.execute("SELECT business_date, stored, COALESCE(due_from,''), COALESCE(due_to,'') FROM docterz_export WHERE kind='followup' AND status IN ('current','superseded') "
                           "AND COALESCE(stored,'')<>'' ORDER BY business_date, id").fetchall()
    finally:
        con.close()
    seen, read = {}, []
    for bd, path, lo, hi in logs:
        day = _d(bd)
        if day is None or not os.path.exists(path):
            continue
        try:
            rows = _csv(path, _of_log)
        except Exception:                                            # noqa: BLE001 -- one log that cannot be read is not the whole list
            continue
        i = len(read)
        read.append((day, _d(lo), _d(hi)))
        for a, ph, name, due in rows:
            x = seen.get(a)
            if x is None:
                seen[a] = {"phone": ph, "name": name, "due": due, "first": day, "last": i}
            else:
                x.update(phone=ph or x["phone"], name=name or x["name"], due=due, last=i)
    if not read:
        raise RuntimeError("no follow-up log could be read")
    begin, out = read[0][0], {}
    for a, x in seen.items():
        gone = any(day < x["due"] and (lo is None or lo <= x["due"]) and (hi is None or x["due"] <= hi) for day, lo, hi in read[x["last"] + 1:])
        if gone or (today - x["due"]).days > back:
            continue                                                 # a later log of that span no longer holds it: the date was changed in Docterz
        out[a] = {"phone": x["phone"], "name": x["name"], "due": x["due"], "first": x["first"] if x["first"] > begin else None}
    p = ledger or LEDGER
    if os.path.exists(p):
        try:
            for a, ph, name, due in _csv(p, _of_ledger):
                if a not in seen and due <= today and (today - due).days <= back:
                    out[a] = {"phone": ph, "name": name, "due": due, "first": None}
        except Exception:                                            # noqa: BLE001
            pass
    return out


def label(age):
    return "Due Today" if age <= 0 else ("Grace Period" if age <= 3 else ("Actionable Missed Follow-Up" if age <= 10 else "Probable Dropout"))


def patients(CC, appts, today):
    """One open row a patient (his mobile and his name, S1426), the latest due date kept; one with a later date ahead is not chased on the old one."""
    groups, people, later, removed = {}, {}, set(), 0
    for a in sorted(appts, key=lambda k: (appts[k]["due"], k)):
        x = appts[a]
        n, p = CC.fu_name(x["name"]), x["phone"]
        if p:
            known = people.setdefault(p, [])
            i = next((i for i, k in enumerate(known) if CC.fu_same(k, n)), None)
            if i is None:
                known.append(n)
                i = len(known) - 1
            elif len(n) > len(known[i]):
                known[i] = n
            g = "%s/%d" % (p, i)
        elif n:
            g = "n:" + " ".join(sorted(n))
        else:
            continue
        if x["due"] > today:
            later.add(g)
            continue
        age = (today - x["due"]).days
        removed += g in groups
        groups[g] = {"phone": p, "name": x["name"], "dx": "", "section": label(age), "status": "", "dd": x["due"], "due": x["due"].isoformat(), "first": x["first"], "appt": a}
    for g in later:
        removed += groups.pop(g, None) is not None
    return list(groups.values()), removed


def dx_of(fin_db=None):
    """{clinic ID: (words, group)} from the latest visit with a diagnosis."""
    out = {}
    con = _ro(fin_db or FIN_DEFAULT)
    try:
        for cid, dx, cat, raw in con.execute("SELECT clinic_id, std_dx, category, diagnosis_raw FROM dx_visit WHERE COALESCE(std_dx,'')<>'' ORDER BY visit_date"):
            out[_ck(cid)] = (str(dx), dx_group(cat, raw))
    finally:
        con.close()
    return out


def dx_group(category, raw):
    c = str(category or "").strip()
    if not c:
        return "none"
    if c == "Trauma":
        return "keep" if _FRACT.search(str(raw or "")) else "care"
    return "soft" if c in _SOFT else ("keep" if c in _KEEP else "care")


def slips_today(today, fin_db=None):
    """The clinic IDs with an OPD slip of today: the patient is here."""
    try:
        con = _ro(fin_db or FIN_DEFAULT)
        try:
            return {_ck(r[0]) for r in con.execute("SELECT clinic_id FROM slip WHERE day=? AND series='opd' AND state='ok' AND COALESCE(clinic_id,'')<>''", (today.isoformat(),))}
        finally:
            con.close()
    except sqlite3.Error:
        return set()


# ---------------------------------------------------------------------------------------------- its own store
_SQL = ("CREATE TABLE IF NOT EXISTS answer (jk TEXT PRIMARY KEY, ans TEXT NOT NULL, by_whom TEXT NOT NULL, at TEXT NOT NULL)",
        "CREATE TABLE IF NOT EXISTS act (id INTEGER PRIMARY KEY, pid TEXT NOT NULL, due TEXT NOT NULL, act TEXT NOT NULL, by_whom TEXT NOT NULL, at TEXT NOT NULL)",
        "CREATE TABLE IF NOT EXISTS share (day TEXT NOT NULL, band TEXT NOT NULL, pid TEXT NOT NULL, ord INTEGER NOT NULL, PRIMARY KEY (day, band, pid))",
        "CREATE TABLE IF NOT EXISTS calling (phone TEXT PRIMARY KEY, who TEXT NOT NULL, at TEXT NOT NULL)",
        "CREATE TABLE IF NOT EXISTS given (id INTEGER PRIMARY KEY, pid TEXT NOT NULL, due TEXT NOT NULL, name TEXT NOT NULL, cid TEXT NOT NULL, phone TEXT NOT NULL, said TEXT NOT NULL, "
        "to_whom TEXT NOT NULL, note TEXT NOT NULL, by_whom TEXT NOT NULL, at TEXT NOT NULL, reply TEXT NOT NULL DEFAULT '', reply_at TEXT NOT NULL DEFAULT '', how TEXT NOT NULL DEFAULT '')",
        "CREATE TABLE IF NOT EXISTS told (k TEXT PRIMARY KEY, at TEXT NOT NULL)",
        "CREATE TABLE IF NOT EXISTS summary (k INTEGER PRIMARY KEY, v TEXT NOT NULL, at TEXT NOT NULL)")


def store_path(CC=None):
    v = ""
    if CC is not None:
        v = CC._cfg_path("PORTAL_CALL_RULES_DB", "")
    return v or os.environ.get("PORTAL_CALL_RULES_DB") or STORE_DEFAULT


def _store(path):
    new = not os.path.exists(path)
    con = sqlite3.connect(path, timeout=5)
    for q in _SQL:
        con.execute(q)
    con.commit()
    if new:
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
    return con


def marks(path):
    """({join key: answer}, {patient: [(due, act, at)]})"""
    if not os.path.exists(path):
        return {}, {}
    con = _ro(path)
    try:
        ans = {r[0]: r[1] for r in con.execute("SELECT jk, ans FROM answer")}
        acts = {}
        for pid, due, act, at in con.execute("SELECT pid, due, act, at FROM act ORDER BY id"):
            acts.setdefault(pid, []).append((due, act, _dt.datetime.strptime(at[:19], "%Y-%m-%d %H:%M:%S")))
        return ans, acts
    except sqlite3.Error:
        return {}, {}
    finally:
        con.close()


def put_answer(path, jk, ans, who, now):
    if ans not in ANSWERS:
        raise ValueError(ans)
    con = _store(path)
    try:
        con.execute("INSERT OR REPLACE INTO answer VALUES (?,?,?,?)", (jk, ans, who, now.strftime("%Y-%m-%d %H:%M:%S")))
        con.commit()
    finally:
        con.close()


def put_act(path, pid, due, act, who, now):
    if act not in ("keep", "close", "back"):
        raise ValueError(act)
    con = _store(path)
    try:
        con.execute("INSERT INTO act (pid, due, act, by_whom, at) VALUES (?,?,?,?,?)", (pid, due, act, who, now.strftime("%Y-%m-%d %H:%M:%S")))
        con.commit()
    finally:
        con.close()


# ---- S1455: a patient who needs him, handed to one of the staff, and what came of it
_GIVEN = ("id", "pid", "due", "name", "cid", "phone", "said", "to_whom", "note", "by_whom", "at", "reply", "reply_at", "how")
HOW = ("settled", "doctor")                                          # what the staff member made of it: it is settled, or the doctor must decide
SETTLED_REST = 7                                                     # days a settled patient is left alone before the list asks for him again
AUTO_TO = "shavez"                                                   # the owner, 18-Dec 10:32: "for these cases, automatic escalation should be there for Shavez"
AUTO = ("has a problem", "not satisfied", "bad language", "cost", "distance", "cost or distance", "not coming", WORDS["staff_problem"])      # what a patient said; "no answer on N days" stays with him
# S1457_HANDOVER_FLOW (the owner's final, 18-Dec 11:02 - 11:25): the reason and what to ask, in simple English, on the staff member's page, in the red bar and in the alerts
REASON = {"has a problem": ("Problem", "Ask what the problem is."), WORDS["staff_problem"]: ("Problem", "Ask what the problem is."),
          "not satisfied": ("Complaint", "Ask what the complaint is. Do not argue."), "bad language": ("Bad language", "Ask what upset them. Stay cool."),
          "cost": ("Cost", "Ask what the difficulty is."), "distance": ("Distance", "Ask when they can come. Offer online consultation."),
          "cost or distance": ("Cost or distance", "Ask what the difficulty is, and when they can come. Offer online consultation."),
          "not coming": ("Not coming", "Ask the reason. Explain that treatment is required.")}
BAD = {"problem": "Still has a problem", "staff_problem": "Still has a problem", "unhappy": "Still unhappy", "abusive": "Used bad language again", "cost": "Cost is a difficulty",
       "distance": "Clinic is too far", "cost_distance": "Cost or distance is a difficulty", "refuses": "Will not come"}                  # after the staff member's call: for the doctor
GOOD = {"coming": "Coming", "not_that_day": "Will come another day", "out_of_town": "Out of town", "on_medicines": "Still on medicines", "already_seen": "Already seen",
        "complete": "Treatment complete", "better": "Feeling better", "elsewhere": "Treated elsewhere", "asked_stop": "Asked not to call", "wrong_number": "Wrong number"}      # settled
NO_ANSWER_DAYS = 3                                                   # so many days without an answer: the doctor decides
AGAIN_H = 2                                                          # hours after an unanswered try


def reason_of(g, hist=(), fx=None, ans=None, now=None):
    """(the reason, what to ask): from the call it came of, as the newest reading has it; else as it was when it was handed over."""
    at = _dt.datetime.strptime(g["at"], "%Y-%m-%d %H:%M:%S")
    if g["said"] in REASON and now is not None:
        for c in reversed([c for c in hist if c.get("ch") != "wa" and c["answered"] and c["t"] and c["t"] <= at]):
            w = WORDS.get(outcome(c, fx or {}, ans or {}, now)[0])
            if w in REASON:
                return REASON[w]
            break
    return REASON.get(g["said"]) or ("No answer", "Call again and ask how they are.")


def progress(g, hist, fx, ans, now):
    """What has come of a hand-over, from the calls themselves: {"state": new | tried | later | reading | ask | settled | doctor, "words", "tries": [times], "last", "back": his own
    missed call or None, "jk": the call that raised it, "called_today"}. `hist`: every call of his number."""
    at = _dt.datetime.strptime(g["at"], "%Y-%m-%d %H:%M:%S")
    cs = [c for c in hist if c.get("ch") != "wa" and c["t"]]
    before, after = [c for c in cs if c["t"] <= at], [c for c in cs if c["t"] > at]
    src = next((c for c in reversed(before) if c["answered"] and c.get("has_rec") and c.get("jk")), None)
    talk = None
    for c in reversed([c for c in after if c["answered"]]):
        code, named = outcome(c, fx, ans, now)
        if c["direction"] == "In" and code == "":
            continue                                                 # his own call about something else
        talk = (c, code, named)
        break
    since = talk[0]["t"] if talk else at
    tries = [c["t"] for c in after if c["direction"] == "Out" and not c["answered"]]
    late = [t for t in tries if t > since]
    missed = [c for c in after if c["direction"] == "In" and not c["answered"] and not any(x["answered"] and x["t"] > c["t"] for x in after)]
    out = {"state": "tried" if late else "new", "words": "", "tries": tries, "last": late[-1] if late else None, "back": missed[-1] if missed else None, "jk": src["jk"] if src else "",
           "called_today": any(c["direction"] == "Out" and c["t"].date() == now.date() for c in after), "named": None, "cjk": (talk[0].get("jk") or "") if talk else ""}
    if talk:
        c, code, named = talk
        if code == "pending":
            out["state"] = "reading"
        elif code in BAD:
            out.update(state="doctor", words=BAD[code])
        elif code in GOOD:
            out.update(state="settled", words=GOOD[code] + ((" " + named.strftime("%-d %b")) if named and code in ("coming", "not_that_day", "out_of_town") else ""))
        elif code in ("call_later", "again"):
            out.update(state="later", last=late[-1] if late else c["t"], named=named)
        else:
            out["state"] = "ask"
    if out["state"] in ("tried", "later") and len({t.date() for t in late}) >= NO_ANSWER_DAYS:
        out.update(state="doctor", words="No answer on %d days, %d tries" % (len({t.date() for t in late}), len(late)))
    return out


def give(path, row, to_whom, note, who, now):
    """Hand the patient of `row` (pid, due, name, cid, phone, said) to `to_whom`. One open hand-over a patient: a second one replaces the first."""
    con = _store(path)
    try:
        con.execute("DELETE FROM given WHERE pid=? AND due=? AND reply_at=''", (row["pid"], row["due"]))
        con.execute("INSERT INTO given (pid, due, name, cid, phone, said, to_whom, note, by_whom, at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (row["pid"], row["due"], row["name"], row["cid"], row["phone"], row["said"], to_whom, note, who, now.strftime("%Y-%m-%d %H:%M:%S")))
        con.commit()
    finally:
        con.close()


def take_back(path, pid, due):
    con = _store(path)
    try:
        con.execute("DELETE FROM given WHERE pid=? AND due=? AND reply_at=''", (pid, due))
        con.commit()
    finally:
        con.close()


def given(path):
    """{(patient, due): the newest hand-over}"""
    if not os.path.exists(path):
        return {}
    try:
        con = _ro(path)
        try:
            return {(r[1], r[2]): dict(zip(_GIVEN, r)) for r in con.execute("SELECT %s FROM given ORDER BY id" % ", ".join(_GIVEN))}
        finally:
            con.close()
    except sqlite3.Error:
        return {}


def answer_given(path, gid, text, who, now, how="doctor"):
    """The staff member's own words on it. False = it is not his, or it is answered already."""
    con = _store(path)
    try:
        n = con.execute("UPDATE given SET reply=?, reply_at=?, how=? WHERE id=? AND to_whom=? AND reply_at=''", (text, now.strftime("%Y-%m-%d %H:%M:%S"), how, gid, who)).rowcount
        con.commit()
        return n == 1
    finally:
        con.close()


def told_at(path, prefix):
    """{the rest of the key: when} of the notes kept under `prefix`."""
    if not os.path.exists(path):
        return {}
    try:
        con = _ro(path)
        try:
            return {k[len(prefix):]: at for k, at in con.execute("SELECT k, at FROM told WHERE k LIKE ?", (prefix + "%",))}
        finally:
            con.close()
    except sqlite3.Error:
        return {}


def first_time(path, key, now):
    """True once for each key: the one worker that may tell of it."""
    con = _store(path)
    try:
        n = con.execute("INSERT OR IGNORE INTO told VALUES (?,?)", (key, now.strftime("%Y-%m-%d %H:%M:%S"))).rowcount
        con.commit()
        return n == 1
    finally:
        con.close()


def tell(who, title, body, url, tag):
    """One notification on the clinic app, sent from a thread of its own: no page waits for it. A fault is said in the log, without a name or a number."""
    import threading

    def go():
        try:
            import ring_common
            a, b = ring_common.push_user(who, {"title": title, "body": body, "url": url, "tag": tag, "ttl": 43200, "requireInteraction": True, "renotify": True})
            if not a:
                print("S1455 notice to %s: no device took it (%s)" % (who, b), file=sys.stderr)
        except Exception as ex:                                      # noqa: BLE001
            print("S1455 notice to %s: %s" % (who, type(ex).__name__), file=sys.stderr)
    threading.Thread(target=go, daemon=True).start()


OWNER, EVENING = "manoj", 18


def who_h(r):
    g = r.get("given") or r.get("settled") or {}
    n = r.get("name") or g.get("name") or r.get("phone_h") or "a patient"
    return n + ((" (%s)" % r["cid"]) if r.get("cid") else "")


def place(rows, staff):
    """Where an alert lands: on the one patient it is about, else on the section."""
    base = "/portal/console/staff#" if staff else "/portal/console#fu-given"
    if len(rows) == 1:
        return base + ("g%d" if staff else "/g%d") % rows[0]["given"]["id"]
    return base + ("given" if staff else "")


def tell_staff(rows, title1, titles, body, tag):
    """One alert to the member of staff the rows stand with; titles with the number when there is more than one."""
    n = len(rows)
    tell(rows[0]["given"]["to_whom"], title1 % who_h(rows[0]) if n == 1 else titles % n, body or ", ".join(who_h(r) for r in rows[:6]), place(rows, True), tag)


def tell_given(rows, again=False, note=""):
    """The alert of a new hand-over, to the one it is given to."""
    if len(rows) == 1:
        lab, ask = rows[0]["reason"]
        tell_staff(rows, "Doctor says call again: %s" if again else "Call %s", "", "%s. %s" % (lab, ("Doctor: " + note) if note else "Listen to the recording first."), "calls-given")
    else:
        tell_staff(rows, "", "Call %d patients", "; ".join("%s - %s" % (r["reason"][0], who_h(r)) for r in rows[:5]) + ". Listen to the recordings first.", "calls-given")


def auto_give(path, d, now):
    """A patient who said something that needs a person goes to Shavez by itself, 8 to 21 h, once for each such call: one he took back, or decided, is never handed over again for the same call."""
    if not 8 <= now.hour < 21:
        return
    moved = []
    for r in list(d["needs"]):
        if r.get("given") or r["st"]["why"] not in AUTO or not first_time(path, "auto:%s:%s:%s" % (r["pid"], r["due"], r["st"]["jk"]), now):
            continue
        give(path, {"pid": r["pid"], "due": r["due"], "name": r["name"], "cid": str(r["cid"] or ""), "phone": r["phone"], "said": r["st"]["why"]}, AUTO_TO, "", "auto", now)
        r["given"] = given(path)[(r["pid"], r["due"])]
        r["reason"], r["prog"], r["heard"] = REASON[r["st"]["why"]], progress(r["given"], r["hist"], {}, {}, now), ""
        r["st"] = dict(r["st"], st="given")
        d["needs"].remove(r)
        d["given"].append(r)
        moved.append(r)
    if moved:                                                        # both at the same moment (the owner, 11:23)
        n = len(moved)
        tell_given(moved)
        tell(OWNER, "Given to %s: %s" % (AUTO_TO.title(), "%s, %s" % (moved[0]["name"] or moved[0]["phone_h"], moved[0]["reason"][0].lower()) if n == 1 else "%d patients" % n),
             "%s will listen to the recording and call." % AUTO_TO.title() if n == 1 else "; ".join("%s: %s" % (r["name"] or r["phone_h"], r["reason"][0].lower()) for r in moved[:5]),
             place(moved, False), "calls-auto")


def settle(path, d, now):
    """The result of a hand-over, read from the staff member's own call: settled, or for the doctor. Kept once, told once to both. True when something changed."""
    if not 8 <= now.hour < 21:
        return False
    did = False
    for r in d["given"] + d.get("given_came", []):
        g, p = r["given"], r.get("prog") or {}
        how, words = ("settled", "Came to the clinic") if r["st"]["st"] == "came" else (p.get("state"), p.get("words"))
        if how not in HOW or not answer_given(path, g["id"], words, g["to_whom"], now, how):
            continue
        did = True
        if how == "settled":
            tell(g["to_whom"], "Settled: %s" % who_h(r), "Nothing more to do.", "/portal/console/staff", "calls-given-%d" % g["id"])
            tell(OWNER, "Settled: %s" % who_h(r), words, place([r], False), "calls-given-%d" % g["id"])
        else:
            tell(g["to_whom"], "Sent to doctor: %s" % who_h(r), words, "/portal/console/staff", "calls-given-%d" % g["id"])
            tell(OWNER, "Please decide: %s" % who_h(r), words, "/portal/console#fu-needs/g%d" % g["id"], "calls-given-%d" % g["id"])
    return did


def duty(CC, key, now):
    """(on duty now, since when, absent today) of one member of staff, from the punches. Not known: on duty from ten to eight, never absent."""
    try:
        import presence
        t = presence.today(CC, now)
        p = (t.get("people") or {}).get(key)
        if t.get("ok") and p:
            rw = p.get("rostered")
            return bool(p["on_duty"]), p["in"] or (rw[0] if rw else now), bool(rw and not p["in"] and t["basis"] == "punch" and t["any_punch"] and not t.get("closed") and now >= max(
                rw[0] + _dt.timedelta(hours=1), now.replace(hour=11, minute=0, second=0, microsecond=0)))
    except Exception as ex:                                          # noqa: BLE001
        print("S1457 duty: %s" % type(ex).__name__, file=sys.stderr)
    return 10 <= now.hour < 20, now.replace(hour=10, minute=0, second=0, microsecond=0), False


def remind(CC, path, d, now):
    """While a hand-over is open: the staff member's reminders (on duty only), and at six in the evening the owner's."""
    day = now.date().isoformat()
    by = {}
    for r in d["given"]:
        by.setdefault(r["given"]["to_whom"], []).append(r)
    for key, rows in sorted(by.items()):
        on, since, absent = duty(CC, key, now)
        new = lambda rs, k: [r for r in rs if first_time(path, "%s:%d:%s" % (k, r["given"]["id"], day), now)]      # noqa: E731
        back = [r for r in rows if r["prog"]["back"] and first_time(path, "back:%d:%s" % (r["given"]["id"], r["prog"]["back"]["t"].isoformat()), now)]
        ask = [r for r in rows if r["prog"]["state"] == "ask" and first_time(path, "ask:%d:%s" % (r["given"]["id"], r["prog"]["cjk"]), now)]
        if absent:
            if first_time(path, "absent:%s:%s" % (key, day), now):
                tell(OWNER, "%s is absent" % key.title(), "%d patient%s waiting: %s. You can give them to someone else." % (len(rows), " is" if len(rows) == 1 else "s are", ", ".join(who_h(r) for r in rows[:5])),
                     place(rows, False), "calls-absent")
            continue
        if back:
            tell_staff(back, "%s called you back", "%d patients called you back", "Nobody picked up. Call now.", "calls-back")
        if ask:
            tell_staff(ask, "Call not clear: %s", "%d calls not clear", "Tap Settled or Doctor to decide.", "calls-ask")
        idle = [r for r in rows if r["prog"]["state"] in ("new", "tried", "later") and not r["prog"]["called_today"] and not (r["prog"]["named"] and r["prog"]["named"] > now.date())]
        if now.hour >= EVENING:
            late = new(idle + [r for r in rows if r["prog"]["state"] == "ask"], "six")
            if late:
                tell_staff(late, "Doctor has been told: %s", "Doctor has been told: %d patients", "Not called today, or the call was not answered for.", "calls-late")
                not_called = [r for r in late if r["prog"]["state"] != "ask"]
                tell(OWNER, "%s has not called: %s" % (key.title(), who_h(not_called[0]) if len(not_called) == 1 else "%d patients" % len(not_called)) if not_called else "%s has not answered: %s" % (
                    key.title(), who_h(late[0]) if len(late) == 1 else "%d calls not clear" % len(late)),
                     ", ".join(who_h(r) + (" (call not clear)" if r["prog"]["state"] == "ask" else "") for r in late[:6]), place(late, False), "calls-given-late")
            continue
        if not on:
            continue
        if now.hour >= 16:
            late = new(idle, "four")
            if late:
                new(late, "hour")
                tell_staff(late, "Not called yet: %s", "Not called yet: %d patients", "Doctor will be told at 6 pm.", "calls-late")
        else:
            late = new([r for r in idle if now >= max(since, _dt.datetime.strptime(r["given"]["at"], "%Y-%m-%d %H:%M:%S")) + _dt.timedelta(hours=1)], "hour")
            if late:
                tell_staff(late, "Not called yet: %s", "Not called yet: %d patients", "Listen to the recording, then call.", "calls-late")
        again = [r for r in rows if r["prog"]["state"] in ("tried", "later") and r["prog"]["called_today"] and r["prog"]["last"] and now >= r["prog"]["last"] + _dt.timedelta(hours=AGAIN_H)
                 and not (r["prog"]["named"] and r["prog"]["named"] > now.date()) and first_time(path, "again:%d:%s" % (r["given"]["id"], r["prog"]["last"].isoformat()), now)]
        if again:
            k = len(again[0]["prog"]["tries"])
            tell_staff(again, "Try again: %s", "Try again: %d patients", ("%d tr%s so far." % (k, "y" if k == 1 else "ies")) if len(again) == 1 and k else "", "calls-again")


def watch(CC, path, d, now):
    """The notices of the list: a patient who has newly come to need the owner himself, and the reminders of the hand-overs."""
    if not 8 <= now.hour < 21:
        return
    if first_time(path, "base", now):                                # those who stand there at the install are known to him
        for r in d["needs"]:
            first_time(path, "need:%s:%s:%s" % (r["pid"], r["due"], r["st"]["jk"]), now)
        return
    new = [r for r in d["needs"] if not r.get("given") and r["st"]["why"] not in AUTO and first_time(path, "need:%s:%s:%s" % (r["pid"], r["due"], r["st"]["jk"]), now)]
    if new:
        tell(OWNER, "Call list: %s" % ("%s needs you" % new[0]["name"] if len(new) == 1 else "%d patients need you" % len(new)),
             "; ".join("%s: %s" % (r["name"], r["st"]["why"]) for r in new[:4]), "/portal/console#fu-needs", "calls-needs")
    remind(CC, path, d, now)


def mark_calling(path, phone, who, now):
    con = _store(path)
    try:
        con.execute("INSERT OR REPLACE INTO calling VALUES (?,?,?)", (phone, who, now.strftime("%Y-%m-%d %H:%M:%S")))
        con.commit()
    finally:
        con.close()


def calling(path, now):
    """{phone: (who, when)} of the calls placed from the page in the last few minutes."""
    if not os.path.exists(path):
        return {}
    try:
        con = _ro(path)
        try:
            lo = (now - _dt.timedelta(minutes=CALLING_MIN)).strftime("%Y-%m-%d %H:%M:%S")
            return {p: (w, _dt.datetime.strptime(a, "%Y-%m-%d %H:%M:%S")) for p, w, a in con.execute("SELECT phone, who, at FROM calling WHERE at>=?", (lo,))}
        finally:
            con.close()
    except sqlite3.Error:
        return {}


def share(path, band, rows, today, write=True):
    """{patient: his place} of the patients of `band` to be called today: the newest and the oldest so many, fixed at the day's first reading so that the share
    does not refill."""
    n, o = SHARE[band]
    rs = sorted(rows, key=lambda r: (-r["dd"].toordinal(), r["pid"]))
    pick = [r["pid"] for r in rs[:n]] + [r["pid"] for r in rs[max(n, len(rs) - o):]]
    if not write:
        return {p: i for i, p in enumerate(pick)}
    try:
        con = _store(path)
        try:
            con.execute("BEGIN IMMEDIATE")
            have = [r[0] for r in con.execute("SELECT pid FROM share WHERE day=? AND band=? ORDER BY ord", (today.isoformat(), band))]
            if not have and pick:
                con.executemany("INSERT INTO share VALUES (?,?,?,?)", [(today.isoformat(), band, p, i) for i, p in enumerate(pick)])
                con.execute("DELETE FROM share WHERE day<?", ((today - _dt.timedelta(days=40)).isoformat(),))
                have = pick
            con.commit()
            return {p: i for i, p in enumerate(have)}
        finally:
            con.close()
    except sqlite3.Error:
        return {p: i for i, p in enumerate(pick)}


def facts(jks=None, path=None):
    p = path or FACTS
    if not os.path.exists(p):
        return {}
    try:
        con = _ro(p)
        try:
            return {r[0]: (r[1], _d(r[2])) for r in con.execute("SELECT jk, next, back_date FROM fact")}
        finally:
            con.close()
    except sqlite3.Error:
        return {}


# ---------------------------------------------------------------------------------------------- one call, one patient
def outcome(c, fx, ans, now):
    """(code, the day he named or None) of one ANSWERED call; ('pending', None) while its reading is still on the way; ('', None) = it settles nothing."""
    jk = c.get("jk") or ""
    f = FINAL_MAP.get((c.get("final") or "").strip().lower())
    if f:
        return f, None
    a = ANSWERS.get(ans.get(jk) or "", None)
    if a:
        return a, None
    nxt, back = fx.get(jk, ("", None))
    code = nxt or AI_MAP.get((c.get("ai") or "").strip().lower(), "unclear")
    if code == "unclear" and nxt and AI_MAP.get((c.get("ai") or "").strip().lower(), "unclear") not in ("unclear", "", "other"):
        code = AI_MAP[(c.get("ai") or "").strip().lower()]           # one of the two readings understood the call
    if code == "":
        end = c.get("end") or c.get("t")
        if end is not None and (now - end).total_seconds() < PENDING_MIN * 60:
            return "pending", None
        code = "unclear"
    if code == "unclear":
        code = FILED_MAP.get((c.get("claimed") or "").strip().lower(), "unclear")
        if code == "problem":                                        # S1455 (the owner, 18-Dec 10:20: "nothing in transcript to be flagged"): staff pressed 'to the doctor', the
            code = "unclear" if (c.get("ai") or nxt) else "staff_problem"      # call itself says nothing of the kind -> a call that was not clear; never read at all -> staff's word, said so
    if code == "unclear" and c.get("direction") == "In":
        return "", None                                              # his own call about something else: nobody is asked
    return ("", None) if code == "other" else (code, back)


def decide(r, calls, group, fx, ans, acts, now, visited=None, here=False):
    """Where one patient stands today. r: dd, due, cid, shared . calls: every call of his number since the due day, in order . acts: his marks on this patient.
    visited: a Docterz visit after the one at which this date was given. -> {"st": list|rest|ask|needs|closed|came, "why", "back", "kind": normal|soft|care, "said", "tries"}"""
    today, dd = now.date(), r["dd"]
    age = (today - dd).days
    out = {"st": "list", "why": "", "back": None, "kind": "normal", "said": "", "tries": 0, "jk": "", "who": "", "on": None}

    def put(st, why="", back=None, **k):
        out.update(st=st, why=why, back=back, **k)
        return out
    if here:
        return put("came", "slip today")
    mine = [(a, at) for due, a, at in acts if due == r["due"]]
    last_act = mine[-1] if mine else None
    if last_act and last_act[0] == "close":
        return put("closed", "you closed it")
    back_at = max((at for a, at in mine if a == "back"), default=None)
    keep_at = max((at for a, at in mine if a in ("keep", "back")), default=None)
    calls = [c for c in calls if c.get("ch") != "wa" and c["day"] >= r["due"] and not (
        r.get("shared") and r.get("cid") and _ck(c.get("v_cid")) not in ("", _ck(r["cid"])))]
    outs = []
    for c in calls:
        if not c["answered"] or (back_at and c["t"] and c["t"] <= back_at):
            continue
        code, named = outcome(c, fx, ans, now)
        if code:
            outs.append((c, code, named))
    last = outs[-1] if outs else None
    since = max((x for x in ((last[0]["t"] if last else None), keep_at) if x is not None), default=None)
    missed = sorted({c["day"] for c in calls if c["direction"] == "Out" and not c["answered"] and (since is None or (c["t"] and c["t"] > since))})
    out["tries"] = len(missed)
    if last is None:
        if age > 14 and group in ("soft", "care", "none"):
            out["kind"] = "soft" if group == "soft" else "care"      # a lapsed patient is asked how he is, never why he did not come
    else:
        c, code, named = last
        cd = _d(c["day"])
        out.update(said=code, jk=c.get("jk") or "", who=c.get("agent_h") or "", on=cd)
        dxn = len({x[0]["day"] for x in outs if x[1] in BYDX})
        if code == "pending":
            return put("rest", "the call is being read", today)
        if code == "again":
            out["why"] = "talk not clear"
        elif code == "unclear":
            if cd == today and out["jk"]:
                return put("ask", "call not clear")
            out["why"] = "call not clear"
        elif code == "coming":
            b = max(cd + _dt.timedelta(days=COMING_REST), (named + _dt.timedelta(days=1)) if named else cd)
            if today < b:
                return put("rest", "coming", b)
            out["why"] = "said coming, not come"
        elif code in REST:
            b = named if named and named > cd else cd + _dt.timedelta(days=REST[code])
            if today < b:
                return put("rest", WORDS[code], b)
            out["why"] = "said " + WORDS[code]
        elif code in ("complete", "elsewhere", "asked_stop", "wrong_number"):
            return put("closed", WORDS[code])
        elif code in ("cost_distance", "cost", "distance", "abusive", "unhappy", "problem", "staff_problem"):
            if not (keep_at and c["t"] and keep_at > c["t"]):
                return put("needs", WORDS[code])
            out["why"] = WORDS[code]
        elif code in BYDX:
            if code == "already_seen" and visited is not None:
                return put("came", "already seen", visited)
            if group == "keep":
                if code == "refuses" and not (keep_at and c["t"] and keep_at > c["t"]):
                    return put("needs", "not coming")
                b = cd + _dt.timedelta(days=KEEP_AFTER)
                if today < b:
                    return put("rest", WORDS[code], b)
                out["why"] = "said " + WORDS[code]
            else:
                soft = group == "soft"
                first = dxn == 1 and not (age > 14 and code == "better" and (cd - dd).days > 14)      # a lapsed patient's first call was the how-are-you call
                if (code == "better" and not first) or dxn > (2 if soft else 1):
                    return put("closed", WORDS[code])
                b = cd + _dt.timedelta(days=SOFT_AFTER if soft else CARE_AFTER)
                if today < b:
                    return put("rest", WORDS[code], b, kind="soft" if soft else "care")
                out.update(why="said " + WORDS[code], kind="soft" if soft else "care")
    # on the list: the tries since the last word
    t_days = [x for x in missed if x < today.isoformat()]
    if out["kind"] != "normal" and len(t_days) >= TRIES_TO_MSG:
        return put("rest", "no answer on %d days, for the message" % len(t_days), None)
    if out["kind"] == "normal" and len(t_days) >= TRIES_TO_HIM:
        return put("needs", "no answer on %d days" % len(t_days))
    return out


# ---------------------------------------------------------------------------------------------- the list, for every page that shows it
def followup_list(CC, conn, now, fin_db=None, inbox_path=None, share_write=True):
    """calls_console.followup_list's own shape, from the whole list and his rules, and beside it: needs, ask, rest, closed_call, whole, share. Raises on a fault
    (the caller then keeps the old list)."""
    today, fin = now.date(), fin_db or os.environ.get("FINANCE_DB") or FIN_DEFAULT
    out = {"found": True, "src": "server", "bands": [], "came": [], "today": {}, "who": [], "visits_ok": False, "removed": 0, "open": 0, "wa_ok": True, "fl": {},
           "advice_ok": False, "advised": 0, "early": 0, "dropped": 0, "needs": [], "given": [], "ask": [], "rest": [], "closed_call": [], "whole": 0, "share": {}, "new": True, "sc": {"n": 0, "came": 0, "no": 0, "left": 0}}
    rows, out["removed"] = patients(CC, appointments(today, fin), today)
    pats = {}
    for r in conn.execute(CC._PAT_SQL):
        pats[r[0]] = r
    phones = {r["phone"] for r in rows if r["phone"]}
    family = CC.fu_family(fin, phones)
    n_on = {}
    for r in rows:
        p = pats.get(r["phone"]) if r["phone"] else None
        r["cid"] = ((p[5] or "").strip() if p else "")
        n_on[r["phone"]] = n_on.get(r["phone"], 0) + 1
        fm = family.get(r["phone"]) or []
        r["known"] = CC.fu_who(r["name"], fm, r["cid"])
        if r["known"] and r["known"] != _ck(r["cid"]):
            r["cid"], r["not_p"] = r["known"], True
        r["others"] = {c for c, w, _s in fm if r["known"] and c != r["known"] and w and not CC.fu_same(w, CC.fu_name(r["name"]))}
    for r in rows:
        r["shared"] = bool(r["phone"]) and n_on[r["phone"]] > 1
        p = pats.get(r["phone"]) if r["phone"] else None
        if r["shared"] and not r["known"] and p and not CC.fu_same(CC.fu_name(p[1]), CC.fu_name(r["name"])):
            r["cid"], r["not_p"] = "", True
    oldest = min([r["dd"] for r in rows] or [today])
    R = CC._ro()
    adv = CC.fu_advice(fin, oldest, today)
    visits = R.visits_since((oldest - _dt.timedelta(days=120)).isoformat(), today, fin)
    out["visits_ok"], out["advice_ok"] = bool(visits.get("ok")), True
    if not out["visits_ok"]:
        raise RuntimeError("the visits could not be read")
    ids_n = {}
    for k, v in (visits.get("by_id") or {}).items():
        ids_n.setdefault(_ck(k), []).extend(v)
    fps, keepers = {}, []
    for r in rows:                                                   # who came back, before any call is read
        ds_id = sorted(ids_n.get(_ck(r["cid"]), ())) if r["cid"] else []
        presc = adv["by"].get((_ck(r["cid"]), r["dd"])) if (r["cid"] and adv.get("ok")) else None
        if presc is None and r["first"] is not None:
            presc = max((d for d in ds_id if d <= r["first"] and d < r["dd"]), default=None)
        r["advised"] = (r["dd"] - presc).days if presc is not None else None
        out["advised"] += presc is not None
        ds_fp = []
        if r["phone"]:
            if r["phone"] not in fps:
                try:
                    fps[r["phone"]] = R._mobile_fp(r["phone"])
                except Exception:                                    # noqa: BLE001
                    fps[r["phone"]] = ""
            if fps[r["phone"]]:
                ds_fp = [d for d, c in visits["by_fp"].get(fps[r["phone"]], ()) if _ck(c) not in r["others"]]
            else:
                out["visits_ok"] = False
        r["visit"] = CC.fu_return_day(r["dd"], ds_id, ds_fp, presc, None)
        r["any_visit"] = max((d for d in ds_id if presc is not None and d > presc), default=None)
        r["age"] = (today - r["dd"]).days
        if r["visit"] is not None and r["visit"] < today - _dt.timedelta(days=6):
            continue                                                 # came back long ago
        keepers.append(r)
    rows = keepers
    phones = {r["phone"] for r in rows if r["phone"]}
    lo = min([r["dd"] for r in rows] + [today - _dt.timedelta(days=BACK_DAYS)])
    has_ca = CC._table_exists(conn, "call_agent")
    sql = CC._CALLS_SQL if has_ca else CC._CALLS_SQL.replace("LEFT JOIN call_agent ca ON ca.join_key=c.join_key AND c.join_key<>''",
                                                             "LEFT JOIN (SELECT '' AS join_key, '' AS agent WHERE 0) ca ON 0")
    by = {}
    for row in conn.execute(sql, (lo.isoformat(), today.isoformat())):
        if CC.phone_of(row) in phones:
            it = CC.call_item(row, pats, now)
            by.setdefault(it["phone"], []).append(it)
    wa, out["wa_ok"] = CC.wa_items(inbox_path, (today - _dt.timedelta(days=BACK_DAYS)).isoformat(), today.isoformat(), phones)
    for w in wa:
        by.setdefault(w["phone"], []).append(w)
    for v in by.values():
        v.sort(key=lambda x: (x["t"] or _dt.datetime.min, str(x["id"])))
    fx, dxs, here = facts(), dx_of(fin), slips_today(today, fin)
    path = store_path(CC)
    ans, acts = marks(path)
    handed, heard = given(path), told_at(path, "heard:")
    out["given_came"], out["settled_rows"] = [], []
    wk = (today - _dt.timedelta(days=6)).isoformat()
    out["settled"] = sorted((g for g in handed.values() if g["how"] == "settled" and g["reply_at"][:10] >= wk), key=lambda g: g["reply_at"], reverse=True)
    away = CC.s870_away_days(fin, lo.isoformat(), today.isoformat())
    bands, who, t_closed = {k: [] for k, _t, _s in CC.FU_BANDS}, {}, []
    for r in rows:
        p = pats.get(r["phone"]) if r["phone"] else None
        dxw, r["group"] = dxs.get(_ck(r["cid"]), ("", "none")) if r["cid"] else ("", "none")
        r["pid"] = _ck(r["cid"]) or (r["phone"] + "/" + " ".join(sorted(CC.fu_name(r["name"]))))
        r["name"] = r["name"] or ((p[1] or "").strip() if p else "")
        r["dx"] = dxw or ((p[2] or "").strip() if (p and not r.get("not_p")) else "")
        r["away"] = r["due"] in away
        r["phone_h"], r["due_h"], r["due_wd"] = CC.fmt_num(r["phone"]), r["dd"].strftime("%-d %b"), r["dd"].strftime("%a %-d %b")
        hist = by.get(r["phone"], []) if r["phone"] else []
        tries = [t for t in hist if t["day"] and t["day"] >= r["due"]]
        CC.fu_row_state(r, tries, r["visit"], today, strict=(r["age"] > 0), hist=hist)
        r["hist"] = [t for t in hist if t["day"] and t["day"] >= (r["dd"] - _dt.timedelta(days=3)).isoformat()]
        g = handed.get((r["pid"], r["due"]))                         # S1455
        done = g if g and g["reply_at"] and g["how"] == "settled" else None
        mine = list(acts.get(r["pid"], ()))
        if done:                                                     # settled by Shavez: the calls before his word are behind us
            done_at = _dt.datetime.strptime(done["reply_at"], "%Y-%m-%d %H:%M:%S")
            mine = sorted(mine + [(r["due"], "keep", done_at)], key=lambda x: x[2])
        s = {"st": "came", "why": "visit", "back": r["visit"], "kind": "normal", "said": "", "tries": 0, "jk": "", "who": "", "on": None} if r["visit"] is not None else \
            decide(r, tries, r["group"], fx, ans, mine, now, visited=r["any_visit"], here=bool(r["cid"]) and _ck(r["cid"]) in here)
        if done:
            r["settled"] = done
            b = done_at.date() + _dt.timedelta(days=SETTLED_REST)
            fresh = any(t.get("jk") == s["jk"] and t["t"] and t["t"] > done_at for t in tries if s["jk"] and t.get("ch") != "wa")
            if s["st"] in ("list", "ask") and not fresh and s["said"] not in GOOD and today < b:
                s = dict(s, st="rest", why="settled by %s" % done["to_whom"].title(), back=b)
            r["reason"], r["prog"], r["heard"] = reason_of(done, hist, fx, ans, now), progress(done, hist, fx, ans, now), heard.get(str(done["id"]), "")
            if done["reply_at"][:10] >= wk:
                out["settled_rows"].append(r)
            g = None
        if g:
            r["reason"], r["prog"], r["heard"] = reason_of(g, hist, fx, ans, now), progress(g, hist, fx, ans, now), heard.get(str(g["id"]), "")
            if s["st"] == "came" and not g["reply_at"]:
                r["given"] = g
                out["given_came"].append(r)
        if g and s["st"] != "came" and not any(du == r["due"] and at.strftime("%Y-%m-%d %H:%M:%S") >= (g["reply_at"] or g["at"]) for du, _a, at in acts.get(r["pid"], ())):
            r["given"] = g
            s = dict(s, st="needs" if g["reply_at"] else "given", why=g["said"] if not g["reply_at"] else (g["reply"] if g["how"] == "doctor" and g["reply"] in BAD.values() else g["said"]))
        r["st"] = s
        r["closed"], r["closed_day"] = ("came", r["visit"] or s["back"] or today) if s["st"] == "came" else ("", None)
        if s["st"] != "came" and r["age"] > BACK_DAYS and (r["due"] < BACKLOG_FROM or any(t["direction"] == "Out" for t in tries if t.get("ch") != "wa")):
            continue                                                 # past 60 days; the backlog stays until it has been called once
        week = (today - _dt.timedelta(days=6)).isoformat()
        told = [t for t in tries if t.get("ch") != "wa" and t["answered"] and t["day"] >= week and outcome(t, fx, ans, now)[0] == "coming"]
        if told:                                                     # said coming in the last 7 days: did he?
            out["sc"]["n"] += 1
            out["sc"]["came" if s["st"] == "came" else ("left" if s["st"] == "rest" and s["said"] == "coming" else "no")] += 1
        la = next((t for t in reversed(tries) if t.get("ch") != "wa" and t["answered"]), None)
        r["tries_n"], r["his_n"] = sum(1 for t in tries if t.get("ch") != "wa" and t["direction"] == "Out"), sum(1 for t in tries if t.get("ch") != "wa" and t["direction"] == "In")
        filed = FILED_MAP.get((la.get("claimed") or "").strip().lower(), "") if la else ""
        r["differs"] = la["claimed_h"] if (filed and s["said"] and la.get("jk") == s["jk"] and {filed, s["said"]} in ({"coming", "refuses"}, {"coming", "complete"})) else ""
        for t in tries:
            if t.get("ch") != "wa" and t["direction"] == "Out" and t["day"] == today.isoformat():
                who.setdefault(t["agent_h"] or "staff", set()).add(r["phone"])
        if s["st"] == "came":
            if r["dd"] == today:
                t_closed.append(r)
            if r["closed_day"] >= today - _dt.timedelta(days=6):
                out["came"].append(r)
            continue
        if s["st"] == "closed":
            if s["on"] is None or s["on"] >= today - _dt.timedelta(days=6):
                out["closed_call"].append(r)
            continue
        out["whole"] += 1
        if s["st"] in ("needs", "given", "ask", "rest"):
            out[s["st"]].append(r)
            r["band"] = CC.fu_band(r["age"])
            continue
        bands[CC.fu_band(r["age"])].append(r)
    order = {"rose": 0, "amber": 1, "green": 2, "grey": 3}
    on = {}
    for k, _t, _s in CC.FU_BANDS:
        for x in bands[k]:
            x["also"] = ""
            if x["phone"]:
                on.setdefault(x["phone"], []).append(x)
    for g in on.values():
        for x in g:
            x["also"] = " · ".join("%s, due %s" % (y["name"] or "another patient", y["due_h"]) for y in g if y is not x)
    tday = today.isoformat()
    for k, title, sub in CC.FU_BANDS:
        sub = {"lapsed": "15–60 days late"}.get(k, sub)
        lst = sorted(bands[k], key=lambda x: (-x["dd"].toordinal(), order.get(x["tone"], 9), x["name"]))
        resting = [x for x in out["rest"] + out["needs"] + out["given"] + out["ask"] if x["band"] == k and x["line_today"]]      # reached today and so off the list: still today's work done
        sh = share(path, k, lst + resting, today, share_write) if k in SHARE else None
        for x in lst:
            x["share"] = sh is None or x["pid"] in sh
            x["old"] = bool(sh) and x["pid"] in sh and sh[x["pid"]] >= SHARE[k][0]      # one of the backlog's eight
        work = [x for x in lst + resting if sh is None or x["pid"] in sh or x["line_today"]]
        n = len(lst)
        ct = sum(1 for x in work if x["line_today"])
        goal = len(work) if sh is None else max(len(sh), ct)
        rt = sum(1 for x in work if x["reached_today"])
        left = sum(1 for x in lst if x["share"] and not x["line_today"])
        tone = "green" if not left else ("rose" if ct == 0 else "amber")
        out["bands"].append((k, title, sub, lst, n, sum(1 for x in lst if x["called"]), sum(1 for x in lst if x["reached"]), tone))
        tl = sorted((t for x in work for t in x["hist"] if t.get("ch") != "wa" and t["day"] == tday), key=lambda t: t["t"] or _dt.datetime.min)
        out["fl"][k] = {"n": n, "ct": ct, "rt": rt, "goal": goal, "left": left, "coming": sum(1 for x in work if x["reached_today"] and x["st"]["said"] == "coming"),
                        "na": ct - rt, "ec": sum(1 for x in lst if x["line_before"]), "er": sum(1 for x in lst if x["reached_before"]), "tone": tone, "last": tl[-6:]}
        out["share"][k] = None if sh is None else len(sh)
        out["open"] += n
    out["came"].sort(key=lambda x: (x["closed_day"] or today), reverse=True)
    t_all = bands["today"] + [x for x in out["rest"] + out["needs"] + out["given"] + out["ask"] + out["closed_call"] if x["dd"] == today] + t_closed
    out["today"] = {"due": len(t_all), "called": sum(1 for x in t_all if x["called"]), "reached": sum(1 for x in t_all if x["reached"]), "came": len(t_closed)}
    out["who"] = sorted(((k, len(v)) for k, v in who.items()), key=lambda x: -x[1])
    for k in ("needs", "given", "ask", "rest", "closed_call"):
        out[k].sort(key=lambda x: (-(x["st"]["on"] or x["dd"]).toordinal(), x["name"]))
    return out


# ---------------------------------------------------------------------------------------------- the proof: the new list beside the old one
def _fp(R, phone):
    try:
        return R._mobile_fp(phone)
    except Exception:                                                # noqa: BLE001
        return ""


def compare(CC, conn, now, fin_db=None, inbox_path=None):
    """Every patient on one list and not on the other, with the reason -- counts only. 'unexplained' must be 0 before the new list is shown to anybody."""
    old = CC.followup_list(conn, now, fin_db=fin_db, inbox_path=inbox_path) if not getattr(CC, "followup_list_old", None) else CC.followup_list_old(conn, now, fin_db=fin_db, inbox_path=inbox_path)
    new = followup_list(CC, conn, now, fin_db=fin_db, inbox_path=inbox_path, share_write=False)

    def keyed(lists):
        o = {}
        for st, rs in lists:
            for r in rs:
                o[(r["phone"], r["due"], CC.fu_name(r["name"]))] = (st, r)
        return o
    A = keyed([(b[0], b[3]) for b in old["bands"]])
    B = keyed([(b[0], b[3]) for b in new["bands"]] + [(k, new[k]) for k in ("needs", "given", "ask", "rest", "closed_call", "came")])
    raw = {}
    for a, x in appointments(now.date(), fin_db).items():
        raw.setdefault(x["phone"], []).append(x)
    miss, add, unex = {}, {}, []

    def near(k, M):
        return next((m for m in M if m[0] == k[0] and m[0] and CC.fu_same(m[2], k[2])), None)
    for k, (st, r) in A.items():
        m = k if k in B else near(k, B)
        if m is not None:
            nst, nr = B[m]
            if nst in ("today", "grace", "overdue", "lapsed"):
                w = "on both"
            elif nst == "came":
                w = "came: " + nr["st"]["why"]
            else:
                w = "%s: %s" % (nst, re.sub(r"\d+", "n", nr["st"]["why"]))
        else:
            xs = [x for x in raw.get(k[0], []) if CC.fu_same(CC.fu_name(x["name"]), k[2])]
            w = "a later date given" if any(x["due"] > now.date() for x in xs) else ("came back by the first-log rule" if xs else "")
            if not w:
                unex.append(("old only", st, r["age"]))
                w = "UNEXPLAINED"
        miss[w] = miss.get(w, 0) + 1
    sheet = {}
    for x in CC._fu_source(conn)[0]:
        sheet.setdefault((str(x[3])[-10:], str(x[5])[:10]), []).append(CC.fu_name(x[2]))
    today, R = now.date(), CC._ro()
    vis = R.visits_since((today - _dt.timedelta(days=BACK_DAYS)).isoformat(), today, fin_db or FIN_DEFAULT)
    old_came = keyed([("came", old["came"])])
    for k, (st, r) in B.items():
        if st not in ("today", "grace", "overdue", "lapsed") or k in A or near(k, A):
            continue
        if not any(CC.fu_same(n, k[2]) for n in sheet.get((k[0], k[1]), ())):
            w = "never on the sheet (cut at 120)" if r["age"] > 3 else "not on the sheet, %d days late" % r["age"]
        elif k in old_came or near(k, old_came):
            w = "closed before by the Not coming button"
        elif r["nc_filed"]:
            w = "closed before by the Not coming button"
        elif any(d >= r["dd"] - _dt.timedelta(days=30) and _ck(c) != _ck(r["cid"]) for d, c in (vis.get("by_fp") or {}).get(_fp(R, k[0]), ())):
            w = "closed before by a relative's visit on the same number"
        elif any(p == k[0] and due > today.isoformat() and any(CC.fu_same(n, k[2]) for n in ns) for (p, due), ns in sheet.items()):
            w = "the old sheet holds a later date than Docterz"
        else:
            w = "UNEXPLAINED"
            unex.append(("new only", st, r["age"]))
        add[w] = add.get(w, 0) + 1
    cnt = lambda rs, f: {k: sum(1 for r in rs if f(r) == k) for k in sorted({f(r) for r in rs})}      # noqa: E731
    return {"ok": True, "visits_ok": bool(old["visits_ok"] and new["visits_ok"]), "found": bool(old["found"]), "kit": KIT, "at": now.strftime("%Y-%m-%d %H:%M"), "old": {b[0]: b[4] for b in old["bands"]}, "new": {b[0]: b[4] for b in new["bands"]},
            "whole": new["whole"], "needs": cnt(new["needs"], lambda r: re.sub(r"\d+", "n", r["st"]["why"])), "ask": len(new["ask"]),
            "rest": cnt(new["rest"], lambda r: re.sub(r"\d+", "n", r["st"]["why"])), "closed_call": cnt(new["closed_call"], lambda r: r["st"]["why"]),
            "came": cnt(new["came"], lambda r: r["st"]["why"]), "old_patients": miss, "new_patients": add, "unexplained": unex[:40], "facts": len(facts()),
            "groups": cnt([r for b in new["bands"] for r in b[3]], lambda r: r["group"]), "lines": {k: {x: y for x, y in v.items() if x != "last"} for k, v in new["fl"].items()}}


_LAST = [None, None, None]          # (the connection, when, the list): the pages of one request ask for it two or three times


def forget():
    _LAST[0] = None
    _SAID[0] = None                                                  # his tap reaches the command console at the next look, not a minute later


_SAID = [None]


def settled_on(path, day):
    """What the staff settled on this day: [[name, who, his words, hh:mm]], the newest first."""
    rows = [g for g in given(path).values() if g["how"] == "settled" and g["reply_at"][:10] == day.isoformat()]
    return [[g["name"], g["to_whom"], g["reply"], g["reply_at"][11:16], g["id"]] for g in sorted(rows, key=lambda g: g["reply_at"], reverse=True)][:20]


def keep_summary(path, d, now):
    """S1451: the list's own counts, once a minute, for his command console (finance/owner_console.py reads them): the one line,
    and (S1453) the patients who need him, for its own 'Needs you'. The store is the owner's alone (600)."""
    if _SAID[0] is not None and 0 <= (now - _SAID[0]).total_seconds() < 60:
        return False
    _SAID[0] = now
    L = d["fl"].values()
    v = {"whole": d["whole"], "goal": sum(x["goal"] for x in L), "called": sum(x["ct"] for x in L), "reached": sum(x["rt"] for x in L), "needs": len(d["needs"]),
         "given": [[r["given"]["id"], r["name"] or r["phone_h"], r["given"]["to_whom"], r["reason"][0], r["given"]["at"], r["prog"]["state"], str(r["cid"] or "")] for r in d["given"][:40]],      # S1455: the red bar of his page, and the owner's line
         "settled": settled_on(path, now.date()),
         "who": [[r["name"], str(r["cid"] or ""), r["phone"], (r["given"]["to_whom"].title() + ": " + r["given"]["reply"]) if r.get("given") else r["st"]["why"], r["st"]["on"].isoformat() if r["st"]["on"] else "", r["given"]["id"] if r.get("given") else 0] for r in d["needs"][:40]]}
    con = _store(path)
    try:
        con.execute("INSERT OR REPLACE INTO summary VALUES (1,?,?)", (json.dumps(v), now.strftime("%Y-%m-%d %H:%M")))
        con.commit()
    finally:
        con.close()
    return True


def go_live(CC):
    """The new list in the old one's place, for every page. A fault, or the file OFF, gives the old list back, page by page."""
    if getattr(CC, "followup_list_old", None):
        return
    old = CC.followup_list

    def followup_list_live(conn, now, fin_db=None, inbox_path=None):
        if os.path.exists(OFF):
            return old(conn, now, fin_db=fin_db, inbox_path=inbox_path)
        if _LAST[0] is conn and abs((now - _LAST[1]).total_seconds()) < 3:
            return _LAST[2]
        try:
            d = followup_list(CC, conn, now, fin_db=fin_db, inbox_path=inbox_path)
        except Exception as ex:                                      # noqa: BLE001
            print("S1448 the new call list failed, the old one is shown: %s" % type(ex).__name__, file=sys.stderr)
            return old(conn, now, fin_db=fin_db, inbox_path=inbox_path)
        _LAST[:] = [conn, now, d]
        try:
            if settle(store_path(CC), d, now):                       # S1457: a result read from his call -> the list as it now stands
                d = followup_list(CC, conn, now, fin_db=fin_db, inbox_path=inbox_path)
                _LAST[:] = [conn, now, d]
                _SAID[0] = None
            auto_give(store_path(CC), d, now)                        # S1455
        except Exception as ex:                                      # noqa: BLE001 -- he stays in Needs you
            print("S1455 hand-over: %s" % type(ex).__name__, file=sys.stderr)
        try:
            if keep_summary(store_path(CC), d, now):
                watch(CC, store_path(CC), d, now)
        except Exception as ex:                                      # noqa: BLE001 -- the console's line alone waits
            print("S1451 summary: %s" % type(ex).__name__, file=sys.stderr)
        return d
    CC.followup_list_old, CC.followup_list = old, followup_list_live
    import threading
    threading.Thread(target=beat, args=(CC,), daemon=True).start()


BEAT = 300


def look(CC, now):
    """S1455: one read of the list when no page has read it for four minutes, so that the owner's notices do not wait for somebody to open a page."""
    if not 8 <= now.hour < 21 or os.path.exists(OFF):
        return False
    path = store_path(CC)
    if os.path.exists(path):
        con = _ro(path)
        try:
            r = con.execute("SELECT at FROM summary").fetchone()
        finally:
            con.close()
        if r and 0 <= (now - _dt.datetime.strptime(r[0], "%Y-%m-%d %H:%M")).total_seconds() < BEAT - 60:
            return False
    conn = CC._H["console_conn"]() if CC._H.get("console_conn") else None
    if conn is None:
        return False
    try:
        CC.followup_list(conn, now, fin_db=CC._cfg_path("FINANCE_DB_PATH", None), inbox_path=CC._cfg_path("PORTAL_INBOX_DB", CC.INBOX_DB_DEFAULT))
    finally:
        conn.close()
    return True


def beat(CC):
    while True:
        time.sleep(BEAT)
        try:
            look(CC, CC.now_ist(None).replace(tzinfo=None))
        except Exception as ex:                                      # noqa: BLE001 -- the next look comes in five minutes
            print("S1455 look: %s" % type(ex).__name__, file=sys.stderr)


def mount(app, gate, CC):
    """One door, his login only: the comparison, counts only. No page shows it."""
    from flask import jsonify

    @app.route("/portal/console/api/newlist", endpoint="s1447_newlist")
    @gate
    def _newlist():
        conn = CC._H["console_conn"]() if CC._H.get("console_conn") else None
        if conn is None:
            return jsonify({"ok": False, "error": "no_console"}), 503
        try:
            t = _dt.datetime.now()
            d = compare(CC, conn, CC.now_ist(None), fin_db=CC._cfg_path("FINANCE_DB_PATH", None), inbox_path=CC._cfg_path("PORTAL_INBOX_DB", CC.INBOX_DB_DEFAULT))
            d["ms"] = int((_dt.datetime.now() - t).total_seconds() * 1000)
        except Exception as ex:                                      # noqa: BLE001
            tb = ex.__traceback__
            while tb.tb_next:
                tb = tb.tb_next
            d = {"ok": False, "error": type(ex).__name__, "line": tb.tb_lineno, "file": os.path.basename(tb.tb_frame.f_code.co_filename)}
        finally:
            conn.close()
        resp = jsonify(d)
        resp.headers["Cache-Control"] = "no-store"
        return resp


if __name__ == "__main__":
    # --compare: the proof, from the server's own line, read-only. Exit 0 = every patient who differs has his reason.
    if sys.argv[1:2] != ["--compare"]:
        sys.exit("by hand: call_rules.py --compare")
    sys.path.insert(0, os.environ.get("PORTAL_DIR", "/root/portal"))
    import calls_console as _cc
    _c = _ro(os.environ.get("CC_CONSOLE_DB", "/root/wa/console.db"))
    _c.row_factory = sqlite3.Row
    _d = compare(_cc, _c, _cc.now_ist(None), fin_db=os.environ.get("FINANCE_DB") or FIN_DEFAULT, inbox_path=_cc.INBOX_DB_DEFAULT)
    print("COMPARE S1448 old %d, new %d, not back %d, unexplained %d%s" % (sum(_d["old"].values()), sum(_d["new"].values()), _d["whole"], len(_d["unexplained"]),
                                                                         "" if (_d["visits_ok"] and _d["found"]) else ", NOT A PROOF (the visits or the old list could not be read)"))
    for _k in ("old_patients", "new_patients", "unexplained"):
        print("   %s: %s" % (_k, _d[_k]))
    sys.exit(0 if (not _d["unexplained"] and _d["visits_ok"] and _d["found"]) else 1)
