"""walk_s1709.py -- S1709_PACKS_FIT (S1708's walk + W13: rows on one line, the bundles folded, Sent so far the last two) (the parent, S809, 29-Dec-2026). Mounts the packs.py found in $FIN on a Flask app, signed in
as the owner, on $DB (a COPY of finance.db). Never sends mail (PACKS_MAIL_STUB) nor WhatsApp (the after-send hook is stubbed).
  W1-W4  the page: the one-screen layout, every old section still on it, /finance/packs/old the page as it was
  W5-W6  the state: each send's files, Amir's payments
  W7-W12 batches (needs the month's real files on this machine; on a machine without them they are SKIPPED and said so)
Prints 'N of M green'. On the live (old) files W1-W3, W5, W6 and the batch checks go red -- the control."""
import importlib.util, json, os, sqlite3, sys, tempfile
FIN, DB = os.environ["FIN"], os.environ["DB"]
sys.path[:0] = [FIN, os.path.join(os.path.dirname(FIN), "shared")]
os.environ.setdefault("FINANCE_DB", DB); os.environ["FINANCE_ALLOW_HEADER_AUTH"] = "1"; os.environ["FINANCE_DEV_USER"] = "manoj"   # the copy, signed in as the owner by header (walk only)
stub = tempfile.mkdtemp(prefix="w1707_mail_")
os.environ["PACKS_MAIL_STUB"] = stub
R = []
def ok(n, c, why=""):
    R.append((n, bool(c))); print(("green " if c else "RED   ") + n + ("" if c else "  " + str(why)[:200]))
from flask import Flask
spec = importlib.util.spec_from_file_location("packs", os.path.join(FIN, "packs.py"))
P = importlib.util.module_from_spec(spec); sys.modules["packs"] = P; spec.loader.exec_module(P)
app = Flask("w1707"); app.secret_key = "w"
def db():
    c = sqlite3.connect(DB, timeout=30); c.row_factory = sqlite3.Row; return c
P.init(app, db, lambda *a, **k: (dict(user="manoj", role="checker", roles=["checker"]), None), unit="packs")
P._require = lambda *a, **k: (dict(user="manoj", role="checker", roles=["checker"]), None)   # an import above may have re-mounted packs with the server's own gate
P._db = db
P.s1289_after_send = lambda con, month: []
cl = app.test_client(); cl.environ_base.update(HTTP_X_CLINIC_USER="manoj", HTTP_X_CLINIC_ROLE="checker")
M = os.environ.get("MONTH", "2026-11")
# ------------------------------------------------------------------ the page
r = cl.get("/finance/packs?month=" + M); h = r.get_data(as_text=True)
ok("W1 the page opens", r.status_code == 200, r.status_code)
ok("W2 the one-screen layout: the strip, the table, Sent so far, Needs you now", all(x in h for x in ('body class="v2"', 'id="v2rows"', 'id="v2sent"', 'id="v2need"', 'onclick="v2Send()"')))
old_ids = ["d_pack", "d_cad", "d_gst", "d_wa", "d_lanes", "d_shelf", "d_cards", "d_amir", "d_chk", "d_pw", "topcard", "upcard", 'id="m"']
ok("W3 every section of the old page still on it (folded)", all(("id=\"%s\"" % i if not i.startswith("id=") else i) in h for i in old_ids), [i for i in old_ids if i not in h])
r2 = cl.get("/finance/packs/old?month=" + M); h2 = r2.get_data(as_text=True)
ok("W4 /finance/packs/old is the page as it was", r2.status_code == 200 and 'id="topcard"' in h2 and 'id="v2rows"' not in h2, r2.status_code)
ok("W13 rows on one line, the four bundles folded into one row that opens, Sent so far the last two batches", all(x in h for x in ("table-layout:fixed", "function v2Exp(", 'id:"bundles"', "bt.slice(-2)", "<colgroup>")))
# ------------------------------------------------------------------ the state
s = cl.get("/finance/packs/api/state?month=" + M).get_json() or {}
ok("W5 each send carries its files", s.get("ok") and all(isinstance(x.get("what"), list) for x in s.get("sends", [])) and (not s.get("sends") or any(x["what"] for x in s["sends"])), [type(x.get("what")).__name__ for x in s.get("sends", [])])
ok("W6 Amir's pack carries the month's payments (or none)", "paid" in (s.get("amir") or {}), sorted((s.get("amir") or {}).keys()))
# ------------------------------------------------------------------ batches
con = db(); con.execute("DELETE FROM pack_send WHERE month=?", (M,)); con.commit()
if not (con.execute("SELECT value FROM setting WHERE key='packs.accountant_to'").fetchone() or [""])[0]:
    con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('packs.accountant_to', 'walk@example.invalid')"); con.commit()
