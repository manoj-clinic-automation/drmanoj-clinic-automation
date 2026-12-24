"""mut_s1591.py <to> <live> <home_frame.py> -- each mutant of the three files must turn the walk red. Last line: MUTANTS red/all"""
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
    ("lab_labmate.py", '            held.setdefault((pk, pn), []).append(mem)\n    busy_w', '            pass\n    busy_w'),
    ("lab_labmate.py", 'held = dict((k, [x for x in ms if (k[0], x) not in busy]) for k, ms in held.items())', 'held = held'),
    ("lab_labmate.py", 'for x, v in drop.items() if x not in waiting)', 'for x, v in drop.items())'),
    ("lab_labmate.py", '        k, n = rep.get(k, (k, n))\n', ''),
    ("lab_labmate.py", '"" if drop[x][1] in has.get(pk, ()) else drop[x][1]', 'drop[x][1]'),
    ("lab_labmate.py", '    if ch:\n        nl = sum', '    if False:\n        nl = sum'),
    ("lab_labmate.py", '    if dl:\n        ls.append("Delete', '    if False:\n        ls.append("Delete'),
    ("lab_labmate.py", 'sh = LD._Sheet("Step 1 Change packages"', 'sh = LD._Sheet("Step one"'),
    ("lab_labmate.py", 'sh = LD._Sheet("Step 2 Delete codes"', 'sh = LD._Sheet("Step two"'),
    ("lab_labmate.py", '<h2>Step 1 \\u00b7 Change these packages', '<h2>Packages'),
    ("lab_labmate.py", '            elif all(x in drop for x in have):', '            elif True:'),
    ("lab_test_list.py", "'lm:G02S01T76', 'lm:G02S01T16', 'lm:G02S01T17', 'lm:G02S01T18', 'lm:G02S01T19'],   # S1591: KFT alone", "'lm:G02S01T76'],   # S1591: KFT alone"),
    ("lab_test_list.py", "'lm:G02S01T76'],   # S1591 (his 04:20", "'lm:G02S01T76', 'lm:G02S01T16', 'lm:G02S01T17', 'lm:G02S01T18', 'lm:G02S01T19'],   # S1591 (his 04:20"),
    ("lab_labmate.py", 'if p in used or p in PANEL_ALWAYS]', 'if p in used]'),
    ("lab_masters_now.py", '        cb = codes_after(db)                                               # S1587', '        cb = {"ok": False, "why": "x"}'),
    ("lab_masters_now.py", '    except Exception as ex:                                                # noqa: BLE001\n        return {"ok": False, "why": type(ex).__name__}', '    except ImportError as ex:\n        return {"ok": False, "why": type(ex).__name__}'),
]
red = 0
for i, (f, a, b) in enumerate(MUT, 1):
    d = tempfile.mkdtemp(prefix="m1591_")
    for x in os.listdir(TO):
        shutil.copy2(os.path.join(TO, x), d)
    s = open(os.path.join(d, f), encoding="utf-8").read()
    assert s.count(a) == 1, (i, f, a[:60], s.count(a))
    open(os.path.join(d, f), "w", encoding="utf-8").write(s.replace(a, b))
    p = subprocess.run([sys.executable, "-B", os.path.join(K, "walk_s1591.py"), d, LIVE, HF], capture_output=True, text=True, timeout=600)
    reds = [l.split()[1] for l in p.stdout.splitlines() if l.startswith("RED")]
    ok = bool(reds) or p.returncode != 0 and "WALK" not in p.stdout
    red += ok
    print("M%02d %s %-18s %s" % (i, "red  " if ok else "ALIVE", f, ",".join(reds) or p.stdout.strip().splitlines()[-1:] ), flush=True)
    shutil.rmtree(d, ignore_errors=True)
print("MUTANTS %d/%d" % (red, len(MUT)))
