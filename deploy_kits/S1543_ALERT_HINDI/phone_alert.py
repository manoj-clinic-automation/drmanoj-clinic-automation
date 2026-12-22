"""phone_alert.py -- S1541 (the parent, S754, 22-Dec-2026; his Yes of 09:38). The reception phone's numbers, its loud alerts, and what he is told of it.

1 NUMBERS. The recorder names a file by the contact's saved name. MacroDroid tells the number and the name of every call as it ends (table `heard`); the pair is the phone's
  own word, so a recording under a saved name gets its number, and a waiting caller is cleared (calls_fresh.py). A name MacroDroid has not told: the Docterz patients and the
  suppliers, only when that name belongs to one number alone. Numbers of people he leaves alone are not kept.
2 MYOPERATOR'S OWN LINE. A number whose recordings end within TIGHT_S seconds of two different answered MyOperator calls is MyOperator's line, not a caller: left alone from then on.
3 LOUD ALERTS, spoken by the phone, at most one in two minutes, 9:00 to 20:30, never while it is in a call: somebody waits for a call back (10 minutes, again after 30) .
  a line he typed . a supplier's WhatsApp not sent (10 minutes, again after 60). Each has its switch; one switch over all.
4 HE IS TOLD: the recorder looks off (a MyOperator call answered on this phone, nothing recorded then or since) . nobody has the phone. Shivani is told at 16:00, on a day Alisha
  has not come, to punch out when she leaves (then the phone passes to Shavez).
Same store as phone_rec.py (phone_rec.db). Staff hear Hindi: in Roman letters, which any voice reads, or, once he says the phone has a
Hindi voice (switch al_hi, S1543), in Hindi script; an English voice would be silent on that. No number is ever printed."""
import datetime as dt
import os
import re
import sqlite3
import sys

CONSOLE_DB = os.environ.get("CC_CONSOLE_DB", "/root/wa/console.db")
FIN_DB = os.environ.get("FINANCE_DB", "/root/finance/finance.db")
FMT = "%Y-%m-%d %H:%M:%S"
FROM, TO = dt.time(9, 0), dt.time(20, 30)
TIGHT_S, TALK_S = 6, 20
SWITCHES = ("al_on", "al_call", "al_msg", "al_sup", "tell_unrec", "tell_nobody", "tell_eve")


# (Roman letters, Hindi script): the test; his line; callers waiting (one, more); supplier messages (one, more)
SAY = dict(test=("Yeh test hai. Reception phone ka alert chal raha hai.", "यह टेस्ट है। रिसेप्शन फ़ोन का अलर्ट चल रहा है।"),
           his=("Doctor sahab ka sandesh. ", "डॉक्टर साहब का संदेश। "),
           call1=("Reception. Ek mareez call back ka intezaar kar raha hai. Call Console kholiye.", "रिसेप्शन। एक मरीज़ कॉल बैक का इंतज़ार कर रहा है। कॉल कंसोल खोलिए।"),
           call=("Reception. %d mareez call back ka intezaar kar rahe hain. Call Console kholiye.", "रिसेप्शन। %d मरीज़ कॉल बैक का इंतज़ार कर रहे हैं। कॉल कंसोल खोलिए।"),
           sup1=("Reception. Supplier ko ek WhatsApp message nahi gaya. Phone dekhiye.", "रिसेप्शन। सप्लायर को एक व्हाट्सऐप मैसेज नहीं गया। फ़ोन देखिए।"),
           sup=("Reception. Supplier ko %d WhatsApp message nahi gaye. Phone dekhiye.", "रिसेप्शन। सप्लायर को %d व्हाट्सऐप मैसेज नहीं गए। फ़ोन देखिए।"))


def _R():
    import phone_rec                                 # noqa: PLC0415
    return phone_rec


def _warn(m):
    print("phone_alert S1541: %s" % m, file=sys.stderr)


def init():
    c = _R().con()
    try:
        c.execute("CREATE TABLE IF NOT EXISTS heard (norm TEXT NOT NULL, name TEXT NOT NULL, num TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY (num, norm, at))")
        c.execute("CREATE INDEX IF NOT EXISTS heard_norm ON heard(norm, at)")
        if "how" not in {r[1] for r in c.execute("PRAGMA table_info(rec)")}:
            c.execute("ALTER TABLE rec ADD COLUMN how TEXT NOT NULL DEFAULT ''")   # where a saved name's number came from: phone . list
    finally:
        c.close()


