#!/usr/bin/env python3
"""data_s1667.py -- S1667_RENEWALS_MAIL_NO_WORDS, the data step, once:
    python3 -B data_s1667.py <assets.db> [--undo] [--dry]
Today's OPEN renewal mails in which none of the renewal words was found (renewal_mail.words empty) are set to 'no_words' -- kept,
never offered on 'Found in your mail'. Their ids go to renewal_mail_s1667 so --undo puts exactly those back to 'open'. A mail a
person already answered is never touched. Prints counts only (no subject, no sender). Idempotent."""
import datetime, sqlite3, sys
DB = sys.argv[1]; UNDO = "--undo" in sys.argv; DRY = "--dry" in sys.argv
WHO = "S1667 (no renewal words)"
c = sqlite3.connect(DB, timeout=20)
c.execute("BEGIN IMMEDIATE")
c.execute("CREATE TABLE IF NOT EXISTS renewal_mail_s1667(id INTEGER PRIMARY KEY, at TEXT NOT NULL)")
if UNDO:
    ids = [r[0] for r in c.execute("SELECT id FROM renewal_mail_s1667")]
    n = 0
    for i in ids:
        n += c.execute("UPDATE renewal_mail SET status='open', decided_at=NULL, decided_by='' WHERE id=? AND status='no_words' AND decided_by=?",
                       (i, WHO)).rowcount
    c.execute("DELETE FROM renewal_mail_s1667")
    print("S1667 data step UNDONE: %d mail(s) back to open" % n)
else:
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %H:%M:%S")
    ids = [r[0] for r in c.execute("SELECT id FROM renewal_mail WHERE status='open' AND TRIM(words)=''")]
    for i in ids:
        c.execute("UPDATE renewal_mail SET status='no_words', decided_at=?, decided_by=? WHERE id=? AND status='open'", (now, WHO, i))
        c.execute("INSERT OR IGNORE INTO renewal_mail_s1667(id, at) VALUES(?, ?)", (i, now))
    left = c.execute("SELECT COUNT(*) FROM renewal_mail WHERE status='open'").fetchone()[0]
    print("S1667 data step: %d open mail(s) with no renewal words set aside; %d still to look at" % (len(ids), left))
if DRY:
    c.rollback(); print("(dry: nothing written)")
else:
    c.commit()
c.close()
