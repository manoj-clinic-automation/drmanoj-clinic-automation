# walk_s1081.py -- kit S1081_DARPAN_DROP_RETURNS: the walk on a COPY of finance.db (never the live file).
#   python3 walk_s1081.py <finance dir> <copy.db> [--control]
#   --control: the live folder (order_today.py and darpan_kal.html before S1081) -- W01, W05, W07 must go red.
import json, os, re, sqlite3, subprocess, sys
FD, DB = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
CONTROL = "--control" in sys.argv
os.environ["ORDER_CLOCK"] = "23:59"                             # the list is open on Darpan's tab whatever the install's hour
sys.path.insert(0, FD)
import order_today as T                                         # noqa: E402
res = []


def ok(code, cond, what):
    res.append((code, bool(cond)))
    print(("ok  " if cond else "RED ") + code + " " + what)


con = sqlite3.connect(DB)
T.ensure(con)
OR = T._or()
d = OR._today().isoformat()
con.execute("DELETE FROM order_sysfinal WHERE day=?", (d,))      # the copy only: today's list not final, whatever the live day holds
for k, v in (("sysorder.on", "1"), ("sysorder.darpan_logins", "darpan")):
    con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES (?, ?)", (k, v))
con.execute("DELETE FROM setting WHERE key='sysorder.darpan_drop'")
now = T.now_iso()
L1 = [dict(item="S1081 MED A", qty=10, unit="strip", pack_size=10, packing="1*10", value_p=1000)]
L2 = [dict(item="S1081 MED B", qty=5, unit="strip", pack_size=10, packing="1*10", value_p=500),
      dict(item="S1081 MED C", qty=5, unit="strip", pack_size=10, packing="1*10", value_p=500)]
for sn, ls in (("S1081 DEALER ONE", L1), ("S1081 DEALER TWO", L2), ("S1081 DEALER THREE", L1)):
    con.execute("DELETE FROM order_proposal WHERE day=? AND supplier_norm=?", (d, sn))
    con.execute("INSERT INTO order_proposal (day, supplier_norm, vendor, kind, status, lines, total_p, reason, prepared_at) VALUES (?,?,?,?,?,?,?,?,?)",
                (d, sn, sn, "interim", "open", json.dumps(ls), 0, "", now))
con.commit()


def row(sn):
    r = con.execute("SELECT status, lines, reason FROM order_proposal WHERE day=? AND supplier_norm=?", (d, sn)).fetchone()
    return (r[0], json.loads(r[1]), r[2] or "") if r else (None, [], "")


def audit(sn):
    return con.execute("SELECT action, who, note FROM order_sysorder_act WHERE day=? AND supplier_norm=? ORDER BY id", (d, sn)).fetchall()


b1, c1 = T.act(con, "darpan", "darpan", dict(do="remove", supplier_norm="S1081 DEALER ONE", item="S1081 MED A", kind="interim"))
st, ls, why = row("S1081 DEALER ONE")
ok("W01", c1 == 200 and st == "held" and len(ls) == 1 and "S1081" in why, "Darpan's ✕ on a dealer's last medicine: %s %s -> row %s, lines kept %d" % (c1, b1.get("error") or b1.get("dropped"), st, len(ls)))
a = audit("S1081 DEALER ONE")
ok("W02", (c1 != 200 and not a) or (len(a) == 1 and a[0][0] == "drop" and a[0][1] == "darpan"), "audited once as 'drop' by darpan (%s)" % [x[:2] for x in a])
b3, c3 = T.act(con, "darpan", "darpan", dict(do="remove", supplier_norm="S1081 DEALER TWO", item="S1081 MED B", kind="interim"))
st, ls, _ = row("S1081 DEALER TWO")
ok("W03", c3 == 200 and st == "open" and [l["item"] for l in ls] == ["S1081 MED C"], "a dealer with two medicines: one removed as before, the row open (%s %s %s)" % (c3, st, [l["item"] for l in ls]))
b4, c4 = T.act(con, "darpan", "darpan", dict(do="remove", supplier_norm="S1081 DEALER TWO", item="S1081 MED C", kind="interim"))
ok("W04", c4 == 200 and row("S1081 DEALER TWO")[0] == "held", "then its last one: the dealer off today (%s %s)" % (c4, row("S1081 DEALER TWO")[0]))
b5, c5 = T.act(con, "owner", "manoj", dict(do="remove", supplier_norm="S1081 DEALER THREE", item="S1081 MED A", kind="interim"))
ok("W05", c5 == 409 and b5.get("error") == "last_line" and row("S1081 DEALER THREE")[0] == "open", "the owner's ✕ on a last medicine: refused as before -- his Drop stays his (%s %s)" % (c5, b5.get("error")))
con.execute("INSERT OR REPLACE INTO setting (key, value) VALUES ('sysorder.darpan_drop', '0')"); con.commit()
b6, c6 = T.act(con, "darpan", "darpan", dict(do="remove", supplier_norm="S1081 DEALER THREE", item="S1081 MED A", kind="interim"))
ok("W06", c6 == 409 and b6.get("error") == "last_line" and row("S1081 DEALER THREE")[0] == "open", "switch sysorder.darpan_drop = 0: exactly as before (%s %s)" % (c6, b6.get("error")))
con.execute("DELETE FROM setting WHERE key='sysorder.darpan_drop'"); con.commit()
try:
    import order_road as RD
    opn = {r["supplier_norm"] for r in RD._open_rows(con, d)}
