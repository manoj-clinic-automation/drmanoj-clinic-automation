# REPORT S1736 -- the day's patients on top, the latest first (NK Pathology, session 827, 30-Dec-2026)

**For Dr Manoj**
- Reception's NK Pathology page now opens with today's patients at the top, the latest first and the day's first patient lowest. The older reports are below. It is the same page for reception and for you.
- On a PC the entry form is on the left and today's patients are on the right, both at the top. On a phone today's patients are above the form, in a box that scrolls by itself.
- Yesterday's page and the DTH tab work the same way. On the Reports page, today's reports to give are also latest first.
- Dr Bhawna has her own page of the day (reception's page was never open to her login). It now shows the latest patient first. A critical one, or an urgent one still in the lab, stays above.
- The lab staff's work list and the desk list stay in order of urgency.

**For the chat**

| live file (/root/finance) | FROM | TO, read back on the box |
|---|---|---|
| lab_journey_web.py | 3d36bd33 | b3db00e6f74e6a2c6b9762b6b2bd1c72 |
| lab_bhawna_pages.py | 5b5b3fbf | 1dfa209c177aa7edbf40bfb11cd5c834 |

- Installed 30-Dec 09:50 IST by its own installer over ssh, under the build lock (released). clinic-finance restarted, healthz 200, seven pages closed to an unsigned caller, the log clean. Kit on the box: `/root/deploy/kits_s1736/S1736_LAB_TODAY_FIRST`; log `/root/deploy/S1736_install.log`.
- Walk 14/14 on the PC and on the box; control (the live files) red, 3/14; 8 mutants red. Logins rendered: shivani, alisha, shavez, manoj, bhawna; a DTH login and nobody see nothing, as before.
- Older walks on the new files: s1685 12/12, s1683 10/10, s1679 18/18, s1666 24/24, s1643 30/30, s1727 74/74. s1619 gives 83/91 on the new files AND on the files before, the same nine lines red: its expectations are out of date, not this kit.
- Rehearsed on copies on the box: dry run, install, again (already installed), undo, a forced red (put itself back), a drifted file (refused).
- Measured in Edge at 390, 1024 and 1366 px on made-up data. Live, signed in as the owner at 1024 x 768: today's section at y 189 (it was at 2565). Yesterday's list 7 to 1. Her page of 29-Dec 7 to 1. No sample had been entered yet today, so today's own list was seen empty live. Not opened live as another login: that was done in the walk.
- Backups: `lab_journey_web.py.bak_S1736_3d36bd33`, `lab_bhawna_pages.py.bak_S1736_5b5b3fbf`. No database and no crontab change, so no database backup.
- Undo: `bash /root/deploy/kits_s1736/S1736_LAB_TODAY_FIRST/undo_s1736.sh`
- DUTY_MAP: no duty added, moved or removed.
- Left: rehearsal copies of code only (no patient data) in `/tmp/s1736_reh` on the box.
- Noticed, not touched: at phone width the row of tabs on reception's page is wider than the screen (457 px on 390), before this kit as well.
- NOT done: the publish. It is the owner's double-click.
