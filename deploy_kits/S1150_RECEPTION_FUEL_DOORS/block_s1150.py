# ====================================================================================================== S1150_RECEPTION_FUEL_DOORS
# The owner's word 18:10 / 18:57 IST 06-Dec-2026 (the parent's S638 plan s1; messages/parent_S638_2) and 05:22 IST 07-Dec ("build it"):
# the genset diesel screen (S1072/S1077, /rm/fuel) and the scooty / bike petrol + bike meter screen (S1124, /rm/vehicles/log) open to the
# RECEPTION login too -- each while its own switch is ON (rm.diesel_on . rm.vehicles_staff_on), as Shavez's door already was. This
# supersedes "No reception door (his word, 02-Dec)" in may_fuel's note. The screens themselves are unchanged (Roman Hinglish for staff).
#   * the six doors (the screen, its slip scan, its slip upload -- for each screen) are re-registered with a gate that admits owner,
#     manager AND reception; owner and manager pass exactly as checker_required passed them; any other role is refused as before;
#   * may_fuel / may_log re-bound: + reception while the screen's switch is ON; nothing else of the section opens to reception
#     (the R&M pages, the Vehicles page, the slips' view stay checker_required);
#   * the shared Reception login records WHO from the "Kaun kaam kar raha hai?" picker (S441's clinic_who cookie): 'Shivani (Reception)';
#     the picker is put on these two screens (and their scan pages) for the shared login only;
#   * the owner's Vehicles page line reads "Shavez and reception".
# Nothing written by this block; the switches are set ON by the installer's data step (his word), each with an rm_audit row.
K8 = "S1150"
S1150_ROLES = ("owner", "manager", "reception")
S1150_RECEPTION = "reception"

_may_fuel_s1072 = may_fuel
_may_log_s1124 = may_log
_who_s1059 = _who
_staff_box_s1124 = _staff_box


def may_fuel(db, role=None):
    """S1150: S1072's rule, and reception while rm.diesel_on is ON (his word 18:10 06-Dec)."""
    role = _role() if role is None else role
    return _may_fuel_s1072(db, role) or (role == S1150_RECEPTION and diesel_on(db))


def may_log(db, role=None):
    """S1150: S1124's rule, and reception while rm.vehicles_staff_on is ON (his word 18:57 06-Dec)."""
    role = _role() if role is None else role
    return _may_log_s1124(db, role) or (role == S1150_RECEPTION and staff_on(db))


def _s1150_s441():
    return getattr(AR, "S441", None) if AR is not None else None


def _who():
    """S1150: the shared Reception login is recorded as the person its picker named ('Shivani (Reception)'); everyone else unchanged."""
    try:
        s = _s1150_s441()
        u = g.user
        if s is not None and s.is_shared_login(u["username"]):
            return s.who_label(u["username"], u["display_name"], request.cookies) or _who_s1059()
    except Exception:                                                # noqa: BLE001
        pass
    return _who_s1059()


def _staff_box():
    """S1150: the owner's line on the Vehicles page names reception too."""
    s = str(_staff_box_s1124())
    s = s.replace("ON — Shavez can open it", "ON — Shavez and reception can open it").replace(
        "OFF — Shavez cannot open it yet", "OFF — Shavez and reception cannot open it yet")
    return Markup(s)


def _s1150_with_who(out):
    """The picker on a page served to the shared Reception login (once); any other answer passes unchanged."""
    try:
        s = _s1150_s441()
        if s is None or not isinstance(out, str) or "__whoS441" in out or "</body>" not in out:
            return out
        js = s.who_script(g.user["username"])
        if not js:
            return out
        i = out.rfind("</body>")
        return out[:i] + js + out[i:]
    except Exception:                                                # noqa: BLE001
        return out


def _s1150_door(fn):
    """checker_required's own steps, with reception admitted; the screen's own gate (may_fuel / may_log) decides the rest."""
    import functools

    @functools.wraps(fn)
    def w(*a, **k):
        u = AR.current_user()
        if not u:
            return redirect(url_for("login", next=request.path))
        if u["role"] not in S1150_ROLES:
            abort(403)
        g.user = u
        return _s1150_with_who(fn(*a, **k))
    return w


S1150_DOORS = (("s1072_fuel", "page_fuel"), ("s1077_scan", "fuel_scan"), ("s1077_slip", "fuel_slip_add"),
               ("s1124_log", "page_staff"), ("s1124_scan", "staff_scan"), ("s1124_slipadd", "staff_slip_add"))
S1150_OPENED = []

_init_s1126 = init


def init(ar):
    """S1126's mount chain, then the six doors re-registered for reception (only when R&M mounted)."""
    v = _init_s1126(ar)
    if not MOUNTED:
        return v
    try:
        for ep, name in S1150_DOORS:
            fn = globals().get(name)
            if ep in ar.app.view_functions and fn is not None:
                ar.app.view_functions[ep] = _s1150_door(fn)
                S1150_OPENED.append(ep)
    except Exception as ex:                                          # noqa: BLE001
        print("S1150 doors NOT opened: %s" % ex, file=sys.stderr)
    return v
# ==================================================================================================== S1150 end


