#!/usr/bin/env python3
"""make_s1280.py -- S1280_INCOME_TAX_PAGE (the parent, S693, 13-Dec-2026): remakes the TO files from the live FROM bytes.
  finance_app.py 15f6b32b : one guarded mount block before __main__ -- income_tax.init(app, db, require, audit, unit="packs").
  portal.py a423c409 (S1273's TO) : one block before __main__ -- his 'Income tax' tile (roles none; granted by name to manoj, also in the
      fallback dict), last in his 'Accounts & month-end' folder, opening /finance/packs/tax; that folder's English line names it.
  tile_grants.json v56 cd58f026 : manoj's 'extra' + "Income tax", version 57, one sentence on _note -- its usual shape (indent 1, UTF-8,
      a closing newline); every other byte as it was.
  income_tax.py : NEW -- the kit's own copy (beside this script) is the TO.
Usage: make_s1280.py <live finance_app.py> <live portal.py> <live tile_grants.json> <out dir>   -> out/finance/*, out/portal/*"""
import hashlib
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIN = {"finance_app.py": "15f6b32b", "portal.py": "a423c409", "tile_grants.json": "cd58f026"}
NAME = "Income tax"
FA_MAIN = '\n\nif __name__ == "__main__":\n    if "--selftest" in sys.argv:\n'
FA_BLK = '''

# --- S1280_INCOME_TAX begin -- the owner's income tax page: advance tax for the three persons he files for, the accountants' months,
# the CA's figures, his payments, the tax files (owner, 13-Dec-2026; mock-up FINAL 20:31 IST) ---
# PARENT. Paths /finance/packs/tax/... -- unit 'packs' by _unit_for_path (the doctor checker); inside, ONLY the login manoj (every other
# login 403). Its own tax_* tables, made on the first request (F-303), settings 'tax.*', the files under /root/wa/casepack/tax_files (the
# tree the nightly encrypted state backup carries). WhatsApp to the accountants and the CA goes ONLY through Sanjeevni's S1261 door
# (reception_phone_queue.queue, kind 'tax', caller 'income_tax'; planned_S693_tax) -- never supplier_msg directly. GUARDED (S209): a fault
# inside the module is printed and every other page keeps serving.
try:
    import income_tax                                          # noqa: E402
    income_tax.init(app, db, require, audit, unit="packs")
except Exception as _ex_it:                                    # noqa: BLE001
    _MOUNT_FAILED.append(('income_tax', repr(_ex_it)[:200]))
    print("income_tax NOT mounted: %s" % _ex_it, file=sys.stderr)
# --- S1280_INCOME_TAX end ---'''
PO_MAIN = '\n\nif __name__ == "__main__":\n'
PO_BLK = '''

# ================================================================ S1280 (the parent, S693, 13-Dec-2026; his income tax page, mock-up FINAL
# 20:31 IST): HIS 'INCOME TAX' TILE -- last in his Accounts & month-end folder, opening /finance/packs/tax (advance tax for the three
# persons, the CA's figures, mark paid, the accountants' months, the tax files; the page's own gate: manoj alone). No role carries it:
# granted by name to manoj in tile_grants.json v57 (and in the fallback dict, so a lost grants file still shows it to him); every other
# login never sees it. His folder's line names it. A fault here: the home as before, and said.
S1280_TILE = {"icon": "\\U0001F9FE", "name": "Income tax", "desc": "Advance tax \\u00b7 the CA\\u2019s figures \\u00b7 mark paid \\u00b7 tax files",
              "live": True, "url": "/finance/packs/tax", "roles": []}
S1280_GROUP = "Accounts & month-end"


def _s1280_add_tile():
    if any(t.get("name") == S1280_TILE["name"] for t in TILES):
        return
    t = dict(S1280_TILE, roles=[], group=S1280_GROUP)
    _TILE_GROUP[t["name"]] = S1280_GROUP
    TILES.append(t)
    USER_TILE_EXTRA.setdefault("manoj", set()).add(t["name"])


try:
    _s1280_add_tile()
    S1110_GROUP_DESC_EN[S1280_GROUP] = "Packs \\u00b7 month checklist \\u00b7 renewals \\u00b7 income tax"
except Exception as _ex_s1280:                           # noqa: BLE001 -- the home as before, and said
    import sys as _s1280_sys                             # noqa: PLC0415
    _s1280_sys.stderr.write("portal S1280: the Income tax tile was not added: %s\\n" % _ex_s1280)
'''
NOTE = (" S1280 v57 (the parent S693, 13-Dec-2026): the NEW tile 'Income tax' (/finance/packs/tax, his income tax page) granted to manoj"
        " by name, in Accounts & month-end. No other login is changed.")


