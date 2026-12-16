#!/usr/bin/env python3
# portal_push.py -- kit S366_RING_POPUP + S369_PUSH_DIAG + S370_SW_SCOPE (session 279, 22-Sep-2026)
#                 + S419_RING_OUTCOME (session 284, 27-Sep-2026): install() also mounts ring_outcome's routes
#                   (/portal/ring/outcome GET+POST, /portal/ring/counts) so portal.py itself is not touched.
# The portal's half of the ring-time pop-up: serves the service worker, hands out the public push key, stores
# each phone's push subscription under the signed-in login, and asks the ring-hook service (127.0.0.1) for a
# test pop-up. portal.py calls install(app, login_required, sso_user) once; nothing else in portal.py changes.
import json
import os
import urllib.request

from flask import request, jsonify, make_response, send_file

import ring_common as rc
try:
    import ring_outcome as _ro          # S419 (optional: absent = no outcome page, the card still works)
except Exception:
    _ro = None

SW_FILE = os.path.join(rc.PORTAL_DIR, "portal_sw.js")
DIAG_FILE = os.environ.get("PUSH_DIAG_FILE", os.path.join(rc.PORTAL_DIR, "push_diag.json"))


def _now_ist():
    from datetime import datetime, timezone, timedelta
    return datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %H:%M:%S")


def _env():
    return rc.load_env()


def _ring_port(env):
    try:
        return int(env.get("RING_HOOK_PORT") or "8110")
    except ValueError:
        return 8110


def install(app, login_required, sso_user):
    @app.route("/portal/sw.js")
    def portal_sw():
        resp = make_response(send_file(SW_FILE, mimetype="application/javascript"))
        resp.headers["Cache-Control"] = "no-cache"
        resp.headers["Service-Worker-Allowed"] = "/"   # S370: the scope is /portal (no slash) -- the page itself lives at /portal
        return resp

    @app.route("/portal/push/key")
    def push_key():
        env = _env()
        key = env.get("VAPID_PUBLIC", "")
        return jsonify({"ok": bool(key), "key": key})

    @app.route("/portal/push/status")
    @login_required
    def push_status():
        who = sso_user(request) or {}
        user = who.get("user", "")
        agents = rc.load_agents()
        is_agent = any((a or {}).get("user") == user for a in agents.values())
        return jsonify({"ok": True, "user": user, "agent": is_agent, "lab": lab_login(user) or desk_login(user), "desk": desk_login(user), "subs": len(rc.subs_for(user)),
                        "ready": bool(_env().get("VAPID_PUBLIC"))})

    @app.route("/portal/push/subscribe", methods=["POST"])
    @login_required
    def push_subscribe():
        who = sso_user(request) or {}
        user = who.get("user", "")
        if not user:
            return jsonify({"ok": False, "error": "no login"}), 401
        body = request.get_json(silent=True) or {}
        sub = body.get("subscription") if isinstance(body.get("subscription"), dict) else body
        ok = rc.add_sub(user, sub, ua=request.headers.get("User-Agent", ""))
        return jsonify({"ok": ok, "subs": len(rc.subs_for(user))}), (200 if ok else 400)

    @app.route("/portal/push/unsubscribe", methods=["POST"])
    @login_required
    def push_unsubscribe():
        who = sso_user(request) or {}
        user = who.get("user", "")
        body = request.get_json(silent=True) or {}
        ok = rc.remove_sub(user, str(body.get("endpoint") or ""))
        return jsonify({"ok": ok, "subs": len(rc.subs_for(user))})

    @app.route("/portal/push/diag", methods=["POST"])
    @login_required
    def push_diag_post():
        """S369: the card tells the portal what happened on the phone (permission, standalone, error, UA), so the
        assistant can read it from the doctor's browser instead of asking staff to describe their screen."""
        who = sso_user(request) or {}
        user = who.get("user", "")
        body = request.get_json(silent=True) or {}
        rec = {"when_ist": _now_ist(), "step": str(body.get("step") or "")[:40], "perm": str(body.get("perm") or "")[:20],
               "standalone": bool(body.get("standalone")), "error": str(body.get("error") or "")[:200],
               "sw": str(body.get("sw") or "")[:40], "ua": request.headers.get("User-Agent", "")[:160]}
        try:
            d = rc._read_json(DIAG_FILE, {"users": {}})
            lst = d.setdefault("users", {}).setdefault(user, [])
            lst.append(rec)
            d["users"][user] = lst[-12:]
            rc._atomic_write_json(DIAG_FILE, d)
        except Exception:
            pass
        return jsonify({"ok": True})

    @app.route("/portal/push/diag")
    @login_required
    def push_diag_get():
        who = sso_user(request) or {}
        if who.get("role") != "doctor":
            return jsonify({"ok": False}), 403
        d = rc._read_json(DIAG_FILE, {"users": {}})
        subs = rc.load_subs()["users"]
        return jsonify({"ok": True, "subscribed": {u: len(l) for u, l in subs.items() if l},
                        "attempts": d.get("users", {})})

    @app.route("/portal/push/test", methods=["POST"])
    @login_required
    def push_test():
        who = sso_user(request) or {}
        user = who.get("user", "")
        env = _env()
        key = env.get("RING_INTERNAL_KEY", "")
        if not (user and key):
            return jsonify({"ok": False, "error": "not configured"}), 503
        try:
            req = urllib.request.Request("http://127.0.0.1:%d/ring-hook/test" % _ring_port(env),
                                         data=json.dumps({"user": user}).encode("utf-8"),
                                         headers={"Content-Type": "application/json", "X-Internal-Key": key}, method="POST")
            with urllib.request.urlopen(req, timeout=15) as r:
                return jsonify(json.loads(r.read().decode("utf-8") or "{}"))
        except Exception as e:  # noqa: BLE001
            return jsonify({"ok": False, "error": type(e).__name__}), 502

    try:                                # S1373: the lab staff's phone alert
        install_lab(app, login_required, sso_user)
    except Exception as _ex:            # noqa: BLE001
        print("S1373 lab alert bar NOT mounted: %r" % (_ex,))

    # S419: the outcome page and the doctor's counts, from their own module
    if _ro is not None:
        try:
            _ro.install(app, login_required, sso_user)
        except Exception:
            pass


