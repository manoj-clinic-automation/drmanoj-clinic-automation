#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""phone_copy.py -- kit S1551_PHONE_SETUP_COPY (the parent, S757, 22-Dec-2026; D1611). A phone's own set-up, copied here every night.

THE OWNER, 22-Dec-2026 17:31: "Find a way so that all the setups in all phones stay updated automatically"; 17:37: "nothing is left out and
nothing is stale".

THE ROAD. MacroDroid keeps its own automatic backup (*.mdr) inside its private folder. No other app may read that folder, but a shell line that
MacroDroid runs is MacroDroid itself. The macro 'Clinic setup copy' asks this server every 15 minutes whether a copy is due (once a day from
02:30, or when he presses 'Copy now'); then it lists what it has, and sends the newest backup -- straight from the private folder, or, when that
did not arrive, by the road that is proven on that phone (one full path in the shared folder; the file is taken away again at once).

S1552 (the same evening): the phone's first run (19:38) told that MacroDroid there has no backup file, and that each macro is a live file of its own,
files/macros/<its number> (the number of 'Sanjeevni Whatsapp' is the one in the export of 04-Oct). These are sent, each under a marker line; a
backup only when that folder is empty. One that cannot be read refuses the whole copy: a macro half written is never taken for one removed.

S1553 (the same evening): the first real copy came at 19:51. A field MacroDroid adds with a new version, empty or off, is no change; and Dr Manoj's
own phone (the Fold) has the same macro, with a key of its own, from a page only his login opens.

