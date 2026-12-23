

# ---- S1577 (23-Dec-2026, the Scan App chat's session 763, kit S1577_OT_STORE_LIBRARY; the OT sequence, step 2 and 3) -------------------
#  The OT store linked to the parent's OT master list (ot_library_link.py): mounted here after ot_store, guarded -- absent or failing,
#  this app runs exactly as before. Undo: the kit's README line.
KIT_S1577 = "S1577_OT_STORE_LIBRARY"
try:
    import ot_library_link as _ot_library_link
    _ot_library_link.init(_sys.modules[__name__])
except Exception as _ex_s1577:                                        # noqa: BLE001
    print("ot_library_link NOT mounted: %s" % _ex_s1577, file=_sys.stderr)
# ---- S1577 end --------------------------------------------------------------------------------------------------------------------------
