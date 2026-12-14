# S1344_CARRY_CLOSE_NIGHT — the night check no longer catches a carry the book has just dropped (Sanjeevni S703, 15-Dec-2026)

His 'yes' 04:44 IST. Night 7 of the plan v2 night checks was red: FALSE_CARRY 2 (Yuvika's carries 80/81, ARM SLING M DYNA and KNEE
IMMOBILIZER M TYNOR). Nothing was wrong in the data and no screen showed it: the order book's 00:12 build read both lines 'dropped' (their
window passed at midnight), and S1182's carry close runs only inside the daytime order pass (07:00 on), so the 00:20 data doctor found the
carries still open. Now the same close (`order_track.s1182_close`, not changed) also runs once at 00:16, after the 00:12 build.

- NEW `finance/carry_close_night.py` (TO_PINS.md5) + one cron line `# S1344_CARRY_CLOSE_NIGHT`, 00:16 IST, waiting for the book's lock.
- No existing file changes; no service restart. `order_track.py` b5de1bdd and `data_doctor.py` 6eb0e400 are read at their pins.
- Walk 8 (W1 closes every carry the book settled · W2 the doctor's FALSE_CARRY clears · W3 a second run closes nothing · W4 other open
  carries stay open · W5 its switch · W6 S1182's switch · W7 a stale book: nothing closed, exit 0 · W8 only the audit gains rows);
  without the file 6 red; mutants m1–m4, each with a case only it turns red.
- Switch: `touch /root/finance/_off/S1344_OFF`. Undo: `bash /root/deploy/repo/deploy_kits/S1344_CARRY_CLOSE_NIGHT/undo_s1344.sh`
