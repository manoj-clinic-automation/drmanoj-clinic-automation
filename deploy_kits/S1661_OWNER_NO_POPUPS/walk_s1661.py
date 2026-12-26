#!/usr/bin/env python3
"""walk_s1661.py -- S1661_OWNER_NO_POPUPS: home_frame.dialogs() on a loopback Flask app (owner / staff / JSON / POST / the switch), and the
page script run in jsdom (when node and jsdom are here) on a made-up page with a yes/no form, a yes/no button, a type-a-word button and an alert.
    walk_s1661.py <home_frame.py> [jsdom dir]        Last line: RESULT walk_s1661 n/m."""
import importlib.util, json, os, shutil, subprocess, sys, tempfile
HF = os.path.abspath(sys.argv[1]); JSD = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("JSDOM_DIR", "")
W = tempfile.mkdtemp(prefix="w1661_"); res = []
def ok(n, c, w=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + ("" if c else "  -- " + str(w)[:300]))
def fin():
    shutil.rmtree(W, ignore_errors=True); print("RESULT walk_s1661 %d/%d" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
os.environ["S1661_OFF"] = os.path.join(W, "OFF_S1661"); os.environ["HOME_FRAME_REFUSED"] = os.path.join(W, "refused.log")
for k in ("S1618", "S1403", "S1421", "S1353", "S1476", "S1332", "S1321", "S1533"):
    os.environ[k + "_OFF"] = os.path.join(W, "never_" + k)
s = importlib.util.spec_from_file_location("hf1661", HF); H = importlib.util.module_from_spec(s); s.loader.exec_module(H)
ok("D01 dialogs() is there", hasattr(H, "dialogs") and hasattr(H, "DIALOG_JS"))
if not hasattr(H, "dialogs"):
    fin()
ok("D02 the script holds no closing script tag", "</script" not in H.DIALOG_JS.lower())
from flask import Flask, jsonify, request
app = Flask("w1661"); WHO = {"u": "manoj"}
PAGE = "<html><head><title>T</title></head><body><button onclick=\"return confirm('Delete?')\">Del</button></body></html>"
@app.route("/finance/x")
def x():
    return PAGE
@app.route("/finance/j")
def j():
    return jsonify(ok=True)
@app.route("/finance/p", methods=["POST"])
def p():
    return PAGE
@app.after_request
def aft(resp):
    return H.after(resp, request, lambda: WHO["u"], "finance")
c = app.test_client()
t = c.get("/finance/x").get_data(as_text=True)
ok("D03 the owner's page gains the script once, right after <body>", t.count('id="s1661dlg"') == 1 and t.index("<body>") < t.index('id="s1661dlg"') < t.index("<button"), t[:200])
r = H.dialogs(app.response_class(t, mimetype="text/html"), type("R", (), {"method": "GET"})(), lambda: "manoj")
ok("D04 never twice", r.get_data(as_text=True).count('id="s1661dlg"') == 1)
WHO["u"] = "shivani"
ok("D05 a staff login's page is untouched", 's1661dlg' not in c.get("/finance/x").get_data(as_text=True))
WHO["u"] = "manoj"
ok("D06 JSON and a POST's answer are untouched", 's1661dlg' not in c.get("/finance/j").get_data(as_text=True) and 's1661dlg' not in c.post("/finance/p").get_data(as_text=True))
open(os.environ["S1661_OFF"], "w").close()
ok("D07 the switch off: untouched", 's1661dlg' not in c.get("/finance/x").get_data(as_text=True))
os.remove(os.environ["S1661_OFF"])
node = shutil.which("node")
if not (node and JSD and os.path.isdir(os.path.join(JSD, "node_modules", "jsdom"))):
    print("   (no node/jsdom here: the page script was walked at the build)")
    fin()
js = r"""
const {JSDOM}=require(process.argv[2]+'/node_modules/jsdom');
const html=`<html><body>
<form id=f method=post action="/x" onsubmit="return confirm('Close the month?')"><button id=s type=submit>Close</button></form>
<button id=b style="background:#fff" onclick="if(confirm('Delete?')){window.did=(window.did||0)+1}">Del</button>
<button id=p onclick="var v=prompt('Why?','old');if(v!==null){window.why=v}">Why</button>
<button id=a onclick="alert('Saved')">A</button></body></html>`;
const dom=new JSDOM(html,{runScripts:'dangerously'}); const w=dom.window, d=w.document;
let T=100000; w.Date.now=()=>T; w.subs=0; w.nat=0;
w.confirm=function(){w.nat++;return 'native';}; w.prompt=function(){return 'nativep';};
d.getElementById('f').addEventListener('submit',e=>{if(!e.defaultPrevented)w.subs++; e.preventDefault();});
const sc=d.createElement('script'); sc.textContent=process.argv[3]; d.body.prepend(sc);
const wait=ms=>new Promise(r=>setTimeout(r,ms)); const bar=()=>d.getElementById('s1661bar');
const yes=()=>{const b=[...bar().querySelectorAll('button')].find(x=>/Yes|OK/.test(x.textContent)); b.click();};
(async()=>{const o={};
 d.getElementById('b').click(); o.armed=[w.did||0, !!bar(), bar()&&bar().textContent.indexOf('Delete?')>=0, d.getElementById('b').style.background.indexOf('253, 241, 199')>=0||d.getElementById('b').style.background.toLowerCase().indexOf('fdf1c7')>=0];
 yes(); await wait(20); o.yes=[w.did||0, !!bar()];
 d.getElementById('b').click(); T+=800; d.getElementById('b').click(); o.twice=[w.did||0, !!bar()];
 d.getElementById('b').click(); T+=300; d.getElementById('b').click(); o.quick=[w.did||0, !!bar()];
 d.querySelector('#s1661bar button:last-child').click(); T+=10000;
 d.getElementById('s').click(); o.form1=[w.subs, !!bar(), bar()&&bar().textContent.indexOf('Close the month?')>=0];
 yes(); await wait(20); o.form2=[w.subs, !!bar()];
 d.getElementById('p').click(); const inp=bar()&&bar().querySelector('input'); o.p1=[w.why===undefined, inp?inp.value:''];
 if(inp){inp.value='no stock'; yes();} await wait(20); o.p2=[w.why||'', !!bar()];
 d.getElementById('a').click(); o.alert=[!!bar(), bar()&&bar().textContent.indexOf('Saved')>=0];
 o.outside=[w.confirm('x'), w.nat];
 const ev=d.createElement('div'); ev.innerHTML='<b>x</b>'; o.safe = (function(){ d.getElementById('b').setAttribute('onclick',"confirm('<img src=x onerror=window.pwn=1>')"); d.getElementById('b').click(); return !d.querySelector('#s1661bar img') && !w.pwn; })();
 console.log(JSON.stringify(o));})();
"""
p = os.path.join(W, "w.js"); open(p, "w").write(js)
r = subprocess.run([node, p, os.path.abspath(JSD), H.DIALOG_JS], capture_output=True, text=True, timeout=120)
try:
    o = json.loads(r.stdout.strip().splitlines()[-1])
except Exception:                                                    # noqa: BLE001
    o = {}; print(r.stdout[-400:], r.stderr[-400:])
print("   ", o)
ok("J01 a yes/no button: nothing runs on the first tap; the bar says the question; the button turns yellow", o.get("armed") == [0, True, True, True], o.get("armed"))
ok("J02 'Yes, go ahead' runs it once; the bar goes", o.get("yes") == [1, False], o.get("yes"))
ok("J03 the same button tapped again (after 0.7 s) runs it", o.get("twice") == [2, False], o.get("twice"))
ok("J04 a double tap within 0.7 s does not", o.get("quick") == [2, True], o.get("quick"))
ok("J05 a yes/no form: not sent on the first tap; the bar says the question", o.get("form1") == [0, True, True], o.get("form1"))
ok("J06 'Yes, go ahead' sends the form once", o.get("form2") == [1, False], o.get("form2"))
ok("J07 type-a-word: a text box in the bar with the old words", o.get("p1") == [True, "old"], o.get("p1"))
ok("J08 OK runs the button with the words typed", o.get("p2") == ["no stock", False], o.get("p2"))
ok("J09 an alert: its words in the bar", o.get("alert") == [True, True], o.get("alert"))
ok("J10 a box asked outside a tap keeps the browser's own", o.get("outside") == ["native", 1], o.get("outside"))
ok("J11 the question is shown as words, never as page code", o.get("safe") is True, o.get("safe"))
fin()
