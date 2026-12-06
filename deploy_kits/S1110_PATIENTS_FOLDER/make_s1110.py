#!/usr/bin/env python3
"""make_s1110.py -- kit S1110_PATIENTS_FOLDER (the parent, S622). Makes the three changed files from the LIVE bytes:
    usage: make_s1110.py <live portal.py> <live tile_grants.json> <live parchi_desk.py> <out dir>
portal.py       one block put in just before 'if __name__ == "__main__":' (nothing above it changes)
parchi_desk.py  one block appended at the end (nothing above it changes)
tile_grants.json  manoj's mask gains six names, his extra 'Slip desk', version 50 -> 51, one sentence on _note; written as the
                file is written (indent 1, UTF-8, a closing newline) -- every other byte as it was.
Refuses a FROM that already carries S1110, or a grants file that is not version 50."""
import json
import os
import sys

PORTAL_BLOCK = r'''# ================================================================ S1110 (S622, 06-Dec-2026; the S620 plan K1 -- his rulings 08:33 IST: "I
# don't like Hindi names in my portal" . the slip desk and the check ONE tile; his OK 08:43 on mock-up v1.1). HIS PATIENTS FOLDER, 11 TILES
# TO 6: X-rays . Procedures . Patient records . Slip desk . Online booking . Vitals & Plan. One NEW tile 'Slip desk' (/finance/slips/deskplace
# -- desk_place.py on the finance server: the parchi desk and his X-ray photos & lab reports page as two tabs), with no role: granted by
# name to manoj in tile_grants.json v51 (and in the fallback dict, so a lost grants file still shows it to him); placed after 'Patient
# records'. Procedures & prices, X-ray photos, Check karein, Parchi desk, Report baaki and Kal ke procedures leave HIS home by his mask in
# tile_grants.json v51 (A17: masked, never deleted; every page stays live; staff tiles untouched). ENGLISH ON HIS HOME: the names shown to
# the login manoj go through S1110_LABEL_EN, the tiles' Hindi lines through S1110_DESC_EN, the Patients folder's line through
# S1110_GROUP_DESC_EN -- display only: a tile's internal name, every grant, mask and staff home unchanged. A fault here: the home as before.
S1110_USERS = ("manoj",)
S1110_AFTER = "Patient records"
S1110_TILE = {"icon": "\U0001F4CB", "name": "Slip desk",
              "desc": "Slips (OPD · X-ray/Proc · Blood) · Check (X-ray photos & lab reports)",
              "live": True, "url": "/finance/slips/deskplace", "roles": []}
S1110_LABEL_EN = {"Parchi desk": "Slip desk", "Check karein": "Check", "Report baaki": "Reports pending",
                  "Kal ke procedures": "Yesterday's procedures", "Kal ka hisaab": "Yesterday's cash", "Mahine ka kaam": "Month's jobs",
                  "Stock milaan": "Stock match", "Vaapsi Desk": "Returns desk", "Bhati aaj": "Bhati today",
                  "Call ke baad": "After the call", "Meri attendance": "My attendance", "Amir ka kaam": "Amir's jobs",
                  "Aaj ki reports": "Today's reports"}
S1110_DESC_EN = {"Online booking": "Online paid · time · phone",
                 "Call ke baad": "Appointment list · who came, who did not",
                 "Kal ka hisaab": "Yesterday's cash — how much, handed to whom",
                 "Mahine ka kaam": "Month-end jobs — tick them off",
                 "Amir ka kaam": "Today's jobs — steps 1 to 7",
                 "Aaj ki reports": "Marg reports — come / pending",
                 "Medical sale check": "Sanjeevni days · the check and the cash",
                 "Physiotherapy": "Physiotherapy accounts — the day's cash / UPI",
                 "Purchase orders": "Short items → order → came? → bill scan",
                 "Vaapsi Desk": "Return slip — sale return",
                 "Stock Check": "Stock count — every step, in order"}
S1110_GROUP_DESC_EN = {"Patients": "X-rays · procedures · records · slip desk · check"}


S1110_MASK = ("Procedures & prices", "X-ray photos", "Check karein", "Parchi desk", "Report baaki", "Kal ke procedures")


def _s1110_add_tile():
    if any(t.get("name") == S1110_TILE["name"] for t in TILES):
        return
    at = [i for i, t in enumerate(TILES) if t.get("name") == S1110_AFTER]
    t = dict(S1110_TILE, roles=list(S1110_TILE["roles"]), group="Patients")
    _TILE_GROUP[t["name"]] = "Patients"
    TILES.insert((at[0] + 1) if at else len(TILES), t)
    USER_TILE_EXTRA.setdefault("manoj", set()).add(t["name"])
    USER_TILE_MASK.setdefault("manoj", set()).update(S1110_MASK)     # a lost grants file: the six folded away there too


try:
    _s1110_add_tile()
except Exception as _ex_s1110:                           # noqa: BLE001 -- the home as before, and said
    import sys as _s1110_sys                             # noqa: PLC0415
    _s1110_sys.stderr.write("portal S1110: the Slip desk tile was not added: %s\n" % _ex_s1110)

_s1110_home_blocks_was = _home_blocks


def _s1110_user():
    try:
        return str((_sso_user(request) or {}).get("user") or "")
    except Exception:                                    # noqa: BLE001
        return ""


def _home_blocks(sections, folders):
    """S1110: the S586 blocks as before; for the login manoj, every name shown in English (display only)."""
    out = _s1110_home_blocks_was(sections, folders)
    try:
        if _s1110_user() not in S1110_USERS:
            return out
        new = []
        for label, items, folded, slug, icon, desc in out:
            its = [dict(t, name=S1110_LABEL_EN.get(t.get("name"), t.get("name")),
                        desc=S1110_DESC_EN.get(t.get("name"), t.get("desc"))) for t in items]
            new.append((label, its, folded, slug, icon, S1110_GROUP_DESC_EN.get(label, desc)))
        return new
    except Exception:                                    # noqa: BLE001 -- the home as before
        return out


'''

