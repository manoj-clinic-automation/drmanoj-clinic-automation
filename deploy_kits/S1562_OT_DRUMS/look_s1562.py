"""look_s1562.py <assetapp dir> <scratch> -> prints md5 of chosen pages (bar's OT drums item removed) for old/new comparison."""
import os, sys, hashlib, re, datetime
APP, SCR = sys.argv[1], sys.argv[2]
os.makedirs(SCR, exist_ok=True); db = os.path.join(SCR, "look.db")
for p in (db,):
    if os.path.exists(p): os.remove(p)
os.environ["ASSETS_DB"] = db; os.environ["ASSETS_UPLOADS"] = os.path.join(SCR, "up"); sys.path.insert(0, APP)
import asset_register as A
U = {"owner": {"id": 1, "username": "manoj", "display_name": "Dr Manoj", "role": "owner", "active": 1},
     "manager": {"id": 2, "username": "shavez", "display_name": "Shavez", "role": "manager", "active": 1},
     "reception": {"id": None, "username": "reception", "display_name": "Reception", "role": "reception", "active": 1}}
W = {"u": None}; A.current_user = lambda: W["u"]; c = A.app.test_client()
for who, path in [("owner", "/"), ("owner", "/procroom"), ("owner", "/assets"), ("owner", "/renewals"), ("manager", "/"),
                  ("manager", "/bills"), ("reception", "/intake"), ("owner", "/admin"), ("owner", "/stationery")]:
    W["u"] = U[who]; r = c.get(path); b = r.get_data(as_text=True)
    b = re.sub(r'<a[^>]*href="[^"]*/ot/drums[^"]*"[^>]*>OT drums</a>', "", b)
    b = re.sub(r"\d{4}-\d\d-\d\d[ T]\d\d:\d\d(:\d\d)?", "T", b)
    print(who, path, r.status_code, hashlib.md5(b.encode()).hexdigest()[:10], len(b))