def is_on(c, k):
    return _R().kv(c, k, "1") == "1"


def hindi(c):
    """He has said the phone speaks with a Hindi voice."""
    return _R().kv(c, "al_hi") == "1"


def words(c, k, n=None):
    t = SAY[k + "1" if n == 1 else k][hindi(c)]
    return t % n if n is not None and n != 1 else t


# ------------------------------------------------------------------ 1 the numbers
def call_ended(c, body, at):
    """MacroDroid's 'number|name' of a call that has just ended. -> True when it is one (a run by the clock carries none)."""
    Q = _R()
    num, _, name = body.partition("|")
    num, name = Q.last10(num) if re.fullmatch(r"\s*[+\d][\d ()\-]{8,}\s*", num) else "", " ".join(name.split())[:80]
    if not num:
        return False
    if "{" in name or "[" in name or Q.last10(name) == num:
        name = ""
    Q.put_kv(c, "md_call", at.strftime(FMT))
    if Q.why_left(c.execute("SELECT * FROM name").fetchall(), name or num, num):
        return True                                  # his own, Dr Bhawna's, one he added, MyOperator's: the call is known to have ended, the number is not kept
    last = c.execute("SELECT at FROM heard WHERE num=? AND norm=? ORDER BY at DESC LIMIT 1", (num, Q.norm(name))).fetchone()
    if not last or at - dt.datetime.strptime(last["at"], FMT) > dt.timedelta(seconds=90):
        c.execute("INSERT OR IGNORE INTO heard VALUES (?,?,?,?)", (Q.norm(name), name, num, at.strftime(FMT)))
    return True


def _lists():
    """{normal name: {numbers}} of the Docterz patients (name; name and clinic ID) and the suppliers."""
    Q, out = _R(), {}

    def add(n, p):
        n, p = Q.norm(n), Q.last10(p)
        if n and p:
            out.setdefault(n, set()).add(p)
    for path, sql in ((CONSOLE_DB, "SELECT name, phone10, clinic_id FROM patients WHERE phone10<>''"), (FIN_DB, "SELECT vendor, phone, NULL FROM purchase_vendor_contact WHERE COALESCE(phone,'')<>''"),
                      (FIN_DB, "SELECT vendor, phone2, NULL FROM purchase_vendor_contact WHERE COALESCE(phone2,'')<>''")):
        try:
            k = sqlite3.connect("file:%s?mode=ro" % path, uri=True, timeout=5)
            try:
                for n, p, cid in k.execute(sql):
                    add(n, p)
                    if n and cid:
                        add("%s %s" % (n, cid), p)
            finally:
                k.close()
        except sqlite3.Error as ex:
            _warn("a list could not be read: %s" % type(ex).__name__)
    return out


def number_of(c, who, end, lists):
    """(number, 'phone' | 'list') of a saved name, or ('', '')."""
    n = _R().norm(who)
    if not n:
        return "", ""
    near = {r["num"] for r in c.execute("SELECT num FROM heard WHERE norm=? AND at>=? AND at<=?", (n, (end - dt.timedelta(minutes=2)).strftime(FMT), (end + dt.timedelta(minutes=5)).strftime(FMT)))}
    if len(near) == 1:
        return near.pop(), "phone"
    ever = {r["num"] for r in c.execute("SELECT DISTINCT num FROM heard WHERE norm=?", (n,))}
    if len(ever) == 1 and not near:
        return ever.pop(), "phone"
    if ever:
        return "", ""                                # the phone itself knows two people of that name
    got = lists().get(n) or set()
    return (next(iter(got)), "list") if len(got) == 1 else ("", "")


def fill(c, at):
    """The numbers of recordings under a saved name; those of the last three days are looked at again, the phone's word may come later."""
    Q, kept, n = _R(), [], 0

    def lists():
        if not kept:
            kept.append(_lists())
        return kept[0]
    for r in c.execute("SELECT key, at, who, secs, num, how FROM rec WHERE (num='' OR how='list') AND who<>'' AND at>=?", ((at - dt.timedelta(days=3)).strftime(FMT),)).fetchall():
        num, how = number_of(c, r["who"], dt.datetime.strptime(r["at"], FMT) + dt.timedelta(seconds=r["secs"] or 0), lists)
        if num and (num, how) != (r["num"], r["how"]):
            if Q.why_left(c.execute("SELECT * FROM name").fetchall(), r["who"], num) == "list":
                Q.forget(c, r["who"], num)           # left alone by its number, saved there under another name
                continue
            c.execute("UPDATE rec SET num=?, how=? WHERE key=?", (num, how, r["key"]))
            n += 1
    return n


