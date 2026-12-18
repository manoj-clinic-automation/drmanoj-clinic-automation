"""step_s1463.py <finance.db> -- the first card day of the new fuel questions = today (kept if already laid). Without this row the card is as it was."""
import datetime as dt
import sqlite3
import sys

con = sqlite3.connect(sys.argv[1], timeout=30)
day = dt.date.today().isoformat()
r = con.execute("SELECT value FROM setting WHERE key='morning.fuel_today'").fetchone()
if r is None:
    con.execute("INSERT INTO setting (key, value, note) VALUES ('morning.fuel_today', ?, 'S1463: scooty / bike ask about today, the genset shows its reading, from this day')", (day,))
    con.commit()
print("STEP S1463: the new lines from %s" % con.execute("SELECT value FROM setting WHERE key='morning.fuel_today'").fetchone()[0])
con.close()
