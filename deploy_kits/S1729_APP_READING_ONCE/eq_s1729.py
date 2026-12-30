#!/usr/bin/env python3
"""eq_s1729.py -- S1729's code proof: the live asset_register.py beside the folded one, each loaded in its own process on its own made-up
root (the live app folder, the live shared readers), every module attribute fingerprinted and compared.
    python3 -B eq_s1729.py --app <live app folder> --shared <live shared folder> --new <the kit's asset_register.py> [--allow a,b] [--newok x,y]
A function is equal when its byte code, constants (nested code the same way), names, arguments, defaults, closure shape and flags are;
only its own name and line numbers may differ (the earlier bodies now carry the name the next layer calls). Every other attribute: equal
by value (a pattern by its text; an object made at import by its kind). Prints 'FAILS <n> of <m>', 'RESULT ...'."""
import json, os, re, shutil, subprocess, sys, tempfile, types
def opt(k, d=None): return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
if "--probe" in sys.argv:
    APP = opt("--probe"); W = os.path.dirname(APP)
    os.environ.update(ASSETS_DB=os.path.join(W, "assets.db"), ASSETS_UPLOADS=os.path.join(W, "up"), SHARED_LIB_DIR=os.path.join(W, "shared"),
                      SCANAPP_ANTHROPIC_KEY_FILE=os.path.join(W, "k"), SCANAPP_ANTHROPIC_URL="https://made-up.invalid/v1",
                      CLINIC_PORTAL_DIR=os.path.join(W, "no"), FINANCE_LOCAL_URL="http://127.0.0.1:9", FINANCE_DB_FOR_STOCK=os.path.join(W, "f.db"),
                      FINANCE_DB_FOR_SCANS=os.path.join(W, "f2.db"), OTS_LIBRARY_DB=os.path.join(W, "l.db"), OTS_FINANCE_DB=os.path.join(W, "f.db"),
                      LAB_DB_FOR_STK=os.path.join(W, "lab.db"), OTHERDOC_ALL_OFF=os.path.join(W, "ALL_OFF"))
    os.chdir(APP); sys.path[:0] = [APP]
    import io, contextlib
    with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
        import asset_register as A
    SKIP = {"co_name", "co_qualname", "co_firstlineno", "co_lnotab", "co_linetable", "co_exceptiontable", "co_filename"}
    def fp_code(c):
        out = {}
        for k in dir(c):
            if not k.startswith("co_") or k in SKIP or callable(getattr(c, k)):
                continue
            v = getattr(c, k)
            if k == "co_consts":
                v = [fp_code(x) if isinstance(x, types.CodeType) else
                     (("<locals>", x.split(".<locals>.", 1)[1]) if isinstance(x, str) and ".<locals>." in x else (type(x).__name__, repr(x))) for x in v]
            out[k] = v if isinstance(v, (int, str, list)) else repr(v)
        return out
    F = {}
    for k, a in vars(A).items():
        if k.startswith("__"):
            continue
        if type(a).__name__ in ("LocalProxy", "LocalStack", "LocalManager"):
            F[k] = ["proxy", type(a).__name__]; continue
        if isinstance(a, types.FunctionType) and a.__module__ == A.__name__:
            F[k] = ["fn", fp_code(a.__code__), repr(a.__defaults__), repr(a.__kwdefaults__), a.__closure__ is None, a.__name__]
        elif isinstance(a, types.ModuleType):
            F[k] = ["mod", a.__name__]
        elif isinstance(a, type):
            F[k] = ["cls", a.__name__, sorted(vars(a))]
        elif callable(a):
            F[k] = ["call", type(a).__name__, getattr(a, "__module__", ""), getattr(a, "__qualname__", "")]
        elif hasattr(a, "pattern"):
            F[k] = ["re", a.pattern, a.flags]
        elif " object at 0x" in repr(a):
            F[k] = ["obj", type(a).__name__]
        else:
            try:
                F[k] = ["val", json.loads(json.dumps(a, default=repr))]
            except Exception:                                        # noqa: BLE001
                F[k] = ["val", re.sub(r" at 0x[0-9a-f]+", "", repr(a))]
    F["__procroom__"] = ["probe", bool(getattr(A, "_s1406_bg", False)), getattr(A._bg_extract_before_s754, "__module__", ""),
                         sorted(r.endpoint for r in A.app.url_map.iter_rules())]
    json.dump(F, open(opt("--out"), "w"), sort_keys=True); sys.exit(0)