# The card on the portal home. Shown only to a login that owns a ringing phone (ring_agents.json); the doctor's
# phone is not in the MyOperator call flow (owner, 21-Sep-2026) so he never sees it. Staff-facing -> Hindi.
CARD_HTML = """
<div id="pushCard" class="card" style="display:none;margin:0 0 12px;padding:12px 14px;border:1px solid var(--line);border-radius:12px;background:var(--card)">
  <div style="display:flex;align-items:center;gap:12px;flex-wrap:wrap">
    <div style="font-size:26px">\U0001F4F3</div>
    <div style="flex:1;min-width:180px">
      <div style="font-weight:600">\u0915\u0949\u0932 \u0906\u0928\u0947 \u092a\u0930 \u092e\u0930\u0940\u091c\u093c \u0915\u093e \u0928\u093e\u092e</div>
      <div id="pushMsg" style="color:var(--muted);font-size:13px">\u092b\u093c\u094b\u0928 \u092c\u091c\u0924\u0947 \u0939\u0940 \u0928\u093e\u092e \u0914\u0930 \u092a\u0941\u0930\u093e\u0928\u0940 visit \u092f\u0939\u093e\u0901 \u0926\u093f\u0916\u0947\u0917\u0940</div>
    </div>
    <button id="pushBtn" onclick="pushEnable()" style="background:var(--blue);color:#fff;border:0;border-radius:10px;padding:10px 16px;font-size:15px;font-weight:600">\u0938\u0942\u091a\u0928\u093e \u091a\u093e\u0932\u0942 \u0915\u0930\u0947\u0902</button>
    <button id="pushTestBtn" onclick="pushTest()" style="display:none;background:transparent;color:var(--ink);border:1px solid var(--line);border-radius:10px;padding:9px 14px;font-size:14px">Test</button>
  </div>
  <div id="pushState" style="display:none;margin-top:10px;padding:10px 12px;border-radius:8px;background:#3b2a12;color:#ffd58a;font-size:14px;line-height:1.5"></div>
</div>
"""

