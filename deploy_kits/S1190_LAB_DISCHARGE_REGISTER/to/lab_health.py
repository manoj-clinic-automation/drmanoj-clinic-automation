#!/usr/bin/env python3
"""lab_health.py -- kit S1190 (NK Pathology). One line on the lab reader for the health page: reads
/root/labdata/reader_health.json (written by lab_reader.py each pass). Red: no pass for 2 h, or a copy in error,
or a copy refused as shrunk. Prints 'state | words'. Wiring it into /finance/health is the parent's one line
(lab_door.health_row is not wired either); until then it is read by hand or by the install."""
import datetime as dt
import json
import os
import sys

HEALTH = os.environ.get("LAB_HEALTH", "/root/labdata/reader_health.json")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def line(now=None):
    now = now or dt.datetime.now(IST)
    try:
        with open(HEALTH, "r", encoding="utf-8") as fh:
            h = json.load(fh)
    except (OSError, ValueError):
        return "red", "the lab reader has never run"
    at = dt.datetime.strptime(h["at"], "%Y-%m-%d %H:%M:%S").replace(tzinfo=IST)
    age = (now - at).total_seconds() / 3600.0
    words = ["last pass %.1f h ago" % age, "%d bills" % h.get("bills", 0), "last read %s" % (h.get("last_read") or "none")]
    state = "green"
    if age > 2:
        state = "red"
        words.append("the reader has not run for 2 h")
    if h.get("errors_open"):
        state = "red"
        words.append("%d copy(ies) in error: %s" % (h["errors_open"], h.get("last_error") or ""))
    if h.get("shrunk"):
        state = "red"
        words.append("%d copy(ies) refused: fewer bills than before" % h["shrunk"])
    return state, " | ".join(words)


if __name__ == "__main__":
    s, w = line()
    print("%s | %s" % (s, w))
    sys.exit(0)
