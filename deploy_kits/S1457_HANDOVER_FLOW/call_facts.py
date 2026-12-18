#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""call_facts.py -- S1447_CALL_RULES (the parent, S733, 18-Dec-2026; the owner's FINAL 08:16 IST on the call list). NEW.

WHAT THE PATIENT SAID NEXT, AND THE DAY HE NAMED. call_verdict.py judges every call and writes the Sheet; its outcome list is frozen, and it has no
'call later', no named day and no reason for a 'not coming'. The owner's rules for the follow-up list need all three. This file asks one short question
more about the same transcript and keeps the answer in a store of its own. The judge's prompt, its answer and the Sheet are not touched: a fault here
never costs a verdict.

  store   /root/wa/call_facts.db, table fact (one row a call, by its join key; mode 600; on the box only)
  asked   by call_verdict.py, right after its own row is written (learn()), and by --backfill for the calls already judged
  sent    the transcript, the direction and the day of the call -- no name, no number, no ID, nobody's filed outcome (the blind rule, D62)

  call_facts.py --selftest          offline, no key
  call_facts.py --test              nine made-up calls through the real model (the installer); prints right / wrong, writes nothing
  call_facts.py --backfill DAYS     the answered calls of the last DAYS days that have a transcript in console.db and no row here
  call_facts.py --counts            counts only
"""
import argparse
import datetime as dt
import json
import os
import re
import sqlite3
import sys
import time

KIT = "S1447_CALL_RULES"
VER = "f3-S1457"                    # S1448: the calendar in the question . S1457: cost and distance apart, bad language its own; --again reads the calls it changes
DB = os.environ.get("CALL_FACTS_DB", "/root/wa/call_facts.db")
CONSOLE = os.environ.get("CALL_FACTS_CONSOLE", "/root/wa/console.db")
OFF = os.environ.get("CALL_FACTS_OFF", "/root/finance/_off/S1447_FACTS")
MAX_AHEAD = 90                      # a named day further off than this is not believed

NEXT = {
    "coming": "will come to the clinic, or has fixed a day to come",
    "call_later": "cannot talk now or asks to be called again (driving, busy, 'baad mein baat karna'), or says he will think and tell; he does NOT say that he will come",
    "not_that_day": "SAYS he cannot come on the day asked about (busy, work, weather, no one to bring him) but means to come some other day, named or not",
    "out_of_town": "is out of town or travelling",
    "on_medicines": "is taking the medicines, has medicines left, or wants to finish them first",
    "already_seen": "says he has already shown himself to the doctor for this follow-up",
    "complete": "the treatment is over, or the doctor told him he need not come again",
    "better": "does not want to come because he is feeling better",
    "refuses": "will not come and gives no reason",
    "cost": "will not come, or hesitates, because of money: fee, tests, medicines or treatment are costly",
    "distance": "will not come, or hesitates, because the clinic is far or the journey is hard",
    "unhappy": "complains: is not satisfied with the treatment, the staff, the waiting or the clinic, or is angry about it",
    "abusive": "uses abusive or foul language, insults or threatens the caller",
    "elsewhere": "is being treated somewhere else",
    "asked_stop": "asks the clinic not to call him again",
    "wrong_number": "the person reached is not the patient and does not know him",
    "problem": "has a problem now that the doctor should know: pain is more, swelling, fever, a wound, a reaction to a medicine, weakness, a fall",
    "other": "a clear conversation about something else (timings, fee, a report, an address)",
    "unclear": "the words do not show what was decided: garbled, cut off, or only greetings",
}

SYSTEM = """You read ONE phone call between an orthopaedic clinic in Bareilly, India and a patient or his family. The call is in Hindi or Hinglish. The transcript has no speaker labels; infer carefully who is speaking.

Say what the PATIENT'S SIDE decided about coming to the clinic. Pick exactly one code:
%s

