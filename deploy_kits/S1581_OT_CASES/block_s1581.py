

# ---- S1581 (23-Dec-2026, the Scan App chat's session 763, kit S1581_OT_CASES; the OT sequence, step 5) -------------------
#  Round 2 of the OT store: a case on every used and kit given, the DTH pharmacy borrow (ot_cases.py): mounted here after ot_store, guarded -- absent or failing,
#  this app runs exactly as before. Undo: the kit's README line.
KIT_S1581 = "S1581_OT_CASES"
try:
    import ot_cases as _ot_cases
    _ot_cases.init(_sys.modules[__name__])
except Exception as _ex_s1581:                                        # noqa: BLE001
    print("ot_cases NOT mounted: %s" % _ex_s1581, file=_sys.stderr)
# ---- S1581 end --------------------------------------------------------------------------------------------------------------------------
