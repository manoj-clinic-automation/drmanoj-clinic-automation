# S1066_PHYSIO_DAY_SHEET — kit S1066 · 02-Dec-2026 · the parent's session 598 · his "start with bhati physio works here now" 09:45 IST

**What it does (S593_PHYSIO_PLAN_FINAL, K1 + K4; mock-up https://claude.ai/artifact/Fc1vwQDRhswyrK8gBv17Fd passed 08:07–08:24):**
- **Bhati's day sheet** (`/finance/physio/book`, Clinic tab): one day at a time (‹ › and a list from 01-Oct), reception's figure for that
  day on top, several slip lines and **one Save** (all or nothing — one bad line keeps everything back and names the line), a
  **Subah / Shaam** switch that stays set (kept on each slip), the **slip box blank** (F-1925: the book's own number, never guessed),
  the patient as a clinic ID or a name with a mobile (the name shows as it is typed), **"Date galat?"** on every saved slip (the
  old row voided as 'date', a new row on the right day — money never edited in place), and the day's verdict against reception.
- **Baaki din**: every day from 01-Oct to yesterday not yet right (not entered · differs · Cash/UPI split · slips on a shut day), by
  month, each opening its day sheet; the matched days counted. On the 02-Dec copy: 38 reception days not right + 1 shut day (03-Nov).
- **Home visit** (the name everywhere): a card per patient — **"Visit ho gaya"** in one tap (today, his rate; never twice a day),
  "Payment received" opens the patient's page (month calendar there, as before). Reception's logins still see no home visits.
- **The Sunday rule** (his 08:15 + 08:24): every day stands alone. Until reception writes Sunday under Sunday's own date (K2 sets
  `physio_book.sunday_alone_from`; until then never), a Sunday with no reception figure reads "in Monday's total" and Monday is
  matched against both days' slips. Nothing in the money is rewritten.
- **His report** (`/finance/physio/book/report`, same address): opens on the latest month with Bhati's slips; four tiles; every day
  with its status (Matched / Differs / Not entered / Cash-UPI split / Sunday · in Monday's total / Clinic shut — date to check);
  patient by patient with the record link; home visits; month totals.
- **Bhati's duty line** (`aaj_duties.json`, `bhati.physio_register`): the same days as the page (the Sunday pair included); the button
  opens the oldest such day's sheet.

**Files** (FROM → TO in `TO_PINS.md5`; `make_s1066.py` remakes them from the live bytes and must equal the kit's):
`/root/finance/physio_book.py` 9c3442d6 (one exact edit — the back link reads "Home visit" — and one appended block) ·
`/root/finance/aaj_duties.json` bae92eed (the one duty rewritten: words, door, one read-only SELECT). One column added on first use
(`physio_session.sess`, default ''). Reception's physio table is read only. No crontab line, nothing deleted.

**Proof:** `walk_s1066.py` — the real physio_book.py behind a real Flask app on a copy of the database (counts and words only): the
report's view and month, the Sunday pair, the shut day, the duty SQL = the page's days, the blank sheet, a two-line Save, a bad line
saving nothing, a used and a doubled slip number, a line with no Cash/UPI, Date galat, the name check, the one-tap home visit and its
refusals, Baaki din's count, the Home visit tab, the Sunday switch, December so far, reception's money untouched, every page 200;
the control on the live file RED at W01; 2 mutants killed; `rehearse_s1066.sh` on a made-up root. The installer runs the walk again.

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1066kit && \cp -rp /root/deploy/repo/deploy_kits/S1066_PHYSIO_DAY_SHEET /tmp/s1066kit && bash /tmp/s1066kit/install_S1066_PHYSIO_DAY_SHEET.sh`
**Undo:** `bash /tmp/s1066kit/undo_s1066.sh` (refused if a later kit changed a file).
