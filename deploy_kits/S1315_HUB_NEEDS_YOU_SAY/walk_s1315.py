#!/usr/bin/env python3
"""S1315_HUB_NEEDS_YOU_SAY walk. python walk_s1315.py <finance dir under test> <finance.db copy>
Each case is a fresh process on its own copy of the database; a section is made to fail by replacing its source's function with one
that raises. Pushes stubbed."""
import json, os, shutil, subprocess, sys, tempfile

FIN, DB = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
OLD = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 else None   # the live (old) finance dir: N3 compares the plain reading with it
SECTIONS = [("darpan_kal", "api_owner", "Darpan's word check"), ("sale_check", "days_with_mistakes", "Bhati's check of the days"),
            ("porders", "needs_you_lines", "Purchase orders"), ("bank_sms", "needs_you_lines", "The bank SMS check (NEFT)"),
            ("supplier_msg", "needs_you_lines", "Supplier messages"), ("packs", "needs_you_lines", "The statement shelf and month-end checklist"),
            ("order_rules", "needs_you_lines", "The medicine ordering rules"), ("order_today", "needs_you_lines", "Today's order list"),
            ("stock_watch", "needs_you_lines", "The stock watch"), ("amir_day", "needs_you_lines", "Amir's day"),
            ("expiry_watch", "needs_you_lines", "The expiry watch")]
PROBE = r'''
import json, os, sqlite3, sys
FIN, DB, BREAK = sys.argv[1:4]
sys.path.insert(0, FIN); os.chdir(FIN)
import flask
import sanjeevni_approvals as SAP
import darpan_kal
if getattr(darpan_kal, "_require", None) is None:              # outside the service the card cannot sign in: a quiet answer, as the live card gives
    darpan_kal.api_owner = lambda: flask.jsonify(ok=True, count=0)
if BREAK != "-":
    mod, fn = BREAK.split(".")
    m = __import__(mod)
    def boom(*a, **k):
        raise RuntimeError("walk: made to fail")
    setattr(m, fn, boom)
con = sqlite3.connect(DB); con.row_factory = sqlite3.Row
with flask.Flask("w").test_request_context("/finance/sanjeevni/api/needs-you"):
    r = SAP.needs_you(con)
print("JSON:" + json.dumps(dict(lines=r.get("lines"), count=r.get("count"), n_items=r.get("n_items"), n_info=r.get("n_info"),
                                groups=[dict(key=g["key"], n=g["n"], texts=[l.get("text") for l in g["lines"]]) for g in (r.get("groups") or [])],
                                groups_error=r.get("groups_error")), default=str))
'''


def probe(brk, fin=None):
    d = tempfile.mkdtemp(prefix="w1315_")
    db = os.path.join(d, "finance.db"); shutil.copy(DB, db)
    env = dict(os.environ, ORDER_PUSH_STUB=os.path.join(d, "stub.jsonl"))
    p = subprocess.run([sys.executable, "-B", "-c", PROBE, fin or FIN, db, brk], capture_output=True, text=True, timeout=300, env=env)
    shutil.rmtree(d, ignore_errors=True)
    for ln in p.stdout.splitlines():
        if ln.startswith("JSON:"):
            return json.loads(ln[5:])
    return {"error": (p.stderr or p.stdout)[-300:]}


R = []
def check(name, ok, detail=""):
    R.append(bool(ok)); print("%-4s %s %s" % ("OK" if ok else "RED", name, detail))


def unread(r):
    return [l for l in (r.get("lines") or []) if str(l.get("text") or "").endswith("could not be read just now")]


base = probe("-")
U0 = unread(base)
check("N1 a plain reading: no section failing, no grey 'could not be read' line, the groups made",
      "lines" in base and not base.get("groups_error") and not U0, "count=%s n_items=%s unread=%s" % (base.get("count"), base.get("n_items"), [l["text"] for l in U0]))
if OLD:
    ob = probe("-", OLD)
    check("N3 the plain reading is the old file's, line for line (lines, header, groups)",
          ob.get("lines") is not None and ob.get("lines") == base.get("lines") and ob.get("n_items") == base.get("n_items") and ob.get("groups") == base.get("groups"),
          "old %s/%s new %s/%s" % (len(ob.get("lines") or []), ob.get("n_items"), len(base.get("lines") or []), base.get("n_items")))
for mod, fn, name in SECTIONS:
    r = probe("%s.%s" % (mod, fn))
    u = [l for l in unread(r) if l not in U0]
    ok = (len(u) == 1 and u[0]["text"] == "%s could not be read just now" % name and u[0].get("cls") == "info"
          and r.get("n_items") <= base.get("n_items")
          and any(g["key"] == "info" and u[0]["text"] in g["texts"] for g in r.get("groups") or []) and not r.get("groups_error"))
    check("N2 %s failing -> one grey line in 'For your information', the header count not raised" % name, ok,
          "new=%s header %s->%s" % ([l["text"] for l in u], base.get("n_items"), r.get("n_items")))
print("WALK %d/%d %s" % (sum(R), len(R), "GREEN" if all(R) else "RED"))
sys.exit(0 if all(R) else 1)
