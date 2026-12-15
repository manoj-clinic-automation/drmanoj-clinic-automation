#!/usr/bin/env python3
"""make_s1379.py <dir with the live portal_push.py bhawna_home.py> <out dir> -- S1379's two files from their live bytes (pinned):
exact, once-only edits. The phone-alert bar of S1373 for the lab desk's login too (Dr Bhawna), in English, on her own home."""
import hashlib, os, sys
SRC, OUT = sys.argv[1], sys.argv[2]
FROM = {"portal_push.py": "4aa106971c81efaa469256204736988a", "bhawna_home.py": "9cdc52d9eecd0a4ee693098bbba00e4d"}


def rd(n):
    b = open(os.path.join(SRC, n), "rb").read()
    h = hashlib.md5(b).hexdigest()
    if h != FROM[n]:
        sys.exit("!! %s is %s, not %s" % (n, h[:8], FROM[n][:8]))
    return b.decode("utf-8")


def one(s, a, b, n=1):
    if s.count(a) != n:
        sys.exit("!! %d hits (not %d) for %r" % (s.count(a), n, a[:80]))
    return s.replace(a, b)


p = rd("portal_push.py")
p = one(p, '"lab": lab_login(user), "subs"', '"lab": lab_login(user) or desk_login(user), "desk": desk_login(user), "subs"')
p = one(p, 'LAB_JS = r"""/* S1373 */(function(){\n', '''# S1379_BHAWNA_PHONE_ALERT (the parent, S716, 15-Dec-2026; his 'start' 18:18): NK's urgent-sample alert goes to the lab desk's login too (setting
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
''')
W = [  # (the words as they are, the key, the English)
 ("'फ़ोन अलर्ट बंद है (blocked)। ऊपर address के पास ताले 🔒 के निशान → Permissions → Notifications → Allow करें, फिर यह पेज दोबारा खोलें।'", "blocked",
  "'Phone alerts are blocked. Tap the lock 🔒 beside the address → Permissions → Notifications → Allow, then open this page again.'"),
 ("'फ़ोन पूछेगा — Allow दबाइए'", "ask", "'The phone will ask — press Allow'"),
 ("'फ़ोन अलर्ट अभी बंद है — Allow दबाना ज़रूरी है'", "need", "'Phone alerts are still off — please press Allow'"),
 ("'जोड़ रहे हैं…'", "join", "'Joining…'"),
 ("'फ़ोन अलर्ट चालू ✓ — अब लैब के ज़रूरी अलर्ट इसी फ़ोन पर आएँगे'", "on", "'Phone alerts are on ✓ — urgent lab alerts will come to this phone'"),
 ("'✅ NK लैब · फ़ोन अलर्ट चालू'", "nt", "'✅ NK Lab · phone alerts on'"),
 ("'ज़रूरी अलर्ट यहीं आएँगे'", "nb", "'Urgent lab alerts will come here'"),
 ("'नहीं हो पाया — दोबारा दबाइए'", "fail", "'That did not work — tap again'"),
 ("'इस browser में फ़ोन अलर्ट नहीं आते — Clinic app को Chrome में खोलिए'", "nob", "'This browser cannot receive phone alerts — open the Clinic app from its icon on your phone'"),
 ("'फ़ोन अलर्ट टूट गया है'", "broke", "'Phone alerts have stopped — switch them on again'"),
 ("'फ़ोन अलर्ट बंद है — एक बार चालू कीजिए'", "off", "'Phone alerts are off — switch them on once'"),
 ("'फ़ोन अलर्ट चालू करें'", "btn", "'Switch on phone alerts'"),
]
a, z = p.index('LAB_JS = r"""'), p.index("def install_lab(")
js = p[a:z]
for hi, k, en in W:
    js = one(js, hi, "T." + k, 4 if k == "btn" else 1)
js = one(js, "var BLOCKED=T.blocked;", "var T={%s};\nvar EN={%s};   /* S1379: the lab desk's login reads English */" % (
    ",".join("%s:%s" % (k, hi) for hi, k, en in W), ",".join("%s:%s" % (k, en) for hi, k, en in W)))
js = js.replace("BLOCKED", "T.blocked")
js = one(js, "if(!st||!st.ok||!st.lab||st.agent||!st.ready)return;\n",
         "if(!st||!st.ok||!st.lab||st.agent||!st.ready)return;\n"
         " if(st.desk){T=EN;if(st.subs&&!(window.Notification&&Notification.permission==='granted'))return;}   /* S1379: one phone of hers is joined -- her other screens do not ask */\n")
p = p[:a] + js + p[z:]
p = one(p, 'or not lab_login((sso_user(request) or {}).get("user")):', 'or not (lab_login((sso_user(request) or {}).get("user")) or desk_login((sso_user(request) or {}).get("user"))):')

b = rd("bhawna_home.py")
b = one(b, 'VERSION = "S1358"  # + S1358', 'VERSION = "S1379"  # + S1379 (her phone-alert bar; a home left open renews itself when the version moves, F-2211)\n# S1358  # + S1358')
b = one(b, "})();</script></body></html>\"\"\"", "})();</script><script src=\"/portal/push/lab.js\" defer></script></body></html>\"\"\"")
b = one(b, "function mine(){fetch('/finance/mine/api',{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).then(function(j){\n if(!j||!j.ok)return;",
        "function fresh(v){if(!v||v==='__VERSION__')return;try{if(sessionStorage.getItem('s1379v')===v)return;sessionStorage.setItem('s1379v',v);}catch(e){return;}location.reload();}   /* S1379: once per version */\n"
        "function mine(){fetch('/finance/mine/api',{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).then(function(j){\n if(!j||!j.ok)return;fresh(j.version);")
for n, t in (("portal_push.py", p), ("bhawna_home.py", b)):
    compile(t, n, "exec")
    o = t.encode("utf-8")
    open(os.path.join(OUT, n), "wb").write(o)
    print("%s  %s" % (hashlib.md5(o).hexdigest(), n))
