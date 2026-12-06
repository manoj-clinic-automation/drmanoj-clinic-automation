#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""make_s1130.py -- S1130_RENEWAL_DONE: exact, counted edits on renewals_one.py's FROM bytes -> the TO file.

    python3 -B make_s1130.py <from dir (the live assetapp)> <to dir>

FROM pin: renewals_one.py a0b155f1 (S890, read WHOLE at S631). V4a of S624_VEHICLES_RENEWALS_PLAN. Seven edits:
E1 the two new tables in DDL; E2 TABLES names them; E3 each row of the list drawn by _s1130_row (Done ✓ + its folded form, the
paper link) in place of the 'Mark renewed' fold; E4 the 'Paper to come' line + the pick list above the table; E5 the morning mail's
words 'tap Done ✓'; E6 init() mounts the four new doors; E7 the block (block_s1130.py, beside this file) inserted ONCE before the CLI.
"""
import hashlib
import os
import sys

FROM, TO = sys.argv[1], sys.argv[2]
PINS = {"renewals_one.py": "a0b155f1"}
HERE = os.path.dirname(os.path.abspath(__file__))


def load(n):
    raw = open(os.path.join(FROM, n), "rb").read()
    if hashlib.md5(raw).hexdigest()[:8] != PINS[n]:
        sys.exit("STOP: %s is %s, not its FROM pin %s" % (n, hashlib.md5(raw).hexdigest()[:8], PINS[n]))
    return raw.decode("utf-8")


def edit(s, old, new, name):
    c = s.count(old)
    if c != 1:
        sys.exit("STOP: %s: %r found %d times" % (name, old[:70], c))
    return s.replace(old, new)


ro = load("renewals_one.py")
block = open(os.path.join(HERE, "block_s1130.py"), encoding="utf-8").read()
if block.count("S1130_RENEWAL_DONE") != 1 or not block.endswith("\n\n\n"):
    sys.exit("STOP: block_s1130.py is not the kit's block")
ro = edit(ro, '    "CREATE INDEX IF NOT EXISTS renewal_item_open ON renewal_item(closed, expires_on)",\n)\n',
          '    "CREATE INDEX IF NOT EXISTS renewal_item_open ON renewal_item(closed, expires_on)",\n'
          '    # S1130: each Done on a row, and a paper kept with a row (a file of its own, or a scanned paper\'s id + created_at)\n'
          '    """CREATE TABLE IF NOT EXISTS renewal_done(\n'
          '         id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, how TEXT NOT NULL, new_item_id INTEGER, new_expiry TEXT, paid REAL,\n'
          '         paper_wanted INTEGER NOT NULL DEFAULT 1, by_whom TEXT NOT NULL DEFAULT \'\', at TEXT NOT NULL)""",\n'
          '    """CREATE TABLE IF NOT EXISTS renewal_paper(\n'
          '         id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL, file TEXT NOT NULL DEFAULT \'\', bill_id INTEGER,\n'
          '         bill_created_at TEXT NOT NULL DEFAULT \'\', added_by TEXT NOT NULL DEFAULT \'\', added_at TEXT NOT NULL,\n'
          '         voided_at TEXT NOT NULL DEFAULT \'\')""",\n'
          '    "CREATE INDEX IF NOT EXISTS renewal_paper_item ON renewal_paper(item_id, voided_at)",\n)\n', "E1")
ro = edit(ro, 'TABLES = ("renewal_item", "renewal_mail", "renewal_nag")\n',
          'TABLES = ("renewal_item", "renewal_mail", "renewal_nag", "renewal_done", "renewal_paper")\n', "E2")
ro = edit(ro, '        for r, d in shown:\n'
          '            h.append(\'<tr class="%s"><td>%s</td><td>%s%s</td><td class=muted>%s</td><td>%s</td><td class=muted>%s</td><td>%s</td></tr>\'\n'
          '                     % (_row_class(d, int(r["remind_days"])), _badge(d, int(r["remind_days"])), esc(r["what"]),\n'
          '                        (\' <span class=muted>· …%s</span>\' % esc(r["last4"])) if r["last4"] else "",\n'
          '                        esc(r["grp"]), esc(dmy(r["expires_on"])), esc(every_word(r["every_months"])),\n'
          '                        _renew_form(r, "%s/one/renewed/%d" % (base, r["id"])) if may_edit(role, r["grp"]) else ""))\n',
          '        for r, d in shown:\n'
          '            h.append(_s1130_row(db, r, d, base, role))                     # S1130: Done ✓ + its folded form; the paper link\n', "E3")
ro = edit(ro, '    if shown:\n        h.append("<table><tr><th>Days left</th>',
          '    h.append(_s1130_come(db, role, base))                                # S1130: the papers to come; the pick list\n'
          '    if shown:\n        h.append("<table><tr><th>Days left</th>', "E4")
ro = edit(ro, "Renewed? Open the Renewals page and tap Mark renewed on the row -- that is what silences this.",
          "Renewed? Open the Renewals page and tap Done ✓ on the row -- that is what silences this.", "E5")
ro = edit(ro, "    app.jinja_env.globals.update(s890_top=_wrap(section_top), s890_staff=_wrap(section_staff))\n",
          "    _s1130_mount(app, lr)\n"
          "    app.jinja_env.globals.update(s890_top=_wrap(section_top), s890_staff=_wrap(section_staff))\n", "E6")
cli = "# ------------------------------------------------------------------------------------------------------------- CLI\n"
ro = edit(ro, "\n\n" + cli, "\n\n" + block + cli, "E7")
os.makedirs(TO, exist_ok=True)
open(os.path.join(TO, "renewals_one.py"), "wb").write(ro.encode("utf-8"))
print("renewals_one.py %s -> %s" % (PINS["renewals_one.py"], hashlib.md5(ro.encode("utf-8")).hexdigest()[:8]))
