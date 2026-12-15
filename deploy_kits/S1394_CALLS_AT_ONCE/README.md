# S1394_CALLS_AT_ONCE (the parent, S717, 15-Dec-2026)
**His words, 20:33.** Shavez called a missed caller back and spoke to them; his page went on showing the call as missed for five minutes or more.
**Cause (read from the code).** The call pages read `/root/wa/console.db`. One reading takes about a minute and a half, runs every ten minutes, and
between those at most six times an hour (S856), never in the minutes :X7-:X0. On top of that his home asks every 90 seconds and the staff console
draws itself again every 5 minutes. The call itself is in `/root/wa/calls.db` as it ends (S949), but no page read it.
1. NEW `/root/portal/calls_fresh.py`: the calls newer than the last reading are laid over it, on each page's own read-only connection, in memory. The
   same call is never counted twice; a call read as not answered and answered since is corrected. Nothing is written to either file.
2. `calls_console.py` (the owner's Call Console, the staff console and the homes all open their data there) and `callback_clock.py` (the 30 / 60 minute
   alarm) use it: one change each.
3. `calls_staff.py`: "updated" says now; an open staff console looks every 30 seconds and when it is looked at again, and redraws only when a line has
   come or gone, never over an open chat, a recording or typing. `shavez_home.py`: the calls every 30 seconds.
Not changed: who handled a call, its verdict, recording and transcript still come with the next reading. The older page /portal/console/old is as it was.
Off: `touch /root/finance/_off/S1394_OFF`. No data, no cron.
Proof: walk_s1394.py 12/12 (control 4/12) . S951, S959 walks green; S953, S1382 the same as on the files before . the page's script run offline 4/4 . 9,000 calls: 1.14 s
(was 1.10 s) . rehearsal dry / install / again / undo / red4 / red5 / drift. S1386's walk: 7/8 by design (its version line).

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1394_CALLS_AT_ONCE/install_S1394_CALLS_AT_ONCE.sh
