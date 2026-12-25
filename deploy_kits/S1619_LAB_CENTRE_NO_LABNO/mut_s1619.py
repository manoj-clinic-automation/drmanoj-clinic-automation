"""mut_s1619.py <to> <live> <home_frame.py> -- each mutant of the two files must turn walk_s1619 red. Last line: MUTANTS red/all"""
import os, shutil, subprocess, sys, tempfile
TO, LIVE, HF = (os.path.abspath(x) for x in sys.argv[1:4])
K = os.path.dirname(os.path.abspath(__file__))
MUT = [
    ("lab_collect.py", "        if f is None or f[0] not in CENTRE_FAMS or _billed(c, slip):", "        if True:"),
    ("lab_collect.py", "        if J.norm_num(rq) == slip:\n            return True", "        if False:\n            return True"),
    ("lab_collect.py", "        if rows(c, \"slip_no=? AND kind='centre' AND state IN ('here','sent')\", (slip,)):", "        if False:"),
    ("lab_collect.py", 'or J.as_int(j.get("pe")) or j.get("bk"):', 'or j.get("bk"):'),
    ("lab_collect.py", "                    h = h.replace(\"<section><div class='cd'>\", \"<section><div class='cd'>\" + _held_note(held), 1)", "                    pass"),
    ("shavez_home.py", '<a class=u id=nkr href="/finance/lab/check/report">Kal ka report</a>', ''),
]
red = 0
for i, (f, a, b) in enumerate(MUT, 1):
    d = tempfile.mkdtemp(prefix="m1619_")
    for x in os.listdir(TO):
        if x.endswith(".py"):
            shutil.copy2(os.path.join(TO, x), d)
    s = open(os.path.join(d, f), encoding="utf-8").read()
    assert s.count(a) == 1, (i, f, a[:60], s.count(a))
    open(os.path.join(d, f), "w", encoding="utf-8").write(s.replace(a, b))
    p = subprocess.run([sys.executable, "-B", os.path.join(K, "walk_s1619.py"), d, LIVE, HF], capture_output=True, text=True, timeout=600)
    reds = [l.split()[1] for l in p.stdout.splitlines() if l.startswith("RED")]
    ok = bool(reds) or p.returncode != 0 and "WALK" not in p.stdout
    red += ok
    print("M%02d %s %-18s %s" % (i, "red  " if ok else "ALIVE", f, ",".join(reds) or p.stdout.strip().splitlines()[-1:]), flush=True)
    shutil.rmtree(d, ignore_errors=True)
print("MUTANTS %d/%d" % (red, len(MUT)))
