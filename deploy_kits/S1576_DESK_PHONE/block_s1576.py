

# ---- S1576 (23-Dec-2026, the Scan App chat's session 763, kit S1576_DESK_PHONE; his FINAL 22:25 IST on the mock-up) -------------------
#  The sorting desk on a phone and the Fold (desk_mobile.py): mounted here, guarded -- absent or failing, this app runs exactly as before.
#  The computer screen is not changed. Undo: the kit's README line.
KIT_S1576 = "S1576_DESK_PHONE"
try:
    import desk_mobile as _desk_mobile
    _desk_mobile.init(_sys.modules[__name__])
except Exception as _ex_s1576:                                        # noqa: BLE001
    print("desk_mobile NOT mounted: %s" % _ex_s1576, file=_sys.stderr)
# ---- S1576 end --------------------------------------------------------------------------------------------------------------------------