APP, SH, NEW = opt("--app"), opt("--shared"), opt("--new")
ALLOW = set((opt("--allow") or "").split(",")) - {""}
NEWOK = {"FOLDED"} | (set((opt("--newok") or "").split(",")) - {""})
R = []; D = {}; BASE = tempfile.mkdtemp(prefix="eq_s1729_")
for tag, src in (("old", None), ("new", NEW)):
    W = os.path.join(BASE, "root"); shutil.rmtree(W, ignore_errors=True); A = os.path.join(W, "app"); os.makedirs(A); os.makedirs(os.path.join(W, "up"))   # one path for both: values alike
    for f in os.listdir(APP):
        if re.fullmatch(r"[A-Za-z0-9_]+\.(py|js|json)", f): shutil.copy2(os.path.join(APP, f), A)
    shutil.copytree(SH, os.path.join(W, "shared")); open(os.path.join(W, "k"), "w").write("made-up\n")
    if src: shutil.copy(src, os.path.join(A, "asset_register.py"))
    p = subprocess.run([sys.executable, "-B", "-W", "ignore", os.path.abspath(__file__), "--probe", A, "--out", os.path.join(W, "fp.json")],
                       capture_output=True, text=True, timeout=170, env=dict(os.environ, PYTHONHASHSEED="0"))
    if p.returncode != 0:
        print("FAIL the %s file did not load -- %s" % (tag, (p.stdout + p.stderr)[-700:])); print("FAILS 1 of 1"); print("RESULT RED"); sys.exit(0)
    D[tag] = json.load(open(os.path.join(W, "fp.json"))); shutil.rmtree(W, ignore_errors=True)
o, n = D["old"], D["new"]; shutil.rmtree(BASE, ignore_errors=True)
print("     procroom probe: old %s / new %s" % (o["__procroom__"][1:3], n["__procroom__"][1:3]))
extra, gone = sorted(set(n) - set(o)), sorted(set(o) - set(n))
R.append((not gone and set(extra) <= NEWOK, "asset_register.py: the same %d names (new: %s; gone: %s)" % (len(o) - 1, extra or "none", gone or "none")))
R.append((o["__procroom__"] == n["__procroom__"] and o["__procroom__"][1] is True and o["__procroom__"][2] == "procroom",
          "procroom's hook in the chain (its mount found _bg_extract; S754 runs procroom's wrapper) and the same %d endpoints" % len(o["__procroom__"][3])))
nf = nd = 0; bad = []; renamed = []; allowed = []
for k in sorted(set(o) & set(n) - {"__procroom__"}):
    a, b = o[k], n[k]
    if a[0] == "fn":
        nf += 1
        if b[0] != "fn":
            bad.append(k + " not a function"); continue
        if k in ALLOW:
            allowed.append((k, a[1:5] != b[1:5])); continue
        if a[1:5] != b[1:5]:
            bad.append(k)
        if a[5] != b[5]:
            renamed.append("%s (was %s)" % (k, a[5]))
    else:
        nd += 1
        if a != b:
            bad.append(k + " value")
for k, moved in allowed:
    R.append((moved, "%s differs as intended (F-2011)" % k))
R.append((not bad, "%d functions with the same code, %d values equal%s" % (nf - len(allowed), nd, (" -- NOT: %s" % bad[:8]) if bad else "")))
print("     bound once under the name the next layer calls: %s" % (", ".join(renamed) or "none"))
for ok_, w in R:
    print(("PASS " if ok_ else "FAIL ") + w)
k = sum(1 for x in R if not x[0]); print("FAILS %d of %d" % (k, len(R))); print("RESULT " + ("GREEN" if k == 0 else "RED"))
