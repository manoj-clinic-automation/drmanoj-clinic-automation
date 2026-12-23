

# ---- S1562 (23-Dec-2026, the Scan App chat's session 745, kit S1562_OT_DRUMS; mock-up v4 'proceed' 09:54) -----------------------------
#  The OT drums module (ot_drums.py): mounted here, guarded -- absent or failing, this app runs exactly as before. Its menu item
#  joins the one bar (the owner: OT drums, his page; a manager: the team's screen while otd.on is on). Undo: the kit's README line.
KIT_S1562 = "S1562_OT_DRUMS"
try:
    import ot_drums as _ot_drums
    _ot_drums.init(_sys.modules[__name__])
    _s1562_items_was = _s559_items

    def _s559_items(u):                                               # noqa: F811 -- S1562: + OT drums, before Machines
        out = _s1562_items_was(u)
        try:
            extra = list(_ot_drums.menu_items(_s559_role(u))) if out else []
            if extra:
                at = next((i for i, x in enumerate(out) if x[0] == "assets_list"), len(out))
                out = out[:at] + extra + out[at:]
        except Exception as _ex:                                      # noqa: BLE001
            print("S1562 menu: %s" % _ex, file=_sys.stderr)
        return out
except Exception as _ex_s1562:                                        # noqa: BLE001
    print("ot_drums NOT mounted: %s" % _ex_s1562, file=_sys.stderr)
# ---- S1562 end --------------------------------------------------------------------------------------------------------------------------
