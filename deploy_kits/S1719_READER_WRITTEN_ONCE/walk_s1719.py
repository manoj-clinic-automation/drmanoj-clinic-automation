#!/usr/bin/env python3
"""walk_s1719.py -- S1719_READER_WRITTEN_ONCE: the paper reader, the live file beside the kit's (the Scan App, S806, 29-Dec-2026).
    python3 -B walk_s1719.py --live <the app folder> --files <folder with claude_reader.py>
claude_reader.py run TWICE as it is and once as the kit's, each on its own made-up database and frozen clock, with the network
replaced by a made-up reader (urllib's urlopen answers from a script; no call leaves the machine; the key is a made-up file): the
desk's read() and read_bill(), the statement reader, the pharmacy reader with its S783 fallback and S1439's second look, the phone
check, every clean* on a battery of answers, the module's own selftest, refusals (key refused, credit, busy then good, a model
missing, max tokens, a junk answer). For each: the result, every request it sent (model, max_tokens, the prompt's text), the
database after. GREEN when every answer is byte for byte the live file's. Prints 'FAILS <n> of <m>', 'RESULT ...'."""
import sys as _s0
if "--probe" not in _s0.argv:
    import json as _j, os as _o, subprocess as _sp, tempfile as _tf
    def _opt(k, d=None): return _s0.argv[_s0.argv.index(k) + 1] if k in _s0.argv else d
    LIVE, FILES = _opt("--live", "/root/assetapp"), _opt("--files")
    W = _tf.mkdtemp(prefix="walk_s1719_"); R = []; D = {}
    for k, src in (("old", _o.path.join(LIVE, "claude_reader.py")), ("old2", _o.path.join(LIVE, "claude_reader.py")), ("new", _o.path.join(FILES, "claude_reader.py"))):
        p = _sp.run([_s0.executable, "-B", "-W", "ignore", _o.path.abspath(__file__), "--probe", src, "%s/%s.json" % (W, k)], capture_output=True, text=True, timeout=300)
        if p.returncode or not _o.path.exists("%s/%s.json" % (W, k)):
            print("FAIL the %s run failed -- %s" % (k, (p.stdout + p.stderr)[-700:])); print("FAILS 1 of 1"); print("RESULT RED"); _s0.exit(0)
        D[k] = _j.load(open("%s/%s.json" % (W, k)))
    old, new = D["old"], D["new"]
    NOISE = {k for k in old if old[k] != D["old2"].get(k)}
    R.append((not NOISE, "noise between two live runs: %s" % (sorted(NOISE)[:6] or "none")))
    R.append((set(old) == set(new) and len(new) > 40, "the same %d probes in both" % len(new)))
    for grp, pre in (("the prompts' text", ("text ",)), ("the clean functions on %d answers", ("clean",)), ("the readers' results", ("read ",)),
                     ("every request sent (model, length, prompt)", ("sent ",)), ("the database after each", ("db ",)), ("the selftest and the phone check", ("self", "check"))):
        ks = [k for k in old if k.startswith(pre)]
        bad = [k for k in ks if old[k] != new.get(k)]
        R.append((bool(ks) and not bad, "%s: %d, as before%s" % (grp.replace("%d ", ""), len(ks), (" -- NOT: %s" % bad[:3]) if bad else "")))
    for ok_, w in R: print(("PASS " if ok_ else "FAIL ") + w)
    nf = sum(1 for x in R if not x[0]); print("FAILS %d of %d" % (nf, len(R))); print("RESULT " + ("GREEN" if nf == 0 else "RED"))
    import shutil; shutil.rmtree(W, ignore_errors=True); _s0.exit(0)
# ------------------------------------------------------------------ one run
import datetime as _dt, hashlib, importlib.util, io, json, os, shutil, sqlite3, sys, tempfile, time, urllib.request
SRC, OUT = sys.argv[sys.argv.index("--probe") + 1], sys.argv[sys.argv.index("--probe") + 2]
work = tempfile.mkdtemp(prefix="walk_s1719p_")
_FIX = _dt.datetime(2026, 12, 26, 6, 0, tzinfo=_dt.timezone.utc).timestamp()
time.time = lambda: _FIX; time.sleep = lambda s: None
_RDT = _dt.datetime
class _FDT(_RDT):
    @classmethod
    def now(cls, tz=None):
        d = _RDT.fromtimestamp(_FIX, tz); return cls(d.year, d.month, d.day, d.hour, d.minute, d.second, 0, d.tzinfo)
