#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1632.py -- the walk of kit S1632_DOCTOR_MAILS (the parent, S777, 25-Dec-2026). Made-up Gmail, made-up files, a temporary
database: nothing of the box is read or written, Google is never asked.

  python3 walk_s1632.py <folder holding doctor_core.py and doctor_probe.py>

Proves: before its time a mail is not judged; after it, a mail of today is ok and one of yesterday only is not; Gmail not connected
or refusing = an error, no rows; only ids and dates are asked for (fields=internalDate, format=minimal), Trash included, the lab's
sender excluded; doctor_core's check 'mails' turns each missing mail into one S2 finding, reads an error, a missing part and a stale
part as 'cannot read'; the check is registered, runs through run_all and has its name on the card. On the LIVE files it goes red.
"""
import datetime as dt
import importlib.util
import json
import os
import shutil
import sqlite3
import sys
import tempfile

SRC = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.getcwd()
TMP = tempfile.mkdtemp(prefix="walk_s1632_")
PASS, TOTAL = [0], [0]
OUT = os.path.join(TMP, "logs", "doctor_probe.json")
os.environ.update(PROBE_OUT=OUT, DOCTOR_PROBE=OUT, DOCTOR_DB=os.path.join(TMP, "finance.db"))


def ck(label, ok, more=""):
    TOTAL[0] += 1
    if ok:
        PASS[0] += 1
        print("  ok   %s" % label)
    else:
        print("  FAIL %s %s" % (label, more))


def load(name):
    p = os.path.join(SRC, name + ".py")
    spec = importlib.util.spec_from_file_location(name + "_w", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


IST = dt.timedelta(hours=5, minutes=30)


def ms(t):                                                       # an IST datetime -> Gmail's internalDate (ms, UTC)
    return str(int(((t - IST) - dt.datetime(1970, 1, 1)).total_seconds() * 1000))


class FakeGmail(object):
    """Messages by query word; records every address asked."""
    def __init__(self, box, token="tok", boom=False):
        self.box, self.token, self.boom, self.asked = box, token, boom, []

    def access_token(self):
        return self.token

    def _get(self, url, at):
        self.asked.append(url)
        if self.boom:
            raise RuntimeError("Gmail answered 401 (invalid_grant)")
        if "/messages/" in url:
            mid = url.split("/messages/")[1].split("?")[0]
            return {"internalDate": self.box_ids[mid]}
        import urllib.parse
        q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get("q", [""])[0]
        hits = []
        for word, times in self.box.items():
            if word in q:
                hits += times
        return {"messages": [{"id": "m%d" % (abs(hash((q, t))) % 10 ** 8)} for t in hits]} if hits else {}



def gmail(box, **kw):
    g = FakeGmail(box, **kw)
    g.box_ids = {}
    real_get = g._get

    def _get(url, at):
        r = real_get(url, at)
        if "messages" in r and "/messages/" not in url:
            import urllib.parse
            q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query).get("q", [""])[0]
            hits = []
            for word, times in box.items():
                if word in q:
                    hits += times
            for m, t in zip(r["messages"], hits):
                g.box_ids[m["id"]] = ms(t)
        return r
    g._get = _get
    return g


print("A  doctor_probe.py --mails")
try:
    P = load("doctor_probe")
except Exception as ex:                                          # noqa: BLE001
    P = None
    print("  (could not load doctor_probe.py: %s)" % ex)
has = P is not None and hasattr(P, "mails")
ck("the --mails part is there", has)
day = dt.datetime(2026, 12, 26)
if has:
    noon = day.replace(hour=12)
    rows, err = P.mails(noon, gmail({}))
    ck("12:00, nothing yet: every mail 'not due yet', none judged", not err and len(rows) == 3 and all(r["ok"] for r in rows)
       and all(r["why"] == "not due yet" for r in rows), repr(rows))
    box = {"Daily Clinic Report": [day.replace(hour=11, minute=39)],
           '"Clinic Accounts"': [day.replace(hour=11, minute=53) - dt.timedelta(days=1)],
           "UPI reconciliation": [day.replace(hour=12, minute=4), day.replace(hour=12, minute=4) - dt.timedelta(days=1)]}
    g = gmail(box)
    rows, err = P.mails(day.replace(hour=14), g)
    st = {r["name"]: (r["ok"], r["came"]) for r in rows}
    ck("14:00: the report and UPI came today -> ok, with the time they came",
       st.get("Daily Clinic Report") == (True, "2026-12-26 11:39:00") and st.get("UPI reconciliation") == (True, "2026-12-26 12:04:00"), repr(st))
    ck("14:00: the accounts mail only yesterday -> not ok, 'has not come by 13:15'",
       st.get("Clinic Accounts daily", (None,))[0] is False and any("13:15" in r["why"] for r in rows if r["name"] == "Clinic Accounts daily"), repr(rows))
    lists = [u for u in g.asked if "/messages?" in u]
    gets = [u for u in g.asked if "/messages/" in u]
    ck("the lists: Trash included, the last 3 days, the lab's sender excluded, ids only",
       lists and all("includeSpamTrash=true" in u and "newer_than%3A3d" in u and "nkpathology" in u and "fields=messages%2Fid" in u for u in lists), lists[:1])
    ck("each message: its date only (format=minimal, fields=internalDate) -- never a body or a snippet",
       gets and all("format=minimal" in u and "fields=internalDate" in u and "full" not in u and "raw" not in u for u in gets), gets[:1])
    ck("only mails from the account itself are asked for", lists and all("from%3Adrmka.ortho%40gmail.com" in u for u in lists), lists[:1])
    d = json.load(open(OUT))
    ck("written to doctor_probe.json beside the sites and self-tests", "mails" in d and d["mails"]["rows"] and d["mails"]["at"] == "2026-12-26 14:00:00")
    d["sites"] = {"at": "x", "rows": []}
    json.dump(d, open(OUT, "w"))
    rows, err = P.mails(day.replace(hour=14), gmail({}, token=None))
    ck("Gmail not connected: an error, no rows", rows == [] and "not connected" in err, repr(err))
    ck("... and the other parts of the file are kept", "sites" in json.load(open(OUT)))
    rows, err = P.mails(day.replace(hour=14), gmail({}, boom=True))
    ck("Gmail refusing: an error in words, no rows, no number in it", rows == [] and "401" in err and not any(c.isdigit() and len(c) > 5 for c in err.split()), repr(err))
else:
    for _ in range(9):
        ck("the --mails part", False)

print("B  doctor_core.py check 'mails'")
try:
    C = load("doctor_core")
except Exception as ex:                                          # noqa: BLE001
    C = None
    print("  (could not load doctor_core.py: %s)" % ex)
hc = C is not None and hasattr(C, "check_mails")
ck("the check is there and registered", hc and any(n == "mails" for n, _f in C.CHECKS))
if hc:
    t = day.replace(hour=14, minute=10)
    json.dump({"mails": {"at": "2026-12-26 13:47:00", "kit": "S1632", "error": "", "rows": [
        {"name": "Daily Clinic Report", "ok": True, "due": "13:00", "came": "2026-12-26 11:39:00", "why": ""},
        {"name": "Clinic Accounts daily", "ok": False, "due": "13:15", "came": None, "why": "today's has not come by 13:15"},
        {"name": "UPI reconciliation", "ok": True, "due": "13:30", "came": "2026-12-26 12:04:00", "why": ""}]}}, open(OUT, "w"))
    items, src = C.check_mails(t)
    ck("one missing mail -> one S2 finding for the clinic, keyed by the mail", len(items) == 1 and items[0]["severity"] == "S2"
       and items[0]["key"] == "mail Clinic Accounts daily" and items[0]["project"] == "parent" and "13:15" in items[0]["evidence"], repr(items))
    ck("its source time is the probe's", src == "2026-12-26 13:47:00", src)

    def blind(d, tt=t):
        json.dump(d, open(OUT, "w"))
        try:
            C.check_mails(tt)
            return False
        except C.Blind:
            return True
    ck("Gmail's error -> 'cannot read' (Blind), not 'all clear'", blind({"mails": {"at": "2026-12-26 13:47:00", "error": "RuntimeError: x", "rows": []}}))
    ck("the part not written yet -> Blind", blind({"sites": {}}))
    ck("the part older than 3 hours -> Blind", blind({"mails": {"at": "2026-12-26 09:47:00", "error": "", "rows": []}}))
    json.dump({"mails": {"at": "2026-12-26 13:47:00", "kit": "S1632", "error": "", "rows": [
        {"name": "Clinic Accounts daily", "ok": False, "due": "13:15", "came": None, "why": "today's has not come by 13:15"}]}}, open(OUT, "w"))
    con = sqlite3.connect(os.path.join(TMP, "finance.db"))
    said = C.run_all(con, t, only=("mails",))
    r = con.execute("SELECT key, severity, state FROM clinic_finding WHERE \"check\"='mails'").fetchall()
    ck("through run_all: the finding stands open", r == [("mail Clinic Accounts daily", "S2", "open")], repr((said, r)))
    json.dump({"mails": {"at": "2026-12-26 14:47:00", "kit": "S1632", "error": "", "rows": [
        {"name": "Clinic Accounts daily", "ok": True, "due": "13:15", "came": "2026-12-26 14:20:00", "why": ""}]}}, open(OUT, "w"))
    C.run_all(con, t.replace(hour=14, minute=55), only=("mails",))
    r = con.execute("SELECT state FROM clinic_finding WHERE \"check\"='mails'").fetchall()
    ck("the mail comes late: the finding closes by itself", r and r[0][0] == "fixed", repr(r))
    con.close()
    ck("the card names the check", "mails:'The daily report mails'" in open(os.path.join(SRC, "doctor_core.py"), encoding="utf-8").read())
else:
    for _ in range(9):
        ck("the check 'mails'", False)

shutil.rmtree(TMP, ignore_errors=True)
print("RESULT walk_s1632 %d/%d" % (PASS[0], TOTAL[0]))