def rd(path, name):
    b = open(path, "rb").read()
    h = hashlib.md5(b).hexdigest()[:8]
    if h != PIN[name]:
        sys.exit("REFUSED: %s is %s, not FROM %s" % (name, h, PIN[name]))
    return b.decode("utf-8")


def m8(path):
    return hashlib.md5(open(path, "rb").read()).hexdigest()[:8]


def main():
    if len(sys.argv) != 5:
        sys.exit("usage: make_s1280.py <live finance_app.py> <live portal.py> <live tile_grants.json> <out dir>")
    fa = rd(sys.argv[1], "finance_app.py")
    if "S1280_INCOME_TAX" in fa or "import income_tax" in fa:
        sys.exit("REFUSED: finance_app.py already carries S1280")
    if fa.count(FA_MAIN) != 1:
        sys.exit("REFUSED: finance_app.py's __main__ anchor is found %d times" % fa.count(FA_MAIN))
    for need in ("_MOUNT_FAILED.append(", "def require(*roles, unit=UNIT):", "def audit(con, table, row_id, action,", "def db():"):
        if need not in fa:
            sys.exit("REFUSED: finance_app.py has no %r" % need)
    fa = fa.replace(FA_MAIN, FA_BLK + FA_MAIN, 1)
    po = rd(sys.argv[2], "portal.py")
    if "S1280_TILE" in po:
        sys.exit("REFUSED: portal.py already carries S1280")
    if po.count(PO_MAIN) != 1:
        sys.exit("REFUSED: portal.py's __main__ anchor is found %d times" % po.count(PO_MAIN))
    for need in ("S1110_GROUP_DESC_EN = {", "USER_TILE_EXTRA", "_TILE_GROUP", '"Accounts & month-end": ("'):
        if need not in po:
            sys.exit("REFUSED: portal.py has no %r" % need)
    if "S1110_GROUP_DESC_EN[S1280_GROUP]" in po or '"Accounts & month-end": "' in po.split("S1110_GROUP_DESC_EN = ", 1)[-1][:400]:
        sys.exit("REFUSED: the folder's English line is already set elsewhere")
    po = po.replace(PO_MAIN, PO_BLK + PO_MAIN, 1)
    raw = rd(sys.argv[3], "tile_grants.json")
    d = json.loads(raw)
    if json.dumps(d, indent=1, ensure_ascii=False) + "\n" != raw:
        sys.exit("REFUSED: tile_grants.json is not in its usual shape (indent 1, UTF-8)")
    if d.get("version") != 56:
        sys.exit("REFUSED: tile_grants.json is version %r, not 56" % d.get("version"))
    m = d["users"]["manoj"]
    if NAME in (m.get("extra") or []) or NAME in (m.get("mask") or []) or (m.get("only") and NAME not in m["only"]):
        sys.exit("REFUSED: manoj already names %s (or an 'only' list would hide it)" % NAME)
    m.setdefault("extra", []).append(NAME)
    d["version"] = 57
    d["_note"] = str(d.get("_note") or "") + NOTE
    src = os.path.join(HERE, "income_tax.py")
    if not os.path.isfile(src) or "S1280_INCOME_TAX_PAGE" not in open(src, encoding="utf-8").read():
        sys.exit("REFUSED: the kit's income_tax.py is not beside this script")
    out = sys.argv[4]
    os.makedirs(os.path.join(out, "finance"), exist_ok=True)
    os.makedirs(os.path.join(out, "portal"), exist_ok=True)
    open(os.path.join(out, "finance", "finance_app.py"), "w", encoding="utf-8", newline="\n").write(fa)
    shutil.copyfile(src, os.path.join(out, "finance", "income_tax.py"))
    open(os.path.join(out, "portal", "portal.py"), "w", encoding="utf-8", newline="\n").write(po)
    open(os.path.join(out, "portal", "tile_grants.json"), "w", encoding="utf-8", newline="\n").write(json.dumps(d, indent=1, ensure_ascii=False) + "\n")
    print("made finance_app.py %s income_tax.py %s portal.py %s tile_grants.json %s" % (
        m8(os.path.join(out, "finance", "finance_app.py")), m8(os.path.join(out, "finance", "income_tax.py")),
        m8(os.path.join(out, "portal", "portal.py")), m8(os.path.join(out, "portal", "tile_grants.json"))))


if __name__ == "__main__":
    main()