# ------------------------------------------------------------------ 2 MyOperator's own line, and the recorder
def mo_calls(since):
    """[(start, end, talk seconds, agent)] of MyOperator's answered calls since a day; None when they cannot be read."""
    try:
        k = sqlite3.connect("file:%s?mode=ro" % CONSOLE_DB, uri=True, timeout=5)
        k.row_factory = sqlite3.Row
        try:
            import calls_fresh                       # noqa: PLC0415
            calls_fresh.overlay(k)
        except Exception as ex:                      # noqa: BLE001 -- the reading alone
            _warn("fresh calls: %s" % type(ex).__name__)
        try:
            out = []
            for r in k.execute("SELECT c.ended_at_ist e, c.total_duration d, c.customer_talk_duration t, COALESCE(ca.agent,'') a FROM calls c LEFT JOIN call_agent ca ON ca.join_key=c.join_key AND c.join_key<>'' "
                               "WHERE c.answered=1 AND COALESCE(c.category,'')<>'phone' AND substr(c.ended_at_ist,1,10)>=?", (since,)):
                end = dt.datetime.strptime(str(r["e"]).replace(" ", "T")[:19], "%Y-%m-%dT%H:%M:%S")
                d = int(float(r["d"] or 0))
                out.append((end - dt.timedelta(seconds=d), end, int(float(r["t"] or 0)) or d, r["a"]))
            return out
        finally:
            k.close()
    except Exception as ex:                          # noqa: BLE001
        _warn("MyOperator's calls: %s" % type(ex).__name__)
        return None


def own_line(c, at, mo):
    """A number whose recordings end with two different answered MyOperator calls: MyOperator's line. Its recordings go from the list of outside calls."""
    Q, n = _R(), 0
    for num, in c.execute("SELECT DISTINCT num FROM rec WHERE num<>'' AND how='' AND at>=?", ((at - dt.timedelta(days=6)).strftime(FMT),)).fetchall():
        if c.execute("SELECT 1 FROM name WHERE num=?", (num,)).fetchone():
            continue
        met = set()
        for r in c.execute("SELECT at, secs FROM rec WHERE num=? AND secs>0", (num,)).fetchall():
            s = dt.datetime.strptime(r["at"], FMT)
            e = s + dt.timedelta(seconds=r["secs"])
            met |= {x[1] for x in mo if abs((x[1] - e).total_seconds()) <= TIGHT_S and x[0] - dt.timedelta(seconds=5) <= s}
        if len(met) >= 2:
            c.execute("INSERT OR REPLACE INTO name VALUES (?,?,?,'myop',?)", (num, "Number", num, at.strftime(FMT)))
            for r in c.execute("SELECT key, at FROM rec WHERE num=?", (num,)).fetchall():
                Q.leave(c, r["key"], r["at"], "myop")
                c.execute("DELETE FROM rec WHERE key=?", (r["key"],))
                if os.path.exists(Q.path_of(r["key"])):
                    os.remove(Q.path_of(r["key"]))
                n += 1
    return n


def recorded(c, day):
    """[every start the phone's recorder wrote that day]"""
    return [dt.datetime.strptime(r[0], FMT) for q in ("rec", "leftout", "seen") for r in c.execute("SELECT at FROM %s WHERE at LIKE ?" % q, (day + "%",)).fetchall()]


