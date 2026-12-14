#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""cron_s1308.py -- S1308_LAB_READER_FAST: the crontab's # S1190_LAB_READER line, every 15 minutes with a 10-minute settle
-> every 2 minutes with --now (the copy's size and sha256 are still checked against the door's index) at low priority.
Reads the crontab on stdin, writes it on stdout. apply | undo. Exit 3 = already as asked; 1 = the line is not the one
expected (nothing written)."""
import sys

FROM = ("*/15 * * * * [ -e /root/labdata/_off/READER_OFF ] || TZ=Asia/Kolkata /root/labdata/rvenv/bin/python3 -B "
        "/root/labdata/lab_reader.py run >> /root/labdata/reader.log 2>&1 # S1190_LAB_READER")
TO = ("*/2 * * * * [ -e /root/labdata/_off/READER_OFF ] || TZ=Asia/Kolkata nice -n 10 /root/labdata/rvenv/bin/python3 -B "
      "/root/labdata/lab_reader.py run --now >> /root/labdata/reader.log 2>&1 # S1190_LAB_READER S1308")


def main(act):
    tab = sys.stdin.read()
    lines = tab.split("\n")
    a, b = (FROM, TO) if act == "apply" else (TO, FROM)
    tagged = [x for x in lines if "# S1190_LAB_READER" in x]
    if tagged == [b]:
        sys.stdout.write(tab)
        return 3
    if tagged != [a]:
        sys.stderr.write("the reader's line is not the one expected: %r\n" % (tagged,))
        return 1
    sys.stdout.write("\n".join(b if x == a else x for x in lines))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in ("apply", "undo") else "apply"))
