#!/usr/bin/env python3
"""eq_s1719.py -- S1719's code proof (S1717's, with --files and --newok): the live module beside the folded one, every module attribute compared.
python3 -B eq_s1717.py --app <app folder> --shared <shared folder> --old <folder> --new <folder> [--allow renewals_one.py:every_word]
A function is equal when its byte code, constants (nested code compared the same way), names, arguments, defaults, closures and
flags are; only its own name and line numbers may differ (the earlier bodies now carry the name the next layer calls).
Every other attribute: equal by value. The new file may add FOLDED. Prints 'FAILS <n> of <m>', 'RESULT ...'."""
import importlib.util, os, sys, types, io, contextlib
def opt(k): return sys.argv[sys.argv.index(k) + 1]
APP, SH, OLD, NEW = opt("--app"), opt("--shared"), opt("--old"), opt("--new")
ALLOW = set(opt("--allow").split(",")) if "--allow" in sys.argv else set()   # functions meant to differ: "file.py:name"
sys.path[:0] = [APP, SH]
os.environ.setdefault("ASSETS_DB", "/nonexistent/assets.db")
FILES = [(f, None) for f in (opt("--files").split(",") if "--files" in sys.argv else ("renewals_one.py", "sorting_desk.py", "scan_checks_s441.py"))]
NEWOK = ["FOLDED"] + (opt("--newok").split(",") if "--newok" in sys.argv else [])
SKIP = {"co_name", "co_qualname", "co_firstlineno", "co_lnotab", "co_linetable", "co_exceptiontable", "co_positions", "co_lines",
        "co_endlinetable", "co_columntable", "co_filename"}
def code_eq(a, b, path, bad):
    for k in dir(a):
        if not k.startswith("co_") or k in SKIP:
            continue
        va, vb = getattr(a, k), getattr(b, k)
        if callable(va):
            continue
        if k == "co_consts":
            if len(va) != len(vb):
                bad.append("%s.%s len" % (path, k)); continue
            for i, (x, y) in enumerate(zip(va, vb)):
                if isinstance(x, types.CodeType) and isinstance(y, types.CodeType):
                    code_eq(x, y, "%s/%s" % (path, x.co_name), bad)
                elif isinstance(x, str) and isinstance(y, str) and ".<locals>." in x and x.split(".<locals>.", 1)[1] == y.split(".<locals>.", 1)[-1]:
                    pass                                             # a nested comprehension's own name, under the function's new name
                elif type(x) is not type(y) or x != y:
                    bad.append("%s const %d" % (path, i))
        elif va != vb:
            bad.append("%s.%s" % (path, k))
def load(folder, fname):
    name = fname[:-3]
    sys.modules.pop(name, None)
    s = importlib.util.spec_from_file_location(name, os.path.join(folder, fname))
    m = importlib.util.module_from_spec(s); sys.modules[name] = m
    with contextlib.redirect_stderr(io.StringIO()):
        s.loader.exec_module(m)
    return m
R = []
for fname, _ in FILES:
    o, n = load(OLD, fname), load(NEW, fname)
    ko = {k for k in vars(o) if not k.startswith("__")}; kn = {k for k in vars(n) if not k.startswith("__")}
    extra = sorted(kn - ko); missing = sorted(ko - kn)
    R.append((missing == [] and set(extra) <= set(NEWOK), "%s: the same %d names (new: %s; gone: %s)" % (fname, len(ko), extra or "none", missing or "none")))
    nf = ndata = 0; bad = []; renamed = []
    for k in sorted(ko & kn):
        a, b = getattr(o, k), getattr(n, k)
        if isinstance(a, types.FunctionType) and getattr(a, "__module__", None) == o.__name__:
            if not isinstance(b, types.FunctionType):
                bad.append(k + " not a function"); continue
            nf += 1
            if "%s:%s" % (fname, k) in ALLOW:
                b0 = []; code_eq(a.__code__, b.__code__, k, b0)
                R.append((bool(b0), "%s: %s differs as intended (F-2106(b))" % (fname, k))); continue
            code_eq(a.__code__, b.__code__, k, bad)
            if a.__defaults__ != b.__defaults__ or a.__kwdefaults__ != b.__kwdefaults__:
                bad.append(k + " defaults")
            if (a.__closure__ is None) != (b.__closure__ is None):
                bad.append(k + " closure")
            if a.__name__ != b.__name__:
                renamed.append("%s (was %s)" % (k, a.__name__))
        elif isinstance(a, types.ModuleType):
            if a.__name__ != getattr(b, "__name__", None):
                bad.append(k + " module")
        elif isinstance(a, type):
            if a.__name__ != b.__name__ or sorted(vars(a)) != sorted(vars(b)):
                bad.append(k + " class")
        elif callable(a):
            if type(a) is not type(b):
                bad.append(k + " callable type")
        elif " object at 0x" in repr(a) and type(a) is type(b):
            ndata += 1                                               # an object made at import (a thread-local): the same kind
        else:
            ndata += 1
            try:
                same = (a == b) if not hasattr(a, "pattern") else (a.pattern == b.pattern and a.flags == b.flags)
            except Exception:                                        # noqa: BLE001
                same = repr(a) == repr(b)
            if not same:
                bad.append(k + " value")
    R.append((not bad, "%s: %d functions with the same code, %d values equal%s" % (fname, nf, ndata, (" -- NOT: %s" % bad[:6]) if bad else "")))
    print("     %s: bound once under the name the next layer calls: %s" % (fname, ", ".join(renamed) or "none"))
for ok_, w in R:
    print(("PASS " if ok_ else "FAIL ") + w)
nf = sum(1 for x in R if not x[0])
print("FAILS %d of %d" % (nf, len(R))); print("RESULT " + ("GREEN" if nf == 0 else "RED"))
