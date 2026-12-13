#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""licence_wa.py -- S1279_LICENCE_REMINDERS (Scan App S689, 13-Dec-2026): the hourly vendor WhatsApp for licences.
The rules are licences.py's own (S1279 block: wa_due, wa_text, s1279_run); this file only loads it (with renewals_one.py) by path,
the S1079 way, and runs it -- no Flask request, nothing else.
    python3 -B /root/assetapp/licence_wa.py --run   /root/assetapp/assets.db      the hourly run (cron # S1279_LICENCE_WA, 09:28-20:28 IST)
    python3 -B /root/assetapp/licence_wa.py --check /root/assetapp/assets.db      reads only: who gets what, and when; no sending
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name):
    spec = importlib.util.spec_from_file_location("s1279_%s" % name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    was = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(m)
    finally:
        sys.dont_write_bytecode = was
    return m


def rules():
    ro, lic = _load("renewals_one"), _load("licences")
    if "Sanjeevni" not in ro.GROUPS:
        ro.GROUPS = tuple(ro.GROUPS) + ("Sanjeevni",)
    lic.RN = ro
    return lic


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) != 2 or a[0] not in ("--run", "--check"):
        print("usage: licence_wa.py --run|--check <assets.db>", file=sys.stderr)
        sys.exit(2)
    lic = rules()
    if a[0] == "--check":
        for ln in lic.wa_check(a[1]):
            print(ln)
        sys.exit(0)
    sys.exit(lic.s1279_run(a[1]))
