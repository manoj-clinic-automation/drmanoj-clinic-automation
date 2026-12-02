#!/usr/bin/env python3
# walk_s1079.py · kit S1079_RM_CONSOLE_LINE · the console built on COPIES by owner_console's own builder (--build, as the service's
# builder runs it): the FROM files and the new ones, with the Scan App's real rm.py and a copy of the asset database; then with rm.py
# absent and with an asset database that has no R&M tables. The 'Scans & papers' section gains ONE line; nothing else moves.
# Usage: walk_s1079.py NEW_FIN COPY_DB --from OLD_FIN --assets ASSETS_COPY --rm RM_PY [--control]
import hashlib, importlib.util, json, os, re, shutil, sqlite3, subprocess, sys, tempfile
a = sys.argv[1:]
NEW, DB, OLD = [os.path.abspath(x) for x in (a[0], a[1], a[a.index("--from") + 1])]
ASSETS, RM = [os.path.abspath(x) for x in (a[a.index("--assets") + 1], a[a.index("--rm") + 1])]
CONTROL = "--control" in a
res = []


def ck(name, ok, info=""):
    res.append(bool(ok)); print("%s %s %s" % ("ok " if ok else "RED", name, str(info)[:150]))


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def snap(d):
    return sorted(os.listdir(d)) if os.path.isdir(d) else []


def build(fin, tag, work, assets, rm):
    db = os.path.join(work, tag + ".db")
    s = sqlite3.connect("file:%s?mode=ro" % DB, uri=True); d = sqlite3.connect(db); s.backup(d); d.close(); s.close()
    out = os.path.join(work, tag + ".json")
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", CONSOLE_ASSETS_DB=assets, CONSOLE_RM_PY=rm)
    p = subprocess.run([sys.executable, "-W", "ignore", "-B", os.path.join(fin, "owner_console.py"), "--build", "--db", db, "--out", out],
                       cwd=fin, env=env, capture_output=True, text=True, timeout=400)
    if not os.path.exists(out):
        raise RuntimeError("the %s build wrote nothing: %s" % (tag, (p.stderr or p.stdout)[-300:]))
    j = json.load(open(out))
    return j.get("sections") or j.get("snapshot", {}).get("sections"), p.stderr


def plain(t):                                                     # the console's tidy() keeps dates whole: a non-breaking hyphen / space
    return re.sub(r"\s+", " ", str(t or "").replace("\u2011", "-").replace("\u00a0", " ")).strip()


def mask(x):
    return re.sub(r"\d", "#", json.dumps(x, sort_keys=True, ensure_ascii=False))


def expected():
    spec = importlib.util.spec_from_file_location("walk_s1079_rm", RM)
    m = importlib.util.module_from_spec(spec); sys.dont_write_bytecode = True; spec.loader.exec_module(m)
    c = sqlite3.connect("file:%s?mode=ro" % ASSETS, uri=True); c.row_factory = sqlite3.Row
    try:
        return str(m.console_line(c) or "").strip()
    finally:
        c.close()


work = tempfile.mkdtemp(prefix="s1079walk_")
try:
    a_md5, rm_md5, rm_dir = md5(ASSETS), md5(RM), os.path.dirname(os.path.abspath(RM)); rm_pyc = snap(os.path.join(rm_dir, "__pycache__"))
    want = expected()
    empty = os.path.join(work, "empty_assets.db")
    c = sqlite3.connect(empty); c.execute("CREATE TABLE bills (id INTEGER PRIMARY KEY, lane TEXT, status TEXT, dup_of INTEGER, page_of INTEGER, subgroup TEXT)"); c.commit(); c.close()
    So, _e = build(OLD, "old", work, ASSETS, RM)
    Sn, err = build(NEW, "new", work, ASSETS, RM)
    Sx, _e = build(NEW, "norm", work, ASSETS, os.path.join(work, "no_such_rm.py"))
    Sz, _e = build(NEW, "notab", work, empty, RM)
    Sy, _e = build(OLD, "oldnotab", work, empty, RM)
except Exception as e:                                            # noqa: BLE001
    print("RED setup %r" % (e,)); print("S1079 walk 0/9"); sys.exit(1)
po, pn = So["papers"], Sn["papers"]
ol, nl = po.get("lines") or [], pn.get("lines") or []
ck("W00 the Scan App's own line is there to show (the asset copy has its R&M tables)", want.startswith("R&M: "), want)
last = nl[-1] if nl else {}
ck("W01 ONE R&M line at the foot of Scans & papers = rm.console_line on the same database, opening /scanapp/rm",
   len(nl) == len(ol) + 1 and plain(last.get("text")) == plain(want) and last.get("href") == "/scanapp/rm" and last.get("dot") == "n"
   and sum(1 for l in nl if str(l.get("text") or "").startswith("R&M")) == 1, last.get("text"))
ck("W02 the section's other lines, chip and word unchanged", mask(ol) == mask(nl[:-1]) and po.get("chip") == pn.get("chip") and po.get("word") == pn.get("word"),
   "%s | %s" % (pn.get("chip"), pn.get("word")))
diff = [k for k in So if k != "papers" and mask(So[k]) != mask(Sn.get(k))]
ck("W03 every other section the same", not diff and set(So) == set(Sn), ",".join(diff))
xl = Sx["papers"].get("lines") or []
ck("W04 rm.py absent: one grey 'could not be read' line, the rest as before", len(xl) == len(ol) + 1 and xl[-1].get("dot") == "n"
   and xl[-1].get("text") == "Repair & maintenance could not be read just now." and mask(xl[:-1]) == mask(ol), xl[-1].get("text") if xl else "")
ck("W05 no R&M tables: no line, the section exactly as the FROM file gives it", mask(Sz["papers"]) == mask(Sy["papers"]))
ck("W06 read only: the asset database unchanged, rm.py unchanged, no .pyc made beside it",
   md5(ASSETS) == a_md5 and md5(RM) == rm_md5 and snap(os.path.join(rm_dir, "__pycache__")) == rm_pyc)
code = ("import os,sys; sys.path.insert(0, %r); os.chdir(%r); import owner_console as O; t = O.s1079_rm_line(); "
        "print('rm' in sys.modules, 's1079_scanapp_rm' in sys.modules, [k for k, f in O.ORDER], dict(O.ORDER)['papers'] is O.sec_papers, bool(t))" % (NEW, NEW))
p = subprocess.run([sys.executable, "-W", "ignore", "-B", "-c", code], cwd=NEW, capture_output=True, text=True, timeout=200,
                   env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", CONSOLE_ASSETS_DB=ASSETS, CONSOLE_RM_PY=RM))
outl = (p.stdout.strip().splitlines() or [""])[-1]
ck("W07 the Scan App's file is never 'rm' in the console's process, nor left behind", outl.startswith("False False "), outl or p.stderr[-150:])
ck("W08 ORDER: the same eight sections in the same order; papers is the S1079 function",
   outl.endswith("['needs', 'month', 'money', 'work', 'att', 'sanj', 'papers', 'system'] True True"), outl)
ck("W09 the build's own log has no S1079 fault", "Traceback" not in err, err[-120:])
shutil.rmtree(work, ignore_errors=True)
g = sum(res)
if CONTROL:
    r = len(res) - g
    print("CONTROL: %d of %d went red as they must" % (r, len(res)) if r >= 3 else "CONTROL: only %d of %d red" % (r, len(res)))
else:
    print("S1079 walk %d/%d" % (g, len(res)))
