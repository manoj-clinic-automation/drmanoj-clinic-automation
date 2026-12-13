#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1245.py -- kit S1245_STAFF_JOBS_LINES (the Scan App S683, 12-Dec-2026; the parent's five files).
usage: walk_s1245.py <new root> <ref root> <scratch> --db <a COPY of finance.db> --sj <the Scan App's staff_jobs.py> [--control]
A root holds portal/ (portal.py, tile_grants.json, its modules), wa/ and finance/ (aaj_duties.json, aaj_seed.py, owner_console.py and the
finance modules). <ref root> is the code as it is live (the FROM); <new root> is it with the kit's five files put in.
  P -- the REAL portal in its own process per root (Flask test client, a made-up user store and signing key in the scratch, made-up
       passwords): every login's home drawn and compared.
  A -- aaj_duties.json / aaj_seed.py: the one new row and the one placed line; the list engine (aaj_kaam.build_all) on the finance copy.
  C -- the owner's console built by owner_console's own builder (--build) on copies (today's files built before AND after the new ones, so
       a section the clock moves between two builds -- 'phone asked the server N min ago' -- is never read as a change), with a MADE-UP asset database (staff_jobs' own tables,
       the switch ON, one made-up battery problem; no clinic row) and the Scan App's real staff_jobs.py: 'Needs you' gains ONE line.
