# S1029_XRAY_ONE_ANSWER — kit S1029 · 01-Dec-2026 · the parent's session 582 · the X-ray work completed (his "do 4 and 5 first" 06:47 IST)

**What it does:**
- **One answer for an X-ray with no photo.** "X-ray nahi hua" given on Report baaki already closed the same item on Check karein. Now the
  other way too: "X-ray nahi hua" given on Check karein (Shavez, a doctor) takes the X-ray off reception's Report baaki at once — and so off the
  console's Report baaki count. The 3 pm / 6 pm push and Aaj ka kaam already read both. "File baad mein daalenge" on Check karein does not hide it
  from Report baaki (reception still uploads). **The safety net:** for 2 days such an X-ray still shows on Report baaki's X-ray tab in its own
  closed section, *Check karein par 'X-ray nahi hua' likha*, with who wrote it and when, and reception's two buttons — *Photo daal di* (the
  photo is there after all: the item opens again everywhere) or *X-ray nahi hua* (agreed: gone).
- **Digits-only clinic IDs at the last two doors (F-1879).** A parchi with no clinic ID takes one at a radd (cancel / refund) or at the day
  check's "ID theek karein" only as digits, or as the ID of a patient the clinic already knows — the same test as the parchi, blood and Report
  baaki forms (S1025). The radd says *Clinic ID mein sirf number likhein — Docterz mein jis ID par bill bana tha*; the day check says to correct
  the ID in Docterz (his English page in English). A parchi that already carries an old ID can still be refunded.
- Nothing deleted, nothing answered by itself, no table, no crontab line, no setting. Any fault: the page as before.

**Files** (FROM → TO in `TO_PINS.md5`; `make_s1029.py` remakes each from the live bytes and must equal the kit's): `/root/finance/slip_log.py`
97977e29 · `/root/finance/slip_adjust.py` 87cf48d7 · `/root/finance/day_check.py` f642e05e (one appended block each).

**Proof:** `walk_s1029.py` — the real finance modules on a copy of the database through the real doors (Check karein's answer, Report baaki's
act), counts only; the control on the live files RED at X03; `rehearse_s1029.sh` on a made-up root. The installer runs the walk again on the
server on a fresh copy of the database before placing (removed after).

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1029kit && \cp -rp /root/deploy/repo/deploy_kits/S1029_XRAY_ONE_ANSWER /tmp/s1029kit && bash /tmp/s1029kit/install_S1029_XRAY_ONE_ANSWER.sh`
**Undo:** `bash /tmp/s1029kit/undo_s1029.sh` (refused if a later kit changed any of the three files).
