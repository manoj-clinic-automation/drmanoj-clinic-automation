#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""check_screens.py -- kit S757_XRAY_LAB_CHECK (the parent; session 413, 09-Nov-2026). D875, F-1205, F-1206.

THE OWNER'S FINAL, 06:39 IST 09-Nov-2026, on mock-up YBLGcgEAGi18QB9PL1bRL4 (v9, four artboards -- Main, PC, Shavez, Owner):
  * STAFF CHECK KAREIN (one address, phone and PC by width): each X-ray picture parked in Drive's "X-ray check" folder with the
    PHOTO INLINE, the reason it was parked, and that day's patients from every slip and Docterz line (the day before and after
    too), the likely one on top; tap the patient + "Haan, daalein" files it through the S373 road (an 'id_fixed' answer: the next
    mailbox run files it -- the mailbox script stays the only Drive writer, D574); "Inmein nahi hai? Clinic ID likhiye",
    "Yeh X-ray nahi hai", "Baad mein". A patient with no X-ray slip and no Docterz X-ray: a warning, and once filed the picture
    is on his "X-ray taken, no X-ray slip" list.
  * SHAVEZ'S PC: X-ray photos and lab reports in ONE queue, newest first by month, chips Sab / X-ray photo / Lab report.
  * LAB REPORT, NO BLOOD SLIP (F-1206): a lab-report day with no blood slip that week. The report inline (the lab's PDF from
    record_file); "Blood parchi bana di" opens the Parchi desk with the blood slip filled and comes back (a saved blood slip
    closes the item by itself); "Seedha lab gaye the"; a likely wrong ID (no visit on the ID that week, the lab's name the
    name of ONE other visitor of the week) -> "Haan, ID ... hai" (the report moves) / "Nahi".
  * HIS CONSOLE (English): four tiles -- filed by themselves since 8-Nov, waiting for staff, X-ray taken with no X-ray slip,
    lab report came with no blood slip -- each opening its list on the same page, grouped by month, newest first, the photo or
    the report inline, the staff's buttons his too; "Wrong patient? Move" on a filed one; "Charged elsewhere" /
    "Missed -- tell Shavez" on the no-slip X-rays (the second puts the X-ray on Shavez's list until a slip is made).
  * The ways in: Shavez's Aaj ka kaam line (a 'fetch' line asking GET /finance/checks/api/mine), a strip on the Parchi desk,
    the Check karein tile as it is. All lists newest first; his pages group by month (his word, 05:53 09-Nov).
  * His FINAL mock shows September on the staff screens: these two queues carry no 01-Oct floor (the other Check karein items
    keep S495's floor exactly as before).

STRICT FILING STANDS (F-1203): nothing here files a picture or moves a record without a person's tap. A suggestion is only an
order and a tag on the list; the person picks and confirms.

WHAT IT WRITES. record_check rows only (the S340 table, same columns), and two record_file corrections a person confirms
(a lab report moved to the ID it names; a filed X-ray moved by the owner), each with a note saying who, when and from what.
Every open of a parked picture is logged in record_open with file_id 0 (no index row yet) -- the picture is named in 'who'.
Keys: xf:<drive id> (the S373 key) · ln:<day>:<id> lab report, no blood slip · nx:<day>:<id> X-ray, no X-ray slip ·
xb:<day>:<id> sent to Shavez to bill · mv:<file id> a filed X-ray moved.

WHO SEES WHAT (F-1179, "can one login read another's"): these are shared work queues -- every permitted login reads the same
list; nothing here is one staff member's own data. The X-ray queue: any login of unit 'checks' (as the old list). The lab
queue and the X-ray-to-bill items: Shavez (record_setting lab_check_logins, default 'shavez') and the doctors. A picture is
served only while it is an open parked picture; a report only while it is an open lab item; the owner's doors are the doctors'
(unit 'records'). Mounted on the records blueprint by records.attach (S757). No patient name, number or secret in this file.

S791 (D906 -- the owner 09:41 / 09:45 IST 11-Nov, the 8-rule plan S428_XRAY_MATCH_PLAN): before each filing plan, after S788 and
S787, every waiting picture is tried by the rules below, each written as a "system · S791 <rule>" answer the next filing run files.
Each needs exactly ONE patient and stops when a second fits.
  B  the number on the file is a patient who came on the film's day +-1, and the film reads the same number OR the name's first
     word is his -- filed whatever form the name takes (no X-ray slip: the X-ray shows under "X-ray taken, no X-ray slip");
     never when the name is another patient's who came (that is C). Also: the ID PRINTED ON THE FILM is an X-ray patient who came
     and the name is his by its first word or its consonants, no number on it another visitor's.
  A  the name -- with its short words kept, the vowels left out or two letters swapped -- is exactly ONE patient who came, he had
     an X-ray, and every number on it is his ID, one keystroke or two swapped digits off it, or no real ID (a misread film).
  C  as A, and a number is a patient who came that day WITHOUT an X-ray (typed wrong at the machine).
  D  only the first name was written and only ONE patient who came that day +-1 has it.
  E  S787 (another photo of a patient filed that day) with A's wider spelling.
  F  nobody who came that week has the name; exactly ONE patient in the whole list has it (two words or more) -> filed, and the
     X-ray goes on Shavez's list to bill (no slip, no Docterz entry that day).
  G  nobody in the whole list and nobody who came that week -> "Not in Docterz" by itself AND a POSSIBLE PAYMENT GAP: a red line
     on his console's Needs-you, the item on Shavez's Check karein, the tile red on his X-ray page; closed only by a person --
     billed (the photo given an ID) or explained (staff / family / free, one tap: key pg:<drive id>).
  H  what stays for a person: two or more possible patients, a number and a name no rule settles, a day with no slip or Docterz
     line (the card says the photo's date may be wrong).

S836_CHECK_KAREIN (the parent, session 465, 14-Nov-2026; D979 item 3, the approved mock-up W5TAwHRWP5zFBpN9HtqFhB):
  * THE DATE STRIP ("Din ke hisaab se", Shavez's first chip; "Last 7 days" on the doctors' page): the last 7 days -- X-rays (slip
    or Docterz) filed / baaki / abhi samay hai / dikkat, blood tests report aayi / baaki / abhi samay hai; a date opens its
    patients. The words come from records' own lists: 'baaki' is records.xray_items' open 'xray_missing' (S834's due rule, never
    copied here) and check_items' open 'blood'; 'abhi samay hai' is records.XRAY_DUE not yet reached.
  * KAL KI X-RAY (reception, from 09:30): the newest X-ray day before today -- how many, how many filed, the rest by name -- and
    what is still baaki from the days before it.
  * THE PAIR (S450 sec I point 7): once a day's upload window is over (every X-ray of it due), a day with exactly ONE X-ray without
    a photo and exactly ONE unplaced picture asks "Kya yeh photo inki hai?" (Haan -> the S373 id_fixed road; Nahi -> ep:<drive id>
    'not_pair', never asked again). It files by itself ("system · S836 P", on "Filed by themselves" with Move) only when nobody has
    answered the picture, it is not a child's, its day is not a guess and is over, its name fits no other patient who came that day
    +-1, no number on it is another known patient's, AND it carries a positive sign -- the name fits him, or the ID read on the
    film is his or one keystroke off it. Otherwise it only asks.
  * "NOT IN DOCTERZ" IS COMPLIMENTARY (the owner 19:27-19:34 IST 13-Nov, replacing his word of 09:45 11-Nov and rule G's payment
    gap): one tap "Muft X-ray" (or "Parchi bana di") by him or Shavez closes it; no red, no 'paisa' line; his console's red line goes.
  * S839 (his word 20:41 IST 14-Nov, 'MUFT = FREE'): the words are 'Free X-ray' on every screen, Hindi and English.
"""
import datetime as dt
import json
import os
import re
import sys
from urllib.parse import quote

from flask import Response, jsonify, request

R = None                                   # the records module (set by attach)
VERSION = "S839 1"
STAFF_DAYS = 7                              # S782 (the owner 05:15 IST 11-Nov): a parked picture older than this leaves the other
                                            # staff's Check karein; the owner and the lab logins (Shavez) keep every one
FILED_SINCE = "2026-11-08"                 # S752 went live (installed 17:08 IST 08-Nov): "filed by themselves since 8-Nov"
LAB_FROM = "2026-09-19"                    # the day blood orders began (records.CHECK_FROM)
LAB_WEEK = 14                              # "no blood slip that week": the report day and the days before it (was 7; S1023 made it 14)
LAB_LOGINS = ("shavez",)                   # who answers the lab queue besides the doctors (record_setting lab_check_logins)
SEP = " · "


def _rec():
    global R
    if R is None:
        import records                     # noqa: PLC0415 -- importing it attaches this module
        R = records
    return R


# ---------------------------------------------------------------- small helpers
def _d(day, n):
    return (dt.date.fromisoformat(day[:10]) + dt.timedelta(days=n)).isoformat()


def _ok_day(s):
    return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(s or "")))


def _month(day):
    try:
        return dt.date.fromisoformat(day[:10]).strftime("%B %Y")
    except (ValueError, TypeError):
        return ""


def _short(day):
    try:
        return dt.date.fromisoformat(day[:10]).strftime("%d-%b")
    except (ValueError, TypeError):
        return day or ""


def _roles(u):
    return set((u or {}).get("roles") or [])


def _doctor(u):
    return "checker" in _roles(u)


def _lab_logins(con):
    v = R.setting(con, "lab_check_logins")
    got = tuple(x.strip().lower() for x in (v or "").split(",") if x.strip())
    return got or LAB_LOGINS


def _lab_ok(con, u):
    _rec()
    return _doctor(u) or R._who(u).lower() in _lab_logins(con)


def _lab_name(file_name):
    """The lab's name for the patient: the third part of 'YYYY-MM-DD · ID · NAME · Blood Report.pdf'."""
    parts = [p.strip() for p in str(file_name or "").split(SEP)]
    return parts[2] if len(parts) >= 4 else ""


def _tidy(name):
    return re.sub(r"\s+", " ", str(name or "")).strip()


# ---------------------------------------------------------------- who came, from every slip and Docterz line
def _people(con, d0, d1, cache, cid=None):
    """{clinic ID: {names, lines: [(day, text)], xdays, vdays, name}} for the days d0..d1 -- every slip (OPD, X-ray / Proc) and
    every Docterz line with a clinic ID (only that ID's, when cid is given). Read once per window per request."""
    key = (d0, d1, cid)
    if key in cache:
        return cache[key]
    out = {}
    one_id = " AND s.clinic_id=?" if cid else ""
    arg = (d0, d1) + ((cid,) if cid else ())

    def one(cid):
        return out.setdefault(cid, {"names": [], "lines": [], "xdays": set(), "vdays": set()})
    items = {}
    for it in R._rows(con, "SELECT i.slip_id, i.kind, i.name, i.side FROM slip_item i JOIN slip s ON s.id=i.slip_id "
                           "WHERE s.state='ok' AND s.clinic_id<>'' AND s.day>=? AND s.day<=?" + one_id + " ORDER BY i.sort, i.id", arg):
        items.setdefault(it["slip_id"], []).append(it)
    for s in R._rows(con, "SELECT id, day, series, clinic_id, name_seen FROM slip s WHERE state='ok' AND clinic_id<>'' "
                          "AND day>=? AND day<=?" + one_id + " ORDER BY day, id", arg):
        p = one(s["clinic_id"])
        if s["name_seen"]:
            p["names"].append(s["name_seen"])
        p["vdays"].add(s["day"])
        xr = [i for i in items.get(s["id"], []) if i["kind"] == "xray"]
        if s["series"] == "xp" and xr:
            p["xdays"].add(s["day"])
            p["lines"].append((s["day"], "X-ray parchi" + SEP + ", ".join(
                _tidy((i["name"] or "X-ray") + (" " + i["side"] if i["side"] else "")) for i in xr)))
        elif s["series"] == "xp":
            p["lines"].append((s["day"], "Proc parchi"))
        else:
            p["lines"].append((s["day"], "OPD parchi"))
    for d in R._rows(con, "SELECT business_date d, clinic_id, patient, section FROM clinic_day_line WHERE clinic_id<>'' "
                          "AND business_date>=? AND business_date<=?" + (" AND clinic_id=?" if cid else "") + " ORDER BY business_date", arg):
        p = one(d["clinic_id"])
        if d["patient"]:
            p["names"].append(d["patient"])
        p["vdays"].add(d["d"])
        if d["section"] == "xray":
            p["xdays"].add(d["d"])
            p["lines"].append((d["d"], "Docterz X-ray"))
        else:
            p["lines"].append((d["d"], "Docterz " + R.SECTION_WORD.get(d["section"], d["section"] or "")))
    ids, ref = sorted(out), {}
    for k in range(0, len(ids), 400):                    # the patient list's names, in one read per 400 IDs
        part = ids[k:k + 400]
        for r in R._rows(con, "SELECT clinic_id, name FROM patient_ref WHERE name<>'' AND clinic_id IN (%s) "
                              "ORDER BY (merged_into IS NULL OR merged_into='') ASC, id DESC" % ",".join("?" * len(part)), tuple(part)):
            ref[r["clinic_id"]] = r["name"]              # the last row wins: unmerged first, then the oldest row
    for c, p in out.items():
        if ref.get(c):
            p["names"].insert(0, ref[c])
        p["name"] = _tidy(p["names"][0]) if p["names"] else ""
    cache[key] = out
    return out


def _name_of(con, cid):
    p = R.person(con, cid) or {}
    return _tidy(p.get("name") or "")


def _xdays(con, cid, d0, d1):
    """The days d0..d1 on which this ID has an X-ray on a slip or a Docterz X-ray line."""
    got = {r["day"] for r in R._rows(con, "SELECT DISTINCT s.day FROM slip s JOIN slip_item i ON i.slip_id=s.id WHERE s.series='xp' "
                                          "AND s.state='ok' AND i.kind='xray' AND s.clinic_id=? AND s.day>=? AND s.day<=?", (cid, d0, d1))}
    got |= {r["d"] for r in R._rows(con, "SELECT DISTINCT business_date d FROM clinic_day_line WHERE section='xray' AND clinic_id=? "
                                         "AND business_date>=? AND business_date<=?", (cid, d0, d1))}
    return got


# ---------------------------------------------------------------- 1 · the parked X-ray pictures
DONE_ANS = ("not_xray", "id_fixed", "no_docterz")      # S787: + 'no_docterz' -- the patient is not registered in Docterz


def _parked(con, recent=False, nodz=False):
    """The open parked pictures (xray_filing state 'check', nobody's answer yet), newest first. recent=True: only those first seen
    in the last STAFF_DAYS days (the reception's list -- S782). nodz=True (S787): ALSO those marked 'not in Docterz' -- they wait
    on his page until an ID exists, and can still be given one."""
    _rec()
    R.xray_ensure(con)
    answers = R._answers(con)
    out = []
    for r in R._rows(con, "SELECT * FROM xray_filing WHERE state='check'"):
        a = answers.get("xf:" + r["src_id"])
        if a and a["answer"] in DONE_ANS and not (nodz and a["answer"] == "no_docterz"):
            continue
        r["day"] = r["day"] if _ok_day(r["day"]) else str(r["planned_at"] or "")[:10]
        if recent and r["day"] < _d(R._today(), -STAFF_DAYS):
            continue                                     # S782: older -- the owner's and Shavez's only
        out.append(r)
    out.sort(key=lambda r: (r["day"], r["file_time"] or "", r["orig_name"] or ""), reverse=True)
    return out


def _alike_rows(a, b):
    """S787: two parked pictures of the same person -- the names alike but for the usual spelling (records._s782_alike, either
    way; a child's 'BABY OF ...' never) and their days at most a week apart."""
    sa, sb = R.xray_stem(a["orig_name"] or ""), R.xray_stem(b["orig_name"] or "")
    ta, tb = R._s752_tokens(sa), R._s752_tokens(sb)
    if not ta or not tb or R._s752_child(sa) or R._s752_child(sb) or not (_ok_day(a["day"]) and _ok_day(b["day"])):
        return False
    if abs((dt.date.fromisoformat(a["day"]) - dt.date.fromisoformat(b["day"])).days) > 7:
        return False
    return R._s782_alike(ta, tb) or R._s782_alike(tb, ta)


def _groups(rows):
    """S787 (the owner 08:38 IST 11-Nov: the same patient's photos entered several times): the parked pictures in groups of one
    person each, in the order given (newest first); the first of a group is the one shown, the answer goes to all of them."""
    out = []
    for r in rows:
        g = next((g for g in out if _alike_rows(g[0], r)), None)
        if g is None:
            out.append([r])
        else:
            g.append(r)
    return out


def group_of(con, sid, nodz=False):
    """The group (list of rows) the picture sid is in, or []."""
    for g in _groups(_parked(con, nodz=nodz)):
        if any(r["src_id"] == sid for r in g):
            return g
    return []


S787_BY = {"user": "system · S787: another photo of this patient was filed that day"}


S788_BY = {"user": "system · S788: the name is this patient's, the number on the photo one digit off"}


def _s788_j(s):
    """A name with its spaces taken out, as it sounds: 'RAMRATI' = 'Ram Rati' (a made-up example)."""
    return R._s782_ph("".join(R._s752_tokens(s)))


def _s788_alike(toks, stem, name):
    """The picture's name is this patient's: word by word (records._s782_alike), or with the spaces taken out -- the same sound, or
    (six letters or more, the same first letter) one vowel apart inside."""
    if R._s782_alike(toks, R._s752_tokens(name)):
        return True
    a, b = _s788_j(stem), _s788_j(name)
    return bool(a and b) and (a == b or (len(a) >= 6 and len(b) >= 6 and a[0] == b[0] and R._s782_lev1(a, b)))


def _s788_name_decides(con, toks, stem, own, how, fr, d0, d1, cache):
    """S788 (the owner 09:14 IST 11-Nov): "the name should be the deciding factor where all other parameters match and the ID is only
    slightly off" (a 24-Oct photo: the film read another X-ray patient's ID of that day, one digit off hers). The clinic ID when the
    picture's name (spaces ignored, the usual spelling) is that of exactly ONE patient who came on the film's day +-1 (so nobody else
    who came has a name like it), he had an X-ray (slip or Docterz) those days, and there IS a number -- read on the film or written in
    the file name -- every one of which is his ID or one digit off it, even when it is another patient's. Else ''."""
    nums = {x for x in (fr[1] if fr else []) if x}
    if how == "one" and own:
        nums.add(own)
    if not nums or len("".join(toks)) < 4:
        return ""
    ppl = _people(con, d0, d1, cache)
    alike = [c for c, p in ppl.items() if any(_s788_alike(toks, stem, nm) for nm in p["names"])]
    if len(alike) != 1:
        return ""
    cid = alike[0]
    if not ppl[cid]["xdays"]:
        return ""
    if not all(x == cid or R._s752_one_off(x, cid) for x in nums):
        return ""
    return cid


# ---------------------------------------------------------------- S791 (D906): the 8-rule plan
S791_TAG = "system · S791 "
S791_WHY = {"B": "the number on the file is this patient's and he came that day",
            "A": "the name is this patient's (spelt another way); every number on it is his or no real ID",
            "C": "the name is this X-ray patient's; the number is someone who came without an X-ray",
            "D": "only the first name was written; only this patient of that day has it",
            "E": "another photo of this patient was filed that day (a name spelt another way)",
            "F": "registered -- the only patient with this name; no slip or Docterz entry that day: on Shavez's list to bill",
            "G": "not registered anywhere -- not in Docterz (a free X-ray?)"}             # S836: no longer a 'payment gap'
PG_WHY = {"staff": "staff", "family": "family / own", "free": "free (no charge)", "billed": "billed another way",
          "muft": "free X-ray", "slip": "slip made"}                              # S836: the two taps of today
_VOW = re.compile(r"[aeiou]")


def _s791_by(rule):
    return {"user": S791_TAG + rule + ": " + S791_WHY[rule]}


def _s791_word(a, b):
    """Two name words of the same person: S782's sound / one vowel; or the vowels left out of one ('KMLSH' = 'KAMLESH': one word has
    no vowel after its first letter and the consonants are the same, three or more); or two letters swapped (five letters or
    more, the same first letter: 'SHAMRA' = 'SHARMA'). KAMLA is never KAMAL, SUNIL never SONAL -- both carry their vowels."""
    if R._s782_word(a, b):
        return True
    pa, pb = R._s782_ph(a), R._s782_ph(b)
    if not pa or not pb or pa[0] != pb[0]:
        return False
    ca, cb = pa[0] + _VOW.sub("", pa[1:]), pb[0] + _VOW.sub("", pb[1:])
    if len(ca) >= 3 and ca == cb and (ca == pa or cb == pb):
        return True
    if len(pa) == len(pb) >= 5 and sorted(pa) == sorted(pb):
        d = [i for i in range(len(pa)) if pa[i] != pb[i]]
        return len(d) == 2 and d[1] == d[0] + 1
    return False


def _s791_alike(pic, pat):
    """records._s782_alike with _s791_word: the first words pair, every word of the picture pairs with its own word of the patient's
    name, a one-word name only a one-word name."""
    if not pic or not pat or not _s791_word(pic[0], pat[0]):
        return False
    if len(pic) < 2 and len(pat) > 1:
        return False
    rest = list(pat[1:])
    for w in pic[1:]:
        k = next((i for i, x in enumerate(rest) if _s791_word(w, x)), None)
        if k is None:
            return False
        rest.pop(k)
    return True


def _s791_name(toks, fs, stem, name):
    """The picture's name is this name: S788's (word by word or spaces out), the strict whole-word rule with the short words kept
    (records._s752_name_match), or word by word with the vowels left out / two letters swapped."""
    if _s788_alike(toks, stem, name):
        return True
    if fs and R._s752_name_match(fs, R._s752_strict_tokens(name)):
        return True
    return _s791_alike(toks, R._s752_tokens(name))


def _s791_cons_all(toks, name):
    """Every word, in order, has the same consonants (vowels changed or left out) -- used ONLY with the film's printed ID behind it."""
    t = R._s752_tokens(name)

    def c(w):
        p = R._s782_ph(w)
        return p[:1] + _VOW.sub("", p[1:])
    return bool(toks) and len(t) == len(toks) and all(len(c(a)) >= 2 and c(a) == c(b) for a, b in zip(toks, t))


def _s791_first(toks, name):
    t = R._s752_tokens(name)
    return bool(toks and t and _s791_word(toks[0], t[0]))


def _s791_near(x, cid):
    """A number that is this ID typed with one keystroke wrong, or with two of its digits swapped."""
    x, cid = str(x or ""), str(cid or "")
    if x == cid or R._s752_one_off(x, cid):
        return True
    if len(x) != len(cid) or sorted(x) != sorted(cid):
        return False
    d = [i for i in range(len(x)) if x[i] != cid[i]]
    return len(d) == 2 and x[d[0]] == cid[d[1]] and x[d[1]] == cid[d[0]]


def _s791_everyone(con, cache):
    """{clinic ID: names} for every patient the clinic knows -- the patient list (unmerged) and every name a slip or a Docterz line
    carried. Read once per run."""
    if "s791all" not in cache:
        out = {}
        for r in R._rows(con, "SELECT clinic_id c, name n FROM patient_ref WHERE name<>'' AND clinic_id<>'' "
                              "AND (merged_into IS NULL OR merged_into='')"):
            out.setdefault(r["c"], set()).add(r["n"])
        for r in R._rows(con, "SELECT DISTINCT clinic_id c, name_seen n FROM slip WHERE state='ok' AND clinic_id<>'' AND name_seen<>''"):
            out.setdefault(r["c"], set()).add(r["n"])
        for r in R._rows(con, "SELECT DISTINCT clinic_id c, patient n FROM clinic_day_line WHERE clinic_id<>'' AND patient<>''"):
            out.setdefault(r["c"], set()).add(r["n"])
        merged = {r["c"] for r in R._rows(con, "SELECT DISTINCT clinic_id c FROM patient_ref WHERE merged_into IS NOT NULL AND merged_into<>''")}
        cache["s791all"] = {c: sorted(v) for c, v in out.items() if c not in merged}
    return cache["s791all"]


def _s791_decide(con, r, cache):
    """(clinic ID, rule) for one waiting picture, ('', 'G') for one not registered anywhere, or ('', '') -- a person decides."""
    stem = R.xray_stem(r["orig_name"] or "")
    toks, fs = R._s752_tokens(stem), R._s752_strict_tokens(stem)
    if not toks or R._s752_child(stem):
        return "", ""
    own, how = R.xray_id(r["orig_name"] or "")
    fr = R._s772_film(con, r["src_id"])
    day = fr[0][0] if fr and fr[0] else r["day"]
    if not _ok_day(day):
        return "", ""
    d0, d1, over = _d(day, -1), _d(day, 1), _d(day, 1) < R._today()
    film = {x for x in (fr[1] if fr else []) if x}
    nums = set(film) | set(R._NUM.findall(R.IMG.sub("", r["orig_name"] or "")))
    real = {x: R._known_id(con, x) for x in nums}
    ppl = _people(con, d0, d1, cache)

    def nm(c, src=None):
        return any(_s791_name(toks, fs, stem, n) for n in (src or ppl)[c]["names"])
    cands = [c for c in ppl if nm(c)]
    # B -- the number decides when it is double-confirmed (and the name is not another patient's who came: then C below)
    if how == "one" and own in ppl and (own in cands or not cands):
        clash = [x for x in film if x != own and real.get(x) and x in ppl]
        if not clash and ((own in film and not R._s1412_stranger(con, r["orig_name"], own)) or own in cands or any(_s791_first(toks, n) for n in ppl[own]["names"])):   # S1412
            return own, "B"
    # B -- the ID printed on the film is an X-ray patient who came, and the name is his by its first word or its consonants
    fx = [x for x in film if x in ppl and ppl[x]["xdays"]]
    if not cands and len(fx) == 1 and not any(x != fx[0] and x in ppl for x in nums):
        if any(_s791_first(toks, n) or _s791_cons_all(toks, n) for n in ppl[fx[0]]["names"]):
            return fx[0], "B"
    if len(cands) == 1:
        c = cands[0]
        if ppl[c]["xdays"] and (nums or (len(fs) >= 2 and over)):
            rule = "A"
            for x in nums:
                if x == c or _s791_near(x, c) or not real[x]:
                    continue
                if x in ppl and not ppl[x]["xdays"] and not nm(x):
                    rule = "C"                           # someone who came without an X-ray: the machine's number typed wrong
                    continue
                return "", ""
            return c, rule
        return "", ""
    if cands:
        return "", ""                                    # two or more: a person
    if len(toks) == 1 and over:                          # D -- the first name alone
        firsts = [c for c in ppl if any(_s791_first(toks, n) for n in ppl[c]["names"])]
        if len(firsts) == 1 and all(x == firsts[0] or _s791_near(x, firsts[0]) or not real[x] for x in nums):
            return firsts[0], "D"
        return "", ""
    if any(real.values()) or not over:
        return "", ""                                    # a real number, or the week not over: a person
    week = _people(con, _d(day, -7), _d(day, 7), cache)
    if any(nm(c, week) or (len(toks) >= 2 and any(_s791_first(toks, n) for n in week[c]["names"])
                           and any(_s791_alike(toks[1:], R._s752_tokens(n)[1:]) for n in week[c]["names"])) for c in week):
        return "", ""
    allp = _s791_everyone(con, cache)
    refs = [c for c, names in allp.items() if any(_s791_name(toks, fs, stem, n) for n in names)]
    if len(refs) == 1 and len(toks) >= 2 and len(fs) >= 2:
        return refs[0], "F"
    if not refs:
        return "", "G"
    return "", ""


def _s787_auto_own(con):
    """S787 (the owner 08:38 IST 11-Nov): a parked picture whose name is -- but for the usual spelling -- the name of the patient
    whose X-ray photo was FILED on the picture's day (the film's printed date when it was read, else its own day; +-1 day) is that
    patient's other photo (a second view, or the same film added again): it is given his ID as a person's answer is, and the next
    filing run files it. Only when exactly ONE such patient, nobody else who came those days has a name like it, the name carries
    no second number, and the film or the name prints no ID of another real patient. Called by records' /api/xray-plan before
    each plan. Returns how many were given."""
    _rec()
    R.ensure(con)
    cache, n = {}, 0
    for r in _parked(con):
        stem = R.xray_stem(r["orig_name"] or "")
        toks = R._s752_tokens(stem)
        if not toks or R._s752_child(stem):
            continue
        own, how = R.xray_id(r["orig_name"] or "")
        fr = R._s772_film(con, r["src_id"])
        day = fr[0][0] if fr and fr[0] else r["day"]
        if not _ok_day(day):
            continue
        d0, d1 = _d(day, -1), _d(day, 1)
        if how != "many":
            nid = _s788_name_decides(con, toks, stem, own, how, fr, d0, d1, cache)   # S788: the name decides, the number one digit off
            if nid:
                _write(con, "xf:" + r["src_id"], "xray_file", r["clinic_id"] or "", "id_fixed", nid, S788_BY)
                n += 1
                continue
            fs = R._s752_strict_tokens(stem)

            def alike(names):                            # S791 (rule E): S787 with the wider spelling of rule A
                return any(_s791_name(toks, fs, stem, nm) for nm in names or [])
            filed = [x["clinic_id"] for x in R._rows(con, "SELECT DISTINCT clinic_id FROM record_file WHERE kind='xray' AND state='ok' "
                                                         "AND clinic_id<>'' AND day>=? AND day<=? ORDER BY clinic_id", (d0, d1))]
            hits = [c for c in filed if alike(R._s782_names(con, c, cache))]
            if len(hits) == 1:
                cid = hits[0]
                ids = set(fr[1]) if fr else set()
                if how == "one" and own:
                    ids.add(own)
                if not any(c != cid and alike(p["names"]) for c, p in _people(con, d0, d1, cache).items()) and \
                        not any(x != cid and R._known_id(con, x) for x in ids):
                    strict = any(R._s782_alike(toks, R._s752_tokens(nm)) for nm in R._s782_names(con, cid, cache))
                    _write(con, "xf:" + r["src_id"], "xray_file", r["clinic_id"] or "", "id_fixed", cid, S787_BY if strict else _s791_by("E"))
                    n += 1
                    continue
        cid, rule = _s791_decide(con, r, cache)          # S791 (D906): rules B, A, C, D, F, G
        if rule == "G":
            _write(con, "xf:" + r["src_id"], "xray_file", r["clinic_id"] or "", "no_docterz", "", _s791_by("G"))
            n += 1
        elif cid and rule:
            _write(con, "xf:" + r["src_id"], "xray_file", r["clinic_id"] or "", "id_fixed", cid, _s791_by(rule))
            n += 1
    n += s836_pairs(con, cache)                          # S836: a day's only X-ray without a photo and only unplaced picture
    if n:
        con.commit()
    return n


def _reason(con, row, people):
    """(Hindi, English) -- why the picture was parked."""
    cid, how = R.xray_id(row["orig_name"])
    if not row.get("file_time"):
        return "Photo ka samay nahi mila — din andaaze se hai", "The picture carries no time — the day is a guess"
    fr = R._s772_film(con, row["src_id"])                 # S788: say what the film itself reads, not only the file's name
    film = [x for x in (fr[1] if fr else []) if x]
    if how == "none" and film:
        who = ", ".join("%s (%s)" % (x, _name_of(con, x) or "not a known ID") for x in film[:2])
        return ("File ke naam mein ID nahi; film par ID %s likha hai" % who, "No ID in the file name; the film reads %s" % who)
    if how == "none":
        return ("File ke naam mein clinic ID nahi" + (" (film abhi padhi nahi gayi)" if fr is None else "; film par bhi ID nahi padha"),
                "No clinic ID in the file name" + (" (the film not read yet)" if fr is None else "; none read on the film"))
    if how == "many":
        return "Photo ke naam mein do number hain — kaun sa clinic ID hai?", "Two numbers in the photo's name — which is the clinic ID?"
    if cid in people and row["day"] in people[cid]["xdays"]:
        return ("Photo par ID %s hai — aaj ki list mein aa gaya, agle run mein file ho jayegi" % cid,
                "ID %s is now on that day's X-ray list — the next run files it" % cid)
    return ("Photo par ID %s hai — us din ki X-ray list mein nahi" % cid,
            "ID %s is not on that day's X-ray list" % cid)


def _pick_list_own(con, row, cache=None):
    """That day's patients for one parked picture, the likely one first. Each: id, name, src, tag, tag_en, top, nox, near, filed."""
    cache = {} if cache is None else cache
    day = row["day"]
    people = _people(con, _d(day, -1), _d(day, 1), cache)
    cid_on, how = R.xray_id(row["orig_name"])
    stem = R.xray_stem(row["orig_name"])
    ft, fs = R._s752_tokens(stem), R._s752_strict_tokens(stem)
    child = R._s752_child(stem)
    filed = {r["clinic_id"] for r in R._rows(con, "SELECT DISTINCT clinic_id FROM record_file WHERE kind='xray' AND state='ok' AND day=?", (day,))}
    near_d = {_d(day, -1): "Ek din pehle", _d(day, 1): "Ek din baad"}
    near_en = {_d(day, -1): "the day before", _d(day, 1): "the day after"}
    out = []
    for cid, p in people.items():
        toks = [R._s752_strict_tokens(n) for n in p["names"]]
        loose = [R._s752_tokens(n) for n in p["names"]]
        tag, tag_en, rank = "", "", 9
        if how == "one" and cid_on == cid:
            tag, tag_en, rank = "ID milta hai", "ID matches", 0
        elif how == "one" and R._s752_one_off(cid_on, cid):
            tag, tag_en, rank = "Ek ank alag", "One digit off", 1
        elif fs and not child and any(R._s752_name_match(fs, t) for t in toks if t):
            tag, tag_en, rank = "Naam milta hai", "Name matches", 1
        elif ft and any(R._s752_name_loose(ft, t) for t in loose if t):
            tag, tag_en, rank = "Naam thoda milta hai", "Name partly matches", 2
        same = day in p["vdays"]
        xr = any(x in p["xdays"] for x in (_d(day, -1), day, _d(day, 1)))
        if rank == 9:
            rank = (3 if day in p["xdays"] else 4) if same else (5 if xr else 6)
        lines = [t for d_, t in p["lines"] if d_ == day] or \
                ["%s: %s" % (near_d.get(d_, _short(d_)), t) for d_, t in p["lines"]]
        lines_en = [t for d_, t in p["lines"] if d_ == day] or \
                   ["%s: %s" % (near_en.get(d_, _short(d_)), t) for d_, t in p["lines"]]
        seen, src, src_en = set(), [], []
        for a, b in zip(lines, lines_en):
            if a not in seen:
                seen.add(a)
                src.append(a)
                src_en.append(b)
        if not xr and same:
            src.append("X-ray nahi likha")
            src_en.append("no X-ray written")
        out.append({"id": cid, "name": p["name"] or "—", "src": SEP.join(src[:3]), "src_en": SEP.join(src_en[:3]),
                    "tag": tag, "tag_en": tag_en, "rank": rank, "top": rank <= 2, "nox": not xr, "near": rank >= 5,
                    "filed": cid in filed})
    # S782 (the owner 05:18 IST 11-Nov): the closest names first -- X-rayed and only seen together: a name that is the picture's
    # but for the spelling (records._s782_alike) is tagged and listed with the matches; the rest by letter likeness
    # (records._s782_sp); the three best on top, everyone else folded under one button when the day is long.
    for x in out:
        x["sp"] = R._s782_sp(ft, people[x["id"]]["names"]) if ft and not child else 0.0
        if x["rank"] > 2 and ft and not child and any(_s791_alike(ft, R._s752_tokens(n)) for n in people[x["id"]]["names"]):   # S791: + vowels out / letters swapped
            x["tag"], x["tag_en"], x["rank"] = "Naam milta-julta", "Similar name", 2
    out.sort(key=lambda x: (min(x["rank"], 3), -round(x["sp"], 2), x["rank"], x["name"].lower(), x["id"]))
    for i, x in enumerate(out):
        x["top"] = x["rank"] <= 2
        x["near"] = len(out) > 5 and i >= 3
    return out


def xray_queue(con, with_people=False, recent=False, nodz_only=False, pairs=True):
    """S787: one item per person (the same person's photos together, 'N photos' in the title); nodz_only=True -- the ones marked
    'not in Docterz' (his page's tile). S836: each item carries 'pair' (the day's only X-ray without a photo, or None)."""
    cache = {}
    out = []
    answers = R._answers(con) if nodz_only else {}
    rows = _parked(con, recent, nodz=nodz_only)
    if nodz_only:
        rows = [r for r in rows if (answers.get("xf:" + r["src_id"]) or {}).get("answer") == "no_docterz"]
    pm = _pairs(con, cache) if pairs else {}             # S836
    for g in _groups(rows):
        r = g[0]
        people = _people(con, _d(r["day"], -1), _d(r["day"], 1), cache)
        hi, en = _reason(con, r, people)
        pg, pg_note = False, ""
        if nodz_only:
            a = answers.get("xf:" + r["src_id"]) or {}
            who = str(a.get("answered_by") or "?")
            who = "the system (S791: nobody of that name in the patient list or that week)" if who.startswith(S791_TAG) else who
            hi = en = "Not in Docterz \u2014 marked by %s on %s" % (who, _short(str(a.get("answered_at") or "")[:10]))
            e = next((answers.get("pg:" + x["src_id"]) for x in g if answers.get("pg:" + x["src_id"])), None)   # S791: explained?
            if e:
                pg_note = "explained: %s (%s, %s)" % (e.get("note") or "?", e.get("answered_by") or "?", _short(str(e.get("answered_at") or "")[:10]))
                hi = en = en + " \u00b7 " + pg_note
            else:
                pg = True                                # S836: open until one tap -- Muft X-ray / Parchi bana di; no red
                en += " \u00b7 free X-ray? One tap: 'Free X-ray', or 'Slip made' if it was billed after all"
                hi = "Docterz mein entry nahi \u2014 free X-ray?"
        elif not any(r["day"] in p["vdays"] for p in people.values()):
            hi += " \u00b7 Is din ki koi parchi / Docterz line nahi \u2014 photo ki tareekh galat ho sakti hai (aas-paas ke din ke marij neeche)"
            en += " \u00b7 No slip or Docterz line on this day \u2014 the photo's date may be wrong (the days around it are listed)"
        it = {"key": "xf:" + r["src_id"], "kind": "xray", "sid": r["src_id"], "day": r["day"], "dshort": _short(r["day"]),
              "month": _month(r["day"]), "time": str(r["file_time"] or "")[11:16],
              "title": (r["orig_name"] or "(no name)") + (SEP + "%d photos" % len(g) if len(g) > 1 else ""),
              "n": len(g), "copies": [x["src_id"] for x in g[1:]], "reason": hi, "reason_en": en, "pg": pg, "pg_note": pg_note,
              "pair": pm.get(r["src_id"])}                                                       # S836
        if with_people:
            it["pats"] = pick_list(con, r, cache)
        out.append(it)
    return out


def pgap_items(con):
    """S791, as S836 words it (the owner 13-Nov: "Not in Docterz" is a complimentary X-ray, not a payment gap): every 'Not in
    Docterz' X-ray -- marked by a person or by rule G -- until it is filed (given an ID: it leaves the list) or closed by one tap
    (pg:<drive id> -- Muft X-ray / Parchi bana di; the older staff / family / free / billed answers close it too)."""
    return [i for i in xray_queue(con, nodz_only=True, pairs=False) if i["pg"]]


# ---------------------------------------------------------------- S836: the pair, the date strip, yesterday's X-rays (D979 item 3)
S836_TAG = "system · S836 P"
S836_WHY = "the only X-ray of that day without a photo, and the only photo of that day without a patient"
STRIP_DAYS = 7                                     # the date strip: today and the six days before it
KAL_FROM = "09:30"                                 # reception's 'Kal ki X-ray' shows from 9:30 am (the mock-up)


def _nows():
    return R._now().strftime("%Y-%m-%d %H:%M:%S")


def _pic_day(con, r):
    """(the picture's day -- the film's printed date when it was read, else its own day -- , the film reading)."""
    fr = R._s772_film(con, r["src_id"])
    day = fr[0][0] if fr and fr[0] else r["day"]
    return (day if _ok_day(day) else ""), fr


def _window_over(day, nows):
    """Every X-ray of this day is due: S834's latest due is an evening X-ray's, 15:00 the next day (records.XRAY_DUE)."""
    return _ok_day(day) and nows >= _d(day, 1) + " 15:00:00"


def _xray_days(con, d0, d1):
    """{(day, clinic ID): due} -- every X-ray on a slip (due from records.XRAY_DUE, S834's own SQL) or on a Docterz X-ray line
    (due '' -- records.xray_items judges those) of the days d0..d1."""
    out = {}
    for s in R._rows(con, "SELECT s.day, s.clinic_id, MIN(" + R.XRAY_DUE + ") AS due FROM slip s JOIN slip_item i ON i.slip_id=s.id "
                          "WHERE s.series='xp' AND s.state='ok' AND i.kind='xray' AND s.clinic_id<>'' AND s.day>=? AND s.day<=? "
                          "GROUP BY s.day, s.clinic_id", (d0, d1)):
        out[(s["day"], s["clinic_id"])] = str(s.get("due") or "")
    for d in R._rows(con, "SELECT DISTINCT business_date day, clinic_id FROM clinic_day_line WHERE section='xray' AND clinic_id<>'' "
                          "AND business_date>=? AND business_date<=?", (d0, d1)):
        out.setdefault((d["day"], d["clinic_id"]), "")
    return out


def _photos(con, d0, d1):
    """{clinic ID: {days}} -- X-ray photos filed d0..d1 + 2 (S834: a photo filed that day or the two days after counts)."""
    out = {}
    for f in R._rows(con, "SELECT clinic_id, day FROM record_file WHERE kind='xray' AND state='ok' AND day>=? AND day<=?", (d0, _d(d1, 2))):
        out.setdefault(f["clinic_id"], set()).add(f["day"])
    return out


def _has_photo(ph, cid, day):
    return any(day <= x <= _d(day, 2) for x in ph.get(cid, ()))


def _no_photo(con, day, answers):
    """The X-ray patients of this day with no photo: not filed, no picture of theirs on its way -- planned, or a waiting picture
    already given his ID by a person or a rule (the filing run files it next; cold review R1) -- and not answered 'X-ray nahi hua'.
    S1025 (K1): filed and on its way are xray_match's (records.s1025_match), the one rule every reader asks. When the match cannot
    be built: nobody (one log line) -- a pair is never made on a guess."""
    try:
        xm = R.s1025_match(con)
    except Exception as ex:                             # noqa: BLE001
        R._s1025_log("_no_photo without the match: %s" % type(ex).__name__)
        return []
    out = []
    for (d_, cid) in sorted(_xray_days(con, day, day)):
        a = answers.get("xm:%s:%s" % (d_, cid))
        if xm.state(d_, cid) in ("filed", "filing") or (a and a["answer"] in ("not_done", "xray_only")):   # S1051
            continue
        out.append(cid)
    return out


def _unplaced(con, answers):
    """The waiting pictures in groups of one person: the open ones, and those marked 'not in Docterz' that no tap has closed."""
    rows = [r for r in _parked(con, nodz=True)
            if (answers.get("xf:" + r["src_id"]) or {}).get("answer") != "no_docterz" or ("pg:" + r["src_id"]) not in answers]
    return _groups(rows)


def _pairs(con, cache, answers=None):
    """S836 (S450 sec I point 7): {drive id: {id, name, day, dshort, auto}} for every picture of a group that is the ONLY unplaced
    picture of its day (the film's date when read), the day's upload window over, the day holding exactly ONE X-ray without a photo,
    and nobody said 'Nahi' (ep:<drive id>). auto: nobody has answered the picture, it is not a child's, its name fits no other
    patient who came that day +-1, and no number on it is another known patient's -- then it may file itself. Cold review (R3, R4):
    never on a picture whose day is a guess (no time and no film date); 'auto' also needs the day itself over (S791's rules F / G
    have had their turn) and a POSITIVE sign -- the name fits this patient, or the ID read on the FILM is his or one keystroke off
    it (a number in the file name is never the sign: it may be the camera's counter -- second review)."""
    answers = R._answers(con) if answers is None else answers
    nows, today = _nows(), R._today()
    byday = {}
    for g in _unplaced(con, answers):
        day, fr = _pic_day(con, g[0])
        byday.setdefault(day, []).append((g, fr))
    out = {}
    for day, gs in byday.items():
        if len(gs) != 1 or not _window_over(day, nows):
            continue
        g, fr = gs[0]
        if any(("ep:" + x["src_id"]) in answers for x in g):
            continue
        if not (fr and fr[0]) and not all(x.get("file_time") for x in g):
            continue                                     # R4: the picture's day is a guess -- never paired
        miss = _no_photo(con, day, answers)
        if len(miss) != 1:
            continue
        cid, r = miss[0], g[0]
        stem = R.xray_stem(r["orig_name"] or "")
        toks, fs = R._s752_tokens(stem), R._s752_strict_tokens(stem)
        ppl = _people(con, _d(day, -1), _d(day, 1), cache)
        others = [c for c, p in ppl.items() if c != cid and toks and any(_s791_name(toks, fs, stem, n) for n in p["names"])]
        nums = {x for x in (fr[1] if fr else []) if x} | set(R._NUM.findall(R.IMG.sub("", r["orig_name"] or "")))
        alien = [x for x in nums if x != cid and not _s791_near(x, cid) and R._known_id(con, x)]
        sign = bool(toks) and any(_s791_name(toks, fs, stem, n) for n in (ppl.get(cid) or {}).get("names", [])) or \
            any(x == cid or _s791_near(x, cid) for x in (fr[1] if fr else []) if x)   # the FILM's ID -- never a camera counter
        auto = (not any(answers.get("xf:" + x["src_id"]) or answers.get("pg:" + x["src_id"]) for x in g) and not R._s752_child(stem)
                and not others and not alien and sign and _d(day, 1) < today)
        name = (ppl.get(cid) or {}).get("name") or _name_of(con, cid) or "—"
        for x in g:
            out[x["src_id"]] = {"id": cid, "name": name, "day": day, "dshort": _short(day), "auto": bool(auto),
                                "group": [y["src_id"] for y in g]}
    return out


def s836_pairs(con, cache=None):
    """Called by s787_auto before each filing plan: a pair that may file itself is given its ID as a person's answer is
    ('system · S836 P'), every photo of the group; the next filing run files it. Returns how many pictures were given."""
    cache = {} if cache is None else cache
    n, done = 0, set()
    answers = R._answers(con)                            # read after the rules above wrote theirs (cold review R1)
    rows = {r["src_id"]: r for r in _parked(con, nodz=True)}
    for sid, p in _pairs(con, cache, answers).items():
        if not p["auto"] or sid in done:
            continue
        g = p["group"]                                   # R2: exactly the pictures _pairs judged, none a person answered
        done.update(g)
        if any(answers.get("xf:" + x) or answers.get("pg:" + x) or x not in rows for x in g):
            continue
        for x in g:
            _write(con, "xf:" + x, "xray_file", rows[x]["clinic_id"] or "", "id_fixed", p["id"], {"user": S836_TAG + ": " + S836_WHY})
            n += 1
    return n


_XORD = {"issue": 0, "pending": 1, "notdue": 2, "filing": 3, "filed": 4, "in": 4, "notdone": 5, "answered": 5}


def _summ(rows, unplaced=0):
    def c(*s):
        return sum(1 for r in rows if r["st"] in s)
    rows.sort(key=lambda r: (_XORD.get(r["st"], 9), r["name"].lower(), r["cid"]))
    return {"n": len(rows), "filed": c("filed", "filing", "in"), "pending": c("pending"), "notdue": c("notdue"),
            "issue": c("issue") + unplaced, "other": c("notdone", "answered"), "unplaced": unplaced, "rows": rows}


def day_strip(con, days=STRIP_DAYS):
    """S836: the last `days` days, newest first -- per day the X-rays (slip or Docterz) and the blood tests, each patient with his
    state, and the day's unplaced pictures. X-ray: filed / filing (on its way) / issue (a picture of his parked) -- S1025: all three
    from xray_match (records.s1025_match), the one rule -- / pending (records.xray_items' open 'xray_missing'; and, when Check
    karein's list could not be built, every due unanswered X-ray not filed) / notdue (records.XRAY_DUE not reached) / notdone
    (answered 'X-ray nahi hua'). Blood: in (a lab report that day or the 14 after -- S1023's window, records.S1023_AFTER) / pending
    (records.check_items' open 'blood') / answered / notdue."""
    _rec()
    R.ensure(con)
    today, nows = R._today(), _nows()
    d0 = _d(today, -(days - 1))
    answers = R._answers(con)
    cache = {}
    ppl = _people(con, _d(d0, -1), _d(today, 1), cache)
    ck = R.check_items(con)
    openx = {i["key"] for i in ck if i["kind"] == "xray_missing"}
    openb = {i["key"] for i in ck if i["kind"] == "blood"}
    xfail = any(i.get("kind") == "check_error" for i in ck)   # S1025 (K2 c): the X-ray list could not be built
    xd, ph = _xray_days(con, d0, today), {}
    try:
        xm = R.s1025_match(con)                          # S1025 (K1): filed / filing / issue -- the one rule
    except Exception as ex:                             # noqa: BLE001 -- the strip stands: the kept two-day test says filed,
        xm, xfail = None, True                           # every other due unanswered day 'pending'
        ph = _photos(con, d0, today)
        R._s1025_log("day_strip without the match: %s" % type(ex).__name__)
    unpl = {}
    for g in _unplaced(con, answers):
        dd = _pic_day(con, g[0])[0] or g[0]["day"]
        unpl[dd] = unpl.get(dd, 0) + 1
    lr = {}
    for r in R._rows(con, "SELECT clinic_id, substr(received_at, 1, 10) d FROM lab_report WHERE received_at>=?", (d0,)):
        lr.setdefault(r["clinic_id"], set()).add(r["d"])
    bo = R._rows(con, "SELECT day, clinic_id, MAX(name_seen) nm, MAX(outcome) oc FROM blood_order WHERE state='ok' AND clinic_id<>'' "
                      "AND day>=? AND day<=? GROUP BY day, clinic_id", (d0, today))

    def nm(cid, alt=""):
        return (ppl.get(cid) or {}).get("name") or _tidy(alt) or _name_of(con, cid) or "—"

    def xst(day, cid, due):
        key = "xm:%s:%s" % (day, cid)
        a = answers.get(key)
        st = xm.state(day, cid) if xm is not None else None
        if st in ("filed", "filing", "issue"):
            return st
        if xm is None and _has_photo(ph, cid, day):
            return "filed"                          # S1025: without the match, the kept S834 test (a photo that day or two after)
        if key in openx:
            return "pending"
        if due and due > nows:
            return "notdue"
        if a and a["answer"] in ("not_done", "xray_only"):   # S1051: 'Sirf X-ray' is a closed day too
            return "notdone"
        if xfail and (due or _window_over(day, nows)):
            return "pending"                        # S1025 (K2 c): the list failed -- a due X-ray not filed is never 'not due'
        return "pending" if a else "notdue"         # 'asked' (comes back after 3 days) / a Docterz line not yet due

    def bst(day, cid, oc):
        key = "bo:%s:%s" % (day, cid)
        if any(day <= x <= _d(day, R.S1023_AFTER) for x in lr.get(cid, ())):   # S1025 (K4 carry): S1023's 14 days
            return "in"
        if key in openb:
            return "pending"
        return "answered" if (oc or key in answers) else "notdue"
    out = []
    for k in range(days):
        day = _d(today, -k)
        xr = []
        for (d_, cid), due in xd.items():
            if d_ == day:
                sh = ("subah" if due[:10] == day else "shaam") if due else ""
                xr.append({"cid": cid, "name": nm(cid), "st": xst(day, cid, due), "sh": sh,
                           "sh_en": {"subah": "morning", "shaam": "evening"}.get(sh, "")})
        br = [{"cid": b["clinic_id"], "name": nm(b["clinic_id"], b["nm"]), "st": bst(day, b["clinic_id"], b["oc"]), "sh": "", "sh_en": ""}
              for b in bo if b["day"] == day]
        out.append({"day": day, "dshort": _short(day), "today": day == today, "x": _summ(xr, unpl.get(day, 0)), "b": _summ(br)})
    return out


def kal_card(strip):
    """Reception's 'Kal ki X-ray': the newest X-ray day before today in the strip -- how many, how many filed, the rest by name --
    and what is still pending from the days before it. None when the week has no X-ray before today."""
    days = [s for s in strip or [] if not s["today"] and s["x"]["n"]]
    if not days:
        return None
    k = days[0]
    rows = [r for r in k["x"]["rows"] if r["st"] in ("pending", "notdue", "issue")]
    older = [dict(r, dshort=s["dshort"]) for s in strip if s["day"] < k["day"] for r in s["x"]["rows"] if r["st"] == "pending"]
    return {"day": k["day"], "dshort": k["dshort"], "n": k["x"]["n"], "filed": k["x"]["filed"], "rows": rows, "older": older,
            "late": R._now().strftime("%H:%M") >= "15:00"}


# ---------------------------------------------------------------- 2 · lab report came, no blood slip (F-1206)
def lab_items(con):
    """One item per patient per report day: a lab report filed (record_file, kind blood, from the lab's mail, with its PDF) with
    no blood slip (blood_order) on that ID in the report day or the seven days before it, and nobody's answer. Newest first."""
    _rec()
    R.ensure(con)
    answers = R._answers(con)
    cache = {}
    out = []
    for r in R._rows(con, "SELECT clinic_id, day, MIN(id) fid, COUNT(*) n FROM record_file WHERE kind='blood' "
                          "AND source='lab_mail' AND state='ok' AND drive_id<>'' AND day>=? GROUP BY clinic_id, day "
                          "ORDER BY day DESC, clinic_id", (LAB_FROM,)):
        cid, day = r["clinic_id"], r["day"]
        if not _ok_day(day):
            continue
        key = "ln:%s:%s" % (day, cid)
        if key in answers:
            continue
        if R._rows(con, "SELECT 1 FROM blood_order WHERE state='ok' AND clinic_id=? AND day>=? AND day<=? LIMIT 1",
                   (cid, _d(day, -LAB_WEEK), day)):
            continue
        fn = R._rows(con, "SELECT file_name FROM record_file WHERE id=?", (r["fid"],))   # R2: the name of the very report shown
        lab = _tidy(_lab_name(fn[0]["file_name"] if fn else ""))
        mine = _people(con, _d(day, -LAB_WEEK), day, cache, cid=cid).get(cid)
        it = {"key": key, "kind": "lab", "cid": cid, "day": day, "dshort": _short(day), "month": _month(day), "fid": r["fid"],
              "n": r["n"], "lab": lab, "name": (mine or {}).get("name") or _name_of(con, cid) or lab or "—",
              "wrong": False, "sug": "", "sug_name": "", "slip_day": day}
        vd = sorted(d_ for d_ in (mine or {}).get("vdays", set()) if d_ >= _d(day, -1))
        if vd:
            last = vd[-1]
            how = [t for d_, t in mine["lines"] if d_ == last]
            word = how[0].split(SEP)[0] if how else "visit"
            if last == day:
                it["note"] = "Isi din clinic aaye (%s) — blood parchi nahi bani" % word
                it["note_en"] = "Came to the clinic the same day (%s) · no blood slip" % word
            else:
                it["note"] = "Ek din pehle clinic aaye (%s) — blood parchi nahi bani" % word
                it["note_en"] = "Came the day before (%s) · no blood slip" % word
            it["slip_day"] = last
        elif mine:
            last = sorted(mine["vdays"])[-1]
            it["note"] = "%s ko clinic aaye — blood parchi nahi bani" % _short(last)
            it["note_en"] = "Came on %s · no blood slip" % _short(last)
            it["slip_day"] = last                          # the slip goes on the day the patient was seen
        else:
            # no visit that week: the slip, if made, goes on the report day (the day the sample reached the lab).
            # A WRONG ID is offered only when the ID's own registered name is NOT the lab's name (cold review R1: a patient who went
            # straight to the lab must never be offered a move to a namesake who visited), only for a single report (R2: a move
            # carries exactly the report the person saw), and only when exactly one visitor of the week has the lab's name.
            fs = R._s752_strict_tokens(lab)
            own = [n for n in (_name_of(con, cid),) if n]
            own_match = bool(fs) and any(R._s752_name_match(fs, R._s752_strict_tokens(n)) for n in own)
            week = _people(con, _d(day, -LAB_WEEK), day, cache)
            hits = [c for c, p in week.items() if c != cid and fs and any(R._s752_name_match(fs, R._s752_strict_tokens(n)) for n in p["names"])]
            if len(hits) == 1 and not R._s752_child(lab) and not own_match and r["n"] == 1:
                s = hits[0]
                it.update(wrong=True, sug=s, sug_name=week[s]["name"] or "—")
                it["note"] = ("Is ID par koi visit nahi. Lab ka naam is hafte ke ek marij se milta hai: %s (%s) — shayad ID galat"
                              % (it["sug_name"], s))
                it["note_en"] = ("No visit on this ID that week · the lab's name matches %s (%s) — the ID is probably wrong"
                                 % (it["sug_name"], s))
            else:
                it["note"] = "Is ID par is hafte koi visit nahi — blood parchi nahi bani"
                it["note_en"] = "No visit on this ID that week · no blood slip"
        it["desk"] = "/finance/slips/desk?lab=" + quote(key, safe="")
        out.append(it)
    return out


def lab_item(con, key):
    return next((i for i in lab_items(con) if i["key"] == key), None)


def lab_slip_day(con, key, cid):
    """For the Parchi desk: the day a blood slip for this open lab item is written on (the visit day), or None."""
    it = lab_item(con, str(key or "")[:80])
    if not it or it["wrong"] or str(cid or "") != it["cid"]:
        return None
    return it["slip_day"]


# ---------------------------------------------------------------- 3 · X-ray taken, no X-ray slip
def nox_items(con):
    """A filed X-ray picture (since the live filing began) on a patient with no X-ray on any slip and no Docterz X-ray line the day
    before, that day or the day after: possibly not charged. One per patient per day. Newest first."""
    answers = R._answers(con)
    live = R.setting(con, "xray_live_from") or R.XRAY_LIVE_FROM
    files = R._rows(con, "SELECT id, clinic_id, day, file_name, source_ref FROM record_file WHERE kind='xray' AND state='ok' "
                         "AND day>=? ORDER BY day DESC, id", (live,))
    if not files:
        return []
    d0 = min(f["day"] for f in files)
    xs = {(r["clinic_id"], r["day"]) for r in R._rows(con, "SELECT DISTINCT s.clinic_id, s.day FROM slip s JOIN slip_item i ON i.slip_id=s.id "
                                                            "WHERE s.series='xp' AND s.state='ok' AND i.kind='xray' AND s.day>=?", (_d(d0, -1),))}
    xs |= {(r["clinic_id"], r["d"]) for r in R._rows(con, "SELECT DISTINCT clinic_id, business_date d FROM clinic_day_line "
                                                           "WHERE section='xray' AND business_date>=?", (_d(d0, -1),))}
    seen, out, cache = set(), [], {}
    try:
        served = R.s1025_match(con).photo_day           # S1025 (K1): the photos the one rule gave to an X-ray day
    except Exception as ex:                             # noqa: BLE001 -- the day-before / day-after test alone, and a log line
        served = {}
        R._s1025_log("nox_items without the match: %s" % type(ex).__name__)
    for f in files:
        cid, day = f["clinic_id"], f["day"]
        if (cid, day) in seen or not _ok_day(day):
            continue
        if f["id"] in served:
            continue                                     # S1025: this photo serves one of his X-ray days; another photo of
        seen.add((cid, day))                             # the same patient-day that serves none still makes its card
        if any((cid, x) in xs for x in (_d(day, -1), day, _d(day, 1))):
            continue
        key = "nx:%s:%s" % (day, cid)
        if key in answers:
            continue
        p = _people(con, _d(day, -1), _d(day, 1), cache).get(cid)
        if p and p["lines"]:
            what = "; ".join(sorted({t for d_, t in p["lines"]}))
            detail = "Photo filed on the patient · %s only · no X-ray on a slip or Docterz" % what
        else:
            detail = "Photo filed on the patient · no slip and no Docterz line that day"
        out.append({"key": key, "kind": "nox", "cid": cid, "day": day, "dshort": _short(day), "month": _month(day), "fid": f["id"],
                    "name": (p or {}).get("name") or _name_of(con, cid) or "—", "study": (f["file_name"] or "").split(SEP)[-1],
                    "detail": detail})
    return out


def xbill_items(con):
    """The no-slip X-rays the owner sent to Shavez ('Missed -- tell Shavez'), until Shavez says the slip is made, or an X-ray slip
    for that ID dated that day or later exists. Newest first."""
    answers = R._answers(con)
    out = []
    for k, a in answers.items():
        if not k.startswith("nx:") or a["answer"] != "tell_shavez":
            continue
        _, day, cid = (k.split(":", 2) + ["", ""])[:3]
        if not _ok_day(day):
            continue
        key = "xb:%s:%s" % (day, cid)
        if key in answers:
            continue
        if R._rows(con, "SELECT 1 FROM slip s JOIN slip_item i ON i.slip_id=s.id WHERE s.series='xp' AND s.state='ok' AND i.kind='xray' "
                        "AND s.clinic_id=? AND s.day>=? LIMIT 1", (cid, _d(day, -1))):
            continue
        f = R._rows(con, "SELECT id, file_name FROM record_file WHERE kind='xray' AND state='ok' AND clinic_id=? AND day=? ORDER BY id LIMIT 1",
                    (cid, day))
        out.append({"key": key, "kind": "xbill", "cid": cid, "day": day, "dshort": _short(day), "month": _month(day),
                    "fid": f[0]["id"] if f else None, "name": _name_of(con, cid) or "—",
                    "study": ((f[0]["file_name"] or "").split(SEP)[-1]) if f else "",
                    "note": "X-ray hua (photo file hai), X-ray parchi nahi bani — Doctor sahab ne bheja (%s)" % _short(a["answered_at"]),
                    "note_en": "X-ray taken, no X-ray slip — sent by the doctor on %s" % _short(a["answered_at"])})
    have = {i["key"] for i in out}                       # S791 rule F: filed on a registered patient with no slip and no Docterz
    for it in nox_items(con):                            # entry that day -- on Shavez's list by itself, until a slip is made
        key = "xb:%s:%s" % (it["day"], it["cid"])
        if key in have or key in answers:
            continue
        if not R._rows(con, "SELECT 1 FROM record_file f JOIN record_check c ON c.key='xf:' || f.source_ref WHERE f.kind='xray' "
                            "AND f.state='ok' AND f.clinic_id=? AND f.day=? AND c.answered_by LIKE ? LIMIT 1",
                       (it["cid"], it["day"], S791_TAG + "F%")):
            continue
        out.append({"key": key, "kind": "xbill", "cid": it["cid"], "day": it["day"], "dshort": it["dshort"], "month": it["month"],
                    "fid": it["fid"], "name": it["name"], "study": it["study"],
                    "note": "X-ray hua (photo is marij ke record mein file ho gayi), us din na parchi na Docterz entry — parchi banaiye",
                    "note_en": "X-ray taken (the photo filed on this registered patient by itself), no slip and no Docterz entry that day"})
    out.sort(key=lambda i: (i["day"], i["cid"]), reverse=True)
    return out


# ---------------------------------------------------------------- 4 · filed by themselves since 8-Nov
def _filed_how(verdict):
    v = str(verdict or "")
    m = re.match(r"ID \S+ given by system · (S\d+)[^:]*: (.*)", v)       # S791: the rules' own answers say which rule and why
    if m:
        return "filed by itself (%s) — %s" % (m.group(1), m.group(2))
    m = re.match(r"ID \S+ given by (\S+)", v)
    if m:
        return "filed by %s from Check karein" % m.group(1).capitalize()
    if v.startswith("S752 re-try: ID"):
        return "filed by itself — its ID came on the day's X-ray slip"
    if v.startswith("S752 re-try: no ID"):
        return "filed by itself — the name matched, the day over"
    return "filed by itself"


def filed_items(con):
    R.xray_ensure(con)
    out = []
    for r in R._rows(con, "SELECT x.src_id, x.orig_name, x.verdict, x.done_at, x.day, f.id fid, f.clinic_id cid, f.file_name, f.note "
                          "FROM xray_filing x JOIN record_file f ON f.id=x.file_id WHERE x.state='done' AND x.done_at>=? AND f.state='ok' "
                          "AND (x.verdict LIKE 'S752 re-try%' OR x.verdict LIKE 'ID % given by %') ORDER BY x.day DESC, x.done_at DESC",
                     (FILED_SINCE,)):
        day = r["day"] if _ok_day(r["day"]) else str(r["done_at"])[:10]
        detail = "%s · %s" % ((r["file_name"] or "").split(SEP)[-1] or "X-ray", _filed_how(r["verdict"]))
        if "moved from" in (r["note"] or ""):
            detail += " · " + r["note"].split(" | ")[-1]
        out.append({"key": "mv:%d" % r["fid"], "kind": "filed", "cid": r["cid"], "day": day, "dshort": _short(day), "month": _month(day),
                    "fid": r["fid"], "name": _name_of(con, r["cid"]) or "—", "orig": r["orig_name"] or "", "detail": detail})
    out += lab_filed_items(con)                          # S854: the lab reports that filed themselves, with Move
    out.sort(key=lambda i: i["day"], reverse=True)
    return out


def lab_filed_items(con):
    """S854: lab reports the lab mailed with no clinic ID that were filed by themselves (lab_noid 'auto', S391) -- or moved by a
    doctor here -- since FILED_SINCE, each with its filed report (record_file, source_ref = the mail's id + '#...')."""
    out = []
    try:
        rows = R._rows(con, "SELECT msg_id, name, received_at, clinic_id, how, at, by_user FROM lab_noid WHERE how IN ('auto','move','pick') "
                            "AND clinic_id<>'' AND received_at>=? ORDER BY received_at DESC", (FILED_SINCE,))
    except Exception:                                    # noqa: BLE001 -- no lab_noid table yet: nothing to show
        return out
    for r in rows:
        f = R._rows(con, "SELECT MIN(id) fid FROM record_file WHERE kind='blood' AND state='ok' AND drive_id<>'' AND clinic_id=? "
                         "AND substr(source_ref,1,length(?)+1)=? || '#'", (r["clinic_id"], r["msg_id"], r["msg_id"]))
        fid = f[0]["fid"] if f else None
        if not fid:
            continue                                     # not filed yet (the mailbox files it on its next run)
        day = str(r["received_at"])[:10]
        how = ("moved here by a doctor" if r["how"] == "move" else
               ("picked at reception by %s" % (r["by_user"] or "staff")) if r["how"] == "pick" else
               {"visit": "filed by itself — the patient's full name, and the visit that day",                        # S1468
                "digit": "filed by itself — the lab had typed one digit too many in the ID"}.get(r["by_user"] or "", "filed by itself — the name on the lab's mail matched one open blood slip"))
        out.append({"key": "lm:%s" % r["msg_id"], "kind": "filed", "lab": True, "cid": r["clinic_id"], "day": day, "dshort": _short(day),
                    "month": _month(day), "fid": fid, "name": _name_of(con, r["clinic_id"]) or "—", "orig": r["name"] or "",
                    "detail": "Lab report (no ID on the lab's mail) · " + how})
    return out


def counts(con):
    """For his console's line: the four tiles' numbers."""
    _rec()
    return {"filed": len(filed_items(con)), "wait": len(_groups(_parked(con))), "nox": len(nox_items(con)), "lab": len([i for i in lab_items(con) if i["wrong"]]),   # S789: only what needs an answer
            "xbill": len(xbill_items(con)), "pgap": len(pgap_items(con))}                    # S791: 'Not in Docterz' open (S836: complimentary?)


# ---------------------------------------------------------------- the answers (staff and owner alike)
def _write(con, key, kind, cid, a, note, u):
    con.execute("INSERT INTO record_check(key, kind, clinic_id, answer, note, answered_by, answered_at) VALUES (?,?,?,?,?,?,?) "
                "ON CONFLICT(key) DO UPDATE SET kind=excluded.kind, clinic_id=excluded.clinic_id, answer=excluded.answer, "
                "note=excluded.note, answered_by=excluded.answered_by, answered_at=excluded.answered_at",
                (key, kind, cid or "", a, note or "", R._who(u), R._stamp()))


def _id_ok(con, nid):
    return bool(nid and re.fullmatch(r"\d{1,8}", nid) and R._known_id(con, nid))


def _answer_own(con, u, body, en=False):
    """{key, a, new_id, check} -> (status, dict). 'check' asks only: who is this ID, and is there an X-ray slip (nothing written)."""
    R.ensure(con)
    key = str(body.get("key") or "")[:80]
    a = str(body.get("a") or "")[:20]
    nid = R._clean_id(body.get("new_id"))
    W = (lambda hi, e: e) if en else (lambda hi, e: hi)
    done = W("Yeh pehle hi ho chuka hai.", "This was already answered.")
    if key.startswith("xf:"):
        sid = key[3:]
        g = group_of(con, sid, nodz=(a in ("id_fixed", "not_xray", "free_xray")))   # S918: + free X-ray (from his Not-in-Docterz tile too)   # S787: the same person's other photos go with it (S791: + not
                                                         # an X-ray, which his 'Not in Docterz' list offers too)
        row = next((r for r in g if r["src_id"] == sid), None)
        if not row:
            return 409, {"ok": False, "err": done}
        many = W(" · %d photo" % len(g), " · %d photos" % len(g)) if len(g) > 1 else ""
        if a == "no_docterz":
            for x in g:
                _write(con, "xf:" + x["src_id"], "xray_file", x["clinic_id"] or "", "no_docterz", "", u)
            con.commit()
            return 200, {"ok": True, "msg": W("Theek hai: Docterz mein nahi \u2014 Doctor sahab ki list mein gayi", "Moved to 'Not in Docterz'") + many}
        if a == "free_xray":                             # S918: a free X-ray, closed in one tap -- not in Docterz AND explained
            for x in g:
                _write(con, "xf:" + x["src_id"], "xray_file", x["clinic_id"] or "", "no_docterz", "free X-ray (S918)", u)
                _write(con, "pg:" + x["src_id"], "xray_payment", "", "explained", PG_WHY["muft"], u)
            con.commit()
            return 200, {"ok": True, "msg": W("Free X-ray \u2014 band ho gaya", "Closed: free X-ray") + many}
        if a == "id_fixed":
            if not _id_ok(con, nid):
                return 400, {"ok": False, "err": W("Yeh ID list mein nahi hai — dobara dekhein.", "That ID is not known — check it again.")}
            name = _name_of(con, nid)
            nox = not _xdays(con, nid, _d(row["day"], -1), _d(row["day"], 1))
            if body.get("check"):
                return 200, {"ok": True, "check": True, "id": nid, "name": name or "—", "nox": nox}
            for x in g:                                  # S787: every photo of the group
                _write(con, "xf:" + x["src_id"], "xray_file", x["clinic_id"] or "", "id_fixed", nid, u)
            con.commit()
            msg = W("File ho gayi: %s (ID %s)" % (name or "—", nid), "Filed: %s (%s)" % (name or "—", nid))
            if nox:
                msg += W(" · Doctor sahab ko dikhega: X-ray hua, parchi nahi", " · it will show under 'X-ray taken, no X-ray slip'")
            return 200, {"ok": True, "msg": msg + many}
        if a == "not_xray":
            _write(con, key, "xray_file", row["clinic_id"] or "", "not_xray", "", u)
            con.commit()
            return 200, {"ok": True, "msg": W("Theek hai: yeh X-ray nahi.", "Marked: not an X-ray.")}
        return 400, {"ok": False, "err": W("Jawab samajh nahi aaya.", "Unknown answer.")}
    if key.startswith("ep:"):                            # S836: "Kya yeh photo inki hai?" -- Nahi: this pair is never asked again
        sid = key[3:]
        g = group_of(con, sid, nodz=True)
        if not g:
            return 409, {"ok": False, "err": done}
        if a != "not_pair":
            return 400, {"ok": False, "err": W("Jawab samajh nahi aaya.", "Unknown answer.")}
        for x in g:
            _write(con, "ep:" + x["src_id"], "xray_pair", "", "not_pair", nid or "", u)
        con.commit()
        return 200, {"ok": True, "msg": W("Theek hai — yeh sujhav hata diya. Sahi marij neeche se chuniye.",
                                          "Noted — the suggestion is withdrawn; pick the right patient below.")}
    if key.startswith("pg:"):                            # S791: 'Not in Docterz' closed by one tap (S836: Muft X-ray / Parchi bana di)
        if not _lab_ok(con, u):
            return 403, {"ok": False, "err": W("Yeh aapke login ke liye nahi hai.", "Not for this login.")}
        sid = key[3:]
        it = next((i for i in pgap_items(con) if i["sid"] == sid), None)
        if not it:
            return 409, {"ok": False, "err": done}
        why = str(body.get("why") or "")[:20]
        if a != "explained" or why not in PG_WHY:
            return 400, {"ok": False, "err": W("Jawab samajh nahi aaya.", "Unknown answer.")}
        word = PG_WHY[why] + ((" — " + _tidy(body.get("text"))[:80]) if _tidy(body.get("text")) else "")
        for x in [sid] + list(it["copies"]):
            _write(con, "pg:" + x, "xray_payment", "", "explained", word, u)
        con.commit()
        return 200, {"ok": True, "msg": W("Note ho gaya: %s" % word, "Explained: %s" % word)}
    if key.startswith(("ln:", "xb:")) and not _lab_ok(con, u):
        return 403, {"ok": False, "err": W("Yeh aapke login ke liye nahi hai.", "Not for this login.")}
    if key.startswith("ln:"):
        it = lab_item(con, key)
        if not it:
            return 409, {"ok": False, "err": done}
        if a == "direct_lab":
            _write(con, key, "lab_noslip", it["cid"], "direct_lab", "", u)
            con.commit()
            return 200, {"ok": True, "msg": W("Note: seedha lab — %s" % it["name"], "Noted, went straight to the lab: %s" % it["name"])}
        if a == "id_ok" and it["wrong"]:
            _write(con, key, "lab_noslip", it["cid"], "id_ok", "", u)
            con.commit()
            return 200, {"ok": True, "msg": W("ID %s sahi maana: %s" % (it["cid"], it["name"]), "ID %s kept: %s" % (it["cid"], it["name"]))}
        if a == "moved" and it["wrong"] and nid == it["sug"] and _id_ok(con, nid):
            note = "moved from %s to %s by %s at %s (lab report, no blood slip: the lab's name)" % (it["cid"], nid, R._who(u), R._stamp())
            n = con.execute("UPDATE record_file SET clinic_id=?, note=CASE WHEN note='' THEN ? ELSE note || ' | ' || ? END "
                            "WHERE id=? AND kind='blood' AND source='lab_mail' AND state='ok' AND clinic_id=? AND day=?",
                            (nid, note, note, it["fid"], it["cid"], it["day"])).rowcount   # R2: exactly the report shown
            if n != 1:
                con.rollback()
                return 409, {"ok": False, "err": W("Report badal gayi hai \u2014 page dobara kholiye.", "The report changed \u2014 reload the page.")}
            _write(con, key, "lab_noslip", it["cid"], "moved", "%s -> %s (%d file%s)" % (it["cid"], nid, n, "" if n == 1 else "s"), u)
            con.commit()
            return 200, {"ok": True, "msg": W("Report %s par daal di: %s" % (nid, it["sug_name"]), "Report moved to %s: %s" % (nid, it["sug_name"]))}
        return 400, {"ok": False, "err": W("Jawab samajh nahi aaya.", "Unknown answer.")}
    if key.startswith("xb:"):
        it = next((i for i in xbill_items(con) if i["key"] == key), None)
        if not it:
            return 409, {"ok": False, "err": done}
        if a == "slip_made":
            _write(con, key, "xray_bill", it["cid"], "slip_made", "", u)
            con.commit()
            return 200, {"ok": True, "msg": W("Parchi ho gayi: %s" % it["name"], "Slip made: %s" % it["name"])}
        return 400, {"ok": False, "err": W("Jawab samajh nahi aaya.", "Unknown answer.")}
    if key.startswith("lm:"):                            # S854: a lab report (no ID on the lab's mail) filed by itself -- Move
        if not _doctor(u):
            return 403, {"ok": False, "err": W("Yeh Doctor sahab ka hai.", "For the doctors only.")}
        it = next((i for i in lab_filed_items(con) if i["key"] == key), None)
        if not it:
            return 409, {"ok": False, "err": "That report is no longer listed."}
        if not _id_ok(con, nid) or nid == it["cid"]:
            return 400, {"ok": False, "err": "Type the right clinic ID (a known ID, not the same one)."}
        name = _name_of(con, nid)
        if body.get("check"):
            return 200, {"ok": True, "check": True, "id": nid, "name": name or "—"}
        msg = key[3:]
        note = "moved from %s to %s by %s at %s (lab report, no ID on the lab's mail)" % (it["cid"], nid, R._who(u), R._stamp())
        n = con.execute("UPDATE record_file SET clinic_id=?, note=CASE WHEN note='' THEN ? ELSE note || ' | ' || ? END "
                        "WHERE kind='blood' AND state='ok' AND clinic_id=? AND substr(source_ref,1,length(?)+1)=? || '#'",
                        (nid, note, note, it["cid"], msg, msg)).rowcount
        con.execute("UPDATE lab_report SET clinic_id=? WHERE msg_id=?", (nid, msg))
        con.execute("UPDATE lab_noid SET clinic_id=?, how='move', by_user=?, at=? WHERE msg_id=?", (nid, R._who(u), R._stamp(), msg))
        _write(con, key, "lab_move", nid, "moved", "%s -> %s (%d file%s)" % (it["cid"], nid, n, "" if n == 1 else "s"), u)
        con.commit()
        return 200, {"ok": True, "msg": "Moved to %s (%s). The record moves; the Drive copy keeps its first name." % (name or "—", nid)}
    if key.startswith(("nx:", "mv:")) and not _doctor(u):
        return 403, {"ok": False, "err": W("Yeh Doctor sahab ka hai.", "For the doctors only.")}
    if key.startswith("nx:"):
        it = next((i for i in nox_items(con) if i["key"] == key), None)
        if not it:
            return 409, {"ok": False, "err": done}
        if a in ("charged_elsewhere", "tell_shavez"):
            _write(con, key, "xray_noslip", it["cid"], a, "", u)
            con.commit()
            return 200, {"ok": True, "msg": ("Marked: charged elsewhere — %s" if a == "charged_elsewhere" else "Sent to Shavez to bill: %s")
                         % ("%s · %s" % (it["name"], it["cid"]))}
        return 400, {"ok": False, "err": "Unknown answer."}
    if key.startswith("mv:"):
        try:
            fid = int(key[3:])
        except ValueError:
            return 400, {"ok": False, "err": "Bad key."}
        f = con.execute("SELECT * FROM record_file WHERE id=? AND kind='xray' AND state='ok'", (fid,)).fetchone()
        if not f:
            return 409, {"ok": False, "err": "That picture is no longer filed."}
        if not _id_ok(con, nid) or nid == f["clinic_id"]:
            return 400, {"ok": False, "err": "Type the right clinic ID (a known ID, not the same one)."}
        name = _name_of(con, nid)
        if body.get("check"):
            return 200, {"ok": True, "check": True, "id": nid, "name": name or "—"}
        note = "moved from %s to %s by %s at %s" % (f["clinic_id"], nid, R._who(u), R._stamp())
        con.execute("UPDATE record_file SET clinic_id=?, note=CASE WHEN note='' THEN ? ELSE note || ' | ' || ? END WHERE id=?",
                    (nid, note, note, fid))
        _write(con, key, "xray_move", nid, "moved", "%s -> %s" % (f["clinic_id"], nid), u)
        con.commit()
        return 200, {"ok": True, "msg": "Moved to %s (%s). The record moves; the Drive copy keeps its first name." % (name or "—", nid)}
    return 400, {"ok": False, "err": W("Jawab samajh nahi aaya.", "Unknown answer.")}


# ---------------------------------------------------------------- the doors
def _json_gate():
    u, err = R._require("maker", "checker", unit=R.CHECK_UNIT)
    if not u:
        return None, (jsonify(ok=False, error="not_permitted"), 403)
    return u, None


def _doc_gate():
    u, err = R._require("checker", unit=R.UNIT)
    if not u:
        return None, (jsonify(ok=False, error="not_permitted"), 403)
    return u, None


def _body():
    try:
        return request.get_json(force=True, silent=True) or {}
    except Exception:                                    # noqa: BLE001
        return {}


def api_mine():
    """The count of this login's Check karein photo and lab work (Aaj ka kaam's fetch line, the Parchi desk's strip)."""
    u, err = _json_gate()
    if err:
        return err
    con = R._db()
    lab = _lab_ok(con, u)
    x = len(_groups(_parked(con, recent=not lab)))     # S787: one per person               # S782: reception -- the last STAFF_DAYS days; Shavez and doctors -- all
    l = len([i for i in lab_items(con) if i["wrong"]]) if lab else 0   # S788: the rest are filed, for information only
    b = len(xbill_items(con)) if lab else 0
    p = len(pgap_items(con)) if lab else 0               # S791: X-rays of someone not registered -- bill or explain
    en = _doctor(u)
    parts = []
    if p:
        parts.append(("%d X-ray%s not in Docterz -- free X-ray?" % (p, "" if p == 1 else "s")) if en else "Free X-ray? %d" % p)   # S836
    if x:
        parts.append(("%d X-ray photo%s" % (x, "" if x == 1 else "s")) if en else "X-ray photo %d" % x)
    if l:
        parts.append(("%d lab report%s with no blood slip" % (l, "" if l == 1 else "s")) if en else "Lab report %d" % l)
    if b:
        parts.append(("%d X-ray to bill" % b) if en else "X-ray parchi %d" % b)
    text = ("Check karein: " + SEP.join(parts) + ("" if en else " baaki")) if parts else ""
    return jsonify(ok=True, open=x + l + b + p, xray=x, lab=l, xbill=b, pgap=p, text=text)


def api_answer_staff():
    u, err = _json_gate()
    if err:
        return err
    code, d = answer(R._db(), u, _body(), en=False)
    return jsonify(**d), code


def api_answer_owner():
    u, err = _doc_gate()
    if err:
        return err
    code, d = answer(R._db(), u, _body(), en=True)
    return jsonify(**d), code


def _pats_for(sid):
    con = R._db()
    row = next((r for r in _parked(con, nodz=True) if r["src_id"] == sid), None)
    if not row:
        return jsonify(ok=False, err="gone"), 404
    return jsonify(ok=True, pats=pick_list(con, row))


def _mobile(con, cid):
    """The patient's mobile number as the clinic holds it (the owner: full numbers); the last four when only those are kept."""
    r = R._rows(con, "SELECT mobile, phone_last4 FROM patient_ref WHERE clinic_id=? ORDER BY (merged_into IS NULL OR merged_into='') DESC, "
                     "id LIMIT 1", (cid,))
    if not r:
        return ""
    m = re.sub(r"\D", "", str(r[0].get("mobile") or ""))
    return m[-10:] if len(m) >= 10 else ("\u2026" + r[0]["phone_last4"] if r[0].get("phone_last4") else "")


def find_people(con, q, day=""):
    """Up to 8 patients for what was typed: a clinic ID; a mobile number (10 digits); or a name -- the name's spelling variants first
    (records._s782_alike), then by likeness; those who came that day (or a day either side) ahead. Each: id, name, mobile, came."""
    q = str(q or "").strip()[:60]
    digits = re.sub(r"\D", "", q)
    found = []
    if re.fullmatch(r"\d{1,8}", q):
        found = [q] if R._known_id(con, q) else []
    elif len(digits) >= 10 and not re.search(r"[A-Za-z]", q):
        m10 = digits[-10:]
        found = [r["clinic_id"] for r in R._rows(con, "SELECT DISTINCT clinic_id, mobile FROM patient_ref WHERE phone_last4=? AND clinic_id<>''",
                                                  (m10[-4:],)) if re.sub(r"\D", "", str(r["mobile"] or ""))[-10:] == m10]
        if not found:                                    # a number the clinic keeps only as its fingerprint
            fp = R._fp_of(m10)[0]
            if fp:
                found = [r["clinic_id"] for r in R._rows(con, "SELECT DISTINCT clinic_id FROM patient_ref WHERE mobile_fp=? AND clinic_id<>''", (fp,))]
    else:
        toks = R._s752_tokens(q)
        if toks:
            near = set(_people(con, _d(day, -1), _d(day, 1), {}).keys()) if _ok_day(day) else set()
            cands = set(near)                            # everyone who came that day, whatever the spelling
            for w in toks[:3]:                           # and anyone whose name shares a word's first four letters
                like = "%" + w[:4] + "%"
                cands |= {r["c"] for r in R._rows(con, "SELECT DISTINCT clinic_id c FROM patient_ref WHERE name LIKE ? AND clinic_id<>'' LIMIT 600", (like,))}
                cands |= {r["c"] for r in R._rows(con, "SELECT DISTINCT clinic_id c FROM slip WHERE name_seen LIKE ? AND clinic_id<>'' LIMIT 300", (like,))}
                cands |= {r["c"] for r in R._rows(con, "SELECT DISTINCT clinic_id c FROM clinic_day_line WHERE patient LIKE ? AND clinic_id<>'' LIMIT 300", (like,))}
            sc = []
            for c in cands:
                names = R._s772_names(con, c)
                s = 1.0 if any(R._s782_alike(toks, R._s752_tokens(n)) for n in names) else R._s782_sp(toks, names)
                if s >= 0.5:
                    sc.append((-(s + (0.2 if c in near else 0)), c))
            found = [c for _, c in sorted(sc)]
    near = set(_people(con, _d(day, -1), _d(day, 1), {}).keys()) if _ok_day(day) else set()
    out, seen = [], set()
    for c in found:
        p = R.person(con, c) or {}
        if c in seen or p.get("merged"):
            continue
        seen.add(c)
        out.append({"id": c, "name": p.get("name") or "\u2014", "mobile": _mobile(con, c), "came": c in near})
        if len(out) >= 8:
            break
    return out


def _find_for(sid, q):
    con = R._db()
    row = next((r for r in _parked(con) if r["src_id"] == sid), None)
    if not row:                                          # only for a picture that is waiting -- never a patient directory
        return jsonify(ok=False, err="gone"), 404
    return jsonify(ok=True, pats=find_people(con, q, row.get("day") or ""))


def api_find_staff():
    u, err = _json_gate()
    if err:
        return err
    return _find_for(str(request.args.get("sid") or "")[:200], request.args.get("q") or "")


def api_find_owner():
    u, err = _doc_gate()
    if err:
        return err
    return _find_for(str(request.args.get("sid") or "")[:200], request.args.get("q") or "")


def api_pats_staff():
    u, err = _json_gate()
    if err:
        return err
    return _pats_for(str(request.args.get("sid") or "")[:200])


def api_pats_owner():
    u, err = _doc_gate()
    if err:
        return err
    return _pats_for(str(request.args.get("sid") or "")[:200])


def _photo(u, sid):
    con = R._db()
    if not re.fullmatch(r"[A-Za-z0-9_\-]{10,200}", sid or ""):
        return Response("No such picture.", status=404, mimetype="text/plain")
    row = next((r for r in _parked(con, nodz=True) if r["src_id"] == sid), None)
    if not row:
        return Response("This picture is no longer waiting.", status=404, mimetype="text/plain")
    data, why = R.drive_media(sid)
    con.execute("INSERT INTO record_open(file_id, who, at, ok) VALUES (?,?,?,?)",
                (0, "%s · parked xf:%s" % (R._who(u), sid[:40]), R._stamp(), 1 if data else 0))
    con.commit()
    if data is None:
        return Response("Drive did not give the picture: %s" % why, status=502, mimetype="text/plain")
    return Response(data, mimetype=R._MIME.get(R._xray_ext(row["orig_name"]), "image/jpeg"),
                    headers={"Cache-Control": "private, max-age=900", "X-Content-Type-Options": "nosniff",
                             "Content-Disposition": "inline"})


def photo_staff(sid):
    u, err = R._check_gate()
    if err:
        return err
    return _photo(u, sid)


def photo_owner(sid):
    u, err = R._gate()
    if err:
        return err
    return _photo(u, sid)


def report_staff(fid):
    u, err = R._check_gate()
    if err:
        return err
    con = R._db()
    if not _lab_ok(con, u):
        return Response("Not for this login.", status=403, mimetype="text/plain")
    f = con.execute("SELECT * FROM record_file WHERE id=? AND kind='blood' AND state='ok' AND drive_id<>''", (fid,)).fetchone()
    if not f or not any(i["cid"] == f["clinic_id"] and i["day"] == f["day"] for i in lab_items(con)):
        return Response("This report is no longer waiting.", status=404, mimetype="text/plain")
    data, why = R.drive_media(f["drive_id"])
    con.execute("INSERT INTO record_open(file_id, who, at, ok) VALUES (?,?,?,?)", (fid, R._who(u), R._stamp(), 1 if data else 0))
    con.commit()
    if data is None:
        return Response("Drive did not give the report: %s" % why, status=502, mimetype="text/plain")
    return Response(data, mimetype=f["mime"] or "application/pdf",
                    headers={"Content-Disposition": "inline", "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"})


def _boot(d):
    return json.dumps(d, ensure_ascii=False).replace("</", "<\\/")


def _staff_page_own(con, u, others, ok=""):
    """Check karein: the photo and lab-report screens; the other open items (blood test with no report, lab ID, no PDF,
    WhatsApp, X-ray with no file) below, exactly as the old list draws them."""
    lab = _lab_ok(con, u)
    items = xray_queue(con, recent=not lab)             # S782: older pictures -- the owner's and Shavez's only
    if lab:
        items += [i for i in lab_items(con) if i["wrong"]] + xbill_items(con)   # S788: only a likely wrong ID asks
        items += pgap_items(con)                         # S791: X-ray of someone not registered -- bill or explain
    items.sort(key=lambda i: (i["day"], i.get("time") or "", i["key"]), reverse=True)
    old = "".join(R._old_item_html(i) for i in others)
    try:
        strip = day_strip(con)                           # S836: Shavez's and the doctors' date strip; reception's 'Kal ki X-ray'
    except Exception:                                    # noqa: BLE001 -- the page stands without it
        strip = []
    boot = {"items": items, "lab": lab, "ok": ok, "others": len(others), "me": R._who(u), "doctor": _doctor(u),
            "strip": strip if lab else [], "kal": None if lab else kal_card(strip),
            "kal_show": R._now().strftime("%H:%M") >= KAL_FROM}
    fill = {"__BOOT__": _boot(boot), "__OTHERS__": old or '<div class="okb">Aur koi sawaal nahi.</div>'}
    html = re.sub(r"__BOOT__|__OTHERS__", lambda m: fill[m.group(0)], STAFF_PAGE)   # R9: one pass
    try:                                                 # S1789: what the red line counted stands here first
        import staff_jobs                                # noqa: PLC0415
        html = html.replace('<div id="msg"></div>', '<div id="msg"></div>' + staff_jobs.cards(staff_jobs.jobs(con, str(R._who(u) or "").strip().lower())), 1)
    except Exception as ex:                              # noqa: BLE001 -- the page as before
        print("S1789 cards: %r" % (ex,), file=sys.stderr)
    return Response(html, mimetype="text/html")


def owner_page():
    u, err = R._gate()
    if err:
        return err
    con = R._db()
    R.ensure(con)
    data = {"filed": filed_items(con), "wait": xray_queue(con), "nox": nox_items(con), "lab": sorted(lab_items(con), key=lambda i: not i["wrong"]),   # S789: the asking ones first
            "nodz": xray_queue(con, nodz_only=True),                                     # S787 (S791: each with its payment-gap flag)
            "xbill": len(xbill_items(con)), "since": _short(FILED_SINCE)}
    try:
        data["strip"] = day_strip(con)                   # S836: the last 7 days by date
    except Exception:                                    # noqa: BLE001 -- the page stands without it
        data["strip"] = []
    tab = request.args.get("tab") or ("wait" if data["wait"] else "lab")
    html = OWNER_PAGE.replace("__BOOT__", _boot(dict(data, tab=tab if tab in ("filed", "wait", "nox", "lab", "nodz") else "wait")))
    return Response(html, mimetype="text/html")


def _attach_own(rec):
    """Called once by records.py at import, before its blueprint is registered: the doors above go on records' blueprint."""
    global R
    R = rec
    bp, CP, P = rec.bp, rec.CP, rec.P
    bp.add_url_rule(CP + "/api/mine", "s757_mine", api_mine)
    bp.add_url_rule(CP + "/api/answer", "s757_answer", api_answer_staff, methods=["POST"])
    bp.add_url_rule(CP + "/api/pats", "s757_pats", api_pats_staff)
    bp.add_url_rule(CP + "/api/find", "s782_find", api_find_staff)              # S782: ID / name / mobile
    bp.add_url_rule(P + "/xray-check/api/find", "s782_owner_find", api_find_owner)
    bp.add_url_rule(CP + "/photo/<sid>", "s757_photo", photo_staff)
    bp.add_url_rule(CP + "/report/<int:fid>", "s757_report", report_staff)
    bp.add_url_rule(P + "/xray-check", "s757_owner", owner_page)
    bp.add_url_rule(P + "/xray-check/api/pats", "s757_owner_pats", api_pats_owner)
    bp.add_url_rule(P + "/xray-check/api/answer", "s757_owner_answer", api_answer_owner, methods=["POST"])
    bp.add_url_rule(P + "/xray-check/photo/<sid>", "s757_owner_photo", photo_owner)
    rec.ANS_EN.update({"direct_lab": "went straight to the lab", "moved": "moved", "charged_elsewhere": "charged elsewhere",
                       "tell_shavez": "sent to Shavez to bill", "slip_made": "slip made",
                       "not_pair": "not this patient (the day's only X-ray without a photo)"})          # S836


# ================================================================ the pages
STAFF_PAGE = r"""<!doctype html><html lang="hi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=5"><meta name="robots" content="noindex,nofollow">
<title>Check karein</title><style>
:root{--g:#0F5E57;--gd:#0A4540;--gl:#E6F4F1;--gt:#F0FAF8;--gb:#7CC4B8;--ink:#17202A;--mut:#4B5563;--mu2:#6B7280;--line:#E5E8EC;
 --l2:#DDE2E7;--bg:#F6F7F9;--or:#9A3412;--orb:#FFF4E5;--nx:#7C2D12;--nxb:#FFEDD5;--bl:#1D4ED8;--blb:#EEF2FF;--blt:#1E3A8A;--ok:#14532D;--okb:#E6F4EA;--dk:#0B0F14}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.4 Inter,"Segoe UI",system-ui,-apple-system,sans-serif}
button{font-family:inherit;cursor:pointer}a{color:var(--g)}
.hd{background:var(--g);color:#fff;padding:12px 16px;display:flex;flex-direction:column;gap:10px}
.hd .r1{display:flex;align-items:center;justify-content:space-between;gap:12px}
.hd .bk{color:#fff;text-decoration:none;border:2px solid rgba(255,255,255,.7);border-radius:8px;padding:6px 10px;font-weight:600;font-size:14px;white-space:nowrap}
.hd .t{display:flex;flex-direction:column;gap:2px;flex:1;min-width:0}.hd .t small{font-size:13px;opacity:.85}.hd .t b{font-size:19px}
.badge{background:#fff;color:var(--g);font-weight:700;font-size:15px;padding:6px 12px;border-radius:999px;white-space:nowrap}
.chips{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.chip{min-height:36px;padding:0 14px;display:inline-flex;align-items:center;border-radius:999px;font-size:14px;border:0;background:rgba(255,255,255,.18);color:#fff}
.chip.on{background:#fff;color:var(--g);font-weight:700}.chips .hint{font-size:13px;opacity:.85}
.done{margin:12px 16px 0;background:var(--okb);color:var(--ok);border-radius:10px;padding:12px 14px;font-size:15px;font-weight:600}
.err{margin:12px 16px 0;background:#FADBD8;color:#7f1d1d;border-radius:10px;padding:12px 14px;font-size:15px;font-weight:600}
.card{margin:12px 16px 0;background:#fff;border-radius:14px;box-shadow:0 1px 3px rgba(16,24,40,.1);overflow:hidden;display:flex;flex-direction:column}
.ch{padding:12px 14px;display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid var(--line);font-size:14px;color:var(--mut)}
.ch b{color:var(--ink)}
.ph{background:var(--dk);height:240px;display:flex;align-items:center;justify-content:center;position:relative}
.ph.big{height:420px}.ph img{max-width:100%;max-height:100%;object-fit:contain;display:block}
.ph .fn{position:absolute;left:10px;bottom:8px;color:#C9D3DD;font-size:12px;max-width:60%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.ph .bb{position:absolute;right:10px;bottom:8px;background:rgba(255,255,255,.16);color:#fff;border:0;border-radius:8px;padding:8px 12px;font-size:13px;min-height:36px}
.ph .ld{color:#C9D3DD;font-size:13px}
.why{font-size:14px;color:var(--or);background:var(--orb);border-radius:8px;padding:8px 10px;margin:12px 14px 0}
.ask{font-size:15px;font-weight:600;padding:10px 14px 4px}
.pl{padding:4px 10px 10px;display:flex;flex-direction:column;gap:8px}
.pr{width:100%;display:flex;justify-content:space-between;align-items:center;gap:10px;min-height:60px;padding:10px 12px;border-radius:10px;background:#fff;border:1px solid var(--l2);text-align:left}
.pr.top{background:var(--gt);border:1px solid var(--gb)}.pr.sel{background:var(--gl);border:2px solid var(--g)}
.pr .nm{font-size:16px;font-weight:600;color:var(--ink);display:block}.pr .sr{font-size:13px;color:var(--mut);display:block;margin-top:2px}
.tag{font-size:12px;font-weight:600;padding:4px 8px;border-radius:999px;white-space:nowrap;background:var(--g);color:#fff}.tag.nx{background:var(--nxb);color:var(--nx)}
.more{margin:0 10px 10px;min-height:42px;background:#fff;border:1px dashed #C7CDD4;border-radius:10px;color:var(--mut);font-size:14px}
.cf{margin:0 10px 12px;border:2px solid var(--g);border-radius:12px;padding:12px;display:flex;flex-direction:column;gap:10px;background:var(--gt)}
.cf .qq{font-size:16px;font-weight:600}.cf .w{font-size:14px;color:var(--nx);background:var(--nxb);border-radius:8px;padding:8px 10px}
.row2{display:flex;gap:10px}.row2>*{flex:1}
.b1{min-height:48px;background:var(--g);color:#fff;border:0;border-radius:10px;font-size:16px;font-weight:700}
.b2{min-height:48px;background:#fff;color:var(--ink);border:1px solid #C7CDD4;border-radius:10px;font-size:16px}
.b3{min-height:44px;background:#fff;color:var(--or);border:1px solid #F3C9A3;border-radius:10px;font-size:15px}
.bb1{min-height:48px;background:var(--bl);color:#fff;border:0;border-radius:10px;font-size:15px;font-weight:700}
.ft{border-top:1px solid var(--line);padding:12px 14px;display:flex;flex-direction:column;gap:10px}
@media (max-width:420px){.row2 .bb1,.row2 .b2,.row2 .b1,.row2 .b3{font-size:14px;padding:0 6px}}
.ft label{font-size:14px;color:var(--mut)}.ft input{flex:1;min-height:44px;border:1px solid #C7CDD4;border-radius:10px;padding:0 12px;font-size:16px;min-width:0}
.ft .go{min-height:44px;padding:0 14px;background:var(--g);color:#fff;border:0;border-radius:10px;font-size:15px;font-weight:600;flex:0 0 auto}
.note{font-size:13px;border-radius:8px;padding:8px 10px;background:var(--blb);color:var(--blt)}.note.w{background:var(--orb);color:var(--or)}
.lc{background:#fff;border-radius:12px;box-shadow:0 1px 3px rgba(16,24,40,.1);padding:12px 14px;display:flex;flex-direction:column;gap:8px;margin:0 16px 10px}
.lc .h{display:flex;justify-content:space-between;align-items:baseline;gap:8px}.lc .h b{font-size:16px}.lc .h span{font-size:13px;color:var(--mut)}
.lc .s{font-size:13px;color:var(--mut)}.see{min-height:40px;background:#fff;color:var(--bl);border:1px solid #BFCCF5;border-radius:10px;font-size:14px;font-weight:600}
.rep{width:100%;height:70vh;border:1px solid var(--l2);border-radius:10px;background:#fff}
.mh{padding:12px 18px 4px;font-size:12px;font-weight:700;color:var(--mu2);text-transform:uppercase;letter-spacing:.05em}
.empty{margin:16px;background:var(--okb);color:var(--ok);border-radius:10px;padding:14px;font-size:16px;font-weight:600}
.foot{margin:14px 16px 24px;font-size:13px;color:var(--mu2);line-height:1.5}
/* S836: the date strip, Kal ki X-ray, the pair */
.sg{display:grid;grid-template-columns:76px 1fr 1fr;gap:8px;padding:9px 14px;border:0;border-top:1px solid var(--line);background:#fff;font-size:13px;text-align:left;align-items:start;width:100%;color:var(--ink)}
.sg.sgh{font-size:11px;font-weight:700;color:var(--mu2);text-transform:uppercase;border-top:0}.sg.on{background:#F7F9FB}
.sd{display:flex;flex-direction:column;gap:5px;padding:6px 14px 10px 24px;background:#F7F9FB;font-size:13px}
.okc{color:#14532D;font-weight:600}.pdc{color:#9A3412;font-weight:600}.isc{color:#B91C1C;font-weight:600}.wtc{color:#6B7280}
.kal{border:2px solid #F0B46A}.kb{display:flex;flex-direction:column;gap:6px;padding:10px 14px 12px;font-size:14px}
.kr{display:flex;justify-content:space-between;gap:10px;padding:7px 0;border-top:1px solid var(--line)}
.cf.pair{margin:12px 10px 4px;border-color:#F0B46A;background:#FFFAF2}
/* the old list's forms (Aur sawaal) */
.oldw{padding:8px 16px 24px}
form.ck{background:#fff;border:2px solid #9fb0bb;border-radius:10px;padding:10px 12px;margin:0 0 10px}
.ckh{font-size:15px}.age{color:#9c2a20;font-weight:700}.ckb{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}
.ckb button{min-height:48px;padding:0 14px;border:2px solid #14456e;background:#fff;color:#14456e;border-radius:9px;font-size:16px;font-weight:600}
.ckb input{min-height:48px;font-size:17px;padding:0 10px;border:2px solid #6b7b86;border-radius:9px;width:150px}
.pks{display:flex;flex-direction:column;gap:6px;margin-top:8px}.pk{font-size:16px;display:flex;gap:8px;align-items:center;min-height:40px}
.pk input{width:22px;height:22px}.sm{font-size:13px;color:#46525b}.okb{background:#dff0d8;border-left:6px solid #2c6e2f;padding:10px 12px;margin:0 0 10px;border-radius:6px}
a.view{display:inline-flex;align-items:center;min-height:44px;padding:0 14px;border-radius:9px;background:#14456e;color:#fff;text-decoration:none;font-weight:600}
/* PC */
.pc{display:flex;gap:16px;padding:16px 24px;height:calc(100vh - 64px);min-height:560px}
.pc .q{width:310px;flex-shrink:0;background:#fff;border-radius:12px;box-shadow:0 1px 3px rgba(16,24,40,.1);overflow:auto}
.pc .q .qh{padding:10px 14px;font-size:13px;color:var(--mut);border-bottom:1px solid var(--line)}
.pc .q .mh{padding:10px 14px 6px;background:var(--bg);border-bottom:1px solid var(--line)}
.qi{width:100%;display:flex;gap:10px;align-items:center;padding:10px 14px;border:0;border-bottom:1px solid #F0F2F4;background:#fff;text-align:left}
.qi.on{background:var(--gl);box-shadow:inset 4px 0 0 var(--g)}
.qi .ic{width:40px;height:40px;border-radius:8px;flex-shrink:0;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:15px;background:var(--dk);color:#C9D3DD}
.qi .ic.b{background:#DBEAFE;color:var(--bl)}.qi .tx{display:flex;flex-direction:column;gap:2px;min-width:0}
.qi .tx b{font-size:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.qi .tx span{font-size:12px;color:var(--mut)}
.pc .mid{flex:1;min-width:0;border-radius:12px;display:flex;flex-direction:column;position:relative;overflow:hidden}
.pc .mid.x{background:var(--dk);align-items:center;justify-content:center}.pc .mid.x img{max-width:100%;max-height:100%;object-fit:contain}
.pc .mid.l{background:#E9ECF0;padding:12px}.pc .mid.l iframe{flex:1;width:100%;border:0;border-radius:6px;background:#fff}
.pc .mid .cap{position:absolute;left:0;right:0;top:0;padding:10px 16px;background:rgba(0,0,0,.6);display:flex;flex-direction:column;gap:4px}.pc .mid .cap b{color:#fff;font-size:16px}.pc .mid .cap span{color:#C9D3DD;font-size:13px}
.pc .mid .rs{position:absolute;left:16px;bottom:14px;right:16px;color:#FDE7D2;background:rgba(154,52,18,.45);border-radius:8px;padding:8px 12px;font-size:14px}
.pc .side{width:400px;flex-shrink:0;background:#fff;border-radius:12px;box-shadow:0 1px 3px rgba(16,24,40,.1);overflow:auto;display:flex;flex-direction:column}
.pc .oldpc{flex:1;overflow:auto;background:#fff;border-radius:12px;padding:16px}
</style></head><body>
<header class="hd"><div class="r1"><a class="bk" href="/portal">&larr; Portal</a><div class="t"><small>Check karein</small><b id="ttl">X-ray photo &mdash; kiski hai?</b></div><span class="badge" id="left"></span></div>
<div class="chips" id="chips"></div></header>
<div id="msg"></div><main id="app"></main>
<template id="oldt"><div class="oldw"><p class="sm">Baaki sawaal &mdash; pehle jaise (blood report, lab ID, WhatsApp, X-ray file nahi aayi). <a href="/finance/checks/add">+ Kagaz jodein</a></p>__OTHERS__</div></template>
<script>
(function(){
var B=__BOOT__, IT=B.items, F=B.lab&&(B.strip||[]).length?'days':'all', DOPEN={}, CUR=null, PICK=-1, BIG=false, MSG=B.ok||'', ERR='', PATS={}, LATER=[], CF=null, OPEN={}, FOUND={}, FQ={};
function $(i){return document.getElementById(i);}
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
function wide(){return window.innerWidth>=1000;}
function isX(i){return i.kind==='xray'||i.kind==='xbill';}
function live(){var a=IT.filter(function(i){return F==='all'||F==='days'||(F==='xray'?isX(i):F==='lab'?i.kind==='lab':(F.indexOf('mon:')===0?isX(i)&&i.dshort.slice(3)===F.slice(4):false));});
 a.sort(function(p,q){var lp=LATER.indexOf(p.key),lq=LATER.indexOf(q.key);if(lp!==lq)return lp-lq;return 0;});return a;}
function nX(){return IT.filter(isX).length;} function nL(){return IT.filter(function(i){return i.kind==='lab';}).length;}
function post(body){return fetch('/finance/checks/api/answer',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}).then(function(r){return r.json();}).catch(function(){return {ok:false,err:'Internet / server nahi mila — dobara dabayein.'};});}
function gone(key,m){IT=IT.filter(function(i){return i.key!==key;});MSG=m||'';ERR='';PICK=-1;CF=null;BIG=false;CUR=null;draw();}
function loadPats(it,cb){if(PATS[it.sid]){cb();return;}fetch('/finance/checks/api/pats?sid='+encodeURIComponent(it.sid),{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.json();}).then(function(d){PATS[it.sid]=d.ok?d.pats:[];cb();}).catch(function(){PATS[it.sid]=[];cb();});}
function chips(){var h='';
 if(B.lab){((B.strip||[]).length?[['days','Din ke hisaab se',-1]]:[]).concat([['all','Sab',IT.length],['xray','X-ray photo',nX()],['lab','Lab report',nL()]]).forEach(function(c){h+='<button class="chip'+(F===c[0]?' on':'')+'" data-f="'+c[0]+'">'+c[1]+(c[2]>=0?' · '+c[2]:'')+'</button>';});}
 else{var ms={};IT.forEach(function(i){ms[i.dshort.slice(3)]=(ms[i.dshort.slice(3)]||0)+1;});var mk=Object.keys(ms);if(mk.length>1)h+='<button class="chip'+(F==='all'?' on':'')+'" data-f="all">Sab '+IT.length+'</button>';mk.forEach(function(m){h+='<button class="chip'+((F==='mon:'+m||mk.length===1&&F==='all')?' on':'')+'" data-f="mon:'+esc(m)+'">'+esc(m)+' '+ms[m]+'</button>';});if(IT.length)h+='<span class="hint">· naya pehle</span>';}
 if(B.others)h+='<button class="chip'+(F==='old'?' on':'')+'" data-f="old">Aur sawaal · '+B.others+'</button>';
 $('chips').innerHTML=h;[].forEach.call($('chips').querySelectorAll('button[data-f]'),function(b){b.onclick=function(){F=b.getAttribute('data-f');CUR=null;PICK=-1;CF=null;draw();};});
 $('left').textContent=(B.lab?IT.length:nX())+' baaki';
 $('ttl').innerHTML=B.lab?'X-ray photo aur lab report &mdash; ek jagah':'X-ray photo &mdash; kiski hai?';}
function msgs(){$('msg').innerHTML=(MSG?'<div class="done">'+esc(MSG)+'</div>':'')+(ERR?'<div class="err">'+esc(ERR)+'</div>':'');}
function oldHtml(){return $('oldt').innerHTML;}
// ---- S836: the date strip (Shavez, doctors), Kal ki X-ray (reception), the pair question
var STW={filed:['file','ok'],filing:['file ho rahi hai','ok'],pending:['baaki','pd'],notdue:['abhi samay hai','wt'],issue:['dikkat','is'],notdone:['X-ray nahi hua','wt'],'in':['aayi','ok'],answered:['jawab diya','wt']};
function cnt(o,b){if(!o.n&&!o.issue)return '<span class="wtc">&mdash;</span>';if(o.n&&o.filed===o.n&&!o.issue)return o.n+' · <span class="okc">sab '+(b?'aayi':'file')+' ✓</span>';
 var p=[];if(o.filed)p.push('<span class="okc">'+o.filed+(b?' aayi':' file')+'</span>');if(o.pending)p.push('<span class="pdc">'+o.pending+' baaki</span>');if(o.issue)p.push('<span class="isc">'+o.issue+' dikkat</span>');if(o.notdue)p.push('<span class="wtc">'+o.notdue+' abhi samay hai</span>');if(o.other)p.push('<span class="wtc">'+o.other+' jawab diya</span>');
 return o.n+' · '+p.join('<br>');}
function sRow(r,what){var w=STW[r.st]||[r.st,'wt'];return '<span><span class="'+w[1]+'c">'+w[0]+'</span> · '+what+' · '+esc(r.name)+' (ID '+esc(r.cid)+')'+(r.sh?' · '+esc(r.sh):'')+'</span>';}
function stripHtml(){var S=B.strip||[];if(!S.length)return '';var h='<div class="card"><div class="ch"><b>Pichhle 7 din</b><span>din dabaiye</span></div><div class="sg sgh"><span>Din</span><span>X-ray</span><span>Blood</span></div>';
 S.forEach(function(s){var o=DOPEN[s.day];h+='<button class="sg'+(o?' on':'')+'" data-day="'+esc(s.day)+'"><span><b>'+esc(s.dshort)+'</b> '+(o?'▴':'▾')+(s.today?'<br>aaj':'')+'</span><span>'+cnt(s.x,0)+'</span><span>'+cnt(s.b,1)+'</span></button>';
  if(o){h+='<div class="sd">';s.x.rows.forEach(function(r){h+=sRow(r,'X-ray');});
   if(s.x.unplaced)h+='<span><span class="isc">dikkat</span> · '+s.x.unplaced+' photo bina marij ke &mdash; neeche ke card</span>';
   s.b.rows.forEach(function(r){h+=sRow(r,'Blood');});
   if(!s.x.rows.length&&!s.b.rows.length&&!s.x.unplaced)h+='<span class="wtc">Is din koi X-ray / blood test nahi.</span>';h+='</div>';}});
 return h+'<div class="foot" style="margin:8px 14px 12px">“Abhi samay hai” = abhi due nahi (subah ki X-ray usi din 3 baje, shaam ki agle din 3 baje). Dikkat wale card neeche hain.</div></div>';}
function kalHtml(){var k=B.kal;if(!k||!B.kal_show)return '';
 var h='<div class="card kal"><div class="ch"><b>Kal ki X-ray &mdash; '+esc(k.dshort)+'</b><span>'+k.n+' X-ray</span></div><div class="kb"><span>'+k.n+' X-ray · <span class="okc">'+k.filed+' ki photo aa gayi ✓</span>'+(k.rows.length?' · <span class="pdc">'+k.rows.length+' baaki</span>':'')+'</span>';
 if(k.rows.length){h+='<span class="wtc">'+(k.late?'Abhi upload kar dijiye:':'Aaj dopahar 3 baje tak upload kar dijiye:')+'</span>';k.rows.forEach(function(r){h+='<span class="kr"><span>'+esc(r.name)+' (ID '+esc(r.cid)+')</span><span class="'+(r.st==='issue'?'isc':'pdc')+'">'+(r.sh?esc(r.sh)+' · ':'')+(r.st==='issue'?'dikkat':'baaki')+'</span></span>';});}
 else h+='<span class="okc">Sab photo aa gayi ✓</span>';
 if(k.older.length){h+='<span class="wtc" style="margin-top:6px">Pichhle 7 din se aur baaki: '+k.older.length+'</span>';k.older.forEach(function(r){h+='<span class="kr"><span>'+esc(r.name)+' (ID '+esc(r.cid)+') · '+esc(r.dshort)+'</span><span class="pdc">baaki</span></span>';});}
 return h+'<span class="wtc" style="font-size:12px">Photo file hote hi line apne aap hat jaati hai.</span></div></div>';}
function pairHtml(it){var p=it.pair;if(!p)return '';
 return '<div class="cf pair"><span class="qq">Kya yeh photo inki hai?</span><span style="font-size:14px">'+esc(p.dshort)+' ko sirf ek X-ray bina photo hai: <b>'+esc(p.name)+'</b> (ID '+esc(p.id)+'). Aur us din sirf yahi photo bina jagah ki hai.</span><div class="row2"><button class="b1" id="pyes">Haan, inki hai</button><button class="b2" id="pno">Nahi</button></div></div>';}
function topHtml(){return (F==='days'?stripHtml():'')+(!B.lab?kalHtml():'');}
function wireTop(){[].forEach.call($('app').querySelectorAll('.sg[data-day]'),function(b){b.onclick=function(){var d=b.getAttribute('data-day');DOPEN[d]=!DOPEN[d];draw();};});}
// ---- one X-ray picture: the picker and the confirm (shared by phone and PC)
function pickerHtml(it){var ps=PATS[it.sid];if(!ps)return '<div class="pl"><span class="sm">Marij la rahe hain…</span></div>';
 var main=ps.filter(function(p){return !p.near;}),near=ps.filter(function(p){return p.near;}),h='<div class="pl">';
 function row(p,k){var tg=p.tag?'<span class="tag">'+esc(p.tag)+'</span>':(p.nox?'<span class="tag nx">X-ray parchi nahi</span>':'');
  return '<button class="pr'+(PICK===k?' sel':(p.top?' top':''))+'" data-k="'+k+'"><span><span class="nm">'+esc(p.name)+'</span><span class="sr">ID '+esc(p.id)+' · '+esc(p.src)+(p.filed?' · photo pehle se':'')+'</span></span>'+tg+'</button>';}
 main.forEach(function(p){h+=row(p,ps.indexOf(p));});
 if(!main.length)h+='<span class="sm">Us din ki koi parchi / Docterz line nahi mili.</span>';
 if(near.length){h+=OPEN[it.key]?near.map(function(p){return row(p,ps.indexOf(p));}).join(''):'<button class="more" data-more="1">Baaki marij ('+near.length+')</button>';}
 return h+'</div>';}
function confirmHtml(){if(!CF)return '';
 return '<div class="cf"><span class="qq">Yeh photo <b>'+esc(CF.name)+'</b> (ID '+esc(CF.id)+') ke record mein daalein?</span>'+(CF.nox?'<span class="w">Is marij ki X-ray parchi nahi bani hai. Photo file ho jayegi, aur Doctor sahab ko dikhega: “X-ray hua, parchi nahi”.</span>':'')+
 '<div class="row2"><button class="b1" id="yes">Haan, daalein'+(wide()?' (Enter)':'')+'</button><button class="b2" id="no">Nahi</button></div></div>';}
function foundHtml(it){var fs=FOUND[it.key];if(!fs)return '';if(!fs.length)return '<span class="sm">Is naam / number ka koi marij nahi mila.</span>';
 return fs.map(function(p,k){return '<button class="pr" data-f="'+k+'"><span><span class="nm">'+esc(p.name)+'</span><span class="sr">ID '+esc(p.id)+(p.mobile?' · '+esc(p.mobile):'')+'</span></span>'+(p.came?'<span class="tag">Us din aaye the</span>':'')+'</button>';}).join('');}
function footHtml(it){return '<div class="ft"><label for="cid">Inmein nahi hai? Clinic ID, naam ya mobile likhiye</label><div class="row2" style="gap:8px"><input id="cid" placeholder="Clinic ID / naam / mobile" autocomplete="off" value="'+esc(FQ[it.key]||'')+'"><button class="go" id="cidgo">Dhoondhein</button></div>'+foundHtml(it)+
 (it.pg?'<span style="font-size:14px;color:#4B5563;background:#F3F4F6;border-radius:8px;padding:8px 10px">Docterz mein entry nahi &mdash; free X-ray? Ek tap se band:</span><div class="row2" style="gap:8px"><button class="b1" data-pg="muft">Free X-ray</button><button class="b2" data-pg="slip">Parchi bana di</button></div></div>':
 '<div class="row2" style="gap:8px"><button class="b3" id="notx">Yeh X-ray nahi hai</button><button class="b3" id="nodz">Free X-ray</button><button class="b2" id="later" style="min-height:44px;font-size:15px">Baad mein</button></div></div>');}
function wireX(it,root){
 [].forEach.call(root.querySelectorAll('.pr'),function(b){b.onclick=function(){var p=PATS[it.sid][+b.getAttribute('data-k')];PICK=+b.getAttribute('data-k');CF={id:p.id,name:p.name,nox:p.nox};MSG='';ERR='';draw();var y=$('yes');if(y)y.scrollIntoView({block:'nearest'});};});
 var m=root.querySelector('[data-more]');if(m)m.onclick=function(){OPEN[it.key]=1;draw();};
 var y=$('yes');if(y)y.onclick=function(){y.disabled=true;post({key:it.key,a:'id_fixed',new_id:CF.id}).then(function(r){if(r.ok)gone(it.key,r.msg);else{ERR=r.err;y.disabled=false;msgs();}});};
 var n=$('no');if(n)n.onclick=function(){PICK=-1;CF=null;draw();};
 var cg=$('cidgo');if(cg)cg.onclick=function(){var v=($('cid').value||'').trim();if(!v){$('cid').focus();return;}
  FQ[it.key]=v;if(!/^\d{1,8}$/.test(v)){fetch('/finance/checks/api/find?sid='+encodeURIComponent(it.sid)+'&q='+encodeURIComponent(v),{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():{ok:false};}).then(function(d){if(d.ok){FOUND[it.key]=d.pats;ERR='';draw();}else{ERR='Dhoondh nahi paaye — page dobara kholiye';msgs();}}).catch(function(){ERR='Internet / server nahi mila — dobara dabaiye';msgs();});return;}
  post({key:it.key,a:'id_fixed',new_id:v,check:1}).then(function(r){if(r.ok){PICK=-1;CF={id:r.id,name:r.name,nox:r.nox};MSG='';ERR='';draw();}else{ERR=r.err;msgs();}});};
 [].forEach.call(root.querySelectorAll('[data-f]'),function(b){b.onclick=function(){var p=FOUND[it.key][+b.getAttribute('data-f')];post({key:it.key,a:'id_fixed',new_id:p.id,check:1}).then(function(r){if(r.ok){PICK=-1;CF={id:r.id,name:r.name,nox:r.nox};MSG='';ERR='';draw();var y=$('yes');if(y)y.scrollIntoView({block:'nearest'});}else{ERR=r.err;msgs();}});};});
 var ci=$('cid');if(ci)ci.onkeydown=function(e){if(e.key==='Enter'){e.preventDefault();cg.click();}};
 var nx=$('notx');if(nx)nx.onclick=function(){post({key:it.key,a:'not_xray'}).then(function(r){if(r.ok)gone(it.key,r.msg);else{ERR=r.err;msgs();}});};
 var nd=$('nodz');if(nd)nd.onclick=function(){nd.disabled=true;post({key:it.key,a:'free_xray'}).then(function(r){if(r.ok)gone(it.key,r.msg);else{ERR=r.err;nd.disabled=false;msgs();}});};
 var lt=$('later');if(lt)lt.onclick=function(){LATER=LATER.filter(function(k){return k!==it.key;});LATER.push(it.key);MSG='';CUR=null;PICK=-1;CF=null;var a=live();CUR=a.length?a[0].key:null;draw();};
 [].forEach.call(root.querySelectorAll('[data-pg]'),function(b){b.onclick=function(){b.disabled=true;post({key:'pg:'+it.sid,a:'explained',why:b.getAttribute('data-pg')}).then(function(r){if(r.ok)gone(it.key,r.msg);else{ERR=r.err;b.disabled=false;msgs();}});};});
 var py=root.querySelector('#pyes');if(py)py.onclick=function(){py.disabled=true;post({key:it.key,a:'id_fixed',new_id:it.pair.id}).then(function(r){if(r.ok)gone(it.key,r.msg);else{ERR=r.err;py.disabled=false;msgs();}});};
 var pn=root.querySelector('#pno');if(pn)pn.onclick=function(){pn.disabled=true;post({key:'ep:'+it.sid,a:'not_pair',new_id:it.pair.id}).then(function(r){if(r.ok){it.pair=null;MSG=r.msg;ERR='';draw();}else{ERR=r.err;pn.disabled=false;msgs();}});};
 var bb=root.querySelector('.bb');if(bb)bb.onclick=function(){BIG=!BIG;draw();};}
// ---- a lab report and an X-ray to bill: the buttons
function labActs(it){if(it.kind==='xbill')return '<div class="row2"><button class="bb1" data-a="slip_made">Parchi bana di</button><a class="b2" style="display:flex;align-items:center;justify-content:center;text-decoration:none" href="/finance/slips/desk">Parchi desk kholiye</a></div>';
 if(it.wrong)return '<span style="font-size:15px;font-weight:600">Kya yeh report ID '+esc(it.sug)+' ki hai?</span><div class="row2"><button class="bb1" data-a="moved">Haan, ID '+esc(it.sug)+' hai</button><button class="b2" data-a="id_ok">Nahi, '+esc(it.cid)+' sahi hai</button></div>';
 return '<span style="font-size:15px;font-weight:600">Blood parchi nahi bani. Ab bana di?</span><div class="row2"><a class="bb1" style="display:flex;align-items:center;justify-content:center;text-decoration:none" href="'+esc(it.desk)+'">Blood parchi bana di</a><button class="b2" data-a="direct_lab">Seedha lab gaye the</button></div>';}
function wireL(it,root){[].forEach.call(root.querySelectorAll('[data-a]'),function(b){b.onclick=function(){b.disabled=true;var a=b.getAttribute('data-a');
 post({key:it.key,a:a,new_id:a==='moved'?it.sug:''}).then(function(r){if(r.ok)gone(it.key,r.msg);else{ERR=r.err;b.disabled=false;msgs();}});};});}
// ---- PHONE
function drawPhone(){var a=live(),h='';
 if(F==='old'){$('app').innerHTML=oldHtml();return;}
 if(!a.length){$('app').innerHTML=topHtml()+'<div class="empty">Sab ho gaya — kuch dekhna baaki nahi.</div>'+(B.others&&F!=='old'?'<div class="foot">Aur sawaal upar “Aur sawaal” mein.</div>':'');return;}
 var xs=a.filter(function(i){return i.kind==='xray';}),rest=a.filter(function(i){return i.kind!=='xray';});
 if(xs.length&&F!=='lab'){if(!CUR||!xs.some(function(i){return i.key===CUR;}))CUR=xs[0].key;var it=xs.filter(function(i){return i.key===CUR;})[0];
  h+='<div class="card xc"><div class="ch"><span>Photo '+(xs.indexOf(it)+1)+' / '+xs.length+' · <b>'+esc(it.dshort)+'</b></span><span>'+esc(it.time)+'</span></div>'+
   '<div class="ph'+(BIG?' big':'')+'"><img src="/finance/checks/photo/'+encodeURIComponent(it.sid)+'" alt="X-ray photo" onerror="this.outerHTML=\'<span class=ld>Photo Drive se nahi aayi — baad mein dekhein</span>\'"><span class="fn">'+esc(it.title)+'</span><button class="bb">'+(BIG?'Chhota':'Bada dekhein')+'</button></div>'+
   '<span class="why">'+esc(it.reason)+'</span>'+pairHtml(it)+'<span class="ask">'+esc(it.dshort)+' ke marij — sahi naam dabaiye</span>'+pickerHtml(it)+confirmHtml()+footHtml(it)+'</div>';
  if(F!=='xray'&&!rest.length)h+='<div class="foot">Har photo ke saath us din ke sab marij: X-ray parchi, Docterz X-ray, aur OPD parchi wale bhi. Jo naam ya ID milta hai, woh sabse upar.</div>';}
 if(rest.length){var last='';h+='<div style="height:8px"></div>';
  rest.forEach(function(it){if(it.month!==last){h+='<div class="mh">'+esc(it.month)+'</div>';last=it.month;}
   h+='<div class="lc" data-key="'+esc(it.key)+'"><div class="h"><b>'+esc(it.name)+'</b><span>'+esc(it.dshort)+'</span></div><span class="s">ID '+esc(it.cid)+' · '+(it.kind==='lab'?'Lab report'+(it.lab&&it.lab.toLowerCase()!==String(it.name).toLowerCase()?' ('+esc(it.lab)+')':''):'X-ray'+(it.study?' · '+esc(it.study):''))+'</span>'+
   '<span class="note'+(it.wrong||it.kind==='xbill'?' w':'')+'">'+esc(it.note)+'</span>'+
   (it.kind==='lab'?'<button class="see" data-see="1">'+(OPEN[it.key]?'Report band karein':'Report dekhein')+'</button>'+(OPEN[it.key]?'<iframe class="rep" src="/finance/checks/report/'+it.fid+'"></iframe><a href="/finance/checks/report/'+it.fid+'" target="_blank" rel="noopener" class="s">Pura kholiye ↗</a>':''):'')+labActs(it)+'</div>';});}
 $('app').innerHTML=topHtml()+h;
 var c=$('app').querySelector('.card.xc');if(c)wireX(xs.filter(function(i){return i.key===CUR;})[0],c);
 [].forEach.call($('app').querySelectorAll('.lc'),function(el){var it=IT.filter(function(i){return i.key===el.getAttribute('data-key');})[0];wireL(it,el);
  var s=el.querySelector('[data-see]');if(s)s.onclick=function(){OPEN[it.key]=!OPEN[it.key];draw();};});
 if(c){var it2=xs.filter(function(i){return i.key===CUR;})[0];if(!PATS[it2.sid])loadPats(it2,draw);var nx=xs[xs.indexOf(it2)+1];if(nx)loadPats(nx,function(){});}}
// ---- PC
function drawPC(){var a=live();
 if(F==='old'){$('app').innerHTML='<div class="pc"><div class="oldpc">'+oldHtml()+'</div></div>';return;}
 if(!a.length){$('app').innerHTML=topHtml()+'<div class="empty">Sab ho gaya — kuch dekhna baaki nahi.</div>';return;}
 if(!CUR||!a.some(function(i){return i.key===CUR;}))CUR=a[0].key;var it=a.filter(function(i){return i.key===CUR;})[0];
 var q='<div class="q"><div class="qh">Naya pehle · mahine ke hisaab se</div>',last='';
 a.forEach(function(i){if(i.month!==last){q+='<div class="mh">'+esc(i.month)+'</div>';last=i.month;}
  var t=i.kind==='xray'?i.title:(i.name+' · '+i.cid),s=i.kind==='xray'?'X-ray · '+(i.pg?'Docterz mein nahi':i.reason.indexOf('ID nahi')>=0?'naam, ID nahi':'ID list mein nahi'):(i.kind==='xbill'?'X-ray · parchi banani hai':'Blood · '+(i.wrong?'ID galat?':'parchi nahi'));
  q+='<button class="qi'+(i.key===CUR?' on':'')+'" data-key="'+esc(i.key)+'"><span class="ic'+(i.kind==='lab'?' b':'')+'">'+(i.kind==='lab'?'B':'X')+'</span><span class="tx"><b>'+esc(t)+'</b><span>'+esc(i.dshort)+' · '+esc(s)+'</span></span></button>';});
 q+='</div>';var mid='',side='';
 if(it.kind==='xray'){mid='<div class="mid x"><img src="/finance/checks/photo/'+encodeURIComponent(it.sid)+'" alt="X-ray photo" onerror="this.outerHTML=\'<span class=ld>Photo Drive se nahi aayi</span>\'"><div class="cap"><b>'+esc(it.title)+'</b><span>X-ray photo · '+esc(it.dshort)+' · '+esc(it.time)+' · <a style="color:#C9D3DD" target="_blank" rel="noopener" href="/finance/checks/photo/'+encodeURIComponent(it.sid)+'">pura dekhein ↗</a></span></div><span class="rs">'+esc(it.reason)+'</span></div>';
  side='<div class="side">'+pairHtml(it)+'<div class="ask" style="padding:14px 16px 8px">'+esc(it.dshort)+' ke marij — sahi naam dabaiye</div>'+pickerHtml(it)+confirmHtml()+footHtml(it)+'</div>';}
 else{mid=it.kind==='lab'?'<div class="mid l"><a style="font-size:13px;margin:0 0 8px" target="_blank" rel="noopener" href="/finance/checks/report/'+it.fid+'">Report pura kholiye ↗</a><iframe src="/finance/checks/report/'+it.fid+'" title="Lab report"></iframe></div>':(it.fid?'<div class="mid x"><span class="ld" style="color:#C9D3DD">X-ray photo file ho chuki hai (Doctor sahab ke record mein)</span></div>':'<div class="mid x"></div>');
  side='<div class="side"><div style="padding:16px;display:flex;flex-direction:column;gap:12px" class="lside"><span style="font-size:16px;font-weight:600">'+esc(it.name)+' · ID '+esc(it.cid)+'</span><span class="s" style="font-size:13px;color:#4B5563">'+(it.kind==='lab'?'Lab report'+(it.lab?' ('+esc(it.lab)+')':''):'X-ray'+(it.study?' · '+esc(it.study):''))+' · '+esc(it.dshort)+'</span><span class="note'+(it.wrong||it.kind==='xbill'?' w':'')+'">'+esc(it.note)+'</span>'+labActs(it)+'<button class="b2" id="later2" style="min-height:42px;font-size:14px">Baad mein</button></div></div>';}
 $('app').innerHTML=topHtml()+'<div class="pc">'+q+mid+side+'</div>';
 [].forEach.call($('app').querySelectorAll('.qi'),function(b){b.onclick=function(){CUR=b.getAttribute('data-key');PICK=-1;CF=null;MSG='';ERR='';draw();};});
 var sd=$('app').querySelector('.side');if(it.kind==='xray'){wireX(it,sd);if(!PATS[it.sid])loadPats(it,draw);var nx=a[a.indexOf(it)+1];if(nx&&nx.kind==='xray')loadPats(nx,function(){});}
 else{wireL(it,sd);var l2=$('later2');if(l2)l2.onclick=function(){LATER=LATER.filter(function(k){return k!==it.key;});LATER.push(it.key);CUR=null;draw();};}
 var pc=$('app').querySelector('.pc');if(pc)pc.style.height=Math.max(520,window.innerHeight-pc.getBoundingClientRect().top-window.scrollY-4)+'px';
 var on=$('app').querySelector('.qi.on');if(on)on.scrollIntoView({block:'nearest'});}
function draw(){chips();msgs();if(wide())drawPC();else drawPhone();wireTop();}
document.addEventListener('keydown',function(e){var ae=document.activeElement;if(e.key==='Enter'&&!e.repeat&&CF&&wide()&&(!ae||ae===document.body||ae.id==='yes')){var y=$('yes');if(y&&!y.disabled){e.preventDefault();y.click();}}});
try{if(sessionStorage.getItem('s757old')){sessionStorage.removeItem('s757old');if(B.others)F='old';}}catch(e){}
document.addEventListener('submit',function(e){if(e.target&&e.target.classList&&e.target.classList.contains('ck')){try{sessionStorage.setItem('s757old','1');}catch(x){}}},true);
var rw=wide();window.addEventListener('resize',function(){if(wide()!==rw){rw=wide();draw();}});
draw();
})();
</script></body></html>"""

OWNER_PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=5"><meta name="robots" content="noindex,nofollow">
<title>X-ray photos</title><style>
:root{--g:#0F5E57;--ink:#17202A;--mut:#4B5563;--mu2:#6B7280;--line:#E5E8EC;--l2:#DDE2E7;--bg:#EEF1F4;--bl:#1D4ED8;--am:#B45309;--dk:#0B0F14;--okb:#E6F4EA;--ok:#14532D}
*{box-sizing:border-box}[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.45 Inter,"Segoe UI",system-ui,-apple-system,sans-serif}
button{font-family:inherit;cursor:pointer}a{color:var(--g)}
.wrap{max-width:1180px;margin:0 auto;padding:16px}
.top{display:flex;justify-content:space-between;align-items:flex-end;gap:12px;flex-wrap:wrap;margin-bottom:14px}
.top small{font-size:13px;color:var(--mut)}.top h1{margin:2px 0 0;font-size:24px}.top .r{font-size:13px;color:var(--mut)}
.bk{display:inline-block;margin-bottom:8px;font-size:14px;font-weight:600;text-decoration:none}
.tiles{display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin-bottom:16px}
@media (max-width:820px){.tiles{grid-template-columns:repeat(2,1fr)}}
.tile{display:flex;flex-direction:column;gap:4px;align-items:flex-start;background:#fff;border-radius:12px;padding:14px;box-shadow:0 1px 3px rgba(16,24,40,.08);border:2px solid transparent;text-align:left}
.tile .l{font-size:13px;color:var(--mut);font-weight:600}.tile .n{font-size:30px;font-weight:700}.tile .s{font-size:12px;color:var(--mu2)}
.list{background:#fff;border-radius:12px;box-shadow:0 1px 3px rgba(16,24,40,.08);overflow:hidden}
.lh{padding:14px 16px;border-bottom:1px solid var(--line);display:flex;flex-direction:column;gap:2px}.lh b{font-size:17px}.lh span{font-size:13px;color:var(--mut)}
.msg{margin:10px 16px;background:var(--okb);color:var(--ok);border-radius:8px;padding:10px 12px;font-weight:600}
.err{margin:10px 16px;background:#FADBD8;color:#7f1d1d;border-radius:8px;padding:10px 12px;font-weight:600}
.mh{padding:10px 16px 6px;font-size:12px;font-weight:700;color:var(--mu2);text-transform:uppercase;letter-spacing:.05em;background:#F6F7F9;border-bottom:1px solid var(--line)}
.it{border-bottom:1px solid #F0F2F4}
.ir{display:flex;align-items:center;gap:12px;padding:10px 16px;flex-wrap:wrap}
.th{width:44px;height:44px;border-radius:8px;background:var(--dk);border:0;display:flex;align-items:center;justify-content:center;color:#C9D3DD;font-weight:700;flex-shrink:0}
.th.b{background:#DBEAFE;color:var(--bl)}
.dy{font-size:13px;color:var(--mut);width:56px;flex-shrink:0}
.tt{flex:1;min-width:220px;display:flex;flex-direction:column;gap:2px}.tt b{font-size:15px}.tt span{font-size:13px;color:var(--mut)}
.acts{display:flex;gap:8px;flex-wrap:wrap}
.b1{min-height:40px;padding:0 14px;border-radius:8px;font-size:14px;background:var(--g);color:#fff;border:0;font-weight:600}
.b2{min-height:40px;padding:0 14px;border-radius:8px;font-size:14px;background:#fff;color:var(--ink);border:1px solid #C7CDD4}
.bbl{background:var(--bl)}
.op{padding:4px 16px 16px 72px;display:flex;gap:16px;flex-wrap:wrap}
@media (max-width:700px){.op{padding:4px 12px 14px}}
.pv{background:var(--dk);border-radius:10px;min-height:260px;flex:1 1 360px;display:flex;align-items:center;justify-content:center;overflow:hidden}
.pv img{max-width:100%;max-height:520px;object-fit:contain}
.rp{flex:1 1 460px;min-height:520px;border:1px solid var(--l2);border-radius:10px;background:#fff}
.pk{flex:1 1 360px;display:flex;flex-direction:column;gap:8px}
.pk .h{font-size:14px;font-weight:600}.pk .f{font-size:12px;color:var(--mu2)}
.pr{display:flex;justify-content:space-between;align-items:center;gap:10px;min-height:52px;padding:8px 12px;border-radius:10px;border:1px solid var(--l2);background:#fff;text-align:left}
.pr.top{background:#F0FAF8;border-color:#7CC4B8}.pr.sel{border:2px solid var(--g);background:#E6F4F1}
.pr b{display:block}.pr span.s{font-size:12px;color:var(--mut)}.tag{font-size:12px;font-weight:600;padding:3px 8px;border-radius:999px;background:var(--g);color:#fff;white-space:nowrap}.tag.nx{background:#FFEDD5;color:#7C2D12}
.cf{border:2px solid var(--g);border-radius:10px;padding:10px;background:#F0FAF8;display:flex;flex-direction:column;gap:8px}
.cf .w{font-size:13px;color:#7C2D12;background:#FFEDD5;border-radius:8px;padding:6px 8px}
.idb{display:flex;gap:8px}.idb input{flex:1;min-height:40px;border:1px solid #C7CDD4;border-radius:8px;padding:0 10px;font-size:15px;min-width:0}
.more{min-height:38px;background:#fff;border:1px dashed #C7CDD4;border-radius:8px;color:var(--mut)}
.empty{padding:20px 16px;color:var(--mut)}
</style></head><body><div class="wrap">
<a class="bk" href="/finance/records">&larr; Patient records</a>
<div class="top"><div><small>Your console &middot; Patients</small><h1>X-ray photos &amp; lab reports</h1></div><span class="r">Newest first &middot; grouped by month &middot; tap a tile</span></div>
<div class="list" id="strip" style="margin-bottom:16px"></div><div class="tiles" id="tiles"></div><div class="list" id="list"></div></div>
<script>
(function(){
var B=__BOOT__, TAB=B.tab, OPEN=null, PICK=-1, CF=null, MSG='', ERR='', PATS={}, MORE={}, FOUND={}, FQ={};
function $(i){return document.getElementById(i);}
function esc(s){return String(s==null?'':s).replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];});}
var T=[['filed','Filed by themselves since '+B.since,'tap to see each photo and where it went','#0F5E57'],['wait','Waiting to be filed','staff see the last 7 days · older ones: you and Shavez','#17202A'],
 ['nox','X-ray taken, no X-ray slip','possibly not charged — check these'+(B.xbill?' · '+B.xbill+' with Shavez':''),'#B45309'],['lab','Lab report — wrong ID?','needs an answer · '+B.lab.filter(function(i){return !i.wrong;}).length+' more filed with no blood slip, for information only','#1D4ED8'],['nodz','Not in Docterz','X-rayed, not registered · free X-ray? one tap closes it','#7C3AED']];
var HEAD={filed:['Filed by themselves','each photo, the patient it went to, and how'],wait:['Waiting to be filed','tap a photo to see it and pick the patient · older than 7 days: only you and Shavez see it'],
 nox:['X-ray taken, no X-ray slip','a photo filed on a patient with no X-ray on a slip or in Docterz (the day before to the day after)'],
 lab:['Lab report filed, no blood slip','each report is already in the patient’s record · no blood slip was made for it — nothing to do · only a report that looks like the wrong ID asks you (and Shavez)'],
 nodz:['Not in Docterz','patients X-rayed but not registered in Docterz · usually a free X-ray: one tap “Free X-ray” closes it, or “Slip made” if it was billed after all · once registered, find them by name or mobile here and file the photo']};
function post(b){return fetch('/finance/records/xray-check/api/answer',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)}).then(function(r){return r.json();}).catch(function(){return{ok:false,err:'The server did not answer — try again.'};});}
function drop(key,m){B[TAB]=B[TAB].filter(function(i){return i.key!==key;});OPEN=null;PICK=-1;CF=null;MSG=m;ERR='';draw();}
function tiles(){
 $('tiles').innerHTML=T.map(function(t){var l=t[1],s=t[2],c=t[3],bg='';
  return '<button class="tile" data-t="'+t[0]+'" style="'+bg+(TAB===t[0]||bg?'border-color:'+c:'')+'"><span class="l">'+esc(l)+'</span><span class="n" style="color:'+c+'">'+(t[0]==='lab'?B.lab.filter(function(i){return i.wrong;}).length:B[t[0]].length)+'</span><span class="s">'+esc(s)+'</span></button>';}).join('');
 [].forEach.call($('tiles').querySelectorAll('.tile'),function(b){b.onclick=function(){TAB=b.getAttribute('data-t');OPEN=null;PICK=-1;CF=null;MSG='';ERR='';draw();};});}
function title(i){if(TAB==='wait'||TAB==='nodz')return i.title;if(TAB==='lab')return i.name+' · '+i.cid+(i.lab&&i.lab.toLowerCase()!==String(i.name).toLowerCase()?' (lab: '+i.lab+')':'');return i.name+' · '+i.cid;}
function detail(i){if(TAB==='wait'||TAB==='nodz')return i.reason_en;if(TAB==='lab')return i.note_en;if(TAB==='nox')return (i.study?i.study+' · ':'')+i.detail;return i.detail;}
function photo(i){return (TAB==='wait'||TAB==='nodz')?'/finance/records/xray-check/photo/'+encodeURIComponent(i.sid):'/finance/records/file/'+i.fid;}
function picker(i){var ps=PATS[i.sid];if(!ps)return '<div class="pk"><span class="f">Loading that day’s patients…</span></div>';
 var h='<div class="pk"><span class="h">Patients of '+esc(i.dshort)+' — pick the right one</span>',main=ps.filter(function(p){return !p.near;}),near=ps.filter(function(p){return p.near;});
 function row(p){var k=ps.indexOf(p),tg=p.tag_en?'<span class="tag">'+esc(p.tag_en)+'</span>':(p.nox?'<span class="tag nx">no X-ray slip</span>':'');
  return '<button class="pr'+(PICK===k?' sel':(p.top?' top':''))+'" data-k="'+k+'"><span><b>'+esc(p.name)+'</b><span class="s">ID '+esc(p.id)+' · '+esc(p.src_en)+(p.filed?' · already has a photo':'')+'</span></span>'+tg+'</button>';}
 main.forEach(function(p){h+=row(p);});if(!main.length)h+='<span class="f">No slip or Docterz line that day.</span>';
 if(near.length)h+=MORE[i.key]?near.map(row).join(''):'<button class="more" data-more="1">All other patients ('+near.length+')</button>';
 if(CF)h+='<div class="cf"><b>File this photo on '+esc(CF.name)+' ('+esc(CF.id)+')?</b>'+(CF.nox?'<span class="w">No X-ray slip for this patient — it will show under “X-ray taken, no X-ray slip”.</span>':'')+'<div class="acts"><button class="b1" id="yes">Yes, file it</button><button class="b2" id="no">No</button></div></div>';
 h+='<div class="idb"><input id="nid" placeholder="Not here? Clinic ID, name or mobile" value="'+esc(FQ[i.key]||'')+'"><button class="b2" id="nidgo">Find</button></div>'+(FOUND[i.key]?(FOUND[i.key].length?FOUND[i.key].map(function(p,k){return '<button class="pr" data-f="'+k+'"><span><b>'+esc(p.name)+'</b><span class="s">ID '+esc(p.id)+(p.mobile?' · '+esc(p.mobile):'')+'</span></span>'+(p.came?'<span class="tag">came that day</span>':'')+'</button>';}).join(''):'<span class="f">No patient found for that name or number.</span>'):'')+'<div class="acts"><button class="b2" id="notx">Not an X-ray</button>'+(TAB==='wait'?'<button class="b2" id="nodz">Free X-ray (not registered)</button>':'')+'</div>';
 h+='<span class="f">The same picker the staff use — a tap here files it (on the next filing run).</span></div>';return h;}
function opened(i){var h='<div class="op">';
 if(TAB==='lab'){h+='<iframe class="rp" src="/finance/records/file/'+i.fid+'" title="Lab report"></iframe><div class="pk"><b>'+(i.wrong?'Is this report for '+esc(i.sug)+' ('+esc(i.sug_name)+')?':'Filed in the patient’s record. No blood slip was made for this test — nothing to do.')+'</b><div class="acts">'+
  (i.wrong?'<button class="b1 bbl" data-a="moved">Yes, it is '+esc(i.sug)+'</button><button class="b2" data-a="id_ok">No, '+esc(i.cid)+' is right</button>':'')+
  '</div>'+(i.wrong?'<span class="f">The same buttons Shavez has — whoever answers first closes it for both.</span>':'')+'</div>';}
 else{h+=(i.lab?'<iframe class="rp" src="/finance/records/file/'+i.fid+'" title="Lab report"></iframe>':'<div class="pv"><a href="'+photo(i)+'" target="_blank" rel="noopener"><img src="'+photo(i)+'" alt="X-ray photo"></a></div>');
  if(TAB==='wait'||TAB==='nodz')h+=pairBox(i)+picker(i);
  if(TAB==='nodz'&&i.pg)h+='<div class="pk"><span class="h">Not in Docterz — free X-ray? One tap closes it:</span><div class="acts"><button class="b1" data-pg="muft">Free X-ray</button><button class="b2" data-pg="slip">Slip made</button></div><span class="f">The same buttons Shavez has — whoever answers first closes it for both.</span></div>';
  if(TAB==='filed')h+='<div class="pk"><span class="h">Wrong patient? Type the right clinic ID</span><div class="idb"><input id="mid" inputmode="numeric" placeholder="Clinic ID"><button class="b2" id="midgo">Check</button></div>'+(CF?'<div class="cf"><b>Move this '+(i.lab?'report':'photo')+' to '+esc(CF.name)+' ('+esc(CF.id)+')?</b><div class="acts"><button class="b1" id="mvyes">Yes, move it</button><button class="b2" id="no">No</button></div></div>':'')+'<span class="f">From: '+esc(i.orig)+'. The record moves; the Drive copy keeps its first name.</span></div>';}
 return h+'</div>';}
function list(){var a=B[TAB],h='<div class="lh"><b>'+esc(HEAD[TAB][0])+'</b><span>'+esc(HEAD[TAB][1])+'</span></div>'+(MSG?'<div class="msg">'+esc(MSG)+'</div>':'')+(ERR?'<div class="err">'+esc(ERR)+'</div>':''),last='';
 if(!a.length)h+='<div class="empty">Nothing here.</div>';
 a.forEach(function(i){if(i.month!==last){h+='<div class="mh">'+esc(i.month)+'</div>';last=i.month;}var on=OPEN===i.key,acts='';
  if(TAB==='wait'||TAB==='nodz')acts='<button class="'+(on?'b2':'b1')+'" data-o="1">'+(on?'Close':'See &amp; file')+'</button>';
  if(TAB==='filed')acts='<button class="b2" data-o="1">'+(on?'Close':(i.lab?'See report':'See photo'))+'</button><button class="b2" data-o="1">Wrong patient? Move</button>';
  if(TAB==='lab')acts='<button class="'+(on||!i.wrong?'b2':'b1 bbl')+'" data-o="1">'+(on?'Close':(i.wrong?'See report &amp; answer':'See report'))+'</button>';
  if(TAB==='nox')acts='<button class="b2" data-o="1">'+(on?'Close':'See photo')+'</button><button class="b2" data-a="charged_elsewhere">Charged elsewhere</button><button class="b1" data-a="tell_shavez">Missed — tell Shavez</button>';
  h+='<div class="it" data-key="'+esc(i.key)+'"><div class="ir"><button class="th'+(TAB==='lab'?' b':'')+'" data-o="1" aria-label="See">'+(TAB==='lab'?'B':'X')+'</button><span class="dy">'+esc(i.dshort)+'</span><span class="tt"><b>'+esc(title(i))+'</b><span>'+esc(detail(i))+(i.pair?' · asks: is it '+esc(i.pair.name)+'?':'')+'</span></span><span class="acts">'+acts+'</span></div>'+(on?opened(i):'')+'</div>';});
 $('list').innerHTML=h;
 [].forEach.call($('list').querySelectorAll('.it'),function(el){var key=el.getAttribute('data-key'),i=B[TAB].filter(function(x){return x.key===key;})[0];
  [].forEach.call(el.querySelectorAll('[data-o]'),function(b){b.onclick=function(){OPEN=OPEN===key?null:key;PICK=-1;CF=null;MSG='';ERR='';draw();if(OPEN&&(TAB==='wait'||TAB==='nodz')&&!PATS[i.sid])fetch('/finance/records/xray-check/api/pats?sid='+encodeURIComponent(i.sid),{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.json();}).then(function(d){PATS[i.sid]=d.ok?d.pats:[];draw();});};});
  [].forEach.call(el.querySelectorAll('[data-a]'),function(b){b.onclick=function(){b.disabled=true;var a=b.getAttribute('data-a');post({key:key,a:a,new_id:a==='moved'?i.sug:''}).then(function(r){if(r.ok)drop(key,r.msg);else{ERR=r.err;b.disabled=false;draw();}});};});
  [].forEach.call(el.querySelectorAll('.pr'),function(b){b.onclick=function(){var p=PATS[i.sid][+b.getAttribute('data-k')];PICK=+b.getAttribute('data-k');CF={id:p.id,name:p.name,nox:p.nox};draw();};});
  var m=el.querySelector('[data-more]');if(m)m.onclick=function(){MORE[key]=1;draw();};
  var y=el.querySelector('#yes');if(y)y.onclick=function(){y.disabled=true;post({key:key,a:'id_fixed',new_id:CF.id}).then(function(r){if(r.ok)drop(key,r.msg);else{ERR=r.err;draw();}});};
  var n=el.querySelector('#no');if(n)n.onclick=function(){PICK=-1;CF=null;draw();};
  [].forEach.call(el.querySelectorAll('[data-f]'),function(b){b.onclick=function(){var p=FOUND[key][+b.getAttribute('data-f')];post({key:key,a:'id_fixed',new_id:p.id,check:1}).then(function(r){if(r.ok){PICK=-1;CF={id:r.id,name:r.name,nox:r.nox};ERR='';}else ERR=r.err;draw();});};});
  var ni=el.querySelector('#nid');if(ni)ni.onkeydown=function(e){if(e.key==='Enter'){e.preventDefault();el.querySelector('#nidgo').click();}};
  var ng=el.querySelector('#nidgo');if(ng)ng.onclick=function(){var v=(el.querySelector('#nid').value||'').trim();if(!v)return;FQ[key]=v;if(!/^\d{1,8}$/.test(v)){fetch('/finance/records/xray-check/api/find?sid='+encodeURIComponent(i.sid)+'&q='+encodeURIComponent(v),{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():{ok:false};}).then(function(d){if(d.ok){FOUND[key]=d.pats;ERR='';}else ERR='The search did not answer — reload the page and try again.';draw();}).catch(function(){ERR='The server did not answer — try again.';draw();});return;}post({key:key,a:'id_fixed',new_id:v,check:1}).then(function(r){if(r.ok){PICK=-1;CF={id:r.id,name:r.name,nox:r.nox};ERR='';}else ERR=r.err;draw();});};
  var nx=el.querySelector('#notx');if(nx)nx.onclick=function(){post({key:key,a:'not_xray'}).then(function(r){if(r.ok)drop(key,r.msg);else{ERR=r.err;draw();}});};
  var nd=el.querySelector('#nodz');if(nd)nd.onclick=function(){nd.disabled=true;post({key:key,a:'free_xray'}).then(function(r){if(r.ok){drop(key,r.msg);}else{ERR=r.err;nd.disabled=false;draw();}});};
  var mg=el.querySelector('#midgo');if(mg)mg.onclick=function(){var v=(el.querySelector('#mid').value||'').trim();if(!v)return;post({key:key,a:'moved',new_id:v,check:1}).then(function(r){if(r.ok){CF={id:r.id,name:r.name};ERR='';}else ERR=r.err;draw();});};
  [].forEach.call(el.querySelectorAll('[data-pg]'),function(b){b.onclick=function(){b.disabled=true;post({key:'pg:'+i.sid,a:'explained',why:b.getAttribute('data-pg')}).then(function(r){if(r.ok){i.pg=false;i.reason_en=i.reason_en.split(' · free X-ray?')[0]+' · '+r.msg;OPEN=null;MSG=r.msg;ERR='';draw();}else{ERR=r.err;b.disabled=false;draw();}});};});
  var py=el.querySelector('#pyes');if(py)py.onclick=function(){py.disabled=true;post({key:key,a:'id_fixed',new_id:i.pair.id}).then(function(r){if(r.ok)drop(key,r.msg);else{ERR=r.err;py.disabled=false;draw();}});};
  var pn=el.querySelector('#pno');if(pn)pn.onclick=function(){pn.disabled=true;post({key:'ep:'+i.sid,a:'not_pair',new_id:i.pair.id}).then(function(r){if(r.ok){i.pair=null;MSG=r.msg;ERR='';draw();}else{ERR=r.err;pn.disabled=false;draw();}});};
  var mv=el.querySelector('#mvyes');if(mv)mv.onclick=function(){mv.disabled=true;post({key:key,a:'moved',new_id:CF.id}).then(function(r){if(r.ok)drop(key,r.msg);else{ERR=r.err;draw();}});};});}
// ---- S836: the last 7 days by date, and the pair question
var DOPEN={},STE={filed:['filed','#14532D'],filing:['being filed','#14532D'],pending:['pending','#9A3412'],notdue:['not due yet','#6B7280'],issue:['issue','#B91C1C'],notdone:['X-ray not done','#6B7280'],'in':['report in','#14532D'],answered:['answered','#6B7280']};
function cntO(o,b){if(!o.n&&!o.issue)return '<span style="color:#6B7280">—</span>';var p=[];if(o.filed)p.push('<span style="color:#14532D;font-weight:600">'+o.filed+(b?' in':' filed')+'</span>');if(o.pending)p.push('<span style="color:#9A3412;font-weight:600">'+o.pending+' pending</span>');if(o.issue)p.push('<span style="color:#B91C1C;font-weight:600">'+o.issue+' issue</span>');if(o.notdue)p.push('<span style="color:#6B7280">'+o.notdue+' not due yet</span>');if(o.other)p.push('<span style="color:#6B7280">'+o.other+' answered</span>');return o.n+' · '+p.join(' · ');}
function sRowO(r,what){var w=STE[r.st]||[r.st,'#6B7280'];return '<span><b style="color:'+w[1]+'">'+w[0]+'</b> · '+what+' · '+esc(r.name)+' ('+esc(r.cid)+')'+(r.sh_en?' · '+esc(r.sh_en):'')+'</span>';}
function stripO(){var S=B.strip||[];if(!S.length){$('strip').hidden=true;return;}
 var h='<div class="lh"><b>Last 7 days</b><span>X-rays (slip or Docterz) and blood tests by date · tap a date for its patients · “not due yet”: a morning X-ray is due at 3 pm, an evening one at 3 pm the next day</span></div>';
 S.forEach(function(s){var o=DOPEN[s.day];h+='<div class="it"><button class="ir" data-day="'+esc(s.day)+'" style="width:100%;background:'+(o?'#F6F7F9':'#fff')+';border:0;text-align:left"><span class="dy"><b>'+esc(s.dshort)+'</b>'+(s.today?'<br>today':'')+'</span><span class="tt"><span>X-ray: '+cntO(s.x,0)+'</span><span>Blood: '+cntO(s.b,1)+'</span></span></button>';
  if(o){h+='<div class="op" style="flex-direction:column;gap:4px;font-size:13px">';s.x.rows.forEach(function(r){h+=sRowO(r,'X-ray');});
   if(s.x.unplaced)h+='<span><b style="color:#B91C1C">issue</b> · '+s.x.unplaced+' photo(s) of this day without a patient — see “Waiting to be filed”</span>';
   s.b.rows.forEach(function(r){h+=sRowO(r,'Blood');});
   if(!s.x.rows.length&&!s.b.rows.length&&!s.x.unplaced)h+='<span style="color:#6B7280">No X-ray or blood test this day.</span>';h+='</div>';}
  h+='</div>';});
 $('strip').innerHTML=h;[].forEach.call($('strip').querySelectorAll('[data-day]'),function(b){b.onclick=function(){var d=b.getAttribute('data-day');DOPEN[d]=!DOPEN[d];stripO();};});}
function pairBox(i){var p=i.pair;if(!p)return '';return '<div class="pk"><div class="cf"><b>Is this photo '+esc(p.name)+' ('+esc(p.id)+')?</b><span class="f">'+esc(p.dshort)+' has only one X-ray without a photo, and this is the only photo of that day without a patient.</span><div class="acts"><button class="b1" id="pyes">Yes, it is</button><button class="b2" id="pno">No</button></div></div></div>';}
function draw(){stripO();tiles();list();}
draw();
})();
</script></body></html>"""


# ================================================================ S1022 (S577, 30-Nov-2026; D1182 K5 -- the owner's OK 20:46 IST on
# mock-up XiEJTvN8ArKnrRkC94p5FH, "open newest first" 20:42): THE BOLD CHECK KAREIN BAR. Every staff page of this server gets one
# small script tag before </body>; the script asks GET /finance/checks/api/bar and, when this login has Check karein work open,
# puts a red bar at the top of the page ("Check karein: N kaam baaki", the kinds below it, "Kholo ›") that opens Check karein --
# which already shows the NEWEST item first. The bar re-asks every 90 s and whenever the page comes back into view: done items
# drop off, and at nothing left the bar is gone. Additional to the present flow (his word 19:58): nothing above is changed.
# Never on: the owner's logins (desk_money.owner_logins -- his console carries his line), Check karein itself, his X-ray check
# page, a login with no Check karein door (api/mine answers 403), a page inside a frame, paper (hidden when printed).
# Switch: records' setting checks.bar = off (table record_setting). Not sticky: it never covers a page's own header. On the
# Parchi desk it stands above the desk's own Check karein strip, as on his mock-up. Only its button is a link (a stray tap on
# the bar loses nothing); it is drawn at once from the last answer this tab kept, so a page does not jump when it loads,
# and asked again at once. The count
# is Check karein's whole list: the screens' items (api/mine) and reception's older items below them (records.check_items). Pages sent as files (send_file) carry no bar.
# A fault anywhere here serves the page exactly as before (the hook returns the response untouched; attach's own doors first).
S1022_TAG = '<script src="/finance/checks/bar.js" defer></script>'

S1022_JS = r"""(function(){
if(window.__ckbar)return;window.__ckbar=1;
try{if(window.top!==window.self)return;}catch(e){return;}
var API="/finance/checks/api/bar",K="ckbar1";
function el(t,s,x){var e=document.createElement(t);if(s)e.style.cssText=s;if(x!=null)e.textContent=x;return e;}
function keep(d){try{window.sessionStorage.setItem(K,JSON.stringify({t:Date.now(),d:d}));}catch(e){}}
function kept(){try{var v=JSON.parse(window.sessionStorage.getItem(K)||"null");return v&&v.d?v:null;}catch(e){return null;}}
/* S1455: what the doctor (or the call list) handed to this login stands above it, in a bar of its own, until he has written back */
function given(d){var b=document.getElementById("drbar"),x=d&&d.dr;if(!x||!x.n){if(b&&b.parentNode)b.parentNode.removeChild(b);return;}
if(!b){b=document.createElement("div");b.id="drbar";b.setAttribute("role","status");b.style.cssText="display:flex;align-items:center;gap:12px;background:#8f1a12;color:#fff;padding:12px 16px;min-height:60px;box-sizing:border-box;position:relative;z-index:50;margin:0 0 10px;border-radius:10px;font:16px/1.3 'Segoe UI',system-ui,sans-serif";}
document.body.insertBefore(b,document.body.firstChild);while(b.firstChild)b.removeChild(b.firstChild);
var t=el("span","flex:1;display:flex;flex-direction:column;gap:2px;min-width:0;overflow-wrap:anywhere");t.appendChild(el("b","font-size:20px;line-height:1.2",x.big));t.appendChild(el("span","font-size:14px",x.small));b.appendChild(t);
var a=el("a","background:#fff;color:#8f1a12;font-weight:700;font-size:16px;border-radius:10px;padding:12px 16px;white-space:nowrap;text-decoration:none;min-height:44px;box-sizing:border-box;display:inline-flex;align-items:center",x.btn);a.href=x.go;b.appendChild(a);}
function draw(d){bar(d);given(d);}
function bar(d){var b=document.getElementById("ckbar");
if(!d||!d.ok||!d.bar||!d.open){if(b&&b.parentNode)b.parentNode.removeChild(b);return;}
if(!b){b=document.createElement("div");b.id="ckbar";b.setAttribute("role","status");
b.style.cssText="display:flex;align-items:center;gap:12px;background:#b42318;color:#fff;padding:12px 16px;min-height:60px;box-sizing:border-box;position:relative;z-index:50;margin:0 0 10px;border-radius:10px;font:16px/1.3 'Segoe UI',system-ui,sans-serif";
document.body.insertBefore(b,document.body.firstChild);
if(!document.getElementById("ckbar-css")){var c=document.createElement("style");c.id="ckbar-css";c.textContent="@media print{#ckbar,#drbar{display:none!important}}";(document.head||document.body).appendChild(c);}}
while(b.firstChild)b.removeChild(b.firstChild);
var t=el("span","flex:1;display:flex;flex-direction:column;gap:2px;min-width:0");
t.appendChild(el("b","font-size:20px;line-height:1.2",d.big||""));
if(d.small)t.appendChild(el("span","font-size:14px",d.small));
b.appendChild(t);
var a=el("a","background:#fff;color:#9b1c1c;font-weight:700;font-size:16px;border-radius:10px;padding:12px 16px;white-space:nowrap;text-decoration:none;min-height:44px;box-sizing:border-box;display:inline-flex;align-items:center",d.btn||"Kholo ›");
a.href=d.go||"/finance/checks";b.appendChild(a);}
function load(){if(!window.fetch)return;fetch(API,{credentials:"same-origin",cache:"no-store"}).then(function(r){return r.ok?r.json():null;}).then(function(d){if(d)keep(d);draw(d);}).catch(function(){});}
var k=kept();if(k)draw(k.d);
load();
setInterval(function(){if(!document.hidden)load();},90000);
document.addEventListener("visibilitychange",function(){if(!document.hidden)load();});
window.addEventListener("pageshow",function(e){if(e&&e.persisted)load();});
})();
"""


def _s1022_view_own(d, who, owners, en, off=False, others=0):
    """The bar's words from api/mine's answer d: {ok, open, bar, big, small, btn, go}. Pure -- the walk tests it alone."""
    d = d if isinstance(d, dict) else {}
    try:
        n = int(d.get("open") or 0)
    except (TypeError, ValueError):
        n = 0
    small = str(d.get("text") or "")
    if small.startswith("Check karein: "):
        small = small[len("Check karein: "):]
    if small.endswith(" baaki"):
        small = small[:-len(" baaki")]
    try:
        o = max(0, int(others or 0))
    except (TypeError, ValueError):
        o = 0
    if o:                                                # reception's own older items, below the screens on Check karein
        n += o
        small = (small + SEP if small else "") + (("%d other question%s" % (o, "" if o == 1 else "s")) if en else "Aur sawaal %d" % o)
    ok = bool(d.get("ok"))
    bar = ok and n > 0 and not off and (str(who or "").strip().lower() not in set(owners or ()))
    return {"ok": ok, "open": n, "bar": bool(bar),
            "big": ("Check karein: %d open" % n) if en else ("Check karein: %d kaam baaki" % n),
            "small": small, "btn": "Open ›" if en else "Kholo ›", "go": R.CP if R is not None else "/finance/checks"}


CALL_RULES_STORE = os.environ.get("CALL_RULES_STORE") or "/root/portal/call_rules.db"        # S1455: the call list's own store, read only


def s1455_given(who):
    """The patients of the call list who stand with this login (portal/call_rules.py), for the red bar: {n, big, small, btn, go}, or None. The list says so itself, at
    most some minutes old; older than half a day it is not shown."""
    import datetime as _dt1455
    import sqlite3 as _sq1455
    who = str(who or "").strip().lower()
    if not who or not os.path.exists(CALL_RULES_STORE):
        return None
    c = _sq1455.connect("file:%s?mode=ro" % CALL_RULES_STORE, uri=True, timeout=2)
    try:
        row = c.execute("SELECT v, at FROM summary WHERE k=1").fetchone()
        left = {r[0] for r in c.execute("SELECT id FROM given WHERE to_whom=? AND reply_at=''", (who,))}      # answered a moment ago: gone at once
    finally:
        c.close()
    if not row or (_dt1455.datetime.now() - _dt1455.datetime.strptime(row[1], "%Y-%m-%d %H:%M")).total_seconds() > 43200:
        return None
    mine = [g for g in json.loads(row[0]).get("given") or [] if g[2] == who and g[0] in left]
    if not mine:
        return None
    call = [g for g in mine if (g[5] if len(g) > 5 else "new") not in ("ask", "reading")]               # S1457: folded, in simple English: one tap opens the section of his call page
    ask = [g for g in mine if len(g) > 5 and g[5] == "ask"]
    big = ("Call %d patient%s. Listen to the recording before calling." % (len(call), "" if len(call) == 1 else "s")) if call else (
        "%d call%s not clear. Tap Settled or Doctor to decide." % (len(ask), "" if len(ask) == 1 else "s") if ask else "The last call is being read. Nothing to do now.")
    say = lambda g: "%s - %s" % ("Call not clear" if g in ask else g[3], g[1])                    # noqa: E731
    return {"n": len(mine), "big": big, "small": " \u00b7 ".join(say(g) for g in mine[:6]) + (" +%d" % (len(mine) - 6) if len(mine) > 6 else ""), "names": [say(g) for g in mine[:6]], "btn": "Open \u203a",
            "go": "/portal/console/staff#" + ("g%d" % mine[0][0] if len(mine) == 1 else "given")}


def _s1022_api_bar():
    r = _s1455_bar_before()
    try:                                                 # S1455: the same answer with 'dr' added; a fault here leaves it as it was
        u, err = _json_gate()
        dr = None if err else s1455_given(R._who(u))
        if dr:
            d = r.get_json(silent=True) or {}
            return jsonify(**dict(d, dr=dr))
    except Exception as ex:                              # noqa: BLE001
        print("S1455 red bar: %s" % type(ex).__name__, file=sys.stderr)
    return r


def _s1455_bar_before():
    try:
        u, err = _json_gate()                            # no Check karein door for this login: no bar, no counting
        if err:
            return jsonify(ok=False, open=0, bar=False)
        con = R._db()
        try:                                             # records' own settings (table record_setting)
            off = str(R.setting(con, "checks.bar") or "").strip().lower() in ("off", "0", "no")
        except Exception:                                # noqa: BLE001
            off = False
        try:
            import desk_money                            # noqa: PLC0415
            owners = desk_money.owner_logins(con)
        except Exception:                                # noqa: BLE001
            owners = []
        if off or str(R._who(u) or "").strip().lower() in set(owners or ()):
            return jsonify(ok=True, open=0, bar=False)   # the owner and the switch cost nothing: api/mine is not run
        r = api_mine()
        if isinstance(r, tuple):
            return jsonify(ok=False, open=0, bar=False)
        d = r.get_json(silent=True) or {}
        try:                                             # the rest of Check karein's own list (blood test with no report,
            others = len([i for i in R._floor_items(con, u, R.check_items(con)) if i.get("kind") != "xray_file"])
        except Exception:                                # noqa: BLE001  no PDF, WhatsApp ...): as its page counts them
            others = 0
        v = _s1022_view(d, R._who(u), owners, _doctor(u), off, others)
        try:                                             # S1789: the pharmacy's own jobs for this login, by name, in the same line
            import staff_jobs                            # noqa: PLC0415
            v = staff_jobs.bar(v, staff_jobs.jobs(con, str(R._who(u) or "").strip().lower()), _doctor(u))
        except Exception as ex:                          # noqa: BLE001 -- the line as before
            print("S1789 red bar: %r" % (ex,), file=sys.stderr)
        return jsonify(**v)
    except Exception:                                    # noqa: BLE001 -- the bar is never worth a broken page
        return jsonify(ok=False, open=0, bar=False)


def _s1022_bar_js():
    return Response(S1022_JS, mimetype="application/javascript", headers={"Cache-Control": "no-cache"})


def _s1022_inject(resp):
    """after every response of the app: one script tag before the last </body> of a staff HTML page. Never raises."""
    try:
        if request.method != "GET" or resp.status_code != 200 or resp.direct_passthrough or resp.is_streamed:
            return resp
        if (resp.mimetype or "") != "text/html" or resp.headers.get("Content-Encoding"):
            return resp
        p = request.path or ""
        cp = R.CP if R is not None else "/finance/checks"
        if not p.startswith("/finance/") or p == cp or p.startswith(cp + "/") or "/xray-check" in p:
            return resp
        body = resp.get_data()
        if len(body) > 4000000 or b"/finance/checks/bar.js" in body:
            return resp
        i = body.rfind(b"</body>")
        if i < 0:
            return resp
        resp.set_data(body[:i] + S1022_TAG.encode("ascii") + body[i:])
    except Exception:                                    # noqa: BLE001
        pass
    return resp


# ================================================================ S1023 (S577, 30-Nov-2026; D1182 K4): a lab report with no blood slip is
# looked for over the same window as the rest of the blood rules -- a slip up to 14 days before the report (was 7). LAB_WEEK, set at the top.


# ================================================================ S1026 (S582, 01-Dec-2026; D1187 -- K5's other half, his words 30-Nov 19:58
# "Check karein should boldly come up, opening directly where it is to be attended, additional to the current flow"): OPEN AT THE ITEM.
# A link with ?go=first (or ?go=kal) to Check karein or to Report baaki opens the page as before and then brings the first item to attend
# into view with a red outline for a few seconds: Check karein -- the selected item (PC list / the phone's X-ray card), else the first
# other card, else the first of "Aur sawaal"; Report baaki -- the first late X-ray row, else the first row; go=kal -- reception's
# "Kal ki X-ray" card first. No patient ID, name or number is ever in the link (the pushes carry it): the page finds the item itself.
# The red bar's button and the pushes now carry ?go=first / ?go=kal. A page with no such item opens exactly as before. A fault anywhere
# here serves the page exactly as before (the hook returns the response untouched).
S1026_GO_PATHS = ("/finance/checks", "/finance/slips/pending")
S1026_GO_WORDS = ("first", "kal")
S1026_TAG = '<script src="/finance/checks/go.js" defer></script>'

S1026_JS = r"""(function(){
if(window.__ckgo)return;window.__ckgo=1;
var q=window.location.search||"",m=/[?&]go=(first|kal)(?:&|$)/.exec(q);if(!m)return;
var p=window.location.pathname.replace(/\/+$/,""),W=m[1],SEL=null,CLK=0,E=null,Y=null;
var CK=[".qi.on",".card.xc",".lc"],RB=["details[open] .lrow.miss","details[open] .lrow"];
function one(L){for(var i=0;i<L.length;i++){var e=document.querySelector(L[i]);if(e){SEL=L[i];return e;}}return null;}
function find(){if(p==="/finance/slips/pending")return one(RB);
 var e=W==="kal"?one([".card.kal"]):null;if(e)return e;e=one(CK);if(e)return e;
 var o=document.querySelector('button.chip[data-f="old"]');if(o&&!CLK&&!document.querySelector("form.ck")){CLK=1;o.click();}
 return one(["form.ck"]);}
function hdr(){var h=document.querySelector("header.hd"),t=8;try{var ps=h?window.getComputedStyle(h).position:"";if(ps==="sticky"||ps==="fixed")t+=h.getBoundingClientRect().height;}catch(x){}return t;}
function put(e){try{if(SEL===".qi.on")e.scrollIntoView({block:"nearest"});
 else if(SEL.indexOf(".lrow")>=0)e.scrollIntoView({block:"center"});
 else window.scrollTo(0,Math.max(0,e.getBoundingClientRect().top+(window.pageYOffset||0)-hdr()));}catch(x){try{e.scrollIntoView();}catch(y){}}
 Y=window.pageYOffset||0;}
function on(e){if(e&&e.style){e.style.outline="3px solid #b42318";e.style.outlineOffset="-3px";}}
function off(e){if(e&&e.style){e.style.outline="";e.style.outlineOffset="";}}
function again(scroll){var e=SEL?document.querySelector(SEL):null;if(!e)return;if(e!==E){off(E);E=e;}on(E);
 if(scroll&&(window.pageYOffset||0)===Y)put(E);}
function clean(){try{var s=q.replace(/([?&])go=(first|kal)(&|$)/,function(x,a,b,c){return c?a:"";}).replace(/[?&]$/,"");
 window.history.replaceState(window.history.state,"",p+s+(window.location.hash||""));}catch(x){}}
var n=0;function go(){var e=find();if(e){E=e;put(e);on(e);clean();
 setTimeout(function(){again(false);},300);setTimeout(function(){again(true);},900);setTimeout(function(){again(false);},1800);
 setTimeout(function(){off(E);},4000);return;}
 if(++n<12)setTimeout(go,150);else clean();}
go();
})();
"""


def _s1026_go_js():
    return Response(S1026_JS, mimetype="application/javascript", headers={"Cache-Control": "no-cache"})


def _s1026_inject(resp):
    """after every response of the app: Check karein / Report baaki asked with ?go=first|kal get one script tag before the last
    </body>. Never raises; anything else is returned untouched."""
    try:
        if request.method != "GET" or resp.status_code != 200 or resp.direct_passthrough or resp.is_streamed:
            return resp
        if (resp.mimetype or "") != "text/html" or resp.headers.get("Content-Encoding"):
            return resp
        if (request.path or "").rstrip("/") not in S1026_GO_PATHS or request.args.get("go") not in S1026_GO_WORDS:
            return resp
        body = resp.get_data()
        if len(body) > 4000000 or b"/finance/checks/go.js" in body:
            return resp
        i = body.rfind(b"</body>")
        if i < 0:
            return resp
        resp.set_data(body[:i] + S1026_TAG.encode("ascii") + body[i:])
    except Exception:                                    # noqa: BLE001
        pass
    return resp


S1026_BAR_FROM = "document.body.insertBefore(b,document.body.firstChild);"
S1026_BAR_TO = ('var af=null;try{var sc=document.querySelector(\'script[src="/finance/checks/bar.js"][data-after]\');'
                'af=sc?document.querySelector(sc.getAttribute("data-after")):null;}catch(x){af=null;}'
                'if(af&&af.parentNode){b.style.zIndex="1";af.parentNode.insertBefore(b,af.nextSibling);}else document.body.insertBefore(b,document.body.firstChild);')

# The words over "Aur sawaal" on Check karein: WhatsApp items and (for reception) X-rays with no photo no longer stand on the staff lists
# (S1028, the same publish), so the list is named without them (the second look of S1028).
S1026_OLDT_FROM = "Baaki sawaal &mdash; pehle jaise (blood report, lab ID, WhatsApp, X-ray file nahi aayi). "
S1026_OLDT_TO = "Baaki sawaal &mdash; pehle jaise. "

def _s1022_view(d, who, owners, en, off=False, others=0):   # was S1026: the bar's button opens at the item
    v = _s1022_view_own(d, who, owners, en, off, others)
    v["go"] = (R.CP if R is not None else "/finance/checks") + "?go=first"
    return v


def attach(rec):
    """Called once by records.py at import: the doors of the first page, then the bar's (S1022), then the go door and hook (S1026)."""
    _attach_own(rec)
    try:                                                 # was S1022: the bar -- without it, everything else as before
        rec.bp.add_url_rule(rec.CP + "/bar.js", "s1022_bar_js", _s1022_bar_js)
        rec.bp.add_url_rule(rec.CP + "/api/bar", "s1022_bar", _s1022_api_bar)
        rec.bp.after_app_request(_s1022_inject)
    except Exception:                                    # noqa: BLE001 -- without the bar, everything else as before
        pass
    try:                                                 # was S1026: the go door and hook
        rec.bp.add_url_rule(rec.CP + "/go.js", "s1026_go_js", _s1026_go_js)
        rec.bp.after_app_request(_s1026_inject)
    except Exception:                                    # noqa: BLE001 -- without it, everything else as before
        pass


# ================================================================ S1042 (S588, 01-Dec-2026; his 13:10 + 13:22 IST, his OK 13:29): "AUR SAWAAL" NEWEST FIRST, ONE
# COUNT, AND EVERY CARD SAYS WHO AND WHAT.
#  * The questions under "Aur sawaal" are listed newest first (his rule: every one of these pages newest first) -- a red item (a stuck
#    filing, a list fault) stays on top. The bar's "Kholo" (go=first) therefore opens at the newest question.
#  * The badge at the top counts what the page holds: the photos and reports above AND the questions below, so it agrees with the red
#    bar ("18 kaam baaki", not "0 baaki").
#  * Each X-ray-missing and lab-ID card is filled by records.s1042_detail (mobile, parchi, studies, the photos found, the likely
#    patients). Any fault here: the page exactly as before.
S1042_BADGE_FROM = "$('left').textContent=(B.lab?IT.length:nX())+' baaki';"
S1042_BADGE_TO = "$('left').textContent=((B.lab?IT.length:nX())+(B.others||0))+' baaki';"

S1042_TOP_KINDS = ("check_error", "xray_stuck")


def _s1042_order(others):
    """Red first (as they came), then newest first: day, then key, both descending -- one stable order."""
    top = [i for i in others if i.get("kind") in S1042_TOP_KINDS]
    rest = [i for i in others if i.get("kind") not in S1042_TOP_KINDS]
    return top + sorted(rest, key=lambda i: (str(i.get("day") or ""), str(i.get("key") or "")), reverse=True)


def staff_page(con, u, others, ok=""):                   # was S1042: newest first, every card filled
    try:
        ordered = _s1042_order(list(others))
        cache, filled, first = {}, [], True
        for i in ordered:
            j = i
            if i.get("kind") in ("xray_missing", "lab_id") and R is not None and hasattr(R, "s1042_detail"):
                try:
                    d = R.s1042_detail(con, i, u, cache)
                except Exception:                        # noqa: BLE001 -- this card as before
                    d = None
                if d:
                    j = dict(i, s1042=d, s1042_first=first)
                    first = False
            filled.append(j)
        return _staff_page_own(con, u, filled, ok)
    except Exception:                                    # noqa: BLE001 -- the page as before
        return _staff_page_own(con, u, others, ok)


# ---------------------------------------------------------------- S1054 (the parent, S590, 01-Dec-2026; his 'ok build' 20:23 IST)
# An X-ray-only patient (not in Docterz) is given an X-ray parchi with no clinic ID at the parchi desk -- her name only. Her photo
# comes to X-ray check under that name with no ID, and no screen offered that parchi: the card listed only patients with an ID
# (the 01-Dec case, parchi 1637, made at 20:19 for the 16:08 photo).
#  * THE PHOTO SETTLES ITSELF (s787_auto, which records' /api/xray-plan calls before each filing plan; S1054 runs first) only when
#    it is certain: the picture's name carries no number and is not a child's; the film has been read and prints no known patient's
#    ID; the picture's day is over; exactly ONE no-ID X-ray parchi (an X-ray on it) of that day or the 3 days before has the same
#    name, word for word (records._s752_strict_tokens, the order left out); every open picture of the person is certain on that same
#    parchi; and nobody the clinic knows by an ID has a name like it (_s791_name over _s791_everyone and the days' visitors). It is closed exactly as the 'Parchi bana di' tap closes a photo
#    not in Docterz: xf: no_docterz (note 'S1054: parchi N (day)') + pg: explained 'slip made -- parchi N', by 'system · S1054'.
#    So it leaves Check karein, the date strip's 'dikkat' and the owner's 'Not in Docterz' list together.
#  * NOT CERTAIN: the card's list carries each no-ID X-ray parchi of the 3 days before to the day after, a like name on top
#    ('Naam milta hai · ID nahi'); a tap and 'Haan, daalein' link it the same way, by the person. Such a row's id is 'P<slip id>'
#    -- never a clinic ID: answer() takes it here and never hands it on.
#  * Any fault: the card, the list and the plan exactly as before.
S1054_BY = {"user": "system · S1054: a no-ID X-ray parchi of the same name"}
S1054_BACK = 3                                           # a parchi up to 3 days before the picture (an evening X-ray, a late upload)
S1054_PID = re.compile(r"P(\d{1,9})")


def _s1054_slips(con, day):
    """The no-ID X-ray parchis (an X-ray on them) of day-3 .. day+1, oldest first."""
    if not _ok_day(day):
        return []
    return R._rows(con, "SELECT s.id, s.slip_no, s.day, s.no_id_name FROM slip s WHERE s.series='xp' AND s.state='ok' "
                        "AND s.clinic_id='' AND s.no_id_name<>'' AND s.day>=? AND s.day<=? AND EXISTS (SELECT 1 FROM slip_item i "
                        "WHERE i.slip_id=s.id AND i.kind='xray') ORDER BY s.day, s.slip_no, s.id", (_d(day, -S1054_BACK), _d(day, 1)))


def _s1054_same(stem, name):
    a, b = sorted(R._s752_strict_tokens(stem)), sorted(R._s752_strict_tokens(name))
    return bool(a) and a == b


def _s1054_open(answers, sid):
    """Still open for a link: no answer, or 'not in Docterz' that no tap has explained."""
    a = answers.get("xf:" + sid)
    return not a or (a["answer"] == "no_docterz" and ("pg:" + sid) not in answers)


def _s1054_link(con, sid, slip, u):
    """The picture (and the same person's other open pictures, group_of) closed on this parchi. A picture already marked 'not in
    Docterz' keeps that answer as it was given (who, when); only its pg: is written. Returns how many."""
    answers = R._answers(con)
    g = [x for x in group_of(con, sid, nodz=True) if _s1054_open(answers, x["src_id"])]
    if not any(x["src_id"] == sid for x in g):
        return 0
    for x in g:
        if not answers.get("xf:" + x["src_id"]):
            _write(con, "xf:" + x["src_id"], "xray_file", x["clinic_id"] or "", "no_docterz",
                   "S1054: parchi %s (%s)" % (slip["slip_no"], slip["day"]), u)
        _write(con, "pg:" + x["src_id"], "xray_payment", "", "explained", "%s \u2014 parchi %s (%s)" % (PG_WHY["slip"], slip["slip_no"],
                                                                                                    slip["day"]), u)
    return len(g)


def _s1054_one(con, r):
    """The ONE parchi this picture is certain to be, or None: its name carries no number and is not a child's; the film has been
    read and prints no known patient's ID; its day (the film's, else its own) is over; exactly one no-ID X-ray parchi of that day
    or the 3 days before has the same name, word for word."""
    name = r["orig_name"] or ""
    own, how = R.xray_id(name)
    stem = R.xray_stem(name)
    if how != "none" or not stem or R._s752_child(stem):
        return None
    fr = R._s772_film(con, r["src_id"])
    if fr is None or any(R._known_id(con, x) for x in (fr[1] or [])):
        return None                                      # not read yet: wait for the read (cold review MUST 2)
    day = fr[0][0] if fr[0] and _ok_day(fr[0][0]) else r["day"]
    if not _ok_day(day) or day >= R._today():
        return None                                      # the day's Docterz lines and registrations are in only once it is over
    hits = [s for s in _s1054_slips(con, day) if s["day"] <= day and _s1054_same(stem, s["no_id_name"])]
    if len(hits) != 1:
        return None
    s = hits[0]
    if R._rows(con, "SELECT 1 FROM record_check WHERE key LIKE 'pg:%' AND note LIKE ? LIMIT 1", ("%%parchi %s (%s)%%" % (s["slip_no"], s["day"]),)):
        return None                                      # second look: a parchi already holding a photo -- a person decides
    return dict(s, pday=day)


def s1054_auto(con):
    """The certain case (above). Every open picture of the person (group_of) must be certain on the SAME parchi (cold review
    MUST 1), and nobody the clinic knows by an ID -- any day (_s791_everyone), and whoever came from the day before the parchi to
    the day after the picture (_people) -- may have a name like it. Returns how many pictures were closed; commits its writes."""
    _rec()
    R.ensure(con)
    answers, cache, n = R._answers(con), {}, 0
    for r in _parked(con, nodz=True):
        if not _s1054_open(answers, r["src_id"]):
            continue
        s = _s1054_one(con, r)
        if not s:
            continue
        g = [x for x in group_of(con, r["src_id"], nodz=True) if _s1054_open(answers, x["src_id"])]
        if any((_s1054_one(con, x) or {}).get("id") != s["id"] for x in g):
            continue
        stem = R.xray_stem(r["orig_name"] or "")
        toks, fs = R._s752_tokens(stem), R._s752_strict_tokens(stem)
        if any(_s791_name(toks, fs, stem, nm) for p in _people(con, _d(s["day"], -1), _d(s["pday"], 1), cache).values()
               for nm in p["names"]):
            continue
        if any(_s791_name(toks, fs, stem, nm) for names in _s791_everyone(con, cache).values() for nm in names):
            continue
        k = _s1054_link(con, r["src_id"], s, S1054_BY)
        if k:
            n += k
            answers = R._answers(con)
    if n:
        con.commit()
    return n


def s787_auto(con):                                      # was S1054: S1054 first, then every earlier rule as before
    n = 0
    try:
        n = s1054_auto(con)
    except Exception as ex:                              # noqa: BLE001 -- the plan as before
        try:
            con.rollback()
            R._s1025_log("s1054_auto: %s" % type(ex).__name__)
        except Exception:                                # noqa: BLE001
            pass
    return n + _s787_auto_own(con)


def pick_list(con, row, cache=None):                     # was S1054: + the no-ID X-ray parchis of those days
    out = _pick_list_own(con, row, cache)
    try:
        stem = R.xray_stem(row["orig_name"] or "")
        toks, fs = R._s752_tokens(stem), R._s752_strict_tokens(stem)
        child = R._s752_child(stem)
        top, rest = [], []
        for s in _s1054_slips(con, row["day"]):
            like = bool(toks) and not child and (_s1054_same(stem, s["no_id_name"]) or _s791_name(toks, fs, stem, s["no_id_name"]))
            x = {"id": "P%d" % s["id"], "name": s["no_id_name"] or "—", "slip": "Parchi %s · ID nahi" % s["slip_no"],
                 "src": "X-ray parchi %s" % _short(s["day"]), "src_en": "X-ray slip %s, no clinic ID" % _short(s["day"]),
                 "tag": "Naam milta hai · ID nahi" if like else "ID nahi", "tag_en": "Name matches · no ID" if like else "No ID",
                 "rank": 1 if like else 4, "top": like, "nox": False, "near": False, "filed": False, "sp": 0.0}
            (top if like else rest).append(x)
        if not top and not rest:
            return out
        main = [x for x in out if not x.get("near")]
        far = [x for x in out if x.get("near")]
        return top + main + rest + far
    except Exception:                                    # noqa: BLE001 -- the list as before
        return out


def _s1054_answer(con, u, sid, slip_id, body, en):
    W = (lambda hi, e: e) if en else (lambda hi, e: hi)
    R.ensure(con)
    g = group_of(con, sid, nodz=True)
    row = next((r for r in g if r["src_id"] == sid), None)
    if not row or not _s1054_open(R._answers(con), sid):
        return 409, {"ok": False, "err": W("Yeh pehle hi ho chuka hai.", "This was already answered.")}
    s = next((x for x in _s1054_slips(con, row["day"]) if x["id"] == slip_id), None)
    if not s:
        return 400, {"ok": False, "err": W("Yeh parchi is photo ke dinon ki nahi — dobara chuniye.",
                                           "That slip is not from this photo's days — pick again.")}
    slip = "Parchi %s · ID nahi" % s["slip_no"]
    if body.get("check"):
        return 200, {"ok": True, "check": True, "id": "P%d" % s["id"], "name": s["no_id_name"] or "—", "nox": False, "slip": slip}
    k = _s1054_link(con, sid, s, u)
    con.commit()
    if not k:
        return 409, {"ok": False, "err": W("Yeh pehle hi ho chuka hai.", "This was already answered.")}
    many = W(" · %d photo" % k, " · %d photos" % k) if k > 1 else ""
    return 200, {"ok": True, "msg": W("Ho gaya — photo parchi %s (%s, ID nahi) se jud gayi" % (s["slip_no"], s["no_id_name"]),
                                      "Done — the photo is on slip %s (%s, no clinic ID)" % (s["slip_no"], s["no_id_name"])) + many}


def answer(con, u, body, en=False):                      # was S1054: a 'P<slip id>' row is a no-ID parchi, never an ID
    body = body or {}
    key = str(body.get("key") or "")[:80]
    m = S1054_PID.fullmatch(str(body.get("new_id") or "").strip())
    if key.startswith("xf:") and m:
        try:
            return _s1054_answer(con, u, key[3:], int(m.group(1)), body, en)
        except Exception as ex:                          # noqa: BLE001 -- never handed on: 'P..' is not a clinic ID
            try:
                con.rollback()
                R._s1025_log("s1054 answer: %s" % type(ex).__name__)
            except Exception:                            # noqa: BLE001
                pass
            return 500, {"ok": False, "err": "Abhi nahi ho paya — dobara dabaiye." if not en else "Could not do it now — try again."}
    return _answer_own(con, u, body, en)


# The cards: a no-ID parchi row reads 'Parchi N · ID nahi' where an ID would be (each change only when its text is found once).
S1054_JS = (("STAFF", "<span class=\"sr\">ID '+esc(p.id)+' ", "<span class=\"sr\">'+(p.slip?esc(p.slip):'ID '+esc(p.id))+' "),
            ("STAFF", "(ID '+esc(CF.id)+')", "('+(CF.slip?esc(CF.slip):'ID '+esc(CF.id))+')"),
            ("STAFF", "CF={id:p.id,name:p.name,nox:p.nox};", "CF={id:p.id,name:p.name,nox:p.nox,slip:p.slip};"),
            ("OWNER", "<span class=\"s\">ID '+esc(p.id)+' ", "<span class=\"s\">'+(p.slip?esc(p.slip):'ID '+esc(p.id))+' "),
            ("OWNER", "File this photo on '+esc(CF.name)+' ('+esc(CF.id)+')?</b>",
             "File this photo on '+esc(CF.name)+' ('+(CF.slip?esc(CF.slip):esc(CF.id))+')?</b>"),
            ("OWNER", "CF={id:p.id,name:p.name,nox:p.nox};", "CF={id:p.id,name:p.name,nox:p.nox,slip:p.slip};"))


# ================================================================ S1527: the import-time changes to the pages' text, written once, in the order they ran
if S1022_JS.count(S1026_BAR_FROM) == 1:                 # S1026: a page may ask for the bar under its own header (data-after);
    S1022_JS = S1022_JS.replace(S1026_BAR_FROM, S1026_BAR_TO)   # every other page exactly as before (no data-after: body's top)
if STAFF_PAGE.count(S1026_OLDT_FROM) == 1:
    STAFF_PAGE = STAFF_PAGE.replace(S1026_OLDT_FROM, S1026_OLDT_TO)
if STAFF_PAGE.count(S1042_BADGE_FROM) == 1:
    STAFF_PAGE = STAFF_PAGE.replace(S1042_BADGE_FROM, S1042_BADGE_TO)
for _w, _a, _b in S1054_JS:
    if _w == "STAFF" and STAFF_PAGE.count(_a) == 1:
        STAFF_PAGE = STAFF_PAGE.replace(_a, _b)
    elif _w == "OWNER" and OWNER_PAGE.count(_a) == 1:
        OWNER_PAGE = OWNER_PAGE.replace(_a, _b)
