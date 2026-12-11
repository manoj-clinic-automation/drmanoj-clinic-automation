# ============================================================================================== S1216_SCANAPP_HOME (K4) -- the mount
# S1216 (S673, 11-Dec-2026): scanapp_home.py (the scan-app home's tiles, Go to's five groups, the Sanjeevni scans page) is mounted
# here, after everything of this file is mounted. Guarded: if scanapp_home.py is absent or cannot load, the app runs exactly as before.
S1216 = "S1216"
_s1216_init_old = init


def init(ar):                                                         # noqa: F811  (S1216: re-bound -- the stationery mount, then scanapp_home)
    v = _s1216_init_old(ar)
    try:
        import scanapp_home as _sh1216
        _sh1216.init(ar)
    except Exception as ex:                                          # noqa: BLE001
        print("scanapp_home NOT mounted: %s" % ex, file=sys.stderr)
    return v