_dt.datetime = _FDT
open(os.path.join(work, "k"), "w").write("made-up-key\n")
os.environ.update(SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(work, "k"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1/messages", ANTHROPIC_API_KEY="")
shutil.copy(SRC, os.path.join(work, "claude_reader.py"))
s = importlib.util.spec_from_file_location("claude_reader", os.path.join(work, "claude_reader.py")); CR = importlib.util.module_from_spec(s)
sys.modules["claude_reader"] = CR; s.loader.exec_module(CR)
H = {}
def rec(k, v):
    b = v if isinstance(v, str) else json.dumps(v, sort_keys=True, default=str, ensure_ascii=False)
    H[k] = hashlib.sha256(b.encode("utf-8", "surrogatepass")).hexdigest()[:16]
def sha(t): return hashlib.sha256((t or "").encode()).hexdigest()[:12]
for nm in ("PROMPT", "PHARMACY_PROMPT", "SUMMARY_PROMPT", "CHECK_PROMPT", "_S783_PROMPT_BEFORE", "_S835_PROMPT_BEFORE", "S1439_LOOK"):
    rec("text " + nm, str(getattr(CR, nm, None)))
rec("text ready", repr([getattr(CR, k, None) for k in ("S841_READY", "S973_READY", "S1017_READY", "VERSION", "MODELS")]))
# ---- the made-up reader: a script of answers; every request kept (its model, max_tokens and the prompt's text, never the image)
SCRIPT = []; SENT = []
class _Resp(io.BytesIO):
    def __init__(s, code, obj): super().__init__(json.dumps(obj).encode()); s.status = code
    def __enter__(s): return s
    def __exit__(s, *a): return False
def _fake(req, timeout=None):
    body = json.loads(req.data.decode())
    txt = [c.get("text") for m in body.get("messages", []) for c in m.get("content", []) if isinstance(c, dict) and c.get("type") == "text"]
    SENT.append([body.get("model"), body.get("max_tokens"), [sha(t) for t in txt], req.headers.get("X-api-key") == "made-up-key"])
    code, obj = SCRIPT.pop(0) if SCRIPT else (200, {"content": [{"type": "text", "text": "{}"}], "stop_reason": "end_turn"})
    if code != 200:
        import urllib.error
        raise urllib.error.HTTPError(req.full_url, code, "x", {}, io.BytesIO(json.dumps(obj).encode()))
    return _Resp(code, obj)
urllib.request.urlopen = _fake
def ans(d, stop="end_turn"): return (200, {"content": [{"type": "text", "text": "Here:\n```json\n" + json.dumps(d) + "\n```"}], "stop_reason": stop})
ITEM = {"name": "PARA 500 TAB", "qty": 10, "free": 2, "rate": 1.5, "amount": 15, "mrp": 2.2, "discount": 5, "gst": 12, "batch": "B1", "expiry": "06/27", "hsn": "3004"}
BILL = {"doc_kind": "tax_invoice", "bill_no": "W-101", "bill_date": "20-12-2026", "supplier": "Walk Pharma Distributors", "gstin": "09AAAAA0000A1Z5",
        "total_amount": "1,234.50", "items": [ITEM, dict(ITEM, name="DOLO 650", free=0, qty="5"), {"name": "", "qty": None}], "made_out_to": "clinic", "is_summary": False}
CN = dict(BILL, doc_kind="credit_note", bill_no="CN-7", against_no="W-090", total_amount=300)
SV = dict(BILL, doc_kind="stock_voucher", voucher_type="ISSUE", supplier=None, total_amount=None)
RS = dict(BILL, doc_kind="stock_voucher", voucher_type="RETURN", bill_no="R-12")
SVM = dict(SV, bill_no="L000123", items=[dict(ITEM, qty_printed="6:11")])
BL = dict(BILL, items=[dict(ITEM, free=None), dict(ITEM, name="DOLO 650", qty=0, free=0)])
ST = {"doc_kind": "statement", "is_summary": True, "seller": "Walk Pharma Distributors", "buyer": "Sanjeevni Medicos", "period_from": "2026-11-01",
      "period_to": "2026-11-30", "as_on": "2026-12-01", "continued": False, "bills": [{"bill_no": "W-1", "bill_date": "2026-11-03", "amount": 500}], "total_amount": 500}
for i, d in enumerate([BILL, CN, SV, RS, SVM, BL, ST, {}, None, "x", {"doc_kind": "bill", "items": "x"}, dict(BILL, doc_kind="estimate"), dict(BILL, bill_date="2026-13-45"),
                       dict(ST, seller="Dr Manoj Agarwal Clinic"), dict(ST, seller="M/S", bills=[])]):
    for fn in ("clean", "clean_pharmacy", "clean_summary", "_s783_num", "clean_look", "needs_look"):
        try: v = getattr(CR, fn)(json.loads(json.dumps(d)) if d is not None else None)
        except Exception as e: v = "EXC %s" % type(e).__name__
        rec("clean %s %d" % (fn, i), v)
db = os.path.join(work, "a.db"); con = sqlite3.connect(db); con.execute("CREATE TABLE settings(key TEXT PRIMARY KEY, value TEXT)"); con.commit(); con.close()
png = os.path.join(work, "p.png")
open(png, "wb").write(bytes.fromhex("89504e470d0a1a0a0000000d4948445200000001000000010806000000" "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082"))
pdf = os.path.join(work, "p.pdf"); open(pdf, "wb").write(CR._made_up_pdf() if hasattr(CR, "_made_up_pdf") else b"%PDF-1.4\n%%EOF\n")
def dump(tag):
    c = sqlite3.connect(db); out = []
    for t in ("claude_reading", "settings"):
        try: out.append([t, [tuple(r) for r in c.execute("SELECT * FROM %s ORDER BY 1" % t)]])
        except sqlite3.Error as e: out.append([t, str(e)])
    c.close(); rec("db " + tag, out)
LOOK = {"free_column": "Free", "total_qty": 15, "lines": [{"name": "PARA 500 TAB", "qty": 10, "free": 3}, {"name": "DOLO 650", "qty": 5, "free": 1}]}
RUNS = [("read bill", "read", png, [ans(BILL)]), ("read cn", "read", pdf, [ans(CN)]), ("read junk then model", "read", png, [(200, {"content": [{"type": "text", "text": "no json"}]}), ans(BILL)]),
        ("read busy", "read", png, [(529, {"error": {"type": "overloaded_error", "message": "busy"}}), ans(BILL)]),
        ("read missing model", "read", png, [(404, {"error": {"type": "not_found_error", "message": "model"}}), ans(BILL)]),
        ("read max", "read", png, [ans(BILL, "max_tokens")]), ("read_bill", "read_bill", png, [ans(BILL)]),
        ("read_summary", "read_summary", png, [ans(ST)]), ("read_summary clinic", "read_summary", png, [ans(dict(ST, seller="Dr Manoj Agarwal Clinic"))]),
        ("read_pharmacy bill", "read_pharmacy", png, [ans(BILL), ans(LOOK)]), ("read_pharmacy cn", "read_pharmacy", png, [ans(CN)]),
        ("read_pharmacy sv", "read_pharmacy", png, [ans(SV)]), ("read_pharmacy rs", "read_pharmacy", png, [ans(RS)]), ("read_pharmacy sv marg", "read_pharmacy", png, [ans(SVM)]),
        ("read_pharmacy look", "read_pharmacy", png, [ans(BL), ans(LOOK)]), ("read_pharmacy look none", "read_pharmacy", png, [ans(BL), (200, {"content": [{"type": "text", "text": "{}"}]})]), ("read_pharmacy st", "read_pharmacy", png, [ans(ST)]),
        ("read_pharmacy max", "read_pharmacy", png, [ans(BILL, "max_tokens"), ans(BILL), ans(LOOK)]),
        ("read_pharmacy look max", "read_pharmacy", png, [ans(BILL), ans(LOOK, "max_tokens")]),
        ("read credit", "read", png, [(400, {"error": {"type": "invalid_request_error", "message": "Your credit balance is too low"}})]),
        ("read after stop", "read", png, []), ("read key", "read", png, [(401, {"error": {"type": "authentication_error", "message": "invalid x-api-key"}})])]
for i, (tag, fn, path, script) in enumerate(RUNS):
    if tag == "read after stop":
        pass
    elif tag in ("read credit",):
        c = sqlite3.connect(db); c.execute("UPDATE settings SET value='on' WHERE key='read.claude'"); c.commit(); c.close()
    SCRIPT[:] = list(script); SENT[:] = []
    try: v = getattr(CR, fn)(path, bid=100 + i, db_path=db)
    except Exception as e: v = "EXC %s: %s" % (type(e).__name__, e)
    rec("read %02d %s" % (i, tag), v); rec("sent %02d %s" % (i, tag), [SENT, len(SCRIPT)]); dump("%02d %s" % (i, tag))
c = sqlite3.connect(db); c.execute("UPDATE settings SET value='on' WHERE key='read.claude'"); c.commit(); c.close()
SCRIPT[:] = [(200, {"content": [{"type": "text", "text": json.dumps({"pages": [{"page": 1, "turn": 90, "upside_down": False}]})}]})]; SENT[:] = []
try: v = CR.check_scan(png, db_path=db)
except Exception as e: v = "EXC %s" % type(e).__name__
rec("check_scan", v); rec("sent check", SENT)
SCRIPT[:] = []
try: v = CR.selftest(db, work)
except Exception as e: v = "EXC %s: %s" % (type(e).__name__, e)
rec("selftest", v); dump("end")
json.dump(H, open(OUT, "w"), sort_keys=True)
shutil.rmtree(work, ignore_errors=True)
