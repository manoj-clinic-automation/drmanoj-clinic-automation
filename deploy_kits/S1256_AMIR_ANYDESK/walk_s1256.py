#!/usr/bin/env python3
# walk_s1256.py <layout dir> <finance.db COPY> -- S1256's walk on a COPY (changed by the walk). "OK/FAIL name", "WALK n/m", "FAILS k".
import datetime as dt
import os
import sqlite3
import sys

LAY, DB = sys.argv[1], sys.argv[2]
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path = [p for p in sys.path if os.path.abspath(p or ".") != _HERE]
sys.path.insert(0, LAY)
for extra in ["/root/shared", "/root/marg_ingest"] + os.environ.get("WALK_EXTRA_PATH", "").split(":"):
    if extra and os.path.isdir(extra):
        sys.path.insert(1, extra)
RES = []


def case(name, ok, why=""):
    RES.append(bool(ok))
    print(("OK %s" % name) if ok else ("FAIL %s: %s" % (name, why)))


from flask import Flask                                         # noqa: E402
import amir_day as A                                            # noqa: E402
import amir_visit as V                                          # noqa: E402

con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
A._db = lambda: con
A._require = lambda *a, **k: ({"user": "amir", "username": "amir"}, None)
app = Flask("walk1256")
T = dt.date.today()
D0 = max(T, dt.date(2026, 12, 13)).isoformat()
D1 = (dt.date.fromisoformat(D0) + dt.timedelta(days=1)).isoformat()


def st(day):
    with app.test_request_context("/"):
        S = A.state(con, day, "amir")
        return S, A._step1(S), A._step2(S), A._step7(S)


# F1 -- the punch step offers 'AnyDesk se kaam'
S, h1, h2, h7 = st(D0)
case("F1_anydesk_choice", "name=punch value=remote" in h1, "no AnyDesk button")
# F2 -- the answer is recorded as 'remote'
con.execute("DELETE FROM amir_step_log WHERE day IN (?,?)", (D0, D1))
con.commit()
A._today = lambda: D0
try:
    with app.test_request_context("/finance/amir/step/1", method="POST", data={"tick": "1", "punch": "remote", "go": "1"}):
        try:
            A.step(1)
        except Exception:                                       # noqa: BLE001 -- the redirect needs the blueprint; the write is before it
            pass
except Exception as e:                                          # noqa: BLE001
    print("   step(1) raised: %s" % str(e)[:120])
r = con.execute("SELECT note FROM amir_step_log WHERE day=? AND step=1 ORDER BY id DESC LIMIT 1", (D0,)).fetchone()
case("F2_remote_recorded", r is not None and r[0] == "remote", "step-1 note %r" % (r[0] if r else None,))
if r is None or r[0] != "remote":                                # the later cases need the AnyDesk day on the copy
    con.execute("INSERT INTO amir_step_log (day, step, done_at, by_user, note, replaces) VALUES (?,1,?,?,?,NULL)", (D0, D0 + "T09:00:00", "walk", "remote"))
# two live bills first carried on the AnyDesk day
bills = [x[0] for x in con.execute("SELECT b.id FROM purchase_bill b WHERE EXISTS (SELECT 1 FROM purchase_export e WHERE e.superseded_by IS NULL AND "
                                   "(e.md5=b.bw_md5 OR e.md5=b.sw_md5)) ORDER BY b.id DESC LIMIT 2").fetchall()]
con.execute("UPDATE purchase_bill SET first_seen_day=? WHERE id IN (%s)" % ",".join("?" * len(bills)), [D0] + bills)
con.commit()
# F3 -- on the AnyDesk day nothing is asked about the register
S, h1, h2, h7 = st(D0)
pend = {int(x["id"]) for x in (getattr(S, "s1256_register", []) or [])}
case("F3_nothing_on_anydesk_day", set(bills) <= pend and "s1256reg" not in h2,
     "the walk's bills pending %s (of %d), card on the AnyDesk day %s" % (set(bills) <= pend, len(pend), "s1256reg" in h2))
# F4 -- the next desk day: the card on Bill entry with both bills, and Band's undone list names it
con.execute("INSERT INTO amir_step_log (day, step, done_at, by_user, note, replaces) VALUES (?,1,?,?,?,NULL)", (D1, D1 + "T08:15:00", "walk", "punched"))
con.commit()
S, h1, h2, h7 = st(D1)
case("F4_card_on_desk_day", "s1256reg" in h2 and h2.count("AnyDesk ") >= 2 and "Register mein Marg number" in h7,
     "card %s, Band line %s" % ("s1256reg" in h2, "Register mein Marg number" in h7))
# F5 -- one tap 'Register mein likh diya' clears it
allp = [int(x["id"]) for x in (getattr(S, "s1256_register", []) or [])]   # the copy may hold today's real bills too
with app.test_request_context("/"):
    A._s494_tap(con, "amir", "s1256reg:" + ",".join(str(b) for b in allp))
S, h1, h2, h7 = st(D1)
case("F5_tap_clears", "s1256reg" not in h2 and not (getattr(S, "s1256_register", None) or []), "still listed %d" % len(getattr(S, "s1256_register", []) or []))
# F6 -- the visit report says AnyDesk
rep = dict(day=D0, start=D0 + "T09:00:00", band="", last=D0 + "T09:20:00", punch="remote", done=[], left=[], history=[])
t = V.wa_text(rep)
case("F6_report_anydesk", "(AnyDesk)" in t.splitlines()[0] and "AnyDesk" in V.push_title(rep), "head %r" % t[:40])
# F7 -- switched off: no AnyDesk choice
offd = os.path.join(LAY, "_off")
os.makedirs(offd, exist_ok=True)
open(os.path.join(offd, "S1256_OFF"), "w").write("walk")
S, h1, h2, h7 = st(D0)
os.remove(os.path.join(offd, "S1256_OFF"))
case("F7_off_is_old", "name=punch value=remote" not in h1 and hasattr(A, "_step1_before_s1256"), "button while off")
con.close()
print("WALK %d/%d" % (sum(RES), len(RES)))
print("FAILS %d" % (len(RES) - sum(RES)))
