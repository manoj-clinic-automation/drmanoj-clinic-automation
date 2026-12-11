# ====================================================================================================== S1222_RM_GROUPS_BY_NAME
# The owner's report 02:11 IST 12-Dec-2026 on the live quick log (S1220): "Printer computer button opens other items also, similar issue
# with other buttons also". The cause (read on his live screen, 51 items): the groups followed the register's CATEGORY first, and the
# register files phones, a door lock, smart switches and LED lights under 'IT / Electronics', the ACs and TVs under 'Other'. Now the
# machine's NAME decides first, the category only when the name says nothing:
#   Vehicle            the five vehicles, and a vehicle's own battery (bike / scooty / Wagon R / Carnival / Vento ... battery)
#   Genset / UPS / inv genset, generator, DG, UPS, inverter, stabiliser, any other battery
#   AC / appliance     AC / air conditioner, TV / LED TV, telephone / mobile / phone, fridge, cooler, geyser, microwave, purifier, fan
#   Printer / computer printer, laser, Epson ..., laptop, computer, desktop, PC, monitor, CPU, Dell, scanner, tablet
#   Building / wiring  lights (LED / bulb / tube / round / slim), door lock, smart switch / wifi / node, lift / traction, wiring, CCTV, camera
#   then the category (Lab Equipment -> Lab, Dr MK Clinic Equipment -> Clinic, Appliance -> AC, IT -> Printer / computer), else Building.
# In a group the printers come first, then by name; two machines of the same name read 'Mobile (1)', 'Mobile (2)'.
# Re-bound at load (F-2038): qgroup and quick_items. Nothing above this line changes; nothing is stored.
K14 = "S1222"
_VEH_RE = re.compile(r"(?i)\b(bike|scooty|scooter|activa|wagon ?r|carnival|vento|car|motorcycle)\b")
_BAT_RE = re.compile(r"(?i)batter")
_POW_RE = re.compile(r"(?i)(genset|generator|\bdg\b|\bups\b|inverter|stabili[sz]er|stabili)")
_APP_RE = re.compile(r"(?i)(\bac\b|air ?condition|\btv\b|television|led tv|telephone|\bmobile\b|\bphone\b|fridge|refrigerator|cooler|geyser|"
                     r"microwave|purifier|\bro\b|\bfan\b|washing|oven)")
_PRN_RE = re.compile(r"(?i)(printer|laserjet|laser jet|\blaser\b|epson|canon|brother|laptop|computer|desktop|\bpc\b|monitor|\bcpu\b|\bdell\b|"
                     r"scanner|tablet|\bipad\b)")
_BLD_RE = re.compile(r"(?i)(\bled\b|bulb|tube ?light|\bround\b|slim|light|door ?lock|lock controller|smart|wifi|wi-fi|\bnode\b|smartnode|"
                     r"\blift\b|\bift\b|traction|wiring|\bcctv\b|camera|switch)")
_ONLY_PRN_RE = re.compile(r"(?i)(printer|laserjet|laser jet|\blaser\b|epson|canon|brother|deskjet|inkjet)")
_qgroup_pre1222 = qgroup


def qgroup(a, vehicle_ids):
    """The machine's group: its NAME first (S1222), the register's category only when the name says nothing."""
    nm = _jcol(a, "name", "") or ""
    cat = (_jcol(a, "category", "") or "").strip()
    if a["id"] in vehicle_ids:
        return "vehicles"
    if _BAT_RE.search(nm) and _VEH_RE.search(nm):
        return "vehicles"
    if _POW_RE.search(nm) or _BAT_RE.search(nm):
        return "power"
    if _APP_RE.search(nm):
        return "ac"
    if _PRN_RE.search(nm):
        return "printers"
    if _BLD_RE.search(nm):
        return "building"
    if cat == "Vehicle":
        return "vehicles"
    if cat.startswith("Electrical"):
        return "power"
    if cat == "Lab Equipment":
        return "lab"
    if cat == "Dr MK Clinic Equipment":
        return "clinic"
    if cat == "Appliance":
        return "ac"
    if cat == "IT / Electronics":
        return "printers"
    return "building"


_quick_items_pre1222 = quick_items


def quick_items(db, owner):
    """S1220's items, the machines of a group in order (printers first in theirs, then by name), same names numbered; places last."""
    its = _quick_items_pre1222(db, owner)
    mach = [i for i in its if i["id"]]
    places = [i for i in its if not i["id"]]
    seen = {}
    for i in sorted(mach, key=lambda x: x["id"]):
        seen.setdefault((i["name"] or "").strip().lower(), []).append(i)
    for same in seen.values():
        if len(same) > 1:
            for n, i in enumerate(same, 1):
                i["name"] = "%s (%d)" % (i["name"], n)
    gi = {k: n for n, (k, _l, _w) in enumerate(QGROUPS)}
    mach.sort(key=lambda x: (gi.get(x["g"], 9), 0 if (x["g"] == "printers" and _ONLY_PRN_RE.search(x["name"] or "")) else 1,
                             (x["name"] or "").lower()))
    return mach + places
# ==================================================================================================== S1222 end