def unrecorded(c, day, mo):
    """(times of MyOperator's calls answered on this phone, 20 s or more spoken, with nothing recorded; True when nothing at all was recorded since the first of them)"""
    li = _R().kv(c, "md_list")
    got = recorded(c, day)
    first = min([r[0] for q in ("rec", "leftout", "seen") for r in c.execute("SELECT MIN(at) FROM %s" % q).fetchall() if r[0]] or [""])   # S1543: before the oldest recording ever listed nothing is known
    out = []
    for s, e, talk, ag in mo or []:
        if s.date().isoformat() == day and ag.lower().startswith("reception") and talk >= TALK_S and li > (e + dt.timedelta(minutes=6)).strftime(FMT) \
                and s.strftime(FMT) >= _R().kv(c, "start") and e.strftime(FMT) >= first and not any(s - dt.timedelta(seconds=10) <= g <= e + dt.timedelta(seconds=10) for g in got):
            out.append(s)
    out.sort()
    return out, bool(out) and not any(g > out[0] for g in got)


# ------------------------------------------------------------------ 3 the loud alerts
def waiting_calls(at):
    """How many callers of today have waited 10 minutes or more, nobody having tried them and nobody calling them now; None when it cannot be read."""
    import call_list_page as LP                      # noqa: PLC0415
    import calls_console as CC                       # noqa: PLC0415
    op = CC._H.get("console_conn")
    conn = op() if op else None
    if conn is None:
        return None
    try:
        n, day = 0, at.strftime("%Y-%m-%d")
        for r in LP.waiting(conn, at):
            t = str(r.get("sort") or "")
            m = re.search(r"(\d\d:\d\d)", " ".join(str(x.get("t_h") or "") for x in ((r.get("line") or {}).get("chain") or [])[-1:]) or t)
            if (r.get("day") or day) == day and not r.get("busy") and not r.get("tries") and m and (at - dt.datetime.strptime("%s %s" % (day, m.group(1)), "%Y-%m-%d %H:%M")).total_seconds() >= 600:
                n += 1
        return n
    finally:
        conn.close()


def unsent(at):
    """How many supplier WhatsApps of today have stood 10 minutes or more, not sent."""
    k = sqlite3.connect("file:%s?mode=ro" % FIN_DB, uri=True, timeout=5)
    try:
        cut = (at - dt.timedelta(minutes=10)).strftime("%Y-%m-%dT%H:%M:%S")
        return sum(1 for (q,) in k.execute("SELECT queued_at FROM supplier_msg WHERE status IN ('queued','failed') AND kind NOT IN ('check','test') AND substr(queued_at,1,10)=?", (at.date().isoformat(),))
                   if str(q).replace(" ", "T")[:19] <= cut)
    finally:
        k.close()


def said_since(c, k, at, minutes):
    v = _R().kv(c, "said_" + k)
    return bool(v) and at - dt.datetime.strptime(v, FMT) < dt.timedelta(minutes=minutes)


def next_line(c, at, calls=waiting_calls, sup=unsent):
    """The one line to speak now, or ''. What is spoken is marked; what cannot be read is silent."""
    Q = _R()
    if Q.kv(c, "al_test"):
        Q.put_kv(c, "al_test", "")
        Q.put_kv(c, "al_tested", at.strftime(FMT))
        return words(c, "test")
    if not is_on(c, "al_on"):
        return ""
    m, t = Q.kv(c, "al_text"), Q.kv(c, "al_text_at")
    if m and is_on(c, "al_msg"):
        Q.put_kv(c, "al_text", "")
        if at - dt.datetime.strptime(t, FMT) < dt.timedelta(minutes=30):
            Q.put_kv(c, "al_text_said", at.strftime(FMT))
            return words(c, "his") + m
    if not (FROM <= at.time() <= TO):
        return ""
    for k, gap, fn in (("call", 30, calls), ("sup", 60, sup)):
        if not is_on(c, "al_" + k) or said_since(c, k, at, gap):
            continue
        try:
            n = fn(at)
        except Exception as ex:                      # noqa: BLE001
            _warn("%s: %s" % (k, type(ex).__name__))
            continue
        if n:
            Q.put_kv(c, "said_" + k, at.strftime(FMT))
            return words(c, k, n)
    return ""


