#!/usr/bin/env python3
"""whole_s1011.py -- the WHOLE month reading, FROM vs TO, on a copy (memory): every field equal but the one STOCK row."""
import datetime as dt, importlib.util, json, os, sqlite3, sys
FIN, DB, FROM, TO = sys.argv[1:5]
sys.path.insert(0, FIN); os.environ["FINANCE_DB"] = DB
def load(p, n):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
src = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
def mem():
    c = sqlite3.connect(":memory:"); src.backup(c); c.row_factory = None; return c
now = dt.datetime(2026, 11, 30, 13, 0)
a = load(FROM, "mr_from").read(mem(), {}, now); b = load(TO, "mr_to").read(mem(), {}, now)
for x in (a, b): x.pop("built", None); x.pop("version", None)
def strip(o):
    if isinstance(o, dict): return {k: strip(v) for k, v in o.items()}
    if isinstance(o, list): return [strip(v) for v in o if not (isinstance(v, dict) and "STOCK bills" in str(v.get("label", "")))]
    return o
# the Sanjeevni subtotal and the month's grand total / cash move by exactly the STOCK line's own amount (0 for a matched pair)
def net(m):
    h = [x for x in m["revenue"]["heads"] if x.get("key") == "sanj"]
    return sum(r["total"] for r in (h[0]["rows"] if h else []) if "STOCK bills" in str(r.get("label", "")))
moves = True
for ma, mb in zip(a["months"], b["months"]):
    d = net(mb)
    ha = [x for x in ma["revenue"]["heads"] if x.get("key") == "sanj"]; hb = [x for x in mb["revenue"]["heads"] if x.get("key") == "sanj"]
    if ha and hb:
        moves = moves and hb[0]["sub"]["total"] - ha[0]["sub"]["total"] == d and hb[0]["sub"]["cash"] - ha[0]["sub"]["cash"] == d
        moves = moves and mb["revenue"]["total"]["total"] - ma["revenue"]["total"]["total"] == d
        for x, y in ((ha[0], hb[0]),):
            y["sub"] = x["sub"]
        for k in ("total", "cash_p", "cash_pct"):
            mb["revenue"][k] = ma["revenue"][k]
        for k, v in list((mb.get("summary") or {}).items()):       # the summary's money follows the grand total: it may move by d only
            va = (ma.get("summary") or {}).get(k)
            if v != va and isinstance(v, (int, float)) and isinstance(va, (int, float)):
                moves = moves and (v - va == d or k.endswith("_pct"))
                mb["summary"][k] = va
same = moves and json.dumps(strip(a), sort_keys=True, default=str) == json.dumps(strip(b), sort_keys=True, default=str)
nst = json.dumps(b, default=str).count("STOCK bills")
print("WHOLE: the rest equal=%s · STOCK rows in TO=%d · months=%d · unread FROM=%d TO=%d" % (same, nst, len(b["months"]),
      sum(len(m.get("unread") or []) for m in a["months"]), sum(len(m.get("unread") or []) for m in b["months"])))
sys.exit(0 if same and nst == 1 else 1)
