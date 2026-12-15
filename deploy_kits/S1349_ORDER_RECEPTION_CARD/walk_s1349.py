#!/usr/bin/env python3
"""S1349_ORDER_RECEPTION_CARD walk. python walk_s1349.py <finance dir under test> <finance.db copy>
Each case is a fresh process on its own copy of the database; the sign-in is stubbed (porders._auth answers as a sender, or with an error)."""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile

FIN, DB = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
PROBE = r'''
import json, os, sqlite3, sys
FIN, DB, MODE = sys.argv[1:4]
sys.path.insert(0, FIN); os.chdir(FIN)
import flask
import porders, order_sheet as OS
import porders_s454 as S
con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
if MODE == "deny":
    porders._auth = lambda: (None, None, None, (flask.jsonify(ok=False, error="login"), 401))
else:
    porders._auth = lambda: (dict(user="shivani"), con, "sender", None)
if MODE == "fake":
    OS.wa_plan = lambda c: ([{"vendor": "AAA"}, {"vendor": "BBB"}, {"vendor": "CCC"}], [{"vendor": "DDD"}], [{"vendor": "EEE"}])
if MODE == "fake2":
    OS.wa_plan = lambda c: ([{"vendor": "AAA"}, {"vendor": "BBB"}], [], [{"vendor": "DDD"}, {"vendor": "EEE"}])
if MODE == "fault":
    def boom(c):
        raise RuntimeError("walk: made to fail")
    OS.wa_plan = boom
if MODE == "frozen":
    con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('order.freeze', ?)", (json.dumps(dict(at="2026-12-15T05:00:00", reason="walk")),)); con.commit()
fn = getattr(S, "api_reception_card_s1349", None)
app = flask.Flask("w")
with app.test_request_context("/finance/porders/api/reception_card"):
    if fn is None:
        print("JSON:" + json.dumps(dict(missing=True))); sys.exit(0)
    tc0 = con.total_changes
    rv = fn()
    if isinstance(rv, tuple):
        body, code = rv[0], rv[1]
    else:
        body, code = rv, 200
    j = body.get_json()
    c = S.counts(con) if MODE in ("plain", "frozen") else {}
    print("JSON:" + json.dumps(dict(code=code, j=j, counts=c, changes=con.total_changes - tc0,
                                    vendors=[e["vendor"] for e in OS.entries(con)] if MODE == "plain" else [])))
'''
R = []
def check(name, ok, detail=""):
    R.append(bool(ok)); print("%-4s %s %s" % ("OK" if ok else "RED", name, detail))


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def probe(mode):
    d = tempfile.mkdtemp(prefix="w1349_")
    db = os.path.join(d, "finance.db"); shutil.copy(DB, db)
    env = dict(os.environ, ORDER_PUSH_STUB=os.path.join(d, "stub.jsonl"))
    m0 = md5(db)
    p = subprocess.run([sys.executable, "-B", "-c", PROBE, FIN, db, mode], capture_output=True, text=True, timeout=300, env=env)
    m1 = md5(db)
    shutil.rmtree(d, ignore_errors=True)
    for ln in p.stdout.splitlines():
        if ln.startswith("JSON:"):
            r = json.loads(ln[5:]); r["same_db"] = (m0 == m1); return r
    return {"error": (p.stderr or p.stdout)[-300:]}


KEYS = {"ok", "kit", "day", "url_home", "url_order", "url_scan", "url_late", "send_wa", "send_call", "scan", "late", "frozen"}
a = probe("plain"); j = a.get("j") or {}; c = a.get("counts") or {}
check("R1 the card answers 200 with exactly its keys, every count a whole number", a.get("code") == 200 and set(j) == KEYS
      and all(isinstance(j.get(k), int) for k in ("send_wa", "send_call", "scan", "late")), str(a.get("error") or j)[:200])
check("R2 the counts are her own screens' counts: WhatsApp + call = 'Order karna hai', scan = 'Bill scan karna hai', late = the call row",
      j and c and j.get("send_wa", -1) + j.get("send_call", -1) == c.get("order") and j.get("scan") == c.get("scan") and j.get("late") == c.get("late"),
      "card %s/%s/%s/%s home %s" % (j.get("send_wa"), j.get("send_call"), j.get("scan"), j.get("late"), c))
check("R3 nothing is written (no change on the connection; the database file unchanged)", a.get("changes") == 0 and a.get("same_db"), "changes=%s" % a.get("changes"))
check("R8 the links are her pages", j.get("url_order") == "/finance/porders/s454/order" and j.get("url_scan") == "/finance/porders/s454/scan"
      and j.get("url_late") == "/finance/porders/s454/late" and j.get("url_home") == "/finance/porders", "")
txt = json.dumps(j)
check("R7 no supplier name and no phone number in the answer", not re.search(r"\d{10}", txt) and not any(v and v in txt for v in (a.get("vendors") or [])), "")
f = probe("fake"); fj = f.get("j") or {}
check("R9a WhatsApp counts the queue only (3 of 3+1+1)", fj.get("send_wa") == 3, str(fj.get("send_wa")))
check("R9b call counts the ones with no WhatsApp number AND the withdrawn ones (1+1)", fj.get("send_call") == 2, str(fj.get("send_call")))
g = probe("fake2"); gj = g.get("j") or {}
check("R9c a day where the only calls are WhatsApps withdrawn after handing over (2): call = 2", gj.get("send_call") == 2 and gj.get("send_wa") == 2, "%s/%s" % (gj.get("send_wa"), gj.get("send_call")))
z = probe("frozen"); zj = z.get("j") or {}
check("R4 ordering held: frozen true, nothing to send", zj.get("frozen") is True and zj.get("send_wa") == 0 and zj.get("send_call") == 0, str(zj)[:160])
x = probe("fault"); xj = x.get("j") or {}
check("R6 a count that cannot be read is null; the others still answer", x.get("code") == 200 and xj.get("send_wa") is None and xj.get("send_call") is None
      and isinstance(xj.get("scan"), int) and isinstance(xj.get("late"), int), str(xj)[:160])
n = probe("deny")
check("R5 not signed in: the sign-in's own refusal, no counts", n.get("code") == 401 and "send_wa" not in (n.get("j") or {}), str(n)[:120])
print("WALK %d/%d %s" % (sum(R), len(R), "GREEN" if all(R) else "RED"))
sys.exit(0 if all(R) else 1)