# ------------------------------------------------------------------ 4 the notices
def tell(c, push, at):
    """Once a day each. push(login, payload) -> (sent, failed)."""
    Q, day, n = _R(), at.date().isoformat(), 0

    def send(k, who, title, body, url):
        if Q.kv(c, k) == day:
            return 0
        try:
            if (push(who, {"title": title, "body": body, "url": url, "tag": "s1541-" + k, "ttl": 7200, "requireInteraction": False, "renotify": True}) or (0, 0))[0] > 0:
                Q.put_kv(c, k, day)
                return 1
        except Exception as ex:                      # noqa: BLE001
            _warn("push: %s" % type(ex).__name__)
        return 0
    if is_on(c, "tell_unrec") and dt.time(9) <= at.time() <= dt.time(21):
        u, off = unrecorded(c, day, mo_calls(day))
        if off:
            n += send("unrec_told", "manoj", "The reception phone may not be recording", "Nothing recorded since a call at %s." % u[0].strftime("%H:%M").lstrip("0"), "/portal/phone/owner")
    try:
        import phone_desk as D                       # noqa: PLC0415
        import calls_console as CC                   # noqa: PLC0415
        import presence as PR                        # noqa: PLC0415
        if not D.on() or not D.current() or PR.clinic_closed(CC, day):
            return n
        got = D.punches(day)
        if got is None or D.machine_down(at, got):
            return n                                 # the machine is not to be relied on now: nobody is judged by it
        h = D.state(at)["holder"]
        if is_on(c, "tell_nobody") and dt.time(9, 15) <= at.time() <= dt.time(19, 30):
            if h:
                Q.put_kv(c, "nobody_from", "")
            elif not Q.kv(c, "nobody_from").startswith(day):
                Q.put_kv(c, "nobody_from", at.strftime(FMT))
            if not h and at - dt.datetime.strptime(Q.kv(c, "nobody_from"), FMT) >= dt.timedelta(minutes=15):
                n += send("nobody_told", "manoj", "Nobody has the reception phone", "Nobody on the list is punched in now.", "/portal/phone/owner")
        if is_on(c, "tell_eve") and dt.time(16) <= at.time() < dt.time(18) and got[0].get("shivani") and h == "shivani" and not got[0].get("alisha"):
            n += send("eve_told", "shivani", "जाते समय punch out कीजिए", "आज Alisha नहीं आई हैं। आपके punch out के बाद phone Shavez को मिलेगा।", "/portal")
    except Exception as ex:                          # noqa: BLE001
        _warn("who has the phone: %s" % type(ex).__name__)
    return n


def work(c, push, at):
    """From phone_rec.work, every three minutes."""
    n = 0
    mo = mo_calls((at - dt.timedelta(days=6)).date().isoformat())
    for f in (lambda: own_line(c, at, mo) if mo else 0, lambda: fill(c, at), lambda: tell(c, push, at)):
        try:
            n += f()
        except Exception as ex:                      # noqa: BLE001 -- one part alone
            _warn("work: %s" % type(ex).__name__)
    return n


def data(c, day):
    """For his page."""
    Q = _R()
    mo = mo_calls(day)
    u = unrecorded(c, day, [x for x in mo if x[0].date().isoformat() == day])[0] if mo else []
    return dict({k: is_on(c, k) for k in SWITCHES}, al_hi=hindi(c), unrec=[t.strftime("%H:%M").lstrip("0") for t in u], md_call=Q.kv(c, "md_call"), tested=Q.kv(c, "al_tested"), testing=bool(Q.kv(c, "al_test")),
                text=Q.kv(c, "al_text"), text_said=Q.kv(c, "al_text_said"))


def owner_do(c, b, at):
    """(ok, what to say) or None when the word is not one of these."""
    Q, act = _R(), str(b.get("act") or "")
    if act in SWITCHES:
        Q.put_kv(c, act, "1" if b.get("on") else "0")
        return True, "Saved."
    if act == "al_hi":                               # changed, and heard at once
        Q.put_kv(c, "al_hi", "1" if b.get("on") else "0")
        Q.put_kv(c, "al_test", "1")
        return True, "Saved. A test will be spoken within two minutes, if the phone is not in a call."
    if act == "al_test":
        Q.put_kv(c, "al_test", "1")
        return True, "The phone will speak within two minutes, if it is not in a call."
    if act == "al_say":
        t = " ".join(re.sub(r"[{}\[\]|]", " ", str(b.get("text") or "")).split())[:160]
        if not t:
            return False, "Write the line to be spoken."
        if not is_on(c, "al_on") or not is_on(c, "al_msg"):
            return False, "Loud alerts are off."
        Q.put_kv(c, "al_text", t)
        Q.put_kv(c, "al_text_at", at.strftime(FMT))
        return True, "It will be spoken within two minutes, if the phone is not in a call."
    return None
