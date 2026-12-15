#!/usr/bin/env python3
"""data_s1367.py <assets.db> do|undo|show -- one settings row of the Scan App: portal_bar.who gains the shared manager login. Shavez's portal
role lands on that row in the Scan App (asset_register._sso_user), so the 'Portal home' bar (S1324/S1347) never showed for him."""
import re, sqlite3, sys
con = sqlite3.connect(sys.argv[1], timeout=30); con.row_factory = sqlite3.Row
KEY = "portal_bar.who"; DEF = "bhawna, shivani, alisha, shavez, sukhveer, ranjit, sandeep, surendra, vikky"
m = con.execute("SELECT username FROM users WHERE role='manager' AND active=1 ORDER BY id LIMIT 1").fetchone()
if not m: sys.exit("DATA S1367 RED: no manager login in the Scan App")
who = str(m["username"]).strip().lower(); r = con.execute("SELECT value FROM settings WHERE key=?", (KEY,)).fetchone()
names = [x for x in re.split(r"[\s,]+", (r["value"] if r else DEF).lower()) if x]; was = list(names)
if sys.argv[2] == "do" and "shavez" in names and who not in names: names.append(who)
if sys.argv[2] == "undo" and who != "shavez": names = [x for x in names if x != who]
if names != was:
    if r: con.execute("UPDATE settings SET value=? WHERE key=?", (", ".join(names), KEY))
    else: con.execute("INSERT INTO settings (key, value) VALUES (?,?)", (KEY, ", ".join(names)))
    con.commit()
v = con.execute("SELECT value FROM settings WHERE key=?", (KEY,)).fetchone(); con.close()
print("DATA S1367 ok: Portal home bar on the Scan App for %d logins, the manager login %s (%d changed)" % (len(names), "in" if who in names else "out", int(names != was)))
