# S1623_DOCTOR_RING — the ladder's phone rung (the parent, S775, 25-Dec-2026; doctor plan D7; his "Build" 19:08)

**What he gets.** When the Doctor card has an **S1** (urgent: patient safety or money today — a staff save that cannot reach the server, a
backup or a device road stale, a service down, the reception phone check failed, the attendance machine silent after 14:00), his phone
is told **once**: one message naming every new S1 ("Clinic doctor: 2 urgent …", the card's link). Never between 22:00 and 06:30 — a
thing found at night is told at 06:30. A thing that comes back after it closed, or an S2 that becomes S1, is told again. S2 and S3 never
ring (they are on the card and the 08:00 mail's first line). The error watch's own ping goes quiet while the doctor rings, so he hears
one message, not two.

**How.** `doctor_core.py` gains `ring()` (run after every 15-minute check): his own devices by the portal's Web Push first, his private
ntfy topic when no device took it; a message nobody took leaves nothing marked and is tried on the next run; every ring logged.
`clinic_finding` gains `rung_at` (added by itself on the first run). Off: `/root/finance/_off/S1623_RING_OFF` (the doctor stops ringing
and the error watch pings as before).

**Files.** `doctor_core.py` 72a1d8c3 → (TO_PINS) · `error_watch.py` fbd97bf5 → (TO_PINS): one guarded block in `nightly()`. No crontab line.

**Not in this kit (protocol §5, allow-list 2–4 and 6), and why:** re-running a missed cron job (2) and re-making a day report (4) need
D8a's honest job pulse first — today a quiet job and a dead job look the same; re-sending a failed queued message (3) waits for the
WhatsApp ladder's own re-queue to be read; replaying a refused staff save (6) needs a once-only key on the server for each save, or a
replay could enter a payment twice. Each is its own kit.

**Proof (build VM).** `walk_s1623.py` **22/22** (stand-in senders, never his phone): once, all in one message, quiet hours, re-open and
promotion ring again, nobody-took-it retried, phone then ntfy, off switch, an older table migrated, no long number in a message; the
error watch quiet while the doctor rings and as before without it. Control (the live files) red 0/1; five mutants red. S1622's walk
31/31 on the new doctor_core. `rehearse_s1623.sh`: 16 cases on a made-up root.

**Install:** `publish S1623_DOCTOR_RING`. Undo: `bash /root/deploy/repo/deploy_kits/S1623_DOCTOR_RING/install_S1623_DOCTOR_RING.sh --undo`.
**check:** errors and crawl gain their S1 rung (the ladder, protocol §4).