DESK_BLOCK = r'''

# ================================================================ S1110 (S622, 06-Dec-2026; the S620 plan K1, his OK 08:43 IST on mock-up v1.1):
# HIS SLIP DESK -- /finance/slips/deskplace (desk_place.py beside this file): this desk and his X-ray photos & lab reports page as two tabs
# under one header, his login only. Mounted here, after the desk's own init, as the evening check, the refund box and the no-slip box are;
# a failure is printed ('desk_place NOT mounted') and the desk stands as it was. Nothing above is changed.
_s1110_init_was = init


def init(app, db_getter, require_fn, audit_fn=None, unit="slips"):
    """Mount only; touches no database (F-303). S1110: the desk's own init, then his Slip desk page."""
    out = _s1110_init_was(app, db_getter, require_fn, audit_fn, unit)
    try:
        import sys as _s1110_sys                         # noqa: PLC0415
        import desk_place                                # noqa: PLC0415
        desk_place.init(app, _s1110_sys.modules[__name__])
        print("desk_place mounted S1110", file=_s1110_sys.stderr)
    except Exception as _ex_s1110:                       # noqa: BLE001 -- the desk as it was, and said
        import sys as _sys                               # noqa: PLC0415
        print("desk_place NOT mounted: %s" % _ex_s1110, file=_sys.stderr)
    return out
'''

MASK_ADD = ["Procedures & prices", "X-ray photos", "Check karein", "Parchi desk", "Report baaki", "Kal ke procedures"]
NOTE_ADD = (" S1110 v51 (S622, 06-Dec-2026, the parent; the S620 plan K1, his OK 08:43 IST on mock-up v1.1): his Patients folder, 11 tiles "
            "to 6 -- the NEW tile 'Slip desk' (/finance/slips/deskplace: the parchi desk and his X-ray photos & lab reports page as two tabs) "
            "granted to manoj by name; 'Procedures & prices', 'X-ray photos', 'Check karein', 'Parchi desk', 'Report baaki' and 'Kal ke "
            "procedures' masked for manoj ONLY -- every page stays live and every staff grant is untouched. Display only; the pages' own "
            "gates are unchanged. Nothing else in this file moves.")
MAIN = 'if __name__ == "__main__":'


def make_portal(src):
    if "S1110_LABEL_EN" in src:
        sys.exit("REFUSED: portal.py already carries S1110")
    if src.count("\n" + MAIN) != 1:
        sys.exit("REFUSED: portal.py's main guard is not where it was")
    i = src.index("\n" + MAIN) + 1
    return src[:i] + PORTAL_BLOCK + src[i:]


def make_desk(src):
    if "_s1110_init_was" in src:
        sys.exit("REFUSED: parchi_desk.py already carries S1110")
    if "\ndef init(app, db_getter, require_fn, audit_fn=None, unit=\"slips\"):" not in src or "__main__" in src:
        sys.exit("REFUSED: parchi_desk.py's init is not as it was")
    return src.rstrip("\n") + "\n" + DESK_BLOCK


def make_grants(raw):
    d = json.loads(raw)
    if json.dumps(d, indent=1, ensure_ascii=False) + "\n" != raw:
        sys.exit("REFUSED: tile_grants.json is not in its usual shape (indent 1, UTF-8)")
    if d.get("version") != 50:
        sys.exit("REFUSED: tile_grants.json is version %s, not 50" % d.get("version"))
    m = d["users"]["manoj"]
    if "Slip desk" in (m.get("extra") or []):
        sys.exit("REFUSED: tile_grants.json already grants Slip desk")
    m["mask"] = list(m.get("mask") or []) + [x for x in MASK_ADD if x not in (m.get("mask") or [])]
    m["extra"] = list(m.get("extra") or []) + ["Slip desk"]
    d["version"] = 51
    d["_note"] = d["_note"] + NOTE_ADD
    return json.dumps(d, indent=1, ensure_ascii=False) + "\n"


def main():
    pp, gp, dp, out = sys.argv[1:5]
    os.makedirs(out, exist_ok=True)
    rd = lambda p: open(p, encoding="utf-8", newline="").read()               # noqa: E731
    for name, text in (("portal.py", make_portal(rd(pp))), ("tile_grants.json", make_grants(rd(gp))),
                       ("parchi_desk.py", make_desk(rd(dp)))):
        with open(os.path.join(out, name), "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
    print("made portal.py . tile_grants.json . parchi_desk.py in", out)


if __name__ == "__main__":
    main()
