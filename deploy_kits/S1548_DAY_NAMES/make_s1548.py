#!/usr/bin/env python3
"""make_s1548.py OLD NEW -- portal_console.py (ffacf618) with S1548's two pieces put in, built on the server from the live file: its own test holds made-up numbers the
repository does not. The installer proves the result by its pin."""
import sys
PIECES = [
    (435, '\n\nDAY_NAMES_DB = os.environ.get("PC_FINANCE_DB", "/root/finance/finance.db")\nDAY_NAMES_BACK = 7                                     # days: the sheet\'s own patient list is refreshed each morning at eight\n\n\ndef top_up_patients(conn, fin_db=None, today=None):\n    """S1548: the patients of the last days whose NUMBER the sheet\'s list does not hold yet, from the server\'s own patient list (finance.db patient_ref, read-only),\n    where new_names.py puts each consultation report\'s new patients. A number the list holds keeps its own rows. Never halts the build."""\n    fin_db = fin_db or DAY_NAMES_DB\n    if not os.path.exists(fin_db):\n        return {"found": False, "added": 0}\n    today = today or datetime.now(IST).strftime("%Y-%m-%d")\n    since = (datetime.strptime(today, "%Y-%m-%d") - timedelta(days=DAY_NAMES_BACK)).strftime("%Y-%m-%d")\n    try:\n        f = sqlite3.connect("file:%s?mode=ro" % fin_db, uri=True, timeout=10)\n        try:\n            rows = f.execute("SELECT mobile, name, COALESCE(last_seen,\'\'), COALESCE(patient_uid,\'\'), clinic_id FROM patient_ref WHERE COALESCE(last_seen,\'\')>=? "\n                             "AND COALESCE(mobile,\'\')<>\'\' AND TRIM(COALESCE(name,\'\'))<>\'\' AND merged_into IS NULL ORDER BY id", (since,)).fetchall()\n        finally:\n            f.close()\n    except sqlite3.Error as ex:\n        return {"found": False, "added": 0, "note": type(ex).__name__}\n    have = {r[0] for r in conn.execute("SELECT phone10 FROM patients WHERE COALESCE(phone10,\'\')<>\'\'")}\n    n = 0\n    for mob, name, seen, uid, cid in rows:\n        ph = norm_phone10(mob)\n        if ph and ph not in have:\n            conn.execute("INSERT INTO patients VALUES (?,?,?,?,?,?,?,?)", (ph, name, "", "", "", seen, uid, cid))\n            n += 1\n    return {"found": True, "added": n}\n'),
    (1682, '    # --- S1548: the new patients of the last days the sheet does not hold yet ---\n    dn_meta = top_up_patients(conn)\n    conn.execute("INSERT OR REPLACE INTO meta VALUES (\'day_names\', ?)", (json.dumps(dn_meta),))\n    print("-- S1548 day names: found=%s added=%s%s --" % (dn_meta["found"], dn_meta["added"], (" (%s)" % dn_meta["note"]) if dn_meta.get("note") else ""))\n'),
]
old = open(sys.argv[1], encoding="utf-8").read().splitlines(True)
out, at = [], 0
for i, text in PIECES:
    out += old[at:i] + [text]
    at = i
open(sys.argv[2], "w", encoding="utf-8").write("".join(out + old[at:]))
