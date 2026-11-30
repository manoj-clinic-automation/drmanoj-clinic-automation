"""live_s1017.py -- the live shape: each month's hold words and every pending return's stage, FROM vs TO, on a database copy (read only;
the copy is copied again). Counts, dealer keys and stages only.   python3 -B live_s1017.py <app dir> <finance.db copy>"""
import os, shutil, sqlite3, sys, tempfile, json
APP, SRC = sys.argv[1], sys.argv[2]
T = tempfile.mkdtemp(prefix="s1017live_")
DB = os.path.join(T, "f.db")
shutil.copy2(SRC, DB)
os.environ["FINANCE_DB"] = DB
sys.path.insert(0, os.path.abspath(APP))
import scan_register as SR
con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
out = {}
ms = sorted({str(x["month"]) for x in SR.s740_model(con)["returns"]} | {"2026-10", "2026-11"})
for m in ms:
    n = SR.s749_month_open(con, m)
    out[m] = dict(returns=n.get("returns"), open=n.get("open"), neft=n.get("neft"), words=n.get("words"))
pend = [(x["key"].split(":")[0], x["month"], x.get("stage")) for x in SR.s740_pending(con)]
print(json.dumps(dict(months=out, pending=pend), ensure_ascii=False))
shutil.rmtree(T, ignore_errors=True)
