"""telecaller.py -- S1420_TELECALLERS_OUT (the parent, S726, 16-Dec-2026; the owner 17:35: the numbers starting with 120 are not patients, the staff do not
pick them up, and they clutter the screens as missed calls).

hit(phone, cfg=None): does this ten-digit number begin with a telecaller's series? 120 = the Noida landlines (call centres); 140 and 160 = the series kept
for promotion and service calls. The setting PORTAL_TELECALLER_PREFIXES (a comma list; "off" = none) changes the list. The CALLER of this file decides the
exception: a number that is in the patient list is always shown. A landline of another town, and every mobile, is never touched.
Nothing is deleted: the calls stay in the record and on the owner's page, as a number marked spam does. Standard library only; no number is written here."""
import re

KIT = "S1420_TELECALLERS_OUT"
DEFAULT = "120,140,160"
WORDS = "telecaller, not a patient"


def prefixes(cfg=None):
    v = ""
    try:
        v = str((cfg("PORTAL_TELECALLER_PREFIXES", DEFAULT) if cfg else DEFAULT) or DEFAULT)
    except Exception:                                    # noqa: BLE001 -- the settings cannot be read: the list as written
        v = DEFAULT
    return tuple(p for p in (re.sub(r"\D", "", x) for x in v.split(",")) if len(p) >= 3)


def hit(phone, cfg=None):
    d = re.sub(r"\D", "", str(phone or ""))
    return len(d) == 10 and d.startswith(prefixes(cfg) or ("x",))
