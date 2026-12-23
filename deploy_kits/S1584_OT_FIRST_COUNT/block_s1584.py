

# ---- S1584 (24-Dec-2026, the Scan App chat's session 763, kit S1584_OT_FIRST_COUNT; his 04:04 count page) -------------------
#  The one-time OT store count (ot_count.py): mounted here after ot_store, guarded -- absent or failing,
#  this app runs exactly as before. Undo: the kit's README line.
KIT_S1584 = "S1584_OT_FIRST_COUNT"
try:
    import ot_count as _ot_count
    _ot_count.init(_sys.modules[__name__])
except Exception as _ex_s1584:                                        # noqa: BLE001
    print("ot_count NOT mounted: %s" % _ex_s1584, file=_sys.stderr)
# ---- S1584 end --------------------------------------------------------------------------------------------------------------------------
