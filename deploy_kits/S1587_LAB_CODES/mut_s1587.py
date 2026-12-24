"""mut_s1587.py <to> <live> <home_frame.py> -- each mutant of the three files must turn the walk red. Last line: MUTANTS red/all"""
import os, shutil, subprocess, sys, tempfile
TO, LIVE, HF = (os.path.abspath(x) for x in sys.argv[1:4])
K = os.path.dirname(os.path.abspath(__file__))
MUT = [
    ("lab_codes.py", 'PREFER = ("G06S02T04",', 'PREFER = ("G99S99T99",'),
    ("lab_codes.py", 'by.setdefault((d["nkey"], d["grp"] if d["grp"] in SAMPLE else "blood"), [])', 'by.setdefault((d["nkey"], "blood"), [])'),
    ("lab_codes.py", 'and d["sub"] not in APART and', 'and'),
    ("lab_codes.py", 'and d["grp"] not in IMAGING and', 'and'),
    ("lab_codes.py", '            if ma and mb and ma != mb:\n                return False\n', '            pass\n'),
    ("lab_codes.py", 'return len(x["nkey"]) >= 4 or x["rate"] == y["rate"]', 'return True'),
    ("lab_codes.py", 'pref = [k for k in NEVER_DELETE if k in s] + [k for k in PREFER if k in s]', 'pref = [k for k in PREFER if k in s]'),
    ("lab_codes.py", "NOT IN ('1', 'true', 'yes', 'y', '-1')", "NOT IN ('x')"),
    ("lab_codes.py", 'return {k: [sum(1 for d in days[k].values() if d > y1)', 'return {k: [sum(1 for d in days[k].values())'),
    ("lab_codes.py", 'for k in {code or "", booked or ""}:', 'for k in {code or ""}:'),
    ("lab_codes.py", '    for a, b, _w in SAME:\n        if a in codes and b in codes:\n            join(a, b)\n', ''),
    ("lab_codes.py", '-len(packs.get(k) or ()), ', ''),
    ("lab_labmate.py", '    if d.get("dup"):                                                       # S1587\n        h += (', '    if False:\n        h += ('),
    ("lab_labmate.py", '    if dd:                                                                 # S1587\n        ls.append(', '    if False:\n        ls.append('),
    ("lab_labmate.py", '    if d.get("dup"):                                                       # S1587\n        sh = LD._Sheet', '    if False:\n        sh = LD._Sheet'),
    ("lab_labmate.py", '            elif all(x in drop for x in have):', '            elif True:'),
    ("lab_labmate.py", '            if not have:\n', '            if True:\n'),
    ("lab_masters_now.py", '        cb = codes_after(db)                                               # S1587', '        cb = {"ok": False, "why": "x"}'),
    ("lab_masters_now.py", '    except Exception as ex:                                                # noqa: BLE001\n        return {"ok": False, "why": type(ex).__name__}', '    except ImportError as ex:\n        return {"ok": False, "why": type(ex).__name__}'),
]
red = 0
for i, (f, a, b) in enumerate(MUT, 1):
    d = tempfile.mkdtemp(prefix="m1587_")
    for x in os.listdir(TO):
        shutil.copy2(os.path.join(TO, x), d)
    s = open(os.path.join(d, f), encoding="utf-8").read()
    assert s.count(a) == 1, (i, f, a[:60], s.count(a))
    open(os.path.join(d, f), "w", encoding="utf-8").write(s.replace(a, b))
    p = subprocess.run([sys.executable, "-B", os.path.join(K, "walk_s1587.py"), d, LIVE, HF], capture_output=True, text=True, timeout=600)
    reds = [l.split()[1] for l in p.stdout.splitlines() if l.startswith("RED")]
    ok = bool(reds) or p.returncode != 0 and "WALK" not in p.stdout
    red += ok
    print("M%02d %s %-18s %s" % (i, "red  " if ok else "ALIVE", f, ",".join(reds) or p.stdout.strip().splitlines()[-1:] ), flush=True)
    shutil.rmtree(d, ignore_errors=True)
print("MUTANTS %d/%d" % (red, len(MUT)))
