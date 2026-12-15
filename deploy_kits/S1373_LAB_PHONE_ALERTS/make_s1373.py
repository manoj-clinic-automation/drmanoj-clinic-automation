#!/usr/bin/env python3
"""make_s1373.py <dir with the live portal_push.py staff_home.py> <out dir> -- S1373's two files from their live bytes (pinned)."""
import hashlib, os, sys
SRC, OUT = sys.argv[1], sys.argv[2]; HERE = os.path.dirname(os.path.abspath(__file__))
FROM = {"portal_push.py": "73c5c7d7804ccff14ddf961fa36e4c8a", "staff_home.py": "fa3b8269ed7cb5d5dbe11bf7c72cec15"}
def rd(n):
    b = open(os.path.join(SRC, n), "rb").read(); h = hashlib.md5(b).hexdigest()
    if h != FROM[n]:
        sys.exit("!! %s is %s, not %s" % (n, h[:8], FROM[n][:8]))
    return b.decode("utf-8")
def one(s, a, b):
    if s.count(a) != 1:
        sys.exit("!! %d hits for %r" % (s.count(a), a[:70]))
    return s.replace(a, b)
p = rd("portal_push.py")
p = one(p, '"agent": is_agent, "subs"', '"agent": is_agent, "lab": lab_login(user), "subs"')
p = one(p, "    # S419: the outcome page and the doctor's counts, from their own module\n",
        "    try:                                # S1373: the lab staff's phone alert\n        install_lab(app, login_required, sso_user)\n"
        "    except Exception as _ex:            # noqa: BLE001\n        print(\"S1373 lab alert bar NOT mounted: %r\" % (_ex,))\n\n"
        "    # S419: the outcome page and the doctor's counts, from their own module\n")
p = p.rstrip("\n") + "\n" + open(os.path.join(HERE, "pp_block_S1373.txt"), encoding="utf-8").read()
h = rd("staff_home.py")
h = one(h, 'VERSION = "S1369"\n', 'VERSION = "S1373"\n')
h = one(h, "})();</script></body></html>\"\"\"\n", "})();</script><script src=\"/portal/push/lab.js\" defer></script></body></html>\"\"\"\n")      # the phone alert's bar (portal_push.py)
# a home left open in the app stayed the old page after an update (the owner saw it on 15-Dec 16:58): it now renews itself, once per version
h = one(h, "function mine(){j('__API__').then(function(d){", "function fresh(v){if(!v||v==='__VERSION__'||$('ipd').value)return;try{if(sessionStorage.getItem('s1373v')===v)return;sessionStorage.setItem('s1373v',v);}catch(e){return;}location.reload();}\n"
        "function mine(){j('__API__').then(function(d){fresh(d&&d.version);")
for n, t in (("portal_push.py", p), ("staff_home.py", h)):
    compile(t, n, "exec"); open(os.path.join(OUT, n), "wb").write(t.encode("utf-8")); print(n, hashlib.md5(t.encode("utf-8")).hexdigest())