con.close()
rows = [x for x in s.get("rows", []) if x.get("optin")]
bank = [x["optin"]["key"] for x in rows if x["key"].startswith("stmt:") and x["optin"].get("can")]
cards = [x["optin"]["key"] for x in rows if (x["key"].startswith("card:") or x["key"] == "cards") and x["optin"].get("can")]
allk = [x["optin"]["key"] for x in rows]
def pick(on):
    cl.post("/finance/packs/api/sendpick", json=dict(month=M, keys=[k for k in allk if k not in on], on=False))
    return cl.post("/finance/packs/api/sendpick", json=dict(month=M, keys=on, on=True)).get_json()
def send():
    return cl.post("/finance/packs/api/send", json=dict(month=M)).get_json() or {}
def subjects():
    out = []
    for f in sorted(os.listdir(stub), key=lambda n: os.path.getmtime(os.path.join(stub, n))):
        with open(os.path.join(stub, f), "rb") as fh:
            for line in fh.read().decode("utf-8", "replace").splitlines():
                if line.startswith("Subject:"):
                    out.append(line[8:].strip()); break
    return out
if not (bank and cards):
    print("SKIP  W7-W12: this machine does not hold the month's statement files (bank %d, cards %d) -- the server's walk runs them" % (len(bank), len(cards)))
else:
  try:
        pick(bank); a = send()
        ok("W7 batch 1 (bank statements alone) goes", a.get("ok") and not a.get("already") and a.get("attachments") == len(bank), a)
        for f in os.listdir(stub): os.rename(os.path.join(stub, f), os.path.join(stub, "1_" + f))
        pick(cards); b = send()
        ok("W8 batch 2 (the cards) goes at once -- other items are not a repeat", b.get("ok") and not b.get("already"), b)
        sj = subjects()
        ok("W9 its subject says batch 2, not resend", len(sj) >= 2 and sj[-1].endswith(" - batch 2"), sj)
        c = send()
        ok("W10 the same batch again at once is held as a repeat", c.get("already") is True, c)
        st = cl.get("/finance/packs/api/state?month=" + M).get_json()
        w = [x.get("what") or [] for x in st.get("sends", [])]
        ok("W11 the page learns which files went in which batch", len(w) >= 2 and len(w[0]) == len(bank) and all(n not in w[0] for n in w[-1]), [len(x) for x in w])
        c2 = db(); c2.execute("UPDATE pack_send SET sent_at=strftime('%Y-%m-%dT%H:%M:%S', sent_at, '-20 minutes') WHERE month=?", (M,)); c2.commit(); c2.close()   # past the 10-minute guard
        pick(bank); d = send()
        sj = subjects()
        ok("W12 bank statements sent a second time say resend", d.get("ok") and d.get("resend") is True and sj[-1].endswith(" - resend"), (d, sj[-1:]))
  except Exception as ex:                                             # a crash is a red (S1707 counted none)
    ok("W7-W12 the batch checks ran to the end", False, "%s: %s" % (type(ex).__name__, ex))
red = [n for n, c in R if not c]
print("\n%d of %d green; red: %s" % (len(R) - len(red), len(R), red[:12]))
