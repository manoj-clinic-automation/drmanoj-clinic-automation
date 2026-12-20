"""look_s1516.py <folder with the kit's files> <portal dir> <finance dir> <console.db> <finance.db> -- the tile's reader on the live data, READ ONLY,
before anything is placed. Prints counts and times only: no name, no mobile, no money. Last line: LOOK OK | LOOK RED <what>."""
import contextlib, datetime as dt, io, os, sqlite3, sys, time
NEW, PD, FD, CDB, FDB = sys.argv[1:6]
bad = []


def kit_file(name):
    """The kit's own file by its path: the live modules put their folders first on the path, where the old one still lies."""
    import importlib.util
    sp = importlib.util.spec_from_file_location(name, os.path.join(NEW, name + ".py"))
    m = importlib.util.module_from_spec(sp); sys.modules[name] = m; sp.loader.exec_module(m)
    return m


err = io.StringIO()
now = dt.datetime.now()
# ---- who is in, the counts, the lab
sys.path[:] = [p for p in sys.path if p not in (PD,)]
sys.path.insert(1, FD)
t0 = time.time()
try:
    with contextlib.redirect_stderr(err):
        os.environ.setdefault("FIN_DB", FDB)
        import owner_console as OC
        CT = kit_file("console_tile")
        con = sqlite3.connect("file:%s?mode=ro" % FDB, uri=True, timeout=10); con.row_factory = sqlite3.Row
        snap, _a = OC._read_snapshot()
        try:
            import lab_journey_web  # noqa: F401  -- not mounted here: the read alone is tried, the figure is the mounted app's
        except Exception:
            pass
        d = CT.live(OC, con, snap or {}, now); con.close()
    miss = [k for k in ("punches", "clinic", "physio", "sanj", "lab") if d[k] is None]
    print("   who is in: %s . counts: clinic %s, Sanjeevni %s . lab %s . %.1f s" % (len(d["punches"]) if d["punches"] is not None else "not read",
          "read" if d["clinic"] else "NOT read", "read" if d["sanj"] else "NOT read", "read" if d["lab"] else "NOT read", time.time() - t0))
    bad += miss
    if d["lab"] and d["lab"]["n_lab"] + d["lab"]["n_dth"] != d["lab"]["patients"]:
        bad.append("lab split")
    elif d["lab"]:
        print("   the lab's patients yesterday: lab %d / DTH %d" % (d["lab"]["n_lab"], d["lab"]["n_dth"]))
except Exception as ex:
    bad.append("tile " + type(ex).__name__)
for l in [x for x in err.getvalue().splitlines() if x.startswith(("S1509", "S1516"))][:4]:
    print("   " + "".join("#" if c.isdigit() else c for c in l[14:])[:120])
print("LOOK OK" if not bad else "LOOK RED " + ", ".join(bad))