CARD_JS = r"""
/* S366 + S369: ring-time pop-up -- enable, keep fresh, test, and REPORT what happened */
function _pushSay(t){ var m=document.getElementById('pushMsg'); if(m) m.textContent=t; }
function _pushState(t, warn){ var s=document.getElementById('pushState'); if(!s) return; if(!t){ s.style.display='none'; return; } s.style.display=''; s.textContent=t; s.style.background=warn?'#4a1d1d':'#1d3b2a'; s.style.color=warn?'#ffb4b4':'#a7f3c4'; }
function _pushDiag(step, extra){ try{ var d={step:step, perm:(window.Notification?Notification.permission:'none'), standalone:!!(window.matchMedia&&window.matchMedia('(display-mode: standalone)').matches)}; if(extra) for(var k in extra) d[k]=extra[k]; fetch('/portal/push/diag',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)}).catch(function(){}); }catch(e){} }
function _b64u(s){ var p='='.repeat((4-s.length%4)%4); var b=atob((s+p).replace(/-/g,'+').replace(/_/g,'/')); var a=new Uint8Array(b.length); for(var i=0;i<b.length;i++)a[i]=b.charCodeAt(i); return a; }
function _swActive(reg){ return new Promise(function(res){ if(reg.active){ res(reg); return; } var w=reg.installing||reg.waiting; if(!w){ res(reg); return; } w.addEventListener('statechange', function(){ if(w.state==='activated'||w.state==='redundant') res(reg); }); }); }
function _withTimeout(p, ms, label){ return Promise.race([p, new Promise(function(_,rej){ setTimeout(function(){ rej(new Error(label||'timeout')); }, ms); })]); }
async function _pushSubscribe(){
  var k=await (await fetch('/portal/push/key',{cache:'no-store'})).json(); if(!k.ok) throw new Error('nokey');
  /* S370: scope '/portal' (no slash) covers this page at /portal; and we wait on THIS registration, never on
     navigator.serviceWorker.ready, which never resolves when the page is outside the scope (Shivani's phone, 22-Sep) */
  var reg=await _withTimeout(navigator.serviceWorker.register('/portal/sw.js',{scope:'/portal'}), 15000, 'sw-register-timeout');
  await _withTimeout(_swActive(reg), 20000, 'sw-activate-timeout');
  try{ (await navigator.serviceWorker.getRegistrations()).forEach(function(r){ if(r!==reg && /\/portal\/$/.test(r.scope)) r.unregister(); }); }catch(e){}   /* S370: retire the S366 '/portal/' registration */
  var sub=await reg.pushManager.getSubscription();
  if(!sub) sub=await _withTimeout(reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:_b64u(k.key)}), 20000, 'subscribe-timeout');
  var r=await fetch('/portal/push/subscribe',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({subscription:sub.toJSON()})});
  if(!r.ok) throw new Error('save-'+r.status);
  return sub;
}
var DENIED_TXT='सूचना बंद है (blocked) — फ़ोन की Settings → Apps → Chrome → Notifications चालू करें; फिर Chrome → Settings → Site settings → Notifications में followup.dr-manoj.in को Allow करें; फिर यहाँ दोबारा दबाएँ';
async function pushEnable(){
  var b=document.getElementById('pushBtn'); if(b) b.disabled=true;
  _pushState('रुकें… Chrome से अनुमति माँग रहे हैं (ऊपर पूछे तो Allow दबाएँ)', false);
  _pushDiag('tap');
  try{
    var perm;
    try{ perm=await _withTimeout(Notification.requestPermission(), 25000, 'permission-timeout'); }
    catch(e){ if(String(e&&e.message).indexOf('permission-timeout')>=0){ _pushDiag('permission-timeout'); _pushState('Chrome ने पूछा ही नहीं — address bar में घंटी (bell) का निशान दबाएँ और Allow चुनें, या Chrome → Site settings → Notifications में followup.dr-manoj.in को Allow करें', true); if(b) b.disabled=false; return; } throw e; }
    if(perm!=='granted'){ _pushDiag('perm-'+perm); _pushState(DENIED_TXT, true); if(b) b.disabled=false; return; }
    _pushState('अनुमति मिली — फ़ोन को जोड़ रहे हैं…', false);
    await _pushSubscribe();
    _pushDiag('subscribed');
    _pushSay('✅ चालू — test सूचना भेजी गई');
    _pushState('✅ चालू — अब test सूचना आनी चाहिए', false);
    if(b) b.style.display='none'; var t=document.getElementById('pushTestBtn'); if(t) t.style.display='';
    pushTest();
  }catch(e){ var msg=(e&&(e.name+': '+e.message))||String(e); _pushDiag('error', {error: msg}); _pushState('नहीं हो पाया — ' + msg + ' — दोबारा दबाएँ', true); if(b) b.disabled=false; }
}
async function pushTest(){
  try{ var r=await (await fetch('/portal/push/test',{method:'POST'})).json(); _pushDiag('test', {error: r.ok?'':('sent='+r.sent+' failed='+r.failed)});
       _pushSay(r.ok?'✅ test सूचना भेजी गई — ऊपर देखें':'test नहीं पहुँची — सूचना दोबारा चालू करें'); }
  catch(e){ _pushSay('server से जवाब नहीं'); }
}
(async function(){
  try{
    if(!('serviceWorker' in navigator)||!('PushManager' in window)||!('Notification' in window)){ _pushDiag('unsupported', {error: navigator.userAgent.slice(0,80)}); return; }
    var st=await (await fetch('/portal/push/status',{cache:'no-store'})).json();
    if(!st||!st.ok||!st.agent||!st.ready) return;
    var card=document.getElementById('pushCard'); if(card) card.style.display='';
    _pushDiag('load', {sw: (await navigator.serviceWorker.getRegistrations()).length + ' reg'});
    if(Notification.permission==='granted'){
      try{ await _pushSubscribe(); _pushDiag('refreshed'); }catch(e){ _pushDiag('refresh-error', {error: String(e&&e.message||e)}); }
      _pushSay('✅ कॉल सूचना चालू है');
      var b=document.getElementById('pushBtn'); if(b) b.style.display='none'; var t=document.getElementById('pushTestBtn'); if(t) t.style.display='';
    } else if(Notification.permission==='denied'){
      _pushState(DENIED_TXT, true);
    }
  }catch(e){ _pushDiag('load-error', {error: String(e&&e.message||e)}); }
})();
"""


