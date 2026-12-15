#!/usr/bin/env python3
"""make_s1394.py <dir with the live files> <out dir> -- S1394: four files from their live bytes (pinned), exact once-only edits."""
import hashlib, os, sys
SRC, OUT = sys.argv[1], sys.argv[2]
FROM = {"calls_console.py": "ea36fb7c831e1dbe3b5ba9b74ac3d559", "callback_clock.py": "8cebe3b3a0257814b5dac96f026747b8",
        "calls_staff.py": "7752dd318a1fd47111fd41b97545a8ea", "shavez_home.py": "759c645b35a9c1557b59a3d134b478a0"}
ED = {
 "calls_console.py": [
  ("    _H.update(helpers or {})\n    _WHO, _CFG = who, cfg_get\n",
   "    _H.update(helpers or {})\n    _WHO, _CFG = who, cfg_get\n"
   "    try:                                                 # S1394: a call counts as it ends, not at the next reading (calls_fresh.py)\n"
   "        import calls_fresh\n"
   "        _H[\"console_conn\"] = calls_fresh.wrap(_H.get(\"console_conn\"))\n"
   "    except Exception as _e1394:                          # noqa: BLE001 -- the reading alone, as before\n"
   "        print(\"S1394 calls_fresh NOT mounted: %r\" % (_e1394,), file=sys.stderr)\n")],
 "callback_clock.py": [
  ("    con = sqlite3.connect(\"file:%s?mode=ro\" % path, uri=True, timeout=10)\n    try:\n        built = None\n",
   "    con = sqlite3.connect(\"file:%s?mode=ro\" % path, uri=True, timeout=10)\n"
   "    try:                                                 # S1394: a caller already called back is not shouted about\n"
   "        if PORTAL_DIR not in sys.path:\n            sys.path.insert(0, PORTAL_DIR)\n"
   "        import calls_fresh\n        calls_fresh.overlay(con)\n"
   "    except Exception:                                    # noqa: BLE001 -- the reading alone, as before\n        pass\n"
   "    try:\n        built = None\n")],
 "calls_staff.py": [
  ("    out[\"counts\"] = {k: len(v) for k, v in out[\"tabs\"].items()}\n    return out\n",
   "    out[\"counts\"] = {k: len(v) for k, v in out[\"tabs\"].items()}\n"
   "    # S1394: the calls are read as they end (calls_fresh.py), so the page says now; a stale reading still says so. `sig` moves only when a\n"
   "    # line comes, goes or gets another call -- an open page looks at it every 30 seconds and draws itself again only then.\n"
   "    try:\n        import calls_fresh\n        out[\"live\"] = calls_fresh.is_live(conn)\n"
   "    except Exception:                                    # noqa: BLE001\n        out[\"live\"] = False\n"
   "    if out[\"live\"] and not out[\"old\"]:\n        out[\"built_h\"], out[\"age_min\"] = now.strftime(\"%H:%M\"), 0\n"
   "    out[\"sig\"] = hashlib.md5(repr([(k, [(r.get(\"phone\"), r.get(\"mid\"), r.get(\"ref\"), [c.get(\"t_h\") for c in (r.get(\"line\") or {}).get(\"chain\") or []])\n"
   "                                         for r in v]) for k, v in out[\"tabs\"].items()]).encode(\"utf-8\")).hexdigest()[:12]\n"
   "    return out\n"),
  ("import datetime as _dt\nimport re\n", "import datetime as _dt\nimport hashlib\nimport re\n"),
  ("location.reload();},300000);\n",
   "location.reload();},300000);\n"
   "/* S1394: every 30 seconds, and the moment the page is looked at again: has a line come or gone? */\n"
   "var SIG={{ ((d.sig if d else \"\") or \"\")|tojson }},AV={{ ((who_h|lower) if as_view else \"\")|tojson }};\n"
   "function busy(){var a=document.querySelector(\"audio\"),e=document.activeElement;return !!(document.hidden||(a&&!a.paused)||(e&&(e.tagName===\"INPUT\"||e.tagName===\"TEXTAREA\"))||document.querySelector(\".wap:not([hidden])\"));}\n"
   "function look(){if(!SIG||busy())return;fetch(\"/portal/console/staff/api/lists\"+(AV?\"?as=\"+encodeURIComponent(AV):\"\"),{credentials:\"same-origin\",cache:\"no-store\"}).then(function(r){return r.ok?r.json():null;}).then(function(j){if(j&&j.sig&&j.sig!==SIG&&!busy())location.reload();}).catch(function(){});}\n"
   "setInterval(look,30000);document.addEventListener(\"visibilitychange\",function(){if(!document.hidden)look();});\n")],
 "shavez_home.py": [
  ('VERSION = "S1386"      # S1386', 'VERSION = "S1394"      # S1394 (his 20:33): the calls looked at again every 30 seconds (a call counts as it ends, calls_fresh.py)\n# S1386'),
  ("all();setInterval(function(){if(!document.hidden)all();},90000);\n",
   "all();setInterval(function(){if(!document.hidden)all();},90000);setInterval(function(){if(!document.hidden)calls();},30000);   /* S1394 */\n")],
}
for n, eds in ED.items():
    b = open(os.path.join(SRC, n), "rb").read()
    if hashlib.md5(b).hexdigest() != FROM[n]:
        sys.exit("!! %s is %s, not %s" % (n, hashlib.md5(b).hexdigest()[:8], FROM[n][:8]))
    s = b.decode("utf-8")
    for a, z in eds:
        if s.count(a) != 1:
            sys.exit("!! %s: %d hits for %r" % (n, s.count(a), a[:80]))
        s = s.replace(a, z)
    compile(s, n, "exec")
    o = s.encode("utf-8")
    open(os.path.join(OUT, n), "wb").write(o)
    print("%s  %s" % (hashlib.md5(o).hexdigest(), n))
