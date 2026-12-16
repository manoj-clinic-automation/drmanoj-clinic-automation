#!/usr/bin/env python3
"""make_job_s1420.py <labpc/lab_delta.py> <was/lab_delta.py> <out dir> -- writes j_delta_S1420.py and j_delta_undo_S1420.py
(unsigned; S655's lab_sign.py signs them on manojz). The same job runs on LABPC and on the DTH laptop."""
import base64, hashlib, os, sys
new, old, out = open(sys.argv[1], "rb").read(), open(sys.argv[2], "rb").read(), sys.argv[3]
md = lambda b: hashlib.md5(b).hexdigest()
assert md(old).startswith("d302ed4e")
J = r'''# timeout=900
# S1420_LAB_DELTA_FAST (NK Pathology, session 725, 16-Dec-2026) -- lab_delta.py d302ed4e -> the fast one: the same rows of
# Labmate from only the pages that hold them. FIRST both builders run on ONE copy of this PC's own Lab.mdb, twice (by days,
# and after a log number): unless every table is the same, value for value, nothing is changed. Then the one file is placed
# (the old kept as lab_delta.py.bak_S1420). The agent is not touched and does not restart; Labmate is only copied.
# Prints counts and seconds only.
NEW_B64 = "%s"
import base64, hashlib, json, os, shutil, subprocess, sys, zipfile
D = os.environ.get("S1420_DIR") or r"C:\ClinicLabAgent"
P = os.path.join(D, "lab_delta.py"); T = os.path.join(D, "delta", "test_S1420"); LIBS = os.path.join(D, "libs", "access_libs.zip")
WAS, NEW = "%s", "%s"
md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
live = md5(P)
print("computer %%s . lab_delta.py %%s" %% (os.environ.get("COMPUTERNAME", "?"), live[:8]))
if live == NEW:
    print("ALREADY: the fast lab_delta.py is in place"); sys.exit(0)
if live != WAS:
    print("STOP: lab_delta.py is not %%s -- nothing changed" %% WAS[:8]); sys.exit(1)
cfg = {}
try:
    cfg = json.load(open(os.path.join(D, "config.json"), encoding="utf-8"))
except (OSError, ValueError):
    pass
src = os.path.join(str(cfg.get("labmate_dir") or r"E:\Labmate982"), "lab.mdb")
body = base64.b64decode(NEW_B64)
assert hashlib.md5(body).hexdigest() == NEW
ok = False
try:
    shutil.rmtree(T, ignore_errors=True); os.makedirs(T)
    np = os.path.join(T, "new_delta.py"); open(np, "wb").write(body)
    cp = os.path.join(T, "lab.mdb")
    for _i in range(4):
        a = os.path.getsize(src); shutil.copyfile(src, cp)
        if os.path.getsize(cp) == a == os.path.getsize(src):
            break
    def run(script, out, after):
        r = subprocess.run([sys.executable, script, "--src", cp, "--out", os.path.join(T, out), "--libs", LIBS if os.path.isfile(LIBS) else "",
                            "--source", "test", "--days", os.environ.get("S1420_DAYS") or "2", "--after-log-id", str(after), "--agent", "test"],
                           capture_output=True, text=True, timeout=380, creationflags=0x08000000 if os.name == "nt" else 0)
        if r.returncode:
            raise RuntimeError("%%s: %%s" %% (out, open(os.path.join(T, out + ".err"), encoding="utf-8").read()[:200]))
        return (json.loads(zipfile.ZipFile(os.path.join(T, out + ".zip")).read("DELTA.json").decode("utf-8")),
                json.load(open(os.path.join(T, out + ".json"), encoding="utf-8")))
    same, after = True, 0
    for k in (1, 2):
        (da, ma), (db, mb) = run(P, "old%%d" %% k, after), run(np, "new%%d" %% k, after)
        eq = da["tables"] == db["tables"] and da["max_log_id"] == db["max_log_id"]
        same = same and eq
        print("try %%d: bills %%d receipts %%d tests %%d log lines %%d . old %%.1f s . new %%.1f s . pages %%s . %%s" %% (
            k, mb["bills"], mb["receipts"], mb["tests"], mb["log_lines"], ma["seconds"], mb["seconds"], json.dumps(mb.get("pages_read")),
            "THE SAME" if eq else "DIFFERENT: " + ", ".join(t for t in da["tables"] if da["tables"][t] != db["tables"].get(t))))
        after = max(1, int(da["max_log_id"]) - 25)
    ok = same and ma["bills"] > 0
except Exception as ex:
    print("the trial stopped: %%s: %%s" %% (ex.__class__.__name__, str(ex)[:250]))
finally:
    shutil.rmtree(T, ignore_errors=True)
if not ok:
    print("STOP: not proven the same -- nothing changed"); sys.exit(1)
if md5(P) != WAS:
    print("STOP: lab_delta.py changed meanwhile -- nothing changed"); sys.exit(1)
shutil.copy2(P, P + ".bak_S1420")
tmp = P + ".s1420.tmp"; open(tmp, "wb").write(body); os.replace(tmp, P)
if md5(P) != NEW:
    shutil.copy2(P + ".bak_S1420", P); print("STOP: the read back failed -- the old file is back"); sys.exit(1)
print("S1420_LAB_DELTA_FAST INSTALLED: lab_delta.py %%s (old kept as lab_delta.py.bak_S1420)" %% NEW[:8])
''' % (base64.b64encode(new).decode(), md(old), md(new))
U = r'''# timeout=60
# S1420 UNDO -- lab_delta.py back from lab_delta.py.bak_S1420.
import hashlib, os, shutil, sys
P = os.path.join(os.environ.get("S1420_DIR") or r"C:\ClinicLabAgent", "lab_delta.py")
md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
if md5(P) != "%s" or not os.path.isfile(P + ".bak_S1420") or md5(P + ".bak_S1420") != "%s":
    print("STOP: not the S1420 file, or no backup -- nothing changed"); sys.exit(1)
shutil.copy2(P + ".bak_S1420", P); print("lab_delta.py back to %%s" %% md5(P)[:8])
''' % (md(new), md(old))
os.makedirs(out, exist_ok=True)
open(os.path.join(out, "j_delta_S1420.py"), "w", newline="\n").write(J)
open(os.path.join(out, "j_delta_undo_S1420.py"), "w", newline="\n").write(U)
print("lab_delta %s -> %s" % (md(old)[:8], md(new)[:8]))