WHAT IS KEPT. The last ten different set-ups of each phone, with every key a placeholder and every stored value blank (a stored value can be a
caller's name). A change is told to him in one line, between 08:00 and 21:00. The store is on this server alone; never in the repository.

  POST /portal/phone/copy/ask?s=1|2     the macro: is a copy due / did it arrive          (its own key, made from the phone's id)
  POST /portal/phone/copy/report        the macro: files, apps, model; plain lines
  POST /portal/phone/copy/put?w=1|2     the macro: the backup itself
  GET  /portal/phone/copy , /file , /state     on that phone: bring the macro in, and see that it works
  POST /portal/phone/copy/owner         his card: 'Checked today' on a line only a person can check; 'Copy now'

card(phone) and restore(phone) are read by /root/finance/pc_kits.py (the page Clinic PCs & phones), which loads this file by its path. Stdlib
only at import. Off: a file /root/finance/_off/S1551.
"""
import datetime as dt
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import sys

KIT = "S1555_PHONE_LIST_TRIM"
HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get("PHONE_COPY_DB", "/root/portal/phone_copy.db")
REC_DB = os.environ.get("PHONE_REC_DB", "/root/portal/phone_rec.db")
DESK_DB = os.environ.get("PHONE_DESK_DB", "/root/portal/phone_desk.db")
FIN_DB = os.environ.get("FINANCE_DB", "/root/finance/finance.db")
OFF = os.environ.get("S1551_OFF", "/root/finance/_off/S1551")
SHELL = os.path.join(os.environ.get("PHONE_KITS_ROOT") or "/root/deploy/repo/deploy_kits/PC_KITS/macrodroid", "%s", "macros.template.mdr")   # the export the macros are put back in
MARK = "#clinic-macro-file"
FMT = "%Y-%m-%d %H:%M:%S"
KEEP, TRIES, MAX_BYTES, HAND_DAYS, OLD_H = 10, 6, 3 * 1024 * 1024, 90, 48
DUE_H, DUE_M = 2, 30
RECEPTION, FOLD = "receptionmobile", "foldphone"
TITLE = {RECEPTION: "Reception mobile", FOLD: "Your phone (Fold)"}
BANK_KEY = os.environ.get("BANK_SMS_KEY_FILE", "/root/finance/bank_sms.key")
OWN = {RECEPTION: ("Clinic phone", "Clinic setup copy"), FOLD: ("Clinic setup copy",)}      # made by the server when downloaded on the phone: not in the file of 'Set up this phone again'
SECRET_NAME = re.compile(r"token|key|auth|secret|pass|cookie|signature", re.I)
# what MacroDroid changes by itself, or a fold on its screen: never 'a change'
QUIET = {"timestamp", "lastEditedTimestamp", "disabledTimestamp", "forceEvenIfNotEnabledTimestamp", "m_descriptionOpen", "childrenCollapsed", "exportAppVersion",
         "breakpoints", "isFavourite", "localVarsAlphabetical", "m_completed", "constraintsCollapsed", "descriptionCollapsed", "isPinned"}
# S1555: the only app names kept of what a phone tells; every other one is dropped as it arrives, and was cleared from the store
APPS = {"com.whatsapp", "com.whatsapp.w4b", "com.arlosoft.macrodroid", "com.tailscale.ipn", "com.cxinventor.file.explorer", "com.myoperatorapp", "com.myoperator.dialer", "com.microsoft.rdc.androidx"}
# lines only a person can check, per phone: key, words
HAND = {RECEPTION: (
    ("wabackup", "WhatsApp Business: Chat backup is on (Settings, Chats, Chat backup)"),
    ("contacts", "The phone's Google account is signed in and its contacts sync is on"),
    ("onlywa", "WhatsApp Business is the only WhatsApp on the phone"),
    ("myoperator", "The MyOperator app is on the phone and signed in"),
    ("hindivoice", "The Hindi voice is on the phone, and the loud alerts sound right")),
    FOLD: (
    ("wabackup", "WhatsApp: Chat backup is on (Settings, Chats, Chat backup)"),
    ("contacts", "Contacts sync is on (Settings, Accounts, Google)"),
    ("tailscale", "Tailscale is signed in and on"),
    ("cxfile", "CX File Explorer opens the PC's folders"),
    ("clinicapp", "The Clinic app is signed in with your login"))}


def _warn(m):
    print("phone_copy: %s" % m, file=sys.stderr)


def on():
    return not os.path.exists(OFF)


def now():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).replace(tzinfo=None, microsecond=0)


def con():
    c = sqlite3.connect(DB, timeout=15, isolation_level=None)
    c.row_factory = sqlite3.Row
    return c


def init():
    c = con()
    try:
        c.execute("CREATE TABLE IF NOT EXISTS copy (id INTEGER PRIMARY KEY, phone TEXT NOT NULL, at TEXT NOT NULL, made TEXT NOT NULL, sha TEXT NOT NULL, names TEXT NOT NULL, said TEXT NOT NULL, body TEXT NOT NULL)")
        c.execute("CREATE TABLE IF NOT EXISTS hand (phone TEXT NOT NULL, k TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY (phone, k))")
        c.execute("PRAGMA secure_delete=ON")
        c.execute("CREATE TABLE IF NOT EXISTS kv (phone TEXT NOT NULL, k TEXT NOT NULL, v TEXT NOT NULL, PRIMARY KEY (phone, k))")
        n = 0
        for r in c.execute("SELECT phone, v FROM kv WHERE k='report'").fetchall():      # S1555: a list kept before this kit
            old = json.loads(r["v"])
            new = few(old)
            if new != old:
                put_kv(c, r["phone"], "report", json.dumps(new, ensure_ascii=False))
                n += 1
        if n:
            c.execute("VACUUM")
    finally:
        c.close()
    os.chmod(DB, 0o600)


def few(r):
    """A phone's report with the app names a card line needs, and no other. None stays None: that phone does not list its apps."""
    d = dict(r)
    for k in ("apps", "media"):
        if d.get(k) is not None:
            d[k] = [a for a in d[k] if a in APPS]
    return d


def kv(c, ph, k, d=""):
    r = c.execute("SELECT v FROM kv WHERE phone=? AND k=?", (ph, k)).fetchone()
    return r["v"] if r else d


def put_kv(c, ph, k, v):
    c.execute("INSERT OR REPLACE INTO kv VALUES (?,?,?)", (ph, k, str(v)))


def _one(path, sql, args=()):
    """One value of another store, read only; '' when it cannot be read."""
    try:
        k = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=3)
        try:
            r = k.execute(sql, args).fetchone()
        finally:
            k.close()
        return str(r[0] or "") if r else ""
    except sqlite3.Error:
        return ""


# ------------------------------------------------------------------ keys out, values blank
def supplier_key():
    return _one(FIN_DB, "SELECT value FROM setting WHERE key='supplier_msg.phone_token'")


def bank_key():
    try:
        with open(BANK_KEY, "r", encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return ""


def scrub(o, known):
    """The export with every key a placeholder and every stored value blank. known: {the live key: its placeholder}."""
    if isinstance(o, list):
        return [scrub(x, known) for x in o]
    if isinstance(o, str):
        for lit, ph in known.items():
            if lit:
                o = o.replace(lit, ph)
        o = re.sub(r"(?i)([?&](?:token|key|secret|sig|auth|password)=)(?![{])[^&\s\"']+", r"\1{{KEY}}", o)
        o = re.sub(r"(?i)(x-[a-z\-]*(?:token|key)\s*:\s*)(?![{])[^\s\"']+", r"\1{{KEY}}", o)
        return re.sub(r"\b[0-9a-fA-F]{32,}\b", "{{KEY}}", o)
    if not isinstance(o, dict):
        return o
    d = {k: scrub(v, known) for k, v in o.items()}
    if "m_name" in d and "m_type" in d and "m_stringValue" in d:                    # a variable: what it held last is nobody's set-up
        d["m_stringValue"] = ""
        for k, v in (("m_intValue", 0), ("m_decimalValue", 0.0), ("m_booleanValue", False)):
            if k in d:
                d[k] = v
        if isinstance(d.get("dictionary"), dict) and "entries" in d["dictionary"]:
            d["dictionary"] = dict(d["dictionary"], entries=[])
    if "paramName" in d and isinstance(d.get("paramValue"), str) and SECRET_NAME.search(str(d["paramName"])) and d["paramValue"] and not d["paramValue"].startswith("{"):
        d["paramValue"] = "{{KEY}}"
    for k, v in d.items():
        if isinstance(v, str) and v and re.search(r"password|secret", k, re.I) and not v.startswith("{"):
            d[k] = "{{KEY}}" if k != "password" else ""
    return d


def plain(o):
    """What is compared: without the fields MacroDroid moves by itself, and without the empty and the off (a new version of it adds such fields to every macro)."""
    if isinstance(o, list):
        return [plain(x) for x in o]
    if isinstance(o, dict):
        d = {k: plain(v) for k, v in o.items() if k not in QUIET}
        return {k: v for k, v in d.items() if v not in (None, False, 0, "", [], {})}
    return o


def _h(o):
    return hashlib.sha256(json.dumps(plain(o), sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def by_name(j):
    out = {}
    for m in j["macroList"]:
        n, i = str(m.get("m_name") or "No name"), 2
        while n in out:
            n, i = "%s (%d)" % (str(m.get("m_name") or "No name"), i), i + 1
        out[n] = m
    return out


def differs(old, new):
    """One line in his words: what is different between two set-ups; '' when nothing is."""
    a, b, out = by_name(old), by_name(new), []
    off = {n for n in a if n in b and bool(a[n].get("m_enabled")) != bool(b[n].get("m_enabled"))}
    for n in sorted(set(b) - set(a)):
        out.append("‘%s’ is new" % n)
    for n in sorted(set(a) - set(b)):
        out.append("‘%s’ was removed" % n)
    for n in sorted(set(a) & set(b)):
        x, y = dict(a[n], m_enabled=0), dict(b[n], m_enabled=0)
        if n in off:
            out.append("‘%s’ was switched %s" % (n, "on" if b[n].get("m_enabled") else "OFF"))
        if _h(x) != _h(y):
            out.append("‘%s’ was changed" % n)
    if not out and _h(old) != _h(new):
        out.append("MacroDroid's own settings were changed")
    return " · ".join(out)


def read_backup(raw):
    """-> (the export as a dict, '') or (None, why). MacroDroid's whole export, or its bare list of macros."""
    if raw.startswith(MARK.encode()):                                             # S1552: the live files, one after another
        ms = []
        for i, part in enumerate(re.split(rb"(?m)^" + MARK.encode() + rb"[ \t]*\r?$", raw)[1:], 1):
            try:
                m = json.loads(part.decode("utf-8-sig"))
                m = m["macro"] if isinstance(m.get("macro"), dict) else m
                assert "m_name" in m and isinstance(m.get("m_actionList"), list)
            except (ValueError, UnicodeDecodeError, AssertionError, AttributeError):
                b = part.strip()[:4]
                return None, "file %d of the macros is not readable (%d bytes, begins %s)" % (i, len(part), "as text" if b[:1] in (b"{", b"[") else b.hex() or "with nothing")
            ms.append(m)
        ms.sort(key=lambda m: (str(m["m_name"]), str(m.get("m_GUID"))))
        return ({"macroList": ms}, "") if ms else (None, "a backup with no macro in it")
    try:
        j = json.loads(raw.decode("utf-8-sig"))
    except (ValueError, UnicodeDecodeError):
        return None, "not readable (%d bytes)" % len(raw)
    if isinstance(j, list) and j and all(isinstance(m, dict) and "m_name" in m for m in j):
        j = {"macroList": j}
    if not isinstance(j, dict) or not isinstance(j.get("macroList"), list) or not all(isinstance(m, dict) for m in j["macroList"]):
        return None, "not a MacroDroid backup"
    if not j["macroList"]:
        return None, "a backup with no macro in it"
    return j, ""


def take(c, ph, raw, known, at):
    """A backup that has arrived. -> (ok, words). A set-up like the last one only moves the date of the last look."""
    j, why = read_backup(raw)
    if j is None:
        put_kv(c, ph, "note", "%s the backup is %s" % (at.strftime(FMT), why))
        return False, why
    try:
        made = dt.datetime.utcfromtimestamp(int(j.get("timestamp") or 0) / 1000 + 19800).strftime(FMT) if j.get("timestamp") else ""
    except (ValueError, OverflowError, TypeError, OSError):
        made = ""
    j = scrub(j, known)
    body = json.dumps(j, ensure_ascii=False)
    if any(lit and lit in body for lit in known):
        put_kv(c, ph, "note", "%s a key was still in the backup: not kept" % at.strftime(FMT))
        return False, "a key was left in it"
    last, sha, t = c.execute("SELECT * FROM copy WHERE phone=? ORDER BY id DESC LIMIT 1", (ph,)).fetchone(), _h(j), at.strftime(FMT)
    if not last or last["sha"] != sha:
        said = differs(json.loads(last["body"]), j) if last else "first copy"
        if last and not said:                                                     # the same set-up, written another way: it takes the last one's place
            c.execute("UPDATE copy SET sha=?, body=? WHERE id=?", (sha, body, last["id"]))
        else:
            c.execute("INSERT INTO copy (phone, at, made, sha, names, said, body) VALUES (?,?,?,?,?,?,?)", (ph, t, made, sha, json.dumps(list(by_name(j)), ensure_ascii=False), said, body))
        c.execute("DELETE FROM copy WHERE phone=? AND id NOT IN (SELECT id FROM copy WHERE phone=? ORDER BY id DESC LIMIT ?)", (ph, ph, KEEP))
        if last and said:
            put_kv(c, ph, "tell", (kv(c, ph, "tell") + " · " + said).strip(" ·")[:400])
    elif last["body"] != body:                                                    # the same set-up with a new version's empty fields: the newest writing is kept
        c.execute("UPDATE copy SET body=? WHERE id=?", (body, last["id"]))
    put_kv(c, ph, "made", made)
    for k, v in (("got", t), ("want", ""), ("note", "")):
        put_kv(c, ph, k, v)
    return True, "kept"


# ------------------------------------------------------------------ when a copy is due
def mark(at):
    m = at.replace(hour=DUE_H, minute=DUE_M, second=0)
    return m if at >= m else m - dt.timedelta(days=1)


def due(c, ph, at):
    """True when the phone should send a copy now. At most TRIES times for one night or one press."""
    want, m = kv(c, ph, "want"), mark(at).strftime(FMT)
    if want and kv(c, ph, "turn") == want and int(kv(c, ph, "tries", "0")) >= TRIES:      # a press that never came through does not stop the nights after it
        want = ""
        put_kv(c, ph, "want", "")
    if not want and kv(c, ph, "got") >= m:
        return False
    turn = want or m
    n = int(kv(c, ph, "tries", "0")) if kv(c, ph, "turn") == turn else 0
    if n >= TRIES:
        return False
    for k, v in (("turn", turn), ("tries", n + 1), ("run", at.strftime(FMT))):
        put_kv(c, ph, k, v)
    return True


def tell(c, ph, at, push=None):
    s = kv(c, ph, "tell")
    if not s or not 8 <= at.hour < 21:
        return
    try:
        if push is None:
            if HERE not in sys.path:
                sys.path.insert(0, HERE)
            import ring_common as rc                 # noqa: PLC0415
            push = rc.push_user
        if (push("manoj", {"title": "%s: its macros are different" % TITLE.get(ph, "A phone"), "body": s + ". The new set-up is saved.", "url": "/finance/pcs", "tag": "s1551-copy", "ttl": 43200, "requireInteraction": False, "renotify": True}) or (0, 0))[0] > 0:
            put_kv(c, ph, "tell", "")
    except Exception as ex:                          # noqa: BLE001
        _warn("push: %s" % type(ex).__name__)


def read_report(text):
    """The phone's plain lines -> {files, apps, acc, model, android}. apps is None when the phone did not let its list be read."""
    r = dict(files=[], apps=[], media=[], acc=None, model="", android="", chosen="")
    for ln in text.splitlines():
        ln = ln.strip()
        if ln.startswith("package:"):
            r["apps"].append(ln[8:][:120])
        elif re.match(r"media com\.[\w.]+$", ln):
            r["media"].append(ln[6:][:120])
        elif ln.startswith("chosen "):
            r["chosen"] = ln[7:][:200]
        elif ln.startswith("model "):
            r["model"] = ln[6:][:60]
        elif ln.startswith("android "):
            r["android"] = ln[8:][:20]
        elif re.match(r"^-[rwxsStT-]{9}", ln):
            r["files"].append(ln[:200])
    r["apps"] = sorted(set(r["apps"])) or None
    return few(r)


# ------------------------------------------------------------------ his card, and the file of 'Set up this phone again'
def _when(s):
    try:
        return dt.datetime.strptime(s[:16].replace("T", " "), "%Y-%m-%d %H:%M").strftime("%d-%b %H:%M")
    except ValueError:
        return ""


def _hours(s, at):
    try:
        return (at - dt.datetime.strptime(s[:19].replace("T", " "), FMT)).total_seconds() / 3600
    except ValueError:
        return None


def _last(c, ph):
    return c.execute("SELECT * FROM copy WHERE phone=? ORDER BY id DESC LIMIT 1", (ph,)).fetchone()


def card(ph, at=None):
    """{lines: [{t, s: y|n|old, w, k}], copied, names, changes, waiting, usable}. s: y = checked, old = check again, n = not confirmed. k: a line he can tick."""
    at = at or now()
    c = con()
    try:
        L, last, got = [], _last(c, ph), kv(c, ph, "got")

        def seen(text, when, words, hours=OLD_H):
            h = _hours(when, at)
            L.append(dict(t=text, k="", s="n" if h is None else "y" if h <= hours else "old", w="nothing has come yet" if h is None else words % _when(when)))
        names = json.loads(last["names"]) if last else []
        seen("Macros copied from the phone" + (": " + " · ".join(names) if names else ""), got, "last copied %s")
        if kv(c, ph, "note") and not (got and _hours(got, at) <= OLD_H):
            L[-1]["w"] += " (%s)" % kv(c, ph, "note")[20:]
        rep = json.loads(kv(c, ph, "report") or "{}")
        acc, acc_at, apps, rep_at = kv(c, ph, "acc"), kv(c, ph, "acc_at"), rep.get("apps"), kv(c, ph, "report_at")
        auto = {}
        if ph == RECEPTION:
            seen("Supplier WhatsApp goes by itself: screen lock None, MacroDroid allowed to press and to draw over other apps, WhatsApp Business signed in",
                 _one(FIN_DB, "SELECT MAX(sent_at) FROM supplier_msg WHERE status='sent' AND sent_by='reception-phone'"), "the phone sent one by itself %s")
            seen("MacroDroid runs in the background (battery unrestricted)", _one(REC_DB, "SELECT v FROM kv WHERE k='md_seen'"), "last heard %s", 24)
            seen("Calls are recorded, and MacroDroid may read them", _one(REC_DB, "SELECT MAX(got_at) FROM rec"), "last recording arrived %s", 72)
            d = _one(DESK_DB, "SELECT set_at FROM device WHERE removed_at='' ORDER BY set_at DESC LIMIT 1")
            L.append(dict(t="It is the reception phone: sign-in by the punches", k="", s="y" if d else "n", w="set up %s" % _when(d) if d else "no phone is set up"))
            if acc_at:
                L.append(dict(t="MacroDroid's accessibility service", k="", s="y" if acc == "1" else "old", w="%s, read %s" % ("on" if acc == "1" else "OFF", _when(acc_at))))
            apps = apps or rep.get("media")                                      # that phone does not list its apps: the folders its messengers keep
            if apps and rep_at:
                wa = sorted({a for a in apps if a in ("com.whatsapp", "com.whatsapp.w4b")})
                auto["onlywa"] = (wa == ["com.whatsapp.w4b"], "read %s" % _when(rep_at) if wa == ["com.whatsapp.w4b"] else "the phone has %s, read %s" % (" and ".join("WhatsApp Business" if a.endswith("w4b") else "the other WhatsApp" for a in wa) or "no WhatsApp", _when(rep_at)))
        if ph == FOLD:
            seen("Bank SMS go to the clinic server by themselves", max(_one(FIN_DB, "SELECT MAX(received_at) FROM bank_sms_settlement"), _one(FIN_DB, "SELECT MAX(received_at) FROM bank_sms_yes")), "last one arrived %s", 96)
            seen("MacroDroid runs in the background (battery unrestricted)", kv(c, ph, "seen"), "last heard %s", 24)
        ticks = {r["k"]: r["at"] for r in c.execute("SELECT * FROM hand WHERE phone=?", (ph,))}
        for k, words in HAND.get(ph, ()):
            if k in auto:
                L.append(dict(t=words, k="", s="y" if auto[k][0] else "old", w=auto[k][1]))
                continue
            t = ticks.get(k, "")
            h = _hours(t, at) if t else None
            L.append(dict(t=words, k=k, s="n" if h is None else "y" if h <= HAND_DAYS * 24 else "old",
                          w="not confirmed" if h is None else ("checked by hand on %s" if h <= HAND_DAYS * 24 else "check again: last checked %s") % _when(t)[:6]))
        ch = [dict(at=_when(r["at"]), said=r["said"]) for r in c.execute("SELECT at, said FROM copy WHERE phone=? AND said<>'first copy' ORDER BY id DESC LIMIT 3", (ph,))]
        return dict(lines=L, copied=_when(got), made=_when(kv(c, ph, "made")), names=names, changes=ch, waiting=bool(kv(c, ph, "want")), usable=bool(last) and not restore(ph, lambda w: "x")[1])
    finally:
        c.close()


def restore(ph, key_of):
    """(the last copy as a file for MacroDroid, what is missing). The macros the server makes itself are left out: they come from the phone's own pages, with that phone's own key."""
    c = con()
    try:
        r = _last(c, ph)
    finally:
        c.close()
    if not r:
        return b"", ["no copy yet"]
    j, missing = json.loads(r["body"]), []
    if "exportFormat" not in j:                                                   # the macros alone: put back in the phone's own export of 04-Oct (its settings), as packed
        try:
            with open(SHELL % ph, "r", encoding="utf-8") as fh:
                j = dict(json.load(fh), macroList=j["macroList"])
        except (OSError, ValueError):
            return b"", ["the export to put the macros back in"]
        if "exportFormat" not in j:
            return b"", ["the export to put the macros back in"]
    j["macroList"] = [m for m in j["macroList"] if m.get("m_name") not in OWN.get(ph, ())]
    if not j["macroList"]:
        return b"", ["no macro to put back"]
    t = json.dumps(j, ensure_ascii=False)
    if "{{PHONE_TOKEN}}" in t:
        v = key_of("supplier_msg.phone_token")
        if v:
            t = t.replace("{{PHONE_TOKEN}}", json.dumps(v)[1:-1])
        else:
            missing.append("supplier_msg.phone_token")
    if "{{BANK_SMS_KEY}}" in t:
        v = key_of("bank_sms")
        if v:
            t = t.replace("{{BANK_SMS_KEY}}", json.dumps(v)[1:-1])
        else:
            missing.append("bank_sms")
    if "{{KEY}}" in t:
        missing.append("a key this server does not know")
    return t.encode("utf-8"), missing


# ------------------------------------------------------------------ the macro
UP = "/storage/emulated/0/Recordings"
PRIV = "/data/data/com.arlosoft.macrodroid"
LISTF, COPYF = "clinic_setup_list.txt", "clinic_setup_copy.txt"
# no [ ] and no { } and no backslash: MacroDroid reads those as its own words
SCRIPT_1 = """P=@PRIV@
L="@UP@/@LISTF@"
C="$P/files/@COPYF@"
rm -f "$C"
N=""
for F in $P/files/macros/*
do
case "$F" in *.backup) continue;; esac
test -f "$F" || continue
echo "@MARK@" >> "$C"
cat "$F" >> "$C"
echo "" >> "$C"
N="$P/files/macros"
done
if test -z "$N"
then
N=$(find $P -type f -name "*.mdr" -print0 2>/dev/null | xargs -0 -r ls -t 2>/dev/null | head -n 1)
test -f "$N" && cp "$N" "$C"
fi
echo "chosen $N" > "$L"
for F in /storage/emulated/0/Android/media/com.*
do
test -d "$F" && echo "media $(basename "$F")" >> "$L"
done
echo "model $(getprop ro.product.model)" >> "$L"
echo "android $(getprop ro.build.version.release)" >> "$L"
find $P -type f ! -path "*cache*" ! -path "*webview*" -print0 2>/dev/null | xargs -0 -r ls -lt 2>/dev/null | head -n 100 >> "$L"
pm list packages -3 2>/dev/null | grep -E "whatsapp|macrodroid|tailscale|cxinventor|myoperator|rdc" >> "$L"
exit 0
"""
SCRIPT_2 = """cp "@PRIV@/files/@COPYF@" "@UP@/@COPYF@"
exit 0
"""
SCRIPT_3 = """rm -f "@UP@/@COPYF@" "@UP@/@LISTF@" "@PRIV@/files/@COPYF@"
exit 0
"""


def macro_file(host, token, up=UP):
    """up: the folder the list of files passes through; the Fold uses MacroDroid's private one, so that it needs no more permissions than it has."""
    """MacroDroid's own single-macro file; every part has the shape of the macro 'Clinic phone', which that phone took in on 22-Dec-2026 (phone_rec.macro_file)."""
    n = [1551000]

    def item(cls, **k):
        n[0] += 7919
        return dict(k, disableLogging=False, m_SIGUID=n[0], m_classType=cls, m_constraintList=k.pop("cons", []), m_isDisabled=False, m_isOrCondition=False)

    def var(name, **k):
        return dict(dictionary=dict(entries=[], isArray=False, variableType=4, type="Dictionary"), isActionBlockWorkingVar=False, isLocalVar=True, isSecure=False, m_booleanValue=False, m_decimalValue=0.0,
                    m_intValue=0, m_name=name, m_stringValue="", m_type=2, supportsInput=k.get("inp", False), supportsOutput=True)

    def http(url, params, answer, text="", path=""):
        return item("HttpRequestAction", requestConfig=dict(
            allFilesAccessPath=path, allowAnyCertificate=False, basicAuthEnabled=False, basicAuthPassword="", basicAuthUsername="", blockNextAction=True, clientCertEnabled=False, clientCertKeyStoreDisplayName="",
            clientCertKeyStoreUri="", clientCertPassword="", contentBodyDynamicFileName="", contentBodyFileDisplayName="", contentBodyFileUri="", contentBodyFolderDisplayName="", contentBodyFolderUri="",
            contentBodySource=1 if path else 0, contentBodyText=text, contentType="text/plain", followRedirects=True, headerParams=[dict(paramName="X-Phone-Token", paramValue=token)], localFileUri="",
            maxTotalDurationSeconds=600, prettifyJson=False, proxyEnabled=False, proxyHost="", proxyPort=8080, proxyType=0, queryParams=[dict(paramName=a, paramValue=b) for a, b in params], requestTimeOutSeconds=60,
            requestType=1, responseVariableName=answer, saveResponseAllFilesAccessPath="", saveResponseFileName="", saveResponseFolderPathDisplayName="", saveResponseFolderPathUri="", saveResponseType=1,
            saveResponseUseAllFilesAccess=False, saveReturnCodeToVariable=False, saveReturnHeadersToVariable=False, urlToOpen=host + url, useAllFilesAccess=bool(path), useLocalFileUri=False,
            useStaticContentBodyFile=not path))

    def shell(s):
        for a, b in (("@MARK@", MARK), ("@PRIV@", PRIV), ("@UP@/@LISTF@", up + "/" + LISTF), ("@UP@", UP), ("@LISTF@", LISTF), ("@COPYF@", COPYF)):
            s = s.replace(a, b)
        return item("ShellScriptAction", blockNextAction=True, m_nonRoot=True, m_script=s, timeoutSeconds=120, useHelper=False, useShizuku=False)

    def when_has(word, name):
        return item("IfConditionAction", childrenCollapsed=False, dontLogIfConditionIsFalse=False, cons=[item(
            "MacroDroidVariableConstraint", checkCase=False, dictionaryKeys=dict(keys=[]), dictionaryType=2, enableRegex=False, m_booleanValue=False, m_doubleValue=0.0, m_intCompareVariable=False,
            m_intGreaterThan=False, m_intLessThan=False, m_intNotEqual=False, m_intValue=0, m_stringComparisonType=1, m_stringEqual=True, m_stringValue=word, m_variable=var(name, inp=True))])
    end = lambda: item("EndIfAction")                # noqa: E731
    acts = [http("/portal/phone/copy/ask", (("s", "1"),), "due", text="acc {setting_secure=enabled_accessibility_services}"),
            when_has("copy-now", "due"), shell(SCRIPT_1),
            http("/portal/phone/copy/report", (), "resp", path=up + "/" + LISTF),
            http("/portal/phone/copy/put", (("w", "1"),), "resp", path=PRIV + "/files/" + COPYF),
            http("/portal/phone/copy/ask", (("s", "2"),), "again", text="-"),
            when_has("shared-now", "again"), shell(SCRIPT_2), http("/portal/phone/copy/put", (("w", "2"),), "resp", path=UP + "/" + COPYF), end(),
            shell(SCRIPT_3), end()]
    trig = item("RegularIntervalTrigger", m_ignoreReferenceStartTime=False, m_minutes=0, m_seconds=900, m_startHour=0, m_startMinute=0, m_useAlarm=True, m_useIntervalVariable=False, m_useReferenceTimeVariable=False)
    m = dict(aiGenerated=0, breakpoints=[], disabledTimestamp=0, exportedActionBlocks=[], forceEvenIfNotEnabledTimestamp=0, isActionBlock=False, isExtra=False, isFavourite=False, lastEditedTimestamp=1797900000000,
             localVariables=[var("due"), var("resp"), var("again")], localVarsAlphabetical=True, loggingLevel=0, m_GUID=-1552220012226, m_actionList=acts, m_category="Uncategorized", m_completed=True,
             m_constraintList=[], m_description="", m_descriptionOpen=False, m_enabled=True, m_excludeLog=False, m_headingColor=0, m_isOrCondition=False, m_name="Clinic setup copy", m_triggerList=[trig])
    return json.dumps(dict(globalVariables=[], macro=m, macroExportVersion=1), ensure_ascii=False, indent=1)


# ------------------------------------------------------------------ the doors
def install(app, on_phone, admin):
    from flask import request, jsonify, make_response, redirect, abort   # noqa: PLC0415
    import phone_desk as D                           # noqa: PLC0415 -- who the phone is
    init()

    def key(what="copy:"):
        dev = D.current()
        return hmac.new((D._S["secret"] or "").encode(), (what + dev).encode(), hashlib.sha256).hexdigest() if dev and D._S["secret"] else ""

    def fold_key():
        """The Fold's own key: from a word made once, when its macro is first downloaded; a new word (act 'newkey') ends the old key."""
        c = con()
        try:
            w = kv(c, FOLD, "word")
        finally:
            c.close()
        return hmac.new((D._S["secret"] or "").encode(), ("copy:%s:%s" % (FOLD, w)).encode(), hashlib.sha256).hexdigest() if w and D._S["secret"] else ""

    def from_macro():
        """Which phone's macro speaks: its id, or ''."""
        given = request.headers.get("X-Phone-Token", "").encode()
        for ph, t in ((RECEPTION, key() if D.on() else ""), (FOLD, fold_key())):
            if on() and t and hmac.compare_digest(given, t.encode()):
                return ph
        return ""

    def nostore(d, code=200):
        r = jsonify(d)
        r.headers["Cache-Control"] = "no-store"
        return r, code

    def body(cap):
        src = next(iter(request.files.values())).stream if (request.mimetype or "").startswith("multipart/") and request.files else request.stream
        out = b""
        while len(out) <= cap:
            b = src.read(65536)
            if not b:
                break
            out += b
        return out

    def locked(fn):
        """fn(c) inside one write transaction."""
        c = con()
        try:
            c.execute("BEGIN IMMEDIATE")
            r = fn(c)
            c.execute("COMMIT")
            return r
        finally:
            c.close()

    @app.route("/portal/phone/copy/ask", methods=["POST"])
    def s1551_ask():
        ph = from_macro()
        if not ph:
            return nostore(dict(ok=False), 401)
        text, at = body(4000).decode("utf-8", "replace"), now()

        def do(c):
            t = at.strftime(FMT)
            put_kv(c, ph, "seen", t)
            if request.args.get("s") == "2":
                run = kv(c, ph, "run")
                return dict(way="shared-now") if run and kv(c, ph, "got") < run and (_hours(run, at) or 0) < 0.5 else {}
            m = re.match(r"acc (?!\{)([\w.$/:-]+)\s*$", text)                 # empty, or the words themselves: that phone does not tell it
            if m:
                put_kv(c, ph, "acc", "1" if "com.arlosoft.macrodroid" in m.group(1) else "0")
                put_kv(c, ph, "acc_at", t)
            return dict(way="copy-now") if due(c, ph, at) else {}
        out = locked(do)
        c = con()
        try:
            tell(c, ph, at)
        finally:
            c.close()
        return nostore(out)

    @app.route("/portal/phone/copy/report", methods=["POST"])
    def s1551_report():
        ph = from_macro()
        if not ph:
            return nostore(dict(ok=False), 401)
        r = read_report(body(100000).decode("utf-8", "replace"))
        if not (r["chosen"] or r["files"] or r["apps"] or r["model"]):
            return nostore(dict(ok=False), 400)

        def do(c):
            put_kv(c, ph, "report", json.dumps(r, ensure_ascii=False))
            put_kv(c, ph, "report_at", now().strftime(FMT))
            if not r["chosen"]:
                put_kv(c, ph, "note", "%s MacroDroid has no backup of its own yet" % now().strftime(FMT))
        locked(do)
        return nostore(dict(ok=True))

    @app.route("/portal/phone/copy/put", methods=["POST"])
    def s1551_put():
        ph = from_macro()
        if not ph:
            return nostore(dict(ok=False), 401)
        raw = body(MAX_BYTES)
        if len(raw) > MAX_BYTES or not raw.strip():
            return nostore(dict(ok=False, error="empty or too large"), 400)
        import phone_rec                             # noqa: PLC0415
        known = {supplier_key(): "{{PHONE_TOKEN}}", phone_rec.token_of(D.current()): "{{CLINIC_PHONE_KEY}}", key(): "{{COPY_KEY}}", fold_key(): "{{COPY_KEY}}", bank_key(): "{{BANK_SMS_KEY}}"}
        ok, said = locked(lambda c: take(c, ph, raw, known, now()))
        if ok and request.args.get("w") in ("1", "2"):
            locked(lambda c: put_kv(c, ph, "way", request.args["w"]))
        return nostore(dict(ok=ok, said=said), 200 if ok else 400)

    @app.route("/portal/phone/copy")
    def s1551_page():
        if not on_phone():
            return redirect("/portal/phone/copy/fold" if admin(request) else "/portal")
        r = make_response(PAGE)
        r.headers["Cache-Control"] = "no-store"
        return r

    @app.route("/portal/phone/copy/fold")
    def s1553_fold():
        if on_phone() or not admin(request):
            return redirect("/portal")
        r = make_response(PAGE.replace("Nightly copy of this phone's macros", "Your phone (Fold): the nightly copy of its macros").replace("/portal/phone/copy/file", "/portal/phone/copy/file?p=fold").replace("/portal/phone/copy/state", "/portal/phone/copy/state?p=fold")
                          .replace("Clinic_setup_copy_2.macro", "Clinic_setup_copy_Fold.macro").replace("<h2>2. Bring in the macro</h2>", "<h2>2. Bring in the macro</h2><p style=\"margin:0 0 10px\">Open this page on the Fold itself.</p>"))
        r.headers["Cache-Control"] = "no-store"
        return r

    @app.route("/portal/phone/copy/file")
    def s1551_file():
        fold = request.args.get("p") == "fold"
        if (on_phone() or not admin(request)) if fold else not on_phone():
            abort(403)
        ph = FOLD if fold else RECEPTION

        def do(c):
            put_kv(c, ph, "want", now().strftime(FMT))                                # the first copy is asked for at once
            if fold and not kv(c, ph, "word"):
                put_kv(c, ph, "word", secrets.token_hex(16))
        locked(do)
        r = make_response(macro_file(request.host_url.replace("http://", "https://").rstrip("/"), fold_key() if fold else key(), PRIV + "/files" if fold else UP))
        r.headers["Content-Type"] = "application/octet-stream"
        r.headers["Content-Disposition"] = 'attachment; filename="%s"' % ("Clinic_setup_copy_Fold.macro" if fold else "Clinic_setup_copy_2.macro")
        r.headers["Cache-Control"] = "no-store"
        return r

    @app.route("/portal/phone/copy/state")
    def s1551_state():
        ph = FOLD if request.args.get("p") == "fold" else RECEPTION
        if not admin(request) and (ph == FOLD or not on_phone()):
            return nostore(dict(ok=False), 403)
        c = con()
        try:
            g = lambda k: kv(c, ph, k)               # noqa: E731
            r, last = json.loads(g("report") or "{}"), _last(c, ph)
            d = dict(ok=True, seen=g("seen"), report=g("report_at"), got=g("got"), waiting=bool(g("want")), note=g("note"), names=json.loads(last["names"]) if last else [])
            if admin(request):
                try:
                    with open(SHELL % ph, "r", encoding="utf-8") as fh:
                        packed = {m["m_name"]: m for m in json.load(fh)["macroList"]}
                    now_ = {m["m_name"]: m for m in json.loads(last["body"])["macroList"]} if last else {}
                    d["packed_same"] = {k: k in now_ and _h(packed[k]) == _h(now_[k]) for k in packed}
                except (OSError, ValueError, KeyError):
                    d["packed_same"] = None
                d.update(media=r.get("media"), way=g("way"), made=g("made"), chosen=r.get("chosen", ""), files=r.get("files", []), apps=r.get("apps"), model=r.get("model", ""), android=r.get("android", ""), acc=g("acc"), acc_at=g("acc_at"), tries=g("tries"),
                         kept=c.execute("SELECT COUNT(*) FROM copy WHERE phone=?", (ph,)).fetchone()[0])
            return nostore(d)
        finally:
            c.close()

    @app.route("/portal/phone/copy/owner", methods=["POST"])
    def s1551_owner():
        if not admin(request):
            return nostore(dict(ok=False), 403)
        if request.headers.get("X-Desk") != "1":
            return nostore(dict(ok=False, error="bad_request"), 400)
        b = request.get_json(silent=True)
        b = b if isinstance(b, dict) else {}
        ph, t = b.get("phone"), now().strftime(FMT)
        if ph not in HAND:
            return nostore(dict(ok=False, error="which phone?"), 400)
        if b.get("act") == "now":
            locked(lambda c: put_kv(c, ph, "want", t))
        elif b.get("act") == "newkey" and ph == FOLD:                               # a lost phone: its key is dead from now
            locked(lambda c: put_kv(c, ph, "word", secrets.token_hex(16)))
        elif b.get("act") == "hand" and b.get("k") in dict(HAND[ph]):
            locked(lambda c: c.execute("INSERT OR REPLACE INTO hand VALUES (?,?,?)", (ph, b["k"], t)))
        elif b.get("act") == "unhand" and b.get("k") in dict(HAND[ph]):
            locked(lambda c: c.execute("DELETE FROM hand WHERE phone=? AND k=?", (ph, b["k"])))
        else:
            return nostore(dict(ok=False, error="bad_request"), 400)
        return nostore(dict(ok=True))


PAGE = r"""<!doctype html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>Nightly copy of this phone</title><style>
*{box-sizing:border-box}body{margin:0;background:#E9EDF1;color:#12181F;font:16px/1.45 "Segoe UI",Inter,system-ui,sans-serif}.bar{background:#14456E;color:#fff;padding:14px;font-weight:700}main{max-width:480px;margin:0 auto;padding:12px;display:flex;flex-direction:column;gap:12px}
section{background:#fff;border:1px solid #D3DAE0;border-radius:10px;padding:14px}h2{margin:0 0 8px;font-size:16px;color:#14456E}ol{margin:12px 0 0;padding-left:22px}li{margin-bottom:8px}a.b{display:flex;align-items:center;justify-content:center;min-height:52px;border-radius:10px;background:#14456E;color:#fff;font-weight:700;text-decoration:none}
.k{display:flex;gap:10px;padding:8px 0;border-top:1px solid #E6EAEE}.k:first-of-type{border:0}.k b{flex:none;width:22px;color:#5F6B76}.k.y b{color:#1E7A45}#n{margin:8px 0 0;color:#8A3B00}</style></head>
<body><div class=bar>Nightly copy of this phone's macros</div><main>
<section><h2>1. Remove the old one</h2><p style="margin:0">Only if MacroDroid already has a <b>Clinic setup copy</b>: press and hold it and delete it.</p></section>
<section><h2>2. Bring in the macro</h2><a class=b href="/portal/phone/copy/file" download>Download the macro</a><ol><li>In MacroDroid, press <b>Export/Import</b>, then under <b>Import</b> press <b>Storage</b> and choose <b>Clinic_setup_copy_2.macro</b>.</li><li>Save it. Leave every other macro as it is.</li></ol></section>
<section><h2>3. Check</h2><p style="margin:0 0 6px">In MacroDroid, press and hold <b>Clinic setup copy</b> and choose <b>Test macro</b>, or wait 15 minutes.</p><div class=k id=s1><b>○</b><span>The macro is talking to the server</span></div><div class=k id=s2><b>○</b><span>The list of files and apps on this phone has come</span></div><div class=k id=s3><b>○</b><span id=s3t>The macros were copied</span></div><p id=n hidden></p></section></main>
<script>(function(){function $(i){return document.getElementById(i);}function set(i,v){$(i).className='k'+(v?' y':'');$(i).firstChild.textContent=v?'✓':'○';}
function go(){if(document.hidden)return;fetch('/portal/phone/copy/state',{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.json();}).then(function(j){set('s1',j.seen);set('s2',j.report);set('s3',j.got);$('s3t').textContent='The macros were copied'+(j.names.length?': '+j.names.join(', '):'');$('n').hidden=!j.note||!!j.got;$('n').textContent=(j.note||'').slice(20);}).catch(function(){});}
go();setInterval(go,10000);document.addEventListener('visibilitychange',go);})();</script></body></html>"""


if __name__ == "__main__":
    init()
    c_ = con()
    print("PHONE_COPY %s: copies %d" % (KIT, c_.execute("SELECT COUNT(*) FROM copy").fetchone()[0]))
    c_.close()