RULES
1. Use only what the transcript says. Never guess. If it does not show what was decided, answer "unclear".
2. "abusive" wins over every other code when the patient's side abuses, insults or threatens the caller; a raised voice or a complaint alone is not abuse. After it, "problem" wins when the patient tells of a new or worse symptom, and "unhappy" wins when he complains about the clinic.
3. A refusal for today with a wish to come later is "not_that_day", never "refuses". A wish to TALK later, with no word about coming, is "call_later".
4. A polite "theek hai" or "ji" by itself is not a promise to come.
5. back_date: ONLY when the patient's side names or agrees to a day ("Somvaar ko", "kal", "25 tareekh ko", "ek hafte baad"). Take the date from the CALENDAR given to you, as YYYY-MM-DD ("aaj", "abhi", "shaam ko" = the day of the call itself). "do-teen din baad" = the later one. No day named = "".
6. Reply with STRICT JSON only: {"next": "<code>", "back_date": "<YYYY-MM-DD or empty>", "confidence": "high|medium|low"}""" % "\n".join(
    "  - %s: %s" % kv for kv in NEXT.items())

_WD = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def ask_text(text, direction, day):
    d = dt.date.fromisoformat(day)
    cal = "\n".join("  %s %s%s" % (_WD[x.weekday()], x.isoformat(), {0: "  aaj (the day of the call)", 1: "  kal", 2: "  parson"}.get((x - d).days, "")) for x in (d + dt.timedelta(days=i) for i in range(15)))
    return "Day of the call: %s (%s)\nCALENDAR:\n%s\nDirection: %s\n\nTRANSCRIPT:\n%s" % (
        day, _WD[d.weekday()], cal, "the clinic called the patient" if direction == "outgoing" else "the patient called the clinic", (text or "").strip()[:12000])


def read_answer(raw, day):
    """The model's reply -> {"next", "back_date", "confidence"}; an answer off the list is 'unclear', a day before the call or too far off is dropped."""
    s = str(raw or "")
    a, b = s.find("{"), s.rfind("}")
    if a < 0 or b <= a:
        raise ValueError("no JSON in the reply")
    j = json.loads(s[a:b + 1])
    n = str(j.get("next") or "").strip().lower()
    n = n if n in NEXT else "unclear"
    bd = str(j.get("back_date") or "").strip()[:10]
    try:
        x, c = dt.date.fromisoformat(bd), dt.date.fromisoformat(day)
        bd = x.isoformat() if c <= x <= c + dt.timedelta(days=MAX_AHEAD) else ""
    except ValueError:
        bd = ""
    cf = str(j.get("confidence") or "").strip().lower()
    return {"next": n, "back_date": bd, "confidence": cf if cf in ("high", "medium", "low") else "low"}


def store(path=None):
    p = path or DB
    new = not os.path.exists(p)
    con = sqlite3.connect(p, timeout=10)
    con.execute("CREATE TABLE IF NOT EXISTS fact (jk TEXT PRIMARY KEY, day TEXT NOT NULL, direction TEXT NOT NULL, next TEXT NOT NULL, back_date TEXT NOT NULL "
                "DEFAULT '', confidence TEXT NOT NULL DEFAULT '', ver TEXT NOT NULL, at TEXT NOT NULL)")
    con.commit()
    if new:
        try:
            os.chmod(p, 0o600)
        except OSError:
            pass
    return con


