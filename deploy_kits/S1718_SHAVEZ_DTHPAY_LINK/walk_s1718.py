#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""walk_s1718.py -- S1718_SHAVEZ_DTHPAY_LINK (NK Pathology, session 814). usage: walk_s1718.py <folder with the file to judge> <folder of the live files>
Shavez's home drawn from each folder (shavez_home.page('shavez')): the new page carries ONE 'DTH payments' link to /finance/lab/dthpay inside the NK
Pathology box, and with that one link taken out it is the live page byte for byte; his preview (?as=) the same. Prints WALK n/n and CONTROL red|green."""
import importlib
import os
import shutil
import sys
import tempfile

LINK = '<a class=u id=nkd href="/finance/lab/dthpay">DTH payments</a>'


def draw(folder, live):
    tmp = tempfile.mkdtemp(prefix="w1718_")
    shutil.copytree(live, os.path.join(tmp, "f"), ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    if folder:
        shutil.copy(os.path.join(folder, "shavez_home.py"), os.path.join(tmp, "f", "shavez_home.py"))
    for m in [m for m in list(sys.modules) if m in ("shavez_home", "home_foot")]:
        del sys.modules[m]
    sys.path.insert(0, os.path.join(tmp, "f"))
    try:
        S = importlib.import_module("shavez_home")
        out = [S.page("shavez", False), S.page("shavez", True)]
        out = [x if isinstance(x, str) else x.get_data(as_text=True) for x in out]
    finally:
        sys.path.pop(0)
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def run(folder, live):
    res = []
    ok = lambda n, c: res.append((n, bool(c)))                            # noqa: E731
    try:
        old, new = draw(None, live), draw(folder, live)
    except Exception as ex:                                                # noqa: BLE001 -- a crash is a red line
        return [("the page draws -- it crashed: %r" % ex, False)]
    for i, how in enumerate(("his own page", "the owner's preview")):
        n = new[i]
        ok("%s: one 'DTH payments' link to /finance/lab/dthpay" % how, n.count("/finance/lab/dthpay") == 1 and n.count(LINK) == 1)
        box = n[n.find("<div class=nk>"):n.find("</div>", n.find("<div class=nk>"))]
        ok("%s: the link stands in the NK Pathology box, after 'Kal ka report'" % how, LINK in box and box.find("Kal ka report") < box.find(LINK))
        ok("%s: without that link, the page is the live one byte for byte" % how, n.replace(LINK, "", 1) == old[i])
    return res


def main():
    folder, live = sys.argv[1], sys.argv[2]
    res = run(folder, live)
    bad = [n for n, o in res if not o]
    print("WALK %d/%d" % (len(res) - len(bad), len(res)))
    for n in bad:
        print("  RED: " + n)
    ctl = run(live, live)
    print("CONTROL %s" % ("red" if any(not o for _n, o in ctl) else "GREEN -- the walk proves nothing"))
    sys.exit(0 if not bad else 1)


if __name__ == "__main__":
    main()