except Exception as e:                                        # noqa: BLE001
    opn = {"err %r" % e}
ok("W07", "S1081 DEALER ONE" not in opn and "S1081 DEALER TWO" not in opn and "S1081 DEALER THREE" in opn,
   "the OK's rows (order_road._open_rows) leave the two dealers out, keep the third")
html = open(os.path.join(FD, "darpan_kal.html"), encoding="utf-8").read()
m = re.search(r"<script>\s*/\* ---- S1014_RETURNS_DESK.*?</script>", html, re.S)
js = m.group(0)[len("<script>"):-len("</script>")] if m else ""
ok("W08", "S1081" in js and js.count("PS.picked") == 1, "Darpan's returns box carries the picked-up list once")
DRAW = r"""
const els={};const order={appendChild(x){els.pr1014=x;x.parentNode=order;},children:[]};
global.document={getElementById(id){if(id==='order')return order;return els[id]||null;},createElement(){return {id:'',innerHTML:'',parentNode:null};},body:{classList:{contains(){return false;}}}};
global.window=global; global.navigator={}; global.toast=()=>{};
const now=new Date(); const iso=d=>new Date(d.getTime()+19800000).toISOString().slice(0,19);
const PSX={ok:true,on:true,reasons:[],open:[{rno:'R-0002',supplier:'ESS KAY',value:'3,292',slip:'02-12 12:56',slip_url:'/x',lines:[{id:2,item:'NURVION LC TAB',qty:24,unit:'पत्ते',reason_label:'x',batch:'b',expiry:'3/28'}]}],
 picked:[{rno:'R-0003',supplier:'SHIVAAZ',value:'5,267',picked:'02-12',picked_at:iso(now),lines:[{item:'VFER 500',qty:12,unit:'पत्ते',batch:'FT7674E'}]},
         {rno:'R-0001',supplier:'L.K.',value:'109',picked:'01-11',picked_at:iso(new Date(now.getTime()-20*86400000)),lines:[{item:'NEWTEL H 40',qty:3,unit:'पत्ते',batch:'31025'}]}]};
global.fetch=async()=>({ok:true,json:async()=>PSX});
""" + js + r"""
setTimeout(()=>{ window.renderOrder=null; },0);
(async()=>{ document.body.classList.contains=()=>true; })();
"""
out = ""
import shutil
NODE = shutil.which("node")
try:
    if not NODE:
        raise RuntimeError("no node")
    js_run = DRAW.replace("if(document.body.classList.contains(\"otab\"))pload();", "pload();")
    p = subprocess.run([NODE, "-e", js_run + "\nsetTimeout(()=>{const x=document.getElementById('pr1014');console.log(JSON.stringify(x?x.innerHTML:''));},200);"],
                       capture_output=True, text=True, timeout=60)
    out = (p.stdout or "").strip().splitlines()[-1] if (p.stdout or "").strip() else p.stderr[-200:]
except Exception as e:                                        # noqa: BLE001
    out = "node: %r" % e
if not NODE:
    print("skip W09 (no node on this machine -- the box is drawn in the browser only)")
else:
  ok("W09", "R-0003" in out and "VFER 500" in out and "R-0001" not in out and "R-0002" in out,
     "drawn: the open R-0002, the picked R-0003 of today; a picked return 20 days old not shown")
con.close()
n_ok = sum(1 for _, v in res if v)
if CONTROL:
    red = len(res) - n_ok
    print("CONTROL: %d/%d went red as they must" % (red, len(res)) if red else "CONTROL: nothing went red -- the walk proves nothing")
else:
    print("S1081 walk %d/%d" % (n_ok, len(res)))
