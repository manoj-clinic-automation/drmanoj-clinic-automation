#!/usr/bin/env python3
# walk_s1180.py NEWDIR OLDDIR COPYDB [--control] -- kit S1180_SHORT_LIST_RECENT. Each probe in its own python on its own copy: the order list
# (order_track_page.model + page, English and the staff's view) from NEWDIR (the kit laid over) beside OLDDIR (the live files). ORACLE: the
# live 'Came short' list cut by the rule here (a line open / part, or placed in the last 7 days); the rest folded, each order once; the page
# outside the section unchanged. Last line "S1180 walk N/M" or "CONTROL: R/M went red as they must". Prints no phone number.
import json, os, re, sqlite3, subprocess, sys, tempfile, shutil, datetime as dt
NEW, OLD, DB = sys.argv[1], sys.argv[2], sys.argv[3]
CONTROL = "--control" in sys.argv
TMP = tempfile.mkdtemp(prefix="w1180_")
PROBE = r'''
import json, os, sys, sqlite3, re, datetime as dt
sys.path.insert(0, os.getcwd())
import flask
app = flask.Flask("walk")
import porders_s454, order_track_page as TP
a = sys.argv[1:]
c = sqlite3.connect(os.environ["FINANCE_DB"], timeout=60); c.row_factory = sqlite3.Row
if os.environ.get("W_PAGES") is not None:
    c.execute("UPDATE setting SET value=? WHERE key='book.pages'", (os.environ["W_PAGES"],)); c.commit()
if "boom" in a and hasattr(TP, "_s1180_split"):
    def _b(*x, **k): raise RuntimeError("forced")
    TP._s1180_split = _b
out = {}
with app.test_request_context("/finance/porders/s454/track"):
    for en in (True, False):
        m = TP.model(c, en)
        h = TP.page(c, {"user": "manoj"}, "owner", "manoj", en)
        h = h[0] if isinstance(h, tuple) else (h if isinstance(h, str) else h.get_data(as_text=True))
        i = h.find('<details class="s7sec" id="sec_short"'); j = h.find('<div class="s7col">', i)
        sec = h[i:j]
        rest = re.sub(r'data-tile="sec_short"[^>]*><b[^>]*>\d+</b>', "TILE", h[:i] + h[j:])
        rest = re.sub(r"\d\d:\d\d", "HH:MM", rest)
        tile = re.search(r'data-tile="sec_short"[^>]*><b[^>]*>(\d+)</b>', h)
        f = sec.find('id="s1180old"')
        out["en" if en else "hi"] = dict(sh=[[s["id"], str(s.get("created_at") or ""), [str(x.get("state")) for x in s.get("lines") or []]] for s in m["sh"]],
                                         tile=int(tile.group(1)) if tile else None, fold=f >= 0, fold_n=(sec[f:].count('data-order') if f >= 0 else 0),
                                         sec_n=sec.count('data-order'), rest=rest, sec=sec)
print("JSON" + json.dumps(out))
'''
def run(d, db, *args, **env):
    e = dict(os.environ, FINANCE_DB=db, PYTHONHASHSEED="0", TZ="Asia/Kolkata", PYTHONDONTWRITEBYTECODE="1", **env)
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", PROBE] + list(args), cwd=d, env=e, capture_output=True, text=True, timeout=600)
    for ln in p.stdout.splitlines():
        if ln.startswith("JSON"):
            return json.loads(ln[4:])
    return {"ERR": (p.stderr or p.stdout)[-400:]}
def copy(tag):
    p = os.path.join(TMP, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); t = sqlite3.connect(p); s.backup(t); t.close(); s.close()
    return p
R = []
def check(n, ok, what):
    R.append(bool(ok)); print(("ok   " if ok else "FAIL ") + n + " " + str(what)[:400])
try:
    c0 = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    base = str(c0.execute("SELECT value FROM setting WHERE key='book.pages'").fetchone()[0] or ""); c0.close()
    words = [w.strip() for w in base.split(",") if w.strip()]
    on = ",".join(words if "track" in words else words + ["track"])
    off = ",".join(w for w in words if w != "track")
    newd = OLD if CONTROL else NEW
    A = run(OLD, copy("a"), W_PAGES=on); B = run(newd, copy("b"), W_PAGES=on)
    Ao = run(OLD, copy("ao"), W_PAGES=off); Bo = run(newd, copy("bo"), W_PAGES=off)
    F = run(newd, copy("f"), "boom", W_PAGES=on)
    for X in (A, B, Ao, Bo, F):
        if "ERR" in X:
            print("     probe:", X["ERR"][-300:])
    cut = (dt.date.today() - dt.timedelta(days=7)).isoformat()
    for lang in ("en", "hi"):
        a, b = A.get(lang) or {}, B.get(lang) or {}
        exp = [s for s in a.get("sh") or [] if any(x in ("open", "part") for x in s[2]) or s[1][:10] >= cut]
        old = [s for s in a.get("sh") or [] if s not in exp]
        check("V1" + lang, b.get("sh") == exp and b.get("tile") == len(exp), "%s: 'Came short' %d -> %d (the tile %s); kept %s" % (lang, len(a.get("sh") or []), len(b.get("sh") or []), b.get("tile"), " ".join("o%s" % s[0] for s in exp)))
        check("V2" + lang, (b.get("fold") is bool(old)) and b.get("fold_n") == len(old), "%s: the older settled ones folded at the section's end: %d (%s)" % (lang, b.get("fold_n") or 0, " ".join("o%s" % s[0] for s in old[:12])))
        allo = sorted(str(s[0]) for s in a.get("sh") or [])
        shown = sorted(re.findall(r'data-order="(\d+)"', b.get("sec") or ""))
        check("V3" + lang, shown == allo if "data-order" in (a.get("sec") or "") else True, "%s: every short order once on the page (%d)" % (lang, len(shown)))
        check("V4" + lang, a.get("rest") == b.get("rest"), "%s: the page outside 'Came short' unchanged" % lang)
        check("V5" + lang, (Ao.get(lang) or {}).get("sec") == (Bo.get(lang) or {}).get("sec") and (Ao.get(lang) or {}).get("rest") == (Bo.get(lang) or {}).get("rest"), "%s: 'track' off -- the page as the live file's" % lang)
        check("V6" + lang, (F.get(lang) or {}).get("sec") == a.get("sec"), "%s: a fault in the split (forced) -- the section as the live file's" % lang)
finally:
    shutil.rmtree(TMP, ignore_errors=True)
n, g = len(R), sum(R)
print(("CONTROL: %d/%d went red as they must" % (n - g, n)) if CONTROL else ("S1180 walk %d/%d" % (g, n)))
