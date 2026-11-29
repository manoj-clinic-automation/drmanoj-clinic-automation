"""shape_s999: every register day of the last 60 on a COPY -- day_check and clinic_money digests (counts only). <code> <db> <out>"""
import hashlib, json, os, shutil, sqlite3, sys
code, dbsrc, outp = sys.argv[1:4]
os.environ.update(REGPUSH_SPAWN="0", TZ="Asia/Kolkata")
sys.path.insert(0, code); os.chdir(code)
w = outp + ".db"
_src = sqlite3.connect("file:%s?mode=ro" % os.path.abspath(dbsrc), uri=True)
con = sqlite3.connect(w); _src.backup(con); _src.close(); con.row_factory = sqlite3.Row
import day_check as DC, clinic_money as CM
days = [r[0] for r in con.execute("SELECT business_date FROM clinic_register_day ORDER BY business_date DESC LIMIT 60")]
days += ["2026-11-28", "2026-11-29"]
out, err = {}, 0
for d in sorted(set(days)):
    try:
        c = DC.check_day(con, d)
        m = CM.match_day(con, d)
        dig = dict(state=c.get("state"), cards=sorted(x["key"] for x in c.get("cards") or []), left=(c.get("top") or {}).get("left"),
                   top=sorted((k, v) for k, v in (c.get("top") or {}).items() if k in ("reg", "doc", "nid", "back", "missing")),
                   counts=c.get("counts"), m=(m.get("p1") or {}).get("diff_p"), mv=m.get("verdict"), nflags=len(m.get("flags") or []))
        out[d] = hashlib.md5(json.dumps(dig, sort_keys=True, default=str).encode()).hexdigest()
    except Exception as ex:   # noqa: BLE001
        err += 1; out[d] = "error:%s" % type(ex).__name__
json.dump(out, open(outp, "w"))
print("days %d errors %d" % (len(out), err))
con.close(); os.remove(w)