def keep(jk, day, direction, ans, path=None):
    con = store(path)
    try:
        con.execute("INSERT OR REPLACE INTO fact VALUES (?,?,?,?,?,?,?,?)", (jk, day, direction, ans["next"], ans["back_date"], ans["confidence"], VER,
                    (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d %H:%M:%S")))
        con.commit()
    finally:
        con.close()


def learn(ask, text, direction, day, jk, path=None):
    """Called by the judge after its own row is written. ask(system, user) -> the model's raw reply. Never raises; says one word for the log."""
    try:
        if os.path.exists(OFF):
            return "off"
        if direction not in ("outgoing", "incoming") or not jk or not (text or "").strip():
            return "skipped"
        ans = read_answer(ask(SYSTEM, ask_text(text, direction, str(day)[:10])), str(day)[:10])
        keep(jk, str(day)[:10], direction, ans, path)
        return ans["next"] + ((" till " + ans["back_date"]) if ans["back_date"] else "")
    except Exception as ex:                                          # noqa: BLE001 -- a fault here never costs a verdict
        return "not kept (%s)" % type(ex).__name__


def _asker():
    """The judge's own sender, key and model."""
    import call_verdict as cv
    import requests as _rq
    cv.requests = _rq
    cv.load_env()
    key, model = cv.require_env("ANTHROPIC_API_KEY"), os.environ.get("AI_JUDGE_MODEL", cv.DEFAULT_MODEL)
    return lambda s, u: cv.call_ai_judge(key, model, s, u)


# made-up calls (nobody's), each with the answers that are right
TESTS = (
    ("outgoing", "2026-12-16", "हेलो, डॉक्टर मनोज अग्रवाल के क्लिनिक से बोल रही हूँ। आज आपका फॉलोअप है। जी हाँ, शाम को पाँच बजे आ जाएँगे। ठीक है।", ("coming",), "2026-12-16"),
    ("outgoing", "2026-12-16", "क्लिनिक से बोल रही हूँ, आज दिखाने आएँगे? नहीं आज तो ड्यूटी है, सोमवार को आ जाऊँगा। ठीक है सर।", ("not_that_day", "coming"), "2026-12-21"),
    ("outgoing", "2026-12-16", "हेलो क्लिनिक से, आज फॉलोअप था आपका। अभी तो दवा चल रही है, दवाई बची हुई है, खत्म हो जाए तब आएँगे। ठीक है।", ("on_medicines",), ""),
    ("outgoing", "2026-12-16", "क्लिनिक से बोल रहे हैं। अभी मैं बाहर हूँ, दिल्ली आया हूँ, 25 तारीख को लौटूँगा तब दिखाऊँगा। ठीक है।", ("out_of_town",), "2026-12-25"),
    ("outgoing", "2026-12-16", "आज आपको दिखाना था। अरे अब तो बिल्कुल आराम है, कोई दर्द नहीं है, अब नहीं आना। अच्छा ठीक है।", ("better",), ""),
    ("outgoing", "2026-12-16", "क्लिनिक से बोल रही हूँ, मम्मी को दिखाने लाएँगे? उनके घुटने में तो सूजन और बढ़ गई है, दो दिन से बुखार भी है। अच्छा, डॉक्टर साहब को बताते हैं।", ("problem",), ""),
    ("outgoing", "2026-12-16", "हेलो, हेलो, आवाज़ आ रही है? हेलो। हाँ जी। हेलो।", ("unclear",), ""),
    ("outgoing", "2026-12-16", "क्लिनिक से बोल रहे हैं, आपका फॉलोअप था। हम तो परसों दिखा गए थे डॉक्टर साहब को। अच्छा दिखा लिया, ठीक है।", ("already_seen",), ""),
    ("outgoing", "2026-12-16", "सर आज दिखाने आना था। अभी गाड़ी चला रहा हूँ, बाद में बात करना। ठीक है जी।", ("call_later", "not_that_day"), ""),
    ("outgoing", "2026-12-16", "क्लिनिक से बोल रही हूँ, आज आपका फॉलोअप था। अरे इतनी दूर से कैसे आएँ, सौ किलोमीटर पड़ता है, बार बार नहीं आ सकते। ठीक है जी।", ("distance",), ""),
    ("outgoing", "2026-12-16", "क्लिनिक से बोल रहे हैं, दिखाने आएँगे? बहुत खर्चा हो गया, दवाई भी महँगी है, अब पैसे नहीं हैं हमारे पास। अच्छा ठीक है।", ("cost",), ""),
    ("outgoing", "2026-12-16", "क्लिनिक से बोल रही हूँ, आप आए नहीं। कोई फायदा नहीं हुआ आपके यहाँ, तीन घंटे बिठाए रखा और ठीक से देखा भी नहीं, अब नहीं आएँगे।", ("unhappy",), ""),
    ("outgoing", "2026-12-16", "क्लिनिक से बोल रही हूँ, आज आपका फॉलोअप था। अबे साले बार बार फोन क्यों करती है, पागल है क्या, दिमाग खराब कर रखा है कमीनों ने, रख फोन।", ("abusive",), ""),
)


def test(ask):
    ok = 0
    for d, day, text, want, back in TESTS:
        try:
            a = read_answer(ask(SYSTEM, ask_text(text, d, day)), day)
            good = a["next"] in want and (not back or a["back_date"] == back or (back == day and not a["back_date"]))      # "today" unsaid changes nothing in the rules
        except Exception as ex:                                      # noqa: BLE001
            a, good = {"next": type(ex).__name__, "back_date": ""}, False
        ok += good
        print("   %s  wanted %s%s, heard %s%s" % ("ok " if good else "NO ", "/".join(want), (" " + back) if back else "", a["next"], (" " + a["back_date"]) if a["back_date"] else ""))
    print("TEST S1457 %d/%d" % (ok, len(TESTS)))
    return ok


AGAIN = ("cost_distance", "unhappy", "problem", "refuses")          # what S1457's question may hear differently


def backfill(ask, days, limit=0, again=False):
    """The answered calls of the last `days` days with a transcript and no row here, the newest first; again: those read before with one of AGAIN, asked once more. Counts only are printed."""
    since = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    con = sqlite3.connect("file:%s?mode=ro" % CONSOLE, uri=True, timeout=10)
    try:
        rows = con.execute("SELECT c.join_key, c.direction, substr(c.ended_at_ist,1,10), (SELECT t.text FROM transcripts t WHERE t.join_key=c.join_key AND COALESCE(t.text,'')<>'' LIMIT 1) "
                           "FROM calls c WHERE c.answered=1 AND COALESCE(c.join_key,'')<>'' AND substr(c.ended_at_ist,1,10)>=? ORDER BY c.ended_at_ist DESC", (since,)).fetchall()
    finally:
        con.close()
    s = store()
    have = {r[0] for r in s.execute("SELECT jk FROM fact" + (" WHERE ver=? OR next NOT IN (%s)" % ",".join("?" * len(AGAIN)) if again else ""), ((VER,) + AGAIN) if again else ())}
    s.close()
    n = bad = 0
    for jk, d, day, text in rows:
        if jk in have or not text or (limit and n >= limit):
            continue
        have.add(jk)
        w = learn(ask, text, {"In": "incoming", "Out": "outgoing"}.get(d, ""), day, jk)
        n += 1
        bad += w.startswith("not kept")
        if n % 50 == 0:
            print("   %d read" % n, flush=True)
        if bad >= 10 and bad == n:
            print("!! the model does not answer -- stopped")
            break
    print("BACKFILL S1457 %d read, %d not kept" % (n, bad))
    return n, bad


def counts():
    if not os.path.exists(DB):
        return {}
    c = store()
    try:
        return dict(c.execute("SELECT next, COUNT(*) FROM fact GROUP BY next ORDER BY 2 DESC").fetchall())
    finally:
        c.close()


def selftest():
    import tempfile
    R = []

    def ck(n, c):
        R.append(bool(c))
        print("%s %s" % ("ok  " if c else "FAIL", n))
    d = "2026-12-16"
    ck("a good answer is read", read_answer('```json\n{"next":"coming","back_date":"2026-12-21","confidence":"high"}```', d) == {"next": "coming", "back_date": "2026-12-21", "confidence": "high"})
    ck("a code off the list is unclear", read_answer('{"next":"maybe"}', d)["next"] == "unclear")
    ck("a day before the call is dropped", read_answer('{"next":"coming","back_date":"2026-12-01"}', d)["back_date"] == "")
    ck("a day too far off is dropped", read_answer('{"next":"coming","back_date":"2027-12-01"}', d)["back_date"] == "")
    ck("the question names the weekday, and no number", "Wednesday" in ask_text("x", "outgoing", d) and not re.search(r"\d{10}", ask_text("x", "outgoing", d)))
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, "f.db")
        ck("learn keeps the answer", learn(lambda s, u: '{"next":"out_of_town","back_date":"2026-12-25","confidence":"high"}', "x", "outgoing", d, "k1", p) == "out_of_town till 2026-12-25"
           and store(p).execute("SELECT next, back_date FROM fact WHERE jk='k1'").fetchone() == ("out_of_town", "2026-12-25"))

        def boom(s, u):
            raise RuntimeError("down")
        ck("a fault never leaves this file", learn(boom, "x", "outgoing", d, "k2", p) == "not kept (RuntimeError)")
        con = store(p)
        con.execute("INSERT INTO fact VALUES ('old1','2026-12-16','outgoing','problem','','high','f2-S1448','x')")
        con.execute("INSERT INTO fact VALUES ('old2','2026-12-16','outgoing','coming','','high','f2-S1448','x')")
        con.commit()
        have = {r[0] for r in con.execute("SELECT jk FROM fact WHERE ver=? OR next NOT IN (?,?,?,?)", (VER,) + AGAIN)}
        ck("only what the new question may hear differently is read again", "old1" not in have and {"old2", "k1"} <= have)
        ck("no transcript, nothing asked", learn(boom, " ", "outgoing", d, "k3", p) == "skipped")
        ck("the store is the owner's alone", (os.stat(p).st_mode & 0o77) == 0)
    print("SELFTEST S1457_FACTS %d/%d" % (sum(R), len(R)))
    return 0 if all(R) else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--test", action="store_true")
    ap.add_argument("--backfill", type=int, default=0)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--again", action="store_true")
    ap.add_argument("--counts", action="store_true")
    a = ap.parse_args()
    os.environ.setdefault("TZ", "Asia/Kolkata")
    time.tzset()
    if a.selftest:
        sys.exit(selftest())
    if a.counts:
        print("FACTS S1447 %s" % json.dumps(counts()))
        sys.exit(0)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    if a.test:
        sys.exit(0 if test(_asker()) >= len(TESTS) - 1 else 1)
    if a.backfill:
        n, bad = backfill(_asker(), a.backfill, a.limit, a.again)
        sys.exit(1 if n and bad == n else 0)
    ap.print_help()
