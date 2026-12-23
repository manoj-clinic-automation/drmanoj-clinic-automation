

# ---- S1564 (23-Dec-2026, the Scan App chat's session 745, kit S1564_OT_STORE; mock-up v4 'proceed' 09:54, 'remaining builds' 11:07) -----
#  The OT store and package kits module (ot_store.py): mounted here, guarded -- absent or failing, this app runs exactly as before. Its
#  menu item joins the one bar after OT drums (the owner: OT store, his page; a manager: the team's screen while ots.on is on).
#  Undo: the kit's README line.
KIT_S1564 = "S1564_OT_STORE"
try:
    import ot_store as _ot_store
    _ot_store.init(_sys.modules[__name__])
    _s1564_items_was = _s559_items

    def _s559_items(u):                                               # noqa: F811 -- S1564: + OT store, before Machines
        out = _s1564_items_was(u)
        try:
            extra = list(_ot_store.menu_items(_s559_role(u))) if out else []
            if extra:
                at = next((i for i, x in enumerate(out) if x[0] == "assets_list"), len(out))
                out = out[:at] + extra + out[at:]
        except Exception as _ex:                                      # noqa: BLE001
            print("S1564 menu: %s" % _ex, file=_sys.stderr)
        return out
except Exception as _ex_s1564:                                        # noqa: BLE001
    print("ot_store NOT mounted: %s" % _ex_s1564, file=_sys.stderr)
# ---- S1564 end --------------------------------------------------------------------------------------------------------------------------