No network; nothing of the clinic written. The control: <new root> = the live code must go RED."""
import hashlib, importlib.util, io, json, os, re, secrets, shutil, sqlite3, subprocess, sys

USERS = (("manoj", "doctor"), ("bhawna", "doctor"), ("shavez", "staff"), ("alisha", "staff"), ("shivani", "staff"),
         ("darpan", "manager"), ("amir", "staff"), ("reception", "staff"), ("bhati", "staff"), ("sukhveer", "staff"))
TILE_RE = re.compile(r'<a class="tile" href="([^"]+)"[^>]*>\s*<div class="ic">[^<]*</div>\s*<div class="tx"><div class="nm">([^<]*)</div>')
PANEL_RE = re.compile(r'<div class="gpanel" id="g-([a-z0-9-]+)"')
JS_RE = re.compile(r"<script>/\* S1245 \*/.*?</script>", re.S)
URL, NM = "/scanapp/staff-jobs", "Staff jobs"
GREEN_BOTH = ("P00", "P03", "P04", "P05", "A03", "C00", "C04", "C05", "C06", "C08")   # no-harm checks: green on the live files too


def md5(s):
    return hashlib.md5(s.encode("utf-8")).hexdigest()


def fmd5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


# ----------------------------------------------------------------------------------------------- P: the portal, one process per root
def portal_half(root, scr, out):
    os.makedirs(scr, exist_ok=True)
    for bad in ("portal_config.py", "clinic_users.json", "signin_log.db"):
        if os.path.exists(os.path.join(root, "portal", bad)):
            sys.exit("REFUSED: portal/%s is in the walk folder" % bad)
    us = os.path.join(scr, "u.json")
    for p in (us, os.path.join(scr, "s.db")):
        if os.path.exists(p):
            os.remove(p)
    os.environ.update({"CLINIC_USERS_FILE": us, "SIGNIN_LOG_DB": os.path.join(scr, "s.db"),
                       "CLINIC_SSO_SECRET": "walk-" + secrets.token_hex(8), "S1224_ASSETS_DB": os.path.join(scr, "none.db"),
                       "TILE_GRANTS_FILE": os.path.join(root, "portal", "tile_grants.json")})
    sys.path.insert(0, os.path.join(root, "wa"))
    sys.path.insert(0, os.path.join(root, "portal"))
    import clinic_users as CU  # noqa: PLC0415
    for u, r in USERS:
        try:
            CU.add_role(us, r)
        except ValueError:
            pass
        CU.add_user(us, u, r, "walkpw-" + u)
    err = io.StringIO()
    real = sys.stderr
    sys.stderr = err
    import portal as PO  # noqa: PLC0415
    sys.stderr = real
    if os.path.abspath(PO.STORE) != os.path.abspath(us):
        sys.exit("REFUSED: the portal did not take the walk's own user store")
    PO.app.testing = True
    toks = {}
    for i, (u, _r) in enumerate(USERS):
        c = PO.app.test_client()
        r = c.post("/portal/login", data={"user": u, "password": "walkpw-" + u}, headers={"X-Forwarded-For": "203.0.113.%d" % (i + 1)})
        t = [m.group(1) for v in r.headers.getlist("Set-Cookie") for m in [re.match(r"clinic_sso=([^;]+);", v)] if m and m.group(1)]
        toks[u] = t[0] if t else ""

    def home(u, q=""):
        k = PO.app.test_client()
        k.set_cookie("clinic_sso", toks[u])
        r = k.get("/portal" + q)
        return r.status_code, r.get_data(as_text=True)

    def parse(h):
        panels = {}
        starts = [(m.start(), m.group(1)) for m in PANEL_RE.finditer(h)]
        for j, (s, slug) in enumerate(starts):
            e = starts[j + 1][0] if j + 1 < len(starts) else len(h)
            panels[slug] = TILE_RE.findall(h[s:e])
        return panels, TILE_RE.findall(h)

    def norm(h):
        return re.sub(r'value="[0-9a-f]{16,}"', "", JS_RE.sub("", h))

    res = {"_err": err.getvalue()[-400:], "homes": {}}
    for u, _r in USERS:
        for q in ("", "?all=1"):
            code, h = home(u, q)
            p, flat = parse(h)
            res["homes"][u + q] = {"code": code, "tok": bool(toks[u]), "md5": md5(norm(h)), "panels": p, "flat": flat,
                                   "blob": h.count('href="%s"' % URL), "js": len(JS_RE.findall(h))}
    keep = PO.TILE_GRANTS_FILE
    PO.TILE_GRANTS_FILE = os.path.join(scr, "no_such_grants.json")
    lost = {}
    for u in ("manoj", "bhawna", "sukhveer"):
        code, h = home(u)
        _p, flat = parse(h)
        lost[u] = {"code": code, "it": [x for x in flat if x[0] == URL],
                   "dups": sorted(n for n in set(n for _u, n in flat) if sum(1 for _x, m in flat if m == n) > 1)}
    res["_lost"] = lost
    PO.TILE_GRANTS_FILE = keep
    try:
        PO._GRANTS_CACHE["mtime"] = None
    except Exception:                                                # noqa: BLE001
        pass
    res["_names"] = sorted(t["name"] for t in PO.TILES)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(res, fh)


def run_half(root, scr, tag):
    out = os.path.join(scr, "res_%s.json" % tag)
    p = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--half", root, os.path.join(scr, tag), out],
                       capture_output=True, text=True, timeout=600, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    if p.returncode != 0 or not os.path.exists(out):
        print("HALF %s failed: %s" % (tag, (p.stderr or p.stdout)[-600:]))
        return None
    return json.load(open(out, encoding="utf-8"))


# ----------------------------------------------------------------------------------------------- A: the list's two files
def aaj_half(fin, db, out):
    sys.path.insert(0, fin)
    os.chdir(fin)
    os.environ["AAJ_DUTIES_JSON"] = os.path.join(fin, "aaj_duties.json")
    r = {}
    D = json.load(open(os.path.join(fin, "aaj_duties.json"), encoding="utf-8"))
    r["ids"] = [x["id"] for x in D["extra"]]
    r["row"] = next((x for x in D["extra"] if x["id"] == "sukhveer.staff_jobs"), None)
    r["rest"] = {k: v for k, v in D.items() if k != "extra"}
    import aaj_seed as SD  # noqa: PLC0415
    r["suk"] = [ln for ln in next(p for p in SD.PEOPLE if p["key"] == "sukhveer")["lines"]]
    r["others"] = {p["key"]: p["lines"] for p in SD.PEOPLE if p["key"] != "sukhveer"}
    try:
        import aaj_kaam as AK  # noqa: PLC0415
        rd = AK.build_all(db)
        its = {x.get("id"): x for x in (rd.get("items") or [])}
        it = its.get("sukhveer.staff_jobs")
        r["engine"] = {"ok": True, "kind": it and it.get("kind"), "err": it and it.get("err"), "fetch": it and it.get("fetch"),
                       "n_items": len(its)}
    except Exception as ex:                                          # noqa: BLE001
        r["engine"] = {"ok": False, "why": repr(ex)[:200]}
    json.dump(r, open(out, "w", encoding="utf-8"), ensure_ascii=False, default=str)


def run_aaj(fin, db, scr, tag):
    out = os.path.join(scr, "aaj_%s.json" % tag)
    c = os.path.join(scr, "aaj_%s.db" % tag)
    s = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
    d = sqlite3.connect(c)
    s.backup(d)
    d.close()
    s.close()
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.abspath(__file__), "--aaj", fin, c, out], capture_output=True, text=True,
                       timeout=600, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", TZ="Asia/Kolkata"))
    os.remove(c)
    if p.returncode != 0 or not os.path.exists(out):
        print("AAJ %s failed: %s" % (tag, (p.stderr or p.stdout)[-600:]))
        return None
    return json.load(open(out, encoding="utf-8"))


# ----------------------------------------------------------------------------------------------- C: the owner's console
def mk_assets(path, sj, on=True, problem=True):
    if os.path.exists(path):
        os.remove(path)
    spec = importlib.util.spec_from_file_location("walk_s1245_sj_make", sj)
    m = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(m)
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS battery_place(id INTEGER PRIMARY KEY, seed_key TEXT, grp TEXT, name TEXT, owner_only INTEGER DEFAULT 0, "
              "active INTEGER DEFAULT 1, sort INTEGER DEFAULT 0, upkeep TEXT DEFAULT '')")
    c.execute("INSERT INTO battery_place(id, seed_key, grp, name) VALUES(1, 'gen_inv.made_up', 'gen_inv', 'Made-up generator')")
    m.ensure(c)
    if on:
        c.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('sj.on', 'on')")
    if problem:
        c.execute("INSERT INTO sj_battery(place_id, ym, day, water, terminal, state, note, by_whom, at) VALUES(1, '2026-12', '2026-12-01', 0, 0, "
                  "'problem', 'Made-up: terminal loose', 'walk', '2026-12-01 09:00:00')")
    c.commit()
    c.close()
    return m


def build(fin, tag, scr, db, assets, sj):
    cdb = os.path.join(scr, "c_%s.db" % tag)
    s = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
    d = sqlite3.connect(cdb)
    s.backup(d)
    d.close()
    s.close()
    out = os.path.join(scr, "c_%s.json" % tag)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", CONSOLE_ASSETS_DB=assets, CONSOLE_SJ_PY=sj, TZ="Asia/Kolkata", PYTHONHASHSEED="0")
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.join(fin, "owner_console.py"), "--build", "--db", cdb, "--out", out],
                       cwd=fin, env=env, capture_output=True, text=True, timeout=400)
    os.remove(cdb)
    if not os.path.exists(out):
        raise RuntimeError("the %s build wrote nothing: %s" % (tag, (p.stderr or p.stdout)[-300:]))
    j = json.load(open(out))
    return j.get("sections") or j.get("snapshot", {}).get("sections"), p.stderr


def plain(t):
    return re.sub(r"\s+", " ", str(t or "").replace("‑", "-").replace(" ", " ")).strip()


def mask(x):
    return re.sub(r"\d", "#", json.dumps(x, sort_keys=True, ensure_ascii=False))


ROOTS = []                                                            # the walk's own folders: never part of what the page shows


def _drawn(x):
    """What the console DRAWS: 'why' is kept in the reading, never drawn (owner_console.L, unread()); the walk's folder names out."""
    if isinstance(x, dict):
        return {k: _drawn(v) for k, v in x.items() if k != "why"}
    if isinstance(x, list):
        return [_drawn(v) for v in x]
    if isinstance(x, str):
        for r in ROOTS:
            x = x.replace(r, "<root>")
        return re.sub(r"/(old|new)/(finance|portal|wa)/", r"/<root>/\2/", x)
    return x


