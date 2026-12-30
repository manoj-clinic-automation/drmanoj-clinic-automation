# REPORT S1739_LAB_ENTRY_BOX_FIRST (NK Pathology, session 827, 30-Dec-2026)

**For the owner**

- On the reception page of NK Pathology the entry box is now at the top, and today's patients come right below it, the latest first. The older reports are below them.
- It is the same for you and for everyone at reception who opens the page. On a PC the entry box is on the left and today's patients on the right, as before.
- It is live since 11:04 on 30-Dec. On a phone the entry box fills the first screen, so today's patients start after one swipe.

**For the chat**

- His words, 10:59: "Today's patient should be below the entry box. At the top, we need the entry box."
- `/root/finance/lab_journey_web.py` b3db00e6 -> 54da6f2d38279116044116c54040be35, read back on the box. Nothing else; `lab_bhawna_pages.py` stays 1dfa209c. No database, no crontab change.
- Only the drawing (CSS order) changed: entry box, the day's section, then the rest in its old order (the missed-entries box and the old-reports link stood above the form and are now below the day's list; on the way, urine later and older as before). On a phone the day's list is up to 60 % of the screen high and scrolls inside itself.
- walk_s1739: 14/14 on the PC and on the server; control (the live file) red 7/14; mutants 5/5 red. Logins shivani, alisha, shavez, manoj, bhawna; the DTH login and nobody see nothing, as before.
- Older walks on the new file: s1685 12/12, s1683 10/10, s1679 18/18, s1666 24/24, s1643 30/30, s1727 74/74; s1619 83 green and the same eight red on the new and the live file (old expectations, not this kit).
- Browser measurement on made-up data at 390, 1024 and 1366 px: entry box first on a phone (160 to 599 px), the first patient of the day at 646 px; on a PC both at the top.
- Rehearsal on copies on the server: dry, install, again, undo, forced red (restored), drifted file (refused).
- Installed 11:04 IST; backup `lab_journey_web.py.bak_S1739_b3db00e6`; clinic-finance restarted, healthz 200, seven pages closed to an unsigned caller, log clean, lock released.
- Read live from his login at phone width: entry box 159 to 819 px, the day's section from 833, older from 1048. The live box is taller than in the walk (mobile number, consent and the like). Today's list was still empty at that moment. The other logins were not opened live.
- Not done: the publish (his double-click). Undo: `bash /root/deploy/kits_s1739/S1739_LAB_ENTRY_BOX_FIRST/undo_s1739.sh`; undo S1739 before S1736.
