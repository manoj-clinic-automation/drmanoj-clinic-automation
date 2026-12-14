#!/usr/bin/env python3
"""S1339_HUB_SECTION_LINES walk. python walk_s1339.py <finance dir under test> <finance.db copy>
Each case is a fresh process on its own copy of the database; a section is made to fail by replacing its source's function with one
that raises. Pushes stubbed."""
import json, os, shutil, subprocess, sys, tempfile

FIN, DB = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
OLD = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 else None   # the live (old) finance dir: N3 compares the plain reading with it
SECTIONS = [("marg_billwatch", "reg_needs_lines", "The Stock Register ask"), ("scan_ask", "needs_lines", "Pharmacy scans not found in Marg"),
            ("month_asks", "needs_lines", "The month's open asks"), ("pharm_alert", "needs_lines", "Pharmacy alerts")]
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
    d = tempfile.mkdtemp(prefix="w1339_")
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

HELPER = r"""
import json, os, sys
FIN = sys.argv[1]; sys.path.insert(0, FIN); os.chdir(FIN)
import sanjeevni_approvals as SAP
f = getattr(SAP, "_s1339_unread", None)
if f is None:
    print("JSON:" + json.dumps(dict(missing=True))); sys.exit(0)
src = dict(lines=[dict(cls="warn", target="porders", text="x")], count=5)
r = f(src, "Test", RuntimeError("t"))
print("JSON:" + json.dumps(dict(r=r, src=src), default=str))
"""
d = tempfile.mkdtemp(prefix="w1339h_")
p = subprocess.run([sys.executable, "-B", "-c", HELPER, FIN], capture_output=True, text=True, timeout=120, env=dict(os.environ, ORDER_PUSH_STUB=os.path.join(d, "s.jsonl")))
shutil.rmtree(d, ignore_errors=True)
H = next((json.loads(l[5:]) for l in p.stdout.splitlines() if l.startswith("JSON:")), {"error": p.stderr[-200:]})
hr = (H.get("r") or {}); hl = (hr.get("lines") or [])
check("N4a the helper adds exactly one grey line, worded 'Test could not be read just now'",
      len(hl) == 2 and hl[-1] == dict(cls="info", target="", text="Test could not be read just now"), str(hl[-1:] or H)[:160])
check("N4b the helper leaves the count and the caller's own answer untouched",
      hr.get("count") == 5 and len((H.get("src") or {}).get("lines") or []) == 1, "count=%s src_lines=%s" % (hr.get("count"), len((H.get("src") or {}).get("lines") or [])))
print("WALK %d/%d %s" % (sum(R), len(R), "GREEN" if all(R) else "RED"))
sys.exit(0 if all(R) else 1)