def maskv(x):
    return mask(_drawn(x))


def main(new, ref, scr, db, sj, control):
    res = []

    def check(name, cond, why=""):
        res.append((name.split(" ")[0], bool(cond)))
        print("%s %s %s" % ("PASS" if cond else "FAIL", name, str(why)[:200] if not cond else ""))

    os.makedirs(scr, exist_ok=True)
    ROOTS[:] = sorted({os.path.abspath(new), os.path.abspath(ref), os.path.realpath(new), os.path.realpath(ref)}, key=len, reverse=True)
    # P
    N, R = run_half(new, scr, "new"), run_half(ref, scr, "ref")
    if not N or not R:
        check("P00 both portals drew", False)
    else:
        H, RH = N["homes"], R["homes"]
        check("P00 every login signed in; every home answers as today",
              all(H[k]["tok"] and H[k]["code"] == RH[k]["code"] for k in H) and H["manoj?all=1"]["code"] == 200)
        m = H["manoj?all=1"]
        it = [x for x in m["flat"] if x[0] == URL]
        slug = [k for k, v in m["panels"].items() if [URL, NM] in v]
        check("P01 manoj: one 'Staff jobs' tile, last in his Assets & papers folder", len(it) == 1 and len(slug) == 1 and "assets" in slug[0]
              and m["panels"][slug[0]][-1:] == [[URL, NM]], "%s %s" % (it, slug))
        check("P02 his home carries the tile's line script once", H["manoj"]["js"] == 1 and RH["manoj"]["js"] == 0)
        others = [u for u, _r in USERS if u != "manoj"]
        check("P03 no other login has the tile (bhawna, darpan the manager, sukhveer included)",
              all(H[u + q]["blob"] == 0 for u in others for q in ("", "?all=1")))
        check("P04 every other login's home is today's (the script aside, which finds no tile there)",
              all(H[u + q]["md5"] == RH[u + q]["md5"] for u in others for q in ("", "?all=1")),
              ", ".join(u for u in others if H[u]["md5"] != RH[u]["md5"]))
        check("P05 his other tiles and folders as they were", [x for x in m["flat"] if x[0] != URL] == RH["manoj?all=1"]["flat"]
              and {k: v for k, v in m["panels"].items() if k not in slug} == {k: v for k, v in RH["manoj?all=1"]["panels"].items() if k not in slug})
        L = N["_lost"]
        check("P06 a lost grants file: manoj still has it once, nothing doubled; bhawna and sukhveer not",
              len(L["manoj"]["it"]) == 1 and not L["manoj"]["dups"] and not L["bhawna"]["it"] and not L["sukhveer"]["it"])
        check("P07 one tile of that name; the portal started without a word about S1245",
              N["_names"].count(NM) == 1 and R["_names"].count(NM) == 0 and "S1245" not in N["_err"], N["_err"][-120:])
    g = json.load(open(os.path.join(new, "portal", "tile_grants.json"), encoding="utf-8"))
    r = json.load(open(os.path.join(ref, "portal", "tile_grants.json"), encoding="utf-8"))
    rr = json.loads(json.dumps(r))
    rr["users"]["manoj"].setdefault("extra", []).append(NM)
    check("P08 tile_grants: v56, only manoj's extra + the tile changed", g.get("version") == 56 and
          {k: v for k, v in g.items() if k not in ("version", "_note")} == {k: v for k, v in rr.items() if k not in ("version", "_note")})
    # A
    An, Ar = run_aaj(os.path.join(new, "finance"), db, scr, "new"), run_aaj(os.path.join(ref, "finance"), db, scr, "ref")
    if not An or not Ar:
        check("A00 both list engines read", False)
    else:
        row = An["row"] or {}
        check("A01 aaj_duties.json: sukhveer.staff_jobs, kind fetch from the Scan App's door (n, text), once; every other row and key as today",
              row.get("kind") == "fetch" and row.get("person") == "sukhveer" and row.get("fetch") == {"url": "/scanapp/staff-jobs/api/line", "field": "n",
              "text_field": "text"} and An["ids"] == Ar["ids"] + ["sukhveer.staff_jobs"] and An["rest"] == Ar["rest"])
        s = An["suk"]
        check("A02 aaj_seed: Sukhveer's 'महीने के काम' FIRST on his list, in 'Sabse pehle', on; his other lines as today",
              s and s[0]["id"] == "sukhveer.staff_jobs" and s[0]["when"] == "first" and s[0]["on"] and s[1:] == Ar["suk"]
              and [x["id"] for x in s].count("sukhveer.staff_jobs") == 1)
        check("A03 every other person's seed lines as today", An["others"] == Ar["others"])
        e = An["engine"]
        check("A04 the list engine (aaj_kaam.build_all) on the finance copy reads it as a fetch line, no fault",
              e.get("ok") and e.get("kind") == "fetch" and not e.get("err") and (e.get("n_items") or 0) == (Ar["engine"].get("n_items") or 0) + 1, e)
    # C
    try:
        assets = os.path.join(scr, "assets_made_up.db")
        m = mk_assets(assets, sj)
        a_md5, sj_md5 = fmd5(assets), fmd5(sj)
        pyc = os.path.join(os.path.dirname(os.path.abspath(sj)), "__pycache__")
        pyc0 = sorted(os.listdir(pyc)) if os.path.isdir(pyc) else []
        ac = sqlite3.connect("file:%s?mode=ro" % assets, uri=True)
        want = m.console_line(ac)
        ac.close()
        So, _e = build(os.path.join(ref, "finance"), "old", scr, db, assets, sj)
        Sn, err = build(os.path.join(new, "finance"), "new", scr, db, assets, sj)
        So2, _e = build(os.path.join(ref, "finance"), "old2", scr, db, assets, sj)   # today's again, AFTER the new: a section the clock moves
        Sx, _e = build(os.path.join(new, "finance"), "nosj", scr, db, assets, os.path.join(scr, "no_such_staff_jobs.py"))
        off = os.path.join(scr, "assets_off.db")
        mk_assets(off, sj, on=False)
        Sf, _e = build(os.path.join(new, "finance"), "off", scr, db, off, sj)
    except Exception as ex:                                          # noqa: BLE001
        check("C00 the consoles built", False, repr(ex))
    else:
        no, nn = So["needs"], Sn["needs"]
        ol = [l for l in (no.get("lines") or []) if l.get("text") != "Nothing is waiting for you."]
        nl = nn.get("lines") or []
        last = nl[-1] if nl else {}
        late = " late (" in want
        check("C00 the Scan App's own line is there to show (the made-up problem)", want.startswith("Sukhveer's jobs: ") and "1 battery problem" in want, want)
        check("C01 'Needs you' gains ONE line = staff_jobs.console_line on the same database, opening /scanapp/staff-jobs",
              len(nl) == len(ol) + 1 and plain(last.get("text")) == plain(want) and last.get("href") == URL and last.get("dot") == ("b" if late else "w"),
              last)
        check("C02 its chip counts it; its other lines as they were", int(nn.get("chip") or 0) == int(no.get("chip") or 0) + 1 and mask(nl[:-1]) == mask(ol)
              and nn.get("cls") in ("b", "w"))
        HJ = "Shown only when something waits behind its page: His jobs:"
        wn = dict(Sn.get("work") or {})
        extra = [l for l in (wn.get("lines") or []) if str(l.get("text") or "").startswith(HJ)]
        wn["lines"] = [l for l in (wn.get("lines") or []) if not str(l.get("text") or "").startswith(HJ)]
        moved = [k for k in So if maskv(So[k]) != maskv(So2.get(k))]     # e.g. 'phone asked the server N min ago' crossing a boundary
        olds = {k: {maskv(So[k]), maskv(So2.get(k))} for k in So}
        news = {k: {maskv(Sn.get(k))} for k in So}
        diff = [k for k in So if k not in ("needs", "work") and not (news[k] & olds[k])]
        for rnd in range(2):                                             # a section that differs: both sides built again, up to twice
            if not diff:
                break
            Sa, _e = build(os.path.join(ref, "finance"), "oldr%d" % rnd, scr, db, assets, sj)
            Sb, _e = build(os.path.join(new, "finance"), "newr%d" % rnd, scr, db, assets, sj)
            for k in diff:
                olds[k].add(maskv(Sa.get(k)))
                news[k].add(maskv(Sb.get(k)))
            moved = sorted(set(moved) | {k for k in diff if len(olds[k]) > 1})
            diff = [k for k in diff if not (news[k] & olds[k])]
        for k in diff:                                                   # said on the screen: the lines that differ (digits hidden)
            ol_ = [plain(l.get("text")) for l in (So[k].get("lines") or [])]
            nl_ = [plain(l.get("text")) for l in (Sn.get(k, {}).get("lines") or [])]
            for tag, xs in (("only-new", [x for x in nl_ if x not in ol_]), ("only-today", [x for x in ol_ if x not in nl_])):
                for x in xs[:3]:
                    print("   %s %s: %s" % (k, tag, re.sub(r"\d", "#", x)[:170]))
            oL, nL = [_drawn(l) for l in (So[k].get("lines") or [])], [_drawn(l) for l in (Sn.get(k, {}).get("lines") or [])]
            shown = 0
            for i, (a_, b_) in enumerate(zip(oL, nL)):
                for f in sorted(set(a_) | set(b_)):
                    if f != "text" and mask(a_.get(f)) != mask(b_.get(f)) and shown < 6:
                        shown += 1
                        print("   %s line %d %s: today %s / new %s" % (k, i + 1, f, mask(a_.get(f))[:80], mask(b_.get(f))[:80]))
            if len(oL) != len(nL):
                print("   %s lines: today %d / new %d" % (k, len(oL), len(nL)))
            for f in ("chip", "cls", "word"):
                if So[k].get(f) != Sn.get(k, {}).get(f):
                    print("   %s %s: today %r / new %r" % (k, f, re.sub(r"\d", "#", str(So[k].get(f))), re.sub(r"\d", "#", str(Sn.get(k, {}).get(f)))))
        check("C03 'Today's work' gains only Sukhveer's new list line (grey, under his panel); every other section the same",
              len(extra) == 1 and extra[0].get("dot") == "n" and extra[0].get("sub") and maskv(wn) in (maskv(So.get("work")), maskv(So2.get("work")))
              and not diff and set(So) == set(Sn), ",".join(diff) + " extra=%d moved_by_the_clock=%s" % (len(extra), ",".join(moved) or "none"))
        check("C04 staff_jobs.py absent: 'Needs you' exactly as today", mask(Sx["needs"]) == mask(no))
        check("C05 the switch OFF: 'Needs you' exactly as today", mask(Sf["needs"]) == mask(no))
        check("C06 read only: the asset database unchanged, staff_jobs.py unchanged, no .pyc made beside it",
              fmd5(assets) == a_md5 and fmd5(sj) == sj_md5 and (sorted(os.listdir(pyc)) if os.path.isdir(pyc) else []) == pyc0)
        fin = os.path.join(new, "finance")
        code = ("import os,sys; sys.path.insert(0, %r); os.chdir(%r); import owner_console as O; t = O.s1245_sj_line(); "
                "print('staff_jobs' in sys.modules, 's1245_scanapp_sj' in sys.modules, [k for k, f in O.ORDER], dict(O.ORDER)['needs'] is O.sec_needs, bool(t))"
                % (fin, fin))
        p = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", code], cwd=fin, capture_output=True, text=True, timeout=200,
                           env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", CONSOLE_ASSETS_DB=assets, CONSOLE_SJ_PY=sj))
        outl = (p.stdout.strip().splitlines() or [""])[-1]
        check("C07 the Scan App's file is never 'staff_jobs' in the console's process, nor left behind; ORDER the same eight, needs = S1245's",
              outl == "False False ['needs', 'month', 'money', 'work', 'att', 'sanj', 'papers', 'system'] True True", outl or p.stderr[-200:])
        check("C08 the build's own log has no S1245 fault", "Traceback" not in err and "S1245" not in err, err[-160:])
    g_ = sum(1 for _n, ok in res if ok)
    if control:
        wrong = [n for n, ok in res if (n in GREEN_BOTH) != ok]
        red = sum(1 for _n, ok in res if not ok)
        print("CONTROL: %d of %d went red as they must" % (red, len(res)) if not wrong else "CONTROL WRONG: %s" % ",".join(wrong))
    else:
        print("S1245 walk %d/%d" % (g_, len(res)))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--half":
        portal_half(sys.argv[2], sys.argv[3], sys.argv[4])
    elif len(sys.argv) > 1 and sys.argv[1] == "--aaj":
        aaj_half(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        a = sys.argv[1:]
        main(a[0], a[1], a[2], a[a.index("--db") + 1], a[a.index("--sj") + 1], "--control" in a)
