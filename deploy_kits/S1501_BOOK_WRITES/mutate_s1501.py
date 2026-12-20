#!/usr/bin/env python3
"""mutate_s1501.py <new code dir> <old code dir> <copy of finance.db> <copy of spine.db> -- each mutant of the kit's files must turn the walk red."""
import os, shutil, subprocess, sys, tempfile
NEW, OLD, DB, SP = [os.path.abspath(x) for x in sys.argv[1:5]]
WALK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "walk_s1501.py")
M = [("m1 writes over a value already there (both guards)", "order_book.py", ' WHERE id=?"\n                                " AND COALESCE(billed_bill_no,\'\')=\'\'"', ' WHERE id=?"'),
     ("m2 a missing line written too", "order_book.py", "todo = [r for r in rows if not int(r[13] or 0) and ", "todo = [r for r in rows if "),
     ("m3 the packs the book counted, not the bill's", "order_book.py", 'if hit and hit.get("how") == "a" and hit.get("qty") is not None:', "if False:"),
     ("m4 complete orders not closed", "order_book.py", '        PO._close_complete_orders(con, "marg")\n    except Exception as e:                                        # noqa: BLE001\n        log("s1501 close", e)',
      '        pass\n    except Exception as e:                                        # noqa: BLE001\n        log("s1501 close", e)'),
     ("m5 the switch always on", "order_book.py", 'return setting(con, "book.writers_off", "0").strip() == "1" and bool(setting(con, "book.write_from", "").strip())', "return True"),
     ("m6 write_from not read", "order_book.py", "AND b.day >= ?\"", "AND (b.day >= ? OR 1)\""),
     ("m7 the old pass also runs when on", "porders.py", "    if not on:\n        return _detect_supplies_before_s1501(con)", "    _detect_supplies_before_s1501(con)"),
     ("m8 the book not built first", "order_book.py", "        _s1501_fresh(con)\n", "        pass\n"),
     ("m9 the undo does nothing", "order_book.py", '            con.execute("UPDATE purchase_order_line SET %s WHERE id=?" % ", ".join("%s=?" % k for k in S1501_COLS), tuple(b.get(k) for k in S1501_COLS) + (lid,))\n            done += 1',
      '            done += 1'),
     ("m10 no record of the writes", "order_book.py", '                    con.execute("INSERT INTO order_book_write', '                    0 and con.execute("INSERT INTO order_book_write')]
M1B = ("and not (not str(r[8] or \"\") and str(r[15] or \"\").strip())]", "]")       # m1's second guard, in the line list
live = 0
for name, f, old, new in M:
    t = tempfile.mkdtemp(prefix="s1501m_"); d = os.path.join(t, "code"); shutil.copytree(NEW, d, symlinks=True)
    p = os.path.join(d, f); s = open(p, encoding="utf-8").read()
    if s.count(old) != 1:
        print("MUTANT-ANCHOR-MISSING", name, s.count(old)); live += 1; shutil.rmtree(t); continue
    s = s.replace(old, new)
    if name.startswith("m1 "):
        if s.count(M1B[0]) != 1:
            print("MUTANT-ANCHOR-MISSING m1b"); live += 1; shutil.rmtree(t); continue
        s = s.replace(M1B[0], M1B[1])
    open(p, "w", encoding="utf-8").write(s)
    db = os.path.join(t, "w.db"); shutil.copy(DB, db)
    r = subprocess.run([sys.executable, "-B", WALK, d, OLD, db, SP], capture_output=True, text=True, timeout=900).stdout
    reds = [l.split()[1] for l in r.splitlines() if l.startswith("RED")]
    print("%-46s %s" % (name, ("red: " + " ".join(sorted(set(reds)))) if reds else "LIVE (walk green)")); live += 0 if reds else 1
    shutil.rmtree(t, ignore_errors=True)
print("MUTANTS %d/%d red" % (len(M) - live, len(M)))
