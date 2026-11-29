# edge_s987.py -- S987 build-time probe (not run by the installer): the count card on chosen days, words only, no patient data.
import os, re, sys, shutil, sqlite3, tempfile, datetime as dt
sys.path[:0]=["/tmp/s987L/new"]; os.environ["ASSETS_DB"]=os.path.expanduser("~/s549/w/assets_fix.db")
from flask import Flask, request, g
app=Flask(__name__); tmp=tempfile.mkdtemp(); DB=tmp+"/db"; shutil.copy(os.path.expanduser("~/s549/db/finance.db"),DB)
def db():
    if "con" not in g: g.con=sqlite3.connect(DB); g.con.row_factory=sqlite3.Row
    return g.con
def require(*r,unit=None): return ({"user":"manoj","roles":["checker"]},None)
import owner_sheets, xray_film, clinic_lists, xray_place
owner_sheets.init(app,db,require,None,unit="clinic"); xray_film.init(app,db,require,None,unit="slips"); clinic_lists.init(app,db,require,None,unit="slips")
for d in ("2026-11-06","2026-11-07","2026-11-08","2026-12-01","2026-12-02"):
    day=dt.date.fromisoformat(d); xray_film._today=lambda day=day: day; xray_place.XF._today=xray_film._today
    t=app.test_client().get("/finance/slips/xray").get_data(as_text=True)
    m=re.search(r"<div class='card'><h3>(?:[A-Z]+ FROM THE 1ST|[A-Z]+ &middot;).*?</div>",t,re.S)
    print(d, "|", re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",m.group(0))).replace("&middot;","·").replace("&mdash;","—")[:330] if m else "NO CARD")
