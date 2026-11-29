"""harness_s985.py -- kit S985_ONE_XRAY_PLACE. One finance-like Flask app on the given module folder and a COPY of the database:
each request's status, Location, body md5 and a few yes/no facts go to a JSON file. Never prints page text.
Usage: harness_s985.py MOD_DIR OUT_JSON DB_COPY ASSETS_DB"""
import re, hashlib, json, os, sqlite3, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
src, out_path, dbsrc, assets = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
sys.path[:0] = [src]
os.environ["ASSETS_DB"] = assets
import flask
from flask import Flask, request, g
app = Flask(__name__); app.config["TESTING"] = True
DB = out_path + ".db"
shutil.copy(dbsrc, DB)
def db():
    if "con" not in g:
        g.con = sqlite3.connect(DB); g.con.row_factory = sqlite3.Row
    return g.con
USERS = {"manoj": ["checker"], "bhawna": ["checker"], "shavez": ["maker"], "nobody": []}
def require(*roles, unit=None):
    u = request.headers.get("X-T", "")
    have = USERS.get(u)
    if not have or not (set(roles) & set(have)):
        return None, ("no", 403)
    return {"user": u, "roles": have}, None
def audit(*a, **k): pass
import owner_sheets; owner_sheets.init(app, db, require, audit, unit="clinic")
import xray_film; xray_film.init(app, db, require, audit, unit="slips")
import clinic_lists; clinic_lists.init(app, db, require, audit, unit="slips")
c = app.test_client()
REQ = json.loads(open(os.path.join(HERE, "reqs_s985.json")).read())
res = {}
for name, who, url in REQ:
    r = c.get(url, headers={"X-T": who})
    body = r.get_data()
    t = body.decode("utf-8", "replace")
    res[name] = dict(st=r.status_code, loc=r.headers.get("Location", ""), md5=hashlib.md5(body).hexdigest(),
                     n=len(body), facts={k: (k in t) for k in ["X-rays</p>", "Needs you", "so far", "xp-head", "<iframe src='/scanapp/xray'",
                       "<base href='/finance/clinic/sheets/'>", "waiting in the sorting desk", "Film bought", "Not permitted",
                       "Nothing needs you", "tab=prices", "tab=prices&amp;kind=xray", "Films left", "films left in the machine", "X-ray film", "<h1>"]},
                     tabs=(t.split("aria-label='X-ray tabs'>", 1)[1].split("</nav>", 1)[0].count("href='/finance/slips/xray?tab=") if "aria-label='X-ray tabs'>" in t else 0), tail_h1=hashlib.md5(t.split("</h1>",1)[-1].encode()).hexdigest(), tail_body=hashlib.md5(re.split(r"<body[^>]*>", t, 1)[-1].encode()).hexdigest(), body_tail=hashlib.md5(t.split("</nav></div>", 1)[-1].encode()).hexdigest()
                     if "xp-head" in t else "")
json.dump(res, open(out_path, "w"), indent=0)
os.remove(DB)
print("done", len(res))