# ================================================================ S1373_LAB_PHONE_ALERTS (the parent, S715, 15-Dec-2026; the owner 16:56: "Sukhveer
# and lab staff should have the phone alert switched on for them"). The card above is for logins that own a ringing phone, so the lab's staff
# had no way to switch alerts on and NK's off-time alerts reached nobody. For the logins NK names (setting lab.staff.logins while lab.staff.on
# = 1, read only): one bar on their home until the phone's alert is on. A phone asks its owner's "Allow" ONCE, and no server can press that;
# after it the bar is gone and every opening of the home keeps the alert joined by itself.  Off: /root/portal/_off/S1373
LAB_OFF = os.environ.get("S1373_OFF", "/root/portal/_off/S1373")
LAB_FIN_DB = os.environ.get("S1373_FIN_DB", "/root/finance/finance.db")
LAB_JS_URL = "/portal/push/lab.js"


def lab_login(user):
    u = str(user or "").strip().lower()
    if not u or os.path.exists(LAB_OFF):
        return False
    try:
        import sqlite3
        c = sqlite3.connect("file:%s?mode=ro" % LAB_FIN_DB, uri=True, timeout=2)
        try:
            s = dict(c.execute("SELECT key, value FROM setting WHERE key IN ('lab.staff.on', 'lab.staff.logins')").fetchall())
        finally:
            c.close()
        return str(s.get("lab.staff.on") or "").strip() == "1" and u in [x.strip().lower() for x in str(s.get("lab.staff.logins") or "").split(",")]
    except Exception:                                    # noqa: BLE001 -- no bar, nothing else changes
        return False


# S1379_BHAWNA_PHONE_ALERT (the parent, S716, 15-Dec-2026; his 'start' 18:18): NK's urgent-sample alert goes to the lab desk's login too (setting
# lab.desk.logins, else bhawna -- NK's own rule in lab_staff_push.desk_logins), and she had no way to join a phone. The same bar, in
# English, on her home; once ONE phone of hers is joined no other screen of hers asks.  Off: /root/portal/_off/S1379
DESK_OFF = os.environ.get("S1379_OFF", "/root/portal/_off/S1379")


