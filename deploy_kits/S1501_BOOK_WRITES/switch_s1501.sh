#!/bin/bash
# switch_s1501.sh on|off|state -- kit S1501's one switch (setting book.writers_off). 'on' only when the nightly check has been clean on the
# last three nights since kit S1500 (no ORDER_AGREE, FALSE_CARRY or MATCH_AGREE red); it sets book.write_from to today (IST): from then
# the order book writes the order lines' state and the old writers stop. 'off': the old writers again on the next page read; the book's
# writes stay (they are what the old writers would have written). FORCE=1 skips the night check (only on Claude's word).
VPY="${VPY:-/root/wa/venv/bin/python3}"; LIVE_DB="${LIVE_DB:-/root/finance/finance.db}"
"$VPY" -B - "$LIVE_DB" "${1:-state}" "${FORCE:-0}" "$(TZ=Asia/Kolkata date +%Y-%m-%d)" <<'PY'
import sqlite3, sys
db, what, force, today = sys.argv[1:5]
c = sqlite3.connect(db, timeout=60)
g = lambda k, d="": (c.execute("SELECT value FROM setting WHERE key=?", (k,)).fetchone() or [d])[0]
def put(k, v, note):
    c.execute("INSERT INTO setting (key, value, note) VALUES (?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (k, v, note))
if what == "on":
    mf = g("book.match_from")
    runs = c.execute("SELECT id, at FROM doctor_run WHERE substr(at,1,10)>? ORDER BY id DESC LIMIT 3", (mf,)).fetchall() if mf else []
    bad = [] if not runs else c.execute("SELECT code, item FROM doctor_finding WHERE run_id IN (%s) AND sev='red' AND code IN ('ORDER_AGREE','FALSE_CARRY','MATCH_AGREE')"
                                        % ",".join(str(r[0]) for r in runs)).fetchall()
    if force != "1" and (len(runs) < 3 or bad):
        print("S1501: NOT switched on -- %s" % ("%d clean night(s) since %s, 3 needed" % (len(runs), mf or "S1500") if len(runs) < 3 else
              "red on the night check: " + ", ".join("%s %s" % b for b in bad[:5])))
        sys.exit(1)
    put("book.write_from", today, "S1501: the order book writes the lines ordered or arrived from this day")
    put("book.writers_off", "1", "S1501: 1 = the order book writes the order lines' state, the old writers stop; 0 = the old writers")
    c.commit()
    print("S1501: ON from %s -- the order book writes; the old writers stop (nights checked: %s)" % (today, ", ".join(r[1][:10] for r in runs) or "forced"))
elif what == "off":
    put("book.writers_off", "0", "S1501: 1 = the order book writes the order lines' state, the old writers stop; 0 = the old writers")
    c.commit()
    print("S1501: OFF -- the old writers write again from the next page read")
n = c.execute("SELECT COUNT(*) FROM sqlite_master WHERE name='order_book_write'").fetchone()[0] and c.execute("SELECT COUNT(*) FROM order_book_write WHERE undone_at IS NULL").fetchone()[0]
print("S1501 state: book.writers_off=%s . book.write_from=%s . lines the book has written: %s" % (g("book.writers_off", "0"), g("book.write_from", "-"), n or 0))
PY
