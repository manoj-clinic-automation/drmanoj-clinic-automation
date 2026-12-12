#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1245.py <from root> <out root> -- kit S1245_STAFF_JOBS_LINES (the Scan App S683, 12-Dec-2026, under PLANNED
planned_S683_staffjobs; his OK 15:30 11-Dec on the mock-up XA5FWDLgtbYxWQ7YHMdMJK, board Flow). Builds the parent's five files from the
LIVE ones (md5-pinned) by exact, counted edits; refuses if a file is not at its pin or an anchor is not found exactly once.
A root holds portal/ and finance/ (the files below).
  portal/portal.py bb4cbb6d       one block before __main__: his 'Staff jobs' tile in Assets & papers (/scanapp/staff-jobs), its line from
                                  /scanapp/staff-jobs/api/tile (S1224's shape); granted by name to manoj only (also in the fallback dict).
  portal/tile_grants.json 4467be26  v55 -> v56: manoj's 'extra' + "Staff jobs"; one sentence on _note; its usual shape (indent 1).
  finance/aaj_duties.json fdc905d5  + one 'extra' row: sukhveer.staff_jobs (kind fetch, /scanapp/staff-jobs/api/line: n and text).
  finance/aaj_seed.py ce9eda9a      one appended block: Sukhveer's line 'महीने के काम' first on his list (when 'first').
  finance/owner_console.py 52e5efdd one appended block (S1079's shape): staff_jobs.console_line read-only -> one 'Needs you' line opening
                                  /scanapp/staff-jobs (red when a job is late, amber for a battery problem); '' = no line."""
import hashlib, json, os, sys

SRC, DST = sys.argv[1], sys.argv[2]
PIN = {"portal/portal.py": "bb4cbb6d", "portal/tile_grants.json": "4467be26", "finance/aaj_duties.json": "fdc905d5",
       "finance/aaj_seed.py": "ce9eda9a", "finance/owner_console.py": "52e5efdd"}
NAME = "Staff jobs"


def rd(name):
    b = open(os.path.join(SRC, name), "rb").read()
    h = hashlib.md5(b).hexdigest()[:8]
    if h != PIN[name]:
        sys.exit("REFUSED: %s is %s, not the pinned %s" % (name, h, PIN[name]))
    return b.decode("utf-8")


def ed(t, a, b, name):
    if t.count(a) != 1:
        sys.exit("REFUSED: %s anchor found %d times: %r" % (name, t.count(a), a[:70]))
    return t.replace(a, b, 1)


def wr(name, t):
    p = os.path.join(DST, name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8", newline="").write(t)
    print("made %s -> %s" % (name, hashlib.md5(t.encode("utf-8")).hexdigest()[:8]))


# ---- portal/portal.py
P_BLK = r'''

# ================================================================ S1245 (the Scan App S683, 12-Dec-2026, under PLANNED planned_S683_staffjobs;
# his OK 15:30 IST 11-Dec on the mock-up https://claude.ai/artifact/XA5FWDLgtbYxWQ7YHMdMJK, board Flow '1 . your portal home'): HIS 'STAFF
# JOBS' TILE -- in Assets & papers, opening the Scan App's Staff jobs page (/scanapp/staff-jobs: Sukhveer's Monday diesel, monthly count and
# battery care, kit S1244). No role carries it: granted by name to manoj in tile_grants.json v56 (and in the fallback dict). One script on
# the home page gives the tile its line from /scanapp/staff-jobs/api/tile ('1 late', '1 battery problem', 'all done', 'off for Sukhveer';
# amber when something waits; no answer = no line). Every other login unchanged. A fault here: the home as before, and said.
S1245_TILE = {"icon": "\U0001F4CB", "name": "Staff jobs", "desc": "Sukhveer · diesel · count · batteries",
              "live": True, "url": "/scanapp/staff-jobs", "roles": []}
S1245_GROUP = "Assets & papers"
S1245_JS = r"""<script>/* S1245 */(function(){
var as=document.querySelectorAll('a.tile[href$="/scanapp/staff-jobs"]');if(!as.length)return;
fetch('/scanapp/staff-jobs/api/tile',{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).then(function(j){
 if(!j||!j.ok||!j.line)return;Array.prototype.forEach.call(as,function(a){var tx=a.querySelector('.tx')||a;
 var b=document.createElement('div');b.className='s1245line';
 b.style.cssText='display:inline-block;font-size:12px;font-weight:600;margin-top:5px;padding:2px 9px;border-radius:999px;border:1px solid currentColor'+(j.n>0?';color:#8a4b00':'');
 b.textContent=j.line;tx.appendChild(b);});
}).catch(function(){});})();</script>"""


def _s1245_add_tile():
    if any(t.get("name") == S1245_TILE["name"] for t in TILES):
        return
    t = dict(S1245_TILE, roles=[], group=S1245_GROUP)
    _TILE_GROUP[t["name"]] = S1245_GROUP
    TILES.append(t)
    USER_TILE_EXTRA.setdefault("manoj", set()).add(t["name"])


def _s1245_add_js():
    global PORTAL_HTML
    if "/* S1245 */" in PORTAL_HTML:
        return
    if PORTAL_HTML.count("</body>") != 1:
        raise RuntimeError("PORTAL_HTML has %d </body>" % PORTAL_HTML.count("</body>"))
    PORTAL_HTML = PORTAL_HTML.replace("</body>", S1245_JS + "</body>", 1)


try:
    _s1245_add_tile()
    _s1245_add_js()
except Exception as _ex_s1245:                           # noqa: BLE001 -- the home as before, and said
    import sys as _s1245_sys                             # noqa: PLC0415
    _s1245_sys.stderr.write("portal S1245: the Staff jobs tile was not added: %s\n" % _ex_s1245)
'''
MAIN = '\n\nif __name__ == "__main__":\n'
t = rd("portal/portal.py")
if "S1245_TILE" in t:
    sys.exit("REFUSED: portal.py already carries S1245")
t = ed(t, MAIN, P_BLK + MAIN, "portal.py")
wr("portal/portal.py", t)

# ---- portal/tile_grants.json
raw = rd("portal/tile_grants.json")
d = json.loads(raw)
if json.dumps(d, indent=1, ensure_ascii=False) + "\n" != raw:
    sys.exit("REFUSED: tile_grants.json is not in its usual shape (indent 1, UTF-8)")
if d.get("version") != 55:
    sys.exit("REFUSED: tile_grants.json is version %r, not 55" % d.get("version"))
m = d["users"]["manoj"]
if NAME in (m.get("extra") or []) or NAME in (m.get("mask") or []) or (m.get("only") and NAME not in m["only"]):
    sys.exit("REFUSED: manoj already names %s (or an 'only' list would hide it)" % NAME)
m.setdefault("extra", []).append(NAME)
d["version"] = 56
d["_note"] = str(d.get("_note") or "") + (" S1245 v56 (the Scan App S683, 12-Dec-2026, mock-up XA5FWDLgtbYxWQ7YHMdMJK board Flow): the NEW"
                                          " tile 'Staff jobs' (/scanapp/staff-jobs, Sukhveer's jobs) granted to manoj by name, in Assets &"
                                          " papers. No other login is changed.")
wr("portal/tile_grants.json", json.dumps(d, indent=1, ensure_ascii=False) + "\n")

# ---- finance/aaj_duties.json
ROW = {"id": "sukhveer.staff_jobs", "person": "sukhveer", "kind": "fetch", "group": "open", "hi": "महीने के काम",
       "en": "Sukhveer: his jobs -- the Monday diesel %, the monthly stationery count, battery care (S1245; read on the page from the Scan "
             "App's own door; shown only when one is due or late, and only while you have switched it on for him on Staff jobs)",
       "tile": "महीने के काम", "door": "/scanapp/staff-jobs/mine",
       "fetch": {"url": "/scanapp/staff-jobs/api/line", "field": "n", "text_field": "text"}}
t = rd("finance/aaj_duties.json")
dd = json.loads(t)
if any(r.get("id") == ROW["id"] for r in dd["extra"]):
    sys.exit("REFUSED: aaj_duties.json already has sukhveer.staff_jobs")
A = '   "ok_hi": "Gaadiyan: kuch nahi"\n  }\n ]\n}'
body = json.dumps(ROW, indent=1, ensure_ascii=False)
body = "\n".join("  " + ln for ln in body.splitlines())
t = ed(t, A, A[:-len("\n ]\n}")] + ",\n" + body + "\n ]\n}", "aaj_duties.json")
d2 = json.loads(t)
if [r["id"] for r in d2["extra"]][:-1] != [r["id"] for r in dd["extra"]] or d2["extra"][-1] != ROW or \
        {k: v for k, v in d2.items() if k != "extra"} != {k: v for k, v in dd.items() if k != "extra"}:
    sys.exit("REFUSED: aaj_duties.json did not come out as one appended row")
wr("finance/aaj_duties.json", t)

# ---- finance/aaj_seed.py
SEED_BLK = '''

# ---- S1245 (the Scan App S683, 12-Dec-2026, under PLANNED planned_S683_staffjobs; mock-up XA5FWDLgtbYxWQ7YHMdMJK board Jobs: 'याद: जिस दिन
#  काम है, उस सुबह आपकी लिस्ट में सबसे ऊपर आएगा'): Sukhveer's 'महीने के काम' line -- aaj_duties.json's sukhveer.staff_jobs (kind fetch, the
#  Scan App's /scanapp/staff-jobs/api/line: n and text) -- FIRST on his list, in 'Sabse pehle'. Shown only when a job is due or late.
def _s1245_place():
    p = next((x for x in PEOPLE if x.get("key") == "sukhveer"), None)
    if p is None:
        return
    ids = [ln.get("id") for ln in p["lines"]]
    if "sukhveer.staff_jobs" in ids:
        return
    p["lines"].insert(0, {"id": "sukhveer.staff_jobs", "hi": "महीने के काम",
                          "en": "His jobs: the Monday diesel %, the monthly stationery count, battery care -- shown on the day one is due, "
                                "until it is done (once you switch it on for him on Staff jobs).",
                          "when": "first", "on": True, "opens": "महीने के काम"})


_s1245_place()
# ---- S1245 end ---------------------------------------------------------------------------------------------------------------------------
'''
t = rd("finance/aaj_seed.py")
if "_s1245_place" in t:
    sys.exit("REFUSED: aaj_seed.py already carries S1245")
if not t.rstrip("\n").splitlines()[-1].startswith("# ---- S1242 end "):
    sys.exit("REFUSED: aaj_seed.py does not end where S1242 left it")
wr("finance/aaj_seed.py", t + SEED_BLK[1:])

# ---- finance/owner_console.py
C_BLK = '''# ---- S1245 (kit S1245_STAFF_JOBS_LINES . the Scan App S683 . 12-Dec-2026, under PLANNED planned_S683_staffjobs; his OK 15:30 IST 11-Dec on
#  the mock-up XA5FWDLgtbYxWQ7YHMdMJK, board Flow '3 . it comes to you') -----------------------------------------------------------------
#  ONE line in 'Needs you' when one of Sukhveer's jobs is late (no Monday diesel by noon; the count or battery care not done by the 5th) or he
#  marked a battery 'problem' you have not seen: the Scan App's own words, staff_jobs.console_line(db) in /root/assetapp/staff_jobs.py,
#  opening /scanapp/staff-jobs. Loaded as S1079 loads rm.py: a private name, never left in sys.modules, no .pyc written; the asset database
#  read-only. '' (the switch OFF, nothing late or open) = no line. Red when a job is late, amber for a problem; the chip counts it.
#  Fail-soft: a fault gives no line (said on stderr); the section never goes down for it.
SJ_PY = _env("CONSOLE_SJ_PY", "/root/assetapp/staff_jobs.py")
_sec_needs_before_s1245 = sec_needs


def s1245_sj_line():
    import importlib.util                                            # noqa: PLC0415
    if not os.path.isfile(SJ_PY):
        return ""
    spec = importlib.util.spec_from_file_location("s1245_scanapp_sj", SJ_PY)
    if spec is None or spec.loader is None:
        return ""
    mod = importlib.util.module_from_spec(spec)
    was = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = was
    ac = sqlite3.connect("file:%s?mode=ro" % ASSETS_DB, uri=True, timeout=5)
    try:
        return str(mod.console_line(ac) or "").strip()
    finally:
        ac.close()


def sec_needs(con, cx):                                  # noqa: F811 -- S1245
    r = _sec_needs_before_s1245(con, cx)
    try:
        t = s1245_sj_line()
    except Exception as e:                               # noqa: BLE001
        print("S1245 staff jobs line: %r" % (e,), file=sys.stderr)
        t = ""
    if not t:
        return r
    try:
        late = " late (" in t
        lines = [l for l in (r.get("lines") or []) if not (l.get("dot") == "g" and l.get("text") == "Nothing is waiting for you.")]
        lines.append(L("b" if late else "w", t, href="/scanapp/staff-jobs", link="Staff jobs"))
        n = int(r.get("chip") or 0) + 1
        m = re.match(r"(\\d+) late$", str(r.get("word") or ""))
        word = ("%d late" % ((int(m.group(1)) if m else 0) + 1)) if late else (r.get("word") if m else "waiting")
        tl = cx.get("tile")
        if isinstance(tl, dict):
            tl["needs_n"] = n
            if late:
                tl["needs_late"] = int(tl.get("needs_late") or 0) + 1
        return dict(r, lines=lines, chip=str(n), cls=("b" if (late or r.get("cls") == "b") else "w"), word=word, open=True)
    except Exception as e:                               # noqa: BLE001
        print("S1245 staff jobs line not added: %r" % (e,), file=sys.stderr)
        return r


ORDER = tuple((k, sec_needs if k == "needs" else f) for k, f in ORDER)
# ---- S1245 end ---------------------------------------------------------------------------------------------------------------------------

'''
C_MAIN = 'if __name__ == "__main__":\n    if "--build" in sys.argv:'
t = rd("finance/owner_console.py")
if "s1245_sj_line" in t:
    sys.exit("REFUSED: owner_console.py already carries S1245")
t = ed(t, "\n" + C_MAIN, "\n" + C_BLK + C_MAIN, "owner_console.py")
wr("finance/owner_console.py", t)
