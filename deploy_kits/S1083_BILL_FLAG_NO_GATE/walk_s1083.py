# walk_s1083.py -- kit S1083_BILL_FLAG_NO_GATE: the walk on a COPY of finance.db (never the live file).
#   python3 walk_s1083.py <finance dir> <copy.db> [--control]
import os, re, shutil, sqlite3, subprocess, sys
FD, DB = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
CONTROL = "--control" in sys.argv
sys.path.insert(0, FD)
import order_road as RD                                          # noqa: E402
import order_d1053_msg as MS                                     # noqa: E402
res = []


def ok(code, cond, what):
    res.append((code, bool(cond)))
    print(("ok  " if cond else "RED ") + code + " " + what)


con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
MS.ensure(con)
con.execute("DELETE FROM setting WHERE key='order.bill_lines_gate_ok'")
con.execute("INSERT OR IGNORE INTO order_d1053_billq (scan, order_id, stamp, vendor, item, kind, read_qty, ordered, unit, status, made_at) "
            "VALUES (990001, NULL, 'B-9901', 'S1083 TEST DEALER', 'S1083 MED', 'extra', '5', '', 'strip', 'open', '2026-12-02T10:00:00')")
con.commit()
nw = len(MS.open_wrong(con))
q = RD._D().questions(con)
nq = int(q.get("pending") or 0)
n, _ = RD.pending(con)
ok("W01", nw >= 1 and n == nq, "the OK's gate counts the decisions only: %d (decisions %d; open bill lines %d stay flagged)" % (n, nq, nw))
con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('order.bill_lines_gate_ok', '1')"); con.commit()
n1, _ = RD.pending(con)
con.execute("DELETE FROM setting WHERE key='order.bill_lines_gate_ok'"); con.commit()
ok("W02", n1 == nq + nw, "switch order.bill_lines_gate_ok = 1: exactly as before (%d)" % n1)
r = dict(kind="extra", read_qty="5", unit="strip", ordered="")
ok("W03", MS._what(r, True) == "came without an order" and MS._what(r, False) == "बिना ऑर्डर आई", "the words: 'came without an order' / 'बिना ऑर्डर आई'")
h = MS.wrong_bills_html(con)
ok("W04", "Bills not matching an order" in h and "Wrong bill" not in h and "came without an order" in h, "his page: 'Bills not matching an order', never 'Wrong bills'")
src = open(os.path.join(FD, "order_d1053_msg.py"), encoding="utf-8").read() + open(os.path.join(FD, "porders_s454.py"), encoding="utf-8").read()
ok("W05", '"Wrong bill"' not in src and '"गलत बिल"' not in src and "मंगाई नहीं थी" not in src, "the push to him and Darpan and the bill page: no 'wrong bill' / 'गलत बिल'")
html = open(os.path.join(FD, "darpan_kal.html"), encoding="utf-8").read()
ok("W06", "Galat bill" not in html and "गलत बिल — आपका फ़ैसला" not in html and "k27bills" in html, "Darpan's tab: no 'Galat bill'; the lines in their own box")
NODE = shutil.which("node")
if not NODE:
    print("skip W07 (no node on this machine)")
else:
    m = re.search(r"function k27faisle\(d\)\{.*?\n\}", html, re.S)
    js = ("function esc(s){return String(s==null?'':s);}function k27btn(){return '';}\n" + (m.group(0) if m else "") +
          "\nconst a=k27faisle({old:[],raised:[],wrong:[{item:'ZYLORIC',vendor:'L.K.',what:'बिना ऑर्डर आई',url:'/x'},{item:'Y',vendor:'V',what:'5 पत्ते आए, 3 मंगाए',url:'/y'}]});"
          "\nconst b=k27faisle({old:[{kind:'late',ref:'1:2',item:'A',vendor:'V',day:'01-12'}],raised:[],wrong:[]});"
          "\nconsole.log(JSON.stringify([a,b]));")
    p = subprocess.run([NODE, "-e", js], capture_output=True, text=True, timeout=60)
    try:
        import json
        a, b = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:                                         # noqa: BLE001
        a, b = "", ""
    ok("W07", "Pehle ye faisle" not in a and "Bina order aaya — <b>ZYLORIC" in a and "Bill mein farak — <b>Y" in a and "Pehle ye faisle (1)" in b,
       "drawn: bill lines alone -> no 'Pehle ye faisle', 'Bina order aaya' / 'Bill mein farak'; a real decision still 'Pehle ye faisle (1)'")
con.close()
n_ok = sum(1 for _, v in res if v)
if CONTROL:
    red = len(res) - n_ok
    print("CONTROL: %d/%d went red as they must" % (red, len(res)) if red else "CONTROL: nothing went red -- the walk proves nothing")
else:
    print("S1083 walk %d/%d" % (n_ok, len(res)))