def desk_login(user):
    u = str(user or "").strip().lower()
    if not u or os.path.exists(DESK_OFF) or lab_login(u):
        return False
    try:
        import sqlite3
        c = sqlite3.connect("file:%s?mode=ro" % LAB_FIN_DB, uri=True, timeout=2)
        try:
            r = c.execute("SELECT value FROM setting WHERE key='lab.desk.logins'").fetchone()
        finally:
            c.close()
        names = [x.strip().lower() for x in str((r[0] if r else "") or "").replace(";", ",").split(",") if x.strip()]
        return u in (names or ["bhawna"])
    except Exception:                                    # noqa: BLE001 -- no bar, nothing else changes
        return False


LAB_JS = r"""/* S1373 */(function(){
if(window._s1373)return;window._s1373=1;
function diag(step,err){try{fetch('/portal/push/diag',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({step:'lab-'+step,error:err||'',perm:(window.Notification?Notification.permission:'none'),standalone:!!(window.matchMedia&&window.matchMedia('(display-mode: standalone)').matches)})}).catch(function(){});}catch(e){}}
function b64(s){var p='='.repeat((4-s.length%4)%4),b=atob((s+p).replace(/-/g,'+').replace(/_/g,'/')),a=new Uint8Array(b.length);for(var i=0;i<b.length;i++)a[i]=b.charCodeAt(i);return a;}
function lim(p,ms,l){return Promise.race([p,new Promise(function(_,n){setTimeout(function(){n(new Error(l));},ms);})]);}
function active(r){return new Promise(function(ok){if(r.active){ok(r);return;}var w=r.installing||r.waiting;if(!w){ok(r);return;}w.addEventListener('statechange',function(){if(w.state==='activated'||w.state==='redundant')ok(r);});});}
async function join(){
 var k=await (await fetch('/portal/push/key',{cache:'no-store'})).json();if(!k.ok)throw new Error('nokey');
 var reg=await lim(navigator.serviceWorker.register('/portal/sw.js',{scope:'/portal'}),15000,'sw-register-timeout');await lim(active(reg),20000,'sw-activate-timeout');
 var sub=await reg.pushManager.getSubscription();
 if(!sub)sub=await lim(reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:b64(k.key)}),20000,'subscribe-timeout');
 var r=await fetch('/portal/push/subscribe',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({subscription:sub.toJSON()})});
 if(!r.ok)throw new Error('save-'+r.status);return reg;}
var box,txt,btn;
function bar(t,b,red){var host=document.querySelector('main')||document.querySelector('.wrap')||document.body;
 if(!box){box=document.createElement('div');box.id='s1373bar';box.style.cssText='border-radius:12px;padding:12px 14px;margin:0 0 10px;color:#fff;font-family:system-ui,-apple-system,sans-serif;display:flex;flex-direction:column;gap:10px';
  txt=document.createElement('div');txt.style.cssText='font-size:15px;font-weight:700;line-height:1.45';btn=document.createElement('button');btn.type='button';
  btn.style.cssText='border:0;border-radius:10px;background:#fff;color:#8E2A20;font-size:17px;font-weight:800;padding:12px;min-height:48px;width:100%';btn.onclick=tap;box.appendChild(txt);box.appendChild(btn);host.insertBefore(box,host.firstChild);}
 box.style.background=red?'#B23A2E':'#0E6E5C';txt.textContent=t;btn.hidden=!b;btn.style.display=b?'':'none';btn.disabled=false;btn.textContent=b||'';}
var T={blocked:'फ़ोन अलर्ट बंद है (blocked)। ऊपर address के पास ताले 🔒 के निशान → Permissions → Notifications → Allow करें, फिर यह पेज दोबारा खोलें।',ask:'फ़ोन पूछेगा — Allow दबाइए',need:'फ़ोन अलर्ट अभी बंद है — Allow दबाना ज़रूरी है',join:'जोड़ रहे हैं…',on:'फ़ोन अलर्ट चालू ✓ — अब लैब के ज़रूरी अलर्ट इसी फ़ोन पर आएँगे',nt:'✅ NK लैब · फ़ोन अलर्ट चालू',nb:'ज़रूरी अलर्ट यहीं आएँगे',fail:'नहीं हो पाया — दोबारा दबाइए',nob:'इस browser में फ़ोन अलर्ट नहीं आते — Clinic app को Chrome में खोलिए',broke:'फ़ोन अलर्ट टूट गया है',off:'फ़ोन अलर्ट बंद है — एक बार चालू कीजिए',btn:'फ़ोन अलर्ट चालू करें'};
var EN={blocked:'Phone alerts are blocked. Tap the lock 🔒 beside the address → Permissions → Notifications → Allow, then open this page again.',ask:'The phone will ask — press Allow',need:'Phone alerts are still off — please press Allow',join:'Joining…',on:'Phone alerts are on ✓ — urgent lab alerts will come to this phone',nt:'✅ NK Lab · phone alerts on',nb:'Urgent lab alerts will come here',fail:'That did not work — tap again',nob:'This browser cannot receive phone alerts — open the Clinic app from its icon on your phone',broke:'Phone alerts have stopped — switch them on again',off:'Phone alerts are off — switch them on once',btn:'Switch on phone alerts'};   /* S1379: the lab desk's login reads English */
async function tap(){btn.disabled=true;txt.textContent=T.ask;diag('tap');
 try{var p=await lim(Promise.resolve(Notification.requestPermission()),40000,'permission-timeout');
  if(p!=='granted'){diag('perm-'+p);if(p==='denied')bar(T.blocked,'',true);else bar(T.need,T.btn,true);return;}
  txt.textContent=T.join;var reg=await join();diag('subscribed');
  bar(T.on,'',false);
  try{await reg.showNotification(T.nt,{body:T.nb,tag:'lab-on',icon:'/portal/pwa-icon-192.png',data:{url:'/portal'}});}catch(e){}
  setTimeout(function(){if(box)box.remove();box=null;},6000);
 }catch(e){diag('error',String(e&&e.message||e));bar(T.fail,T.btn,true);}}
(async function(){try{
 var st=await (await fetch('/portal/push/status',{cache:'no-store'})).json();if(!st||!st.ok||!(st.lab||st.agent)||!st.ready)return;
 if(st.agent){if(document.getElementById('pushCard'))return;T=Object.assign({},T,{on:'कॉल अलर्ट चालू ✓ — फ़ोन बजते ही मरीज़ का नाम इसी फ़ोन पर आएगा',nt:'✅ कॉल अलर्ट चालू',nb:'फ़ोन बजते ही नाम यहीं आएगा',off:'कॉल अलर्ट बंद है — एक बार चालू कीजिए',btn:'कॉल अलर्ट चालू करें',broke:'कॉल अलर्ट टूट गया है'});}   /* S1403: a login with a ringing phone, on its own home -- the tile home has its card */
 if(st.desk){T=EN;if(st.subs&&!(window.Notification&&Notification.permission==='granted'))return;}   /* S1379: one phone of hers is joined -- her other screens do not ask */
 if(!('serviceWorker' in navigator)||!('PushManager' in window)||!('Notification' in window)){diag('unsupported');bar(T.nob,'',true);return;}
 if(Notification.permission==='granted'){try{await join();diag('refreshed');}catch(e){diag('refresh-error',String(e&&e.message||e));if(!st.subs)bar(T.broke,T.btn,true);}return;}
 if(Notification.permission==='denied'){diag('denied');bar(T.blocked,'',true);return;}
 diag('asked');bar(T.off,T.btn,true);
}catch(e){}})();
})();
"""


def install_lab(app, login_required, sso_user):
    @app.route(LAB_JS_URL)
    @login_required
    def push_lab_js():
        resp = make_response(LAB_JS)
        resp.headers["Content-Type"] = "application/javascript; charset=utf-8"
        resp.headers["Cache-Control"] = "no-cache"
        return resp

    @app.after_request
    def push_lab_hook(resp):
        """The tile home of a lab login (Sandeep, Surendra, Vikky) carries the same bar. Display only."""
        try:
            if request.method != "GET" or resp.status_code != 200 or (request.path or "").rstrip("/") != "/portal":
                return resp
            if resp.mimetype != "text/html" or resp.direct_passthrough or resp.is_streamed or not (lab_login((sso_user(request) or {}).get("user")) or desk_login((sso_user(request) or {}).get("user"))):
                return resp
            html = resp.get_data(as_text=True)
            i = html.lower().rfind("</body>")
            if i < 0 or LAB_JS_URL in html:
                return resp
            resp.set_data(html[:i] + '<script src="%s" defer></script>' % LAB_JS_URL + html[i:])
        except Exception:                                # noqa: BLE001 -- the page exactly as it was
            pass
        return resp
