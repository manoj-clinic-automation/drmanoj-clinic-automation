# S1147_SAVE_THE_DATE — Save the date (no paper needed)

Scan App, session 639, 06-Dec-2026. His word 19:30 IST: he added papers to the Vento's RC and insurance from his phone, but their new
dates were not taken. In S1142's Add the paper panel a file saves as soon as it is picked; the date box above it (filled with the
row's old date) went unnoticed on the phone; and once the paper was kept there was no way to change the date without adding a paper.

**What changes** (every Add the paper panel — https://followup.dr-manoj.in/scanapp/renewals and each vehicle's page, e.g.
https://followup.dr-manoj.in/scanapp/rm/vehicles/vento): the *Valid till* box is highlighted, and right under it **Save the date** —
the row's date corrected alone, no paper needed ("First check this date against the paper. Changed it? Save the date — no paper
needed."). The correction is S1142's own: kept in `renewal_fix` (old date, new date, who, when), the row stays open, its reminder
cadence starts afresh, the 08:42 mail reads the new date. Scan / file / pick are unchanged.

**File:** `/root/assetapp/renewals_one.py` a20dbd53 (S1143) → 500176b9 (`TO_PINS.md5`). One counted edit (`make_s1147.py`): the
block (`block_s1147_renewals.py`) before the CLI — `KEEP_HOW` gains `date`; the panel drawn as before with the highlight and the
button added beside S1142's own words (its walk reads them unchanged). No table, no data step.

**Proof:** walk 8/8 on the real app (made-up rows dated 2031), twice; control 4 red on the live file (A0 · D04 · D05 · D07 green on
both, by design); a mutant killed (no date door); the other kits' walks today = with the kit: S1142 19 · S1143 6 · S1130 20 · S1131 5 ·
S890 27/1 (B4, as before) · S1140 18 · S1141 10 (the installer also runs S1120 · S1124 · S1126); rehearsal on a made-up root (3 parts);
the live shape at [3/6] draws every panel on a COPY of the live database and saves one date there.

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1147kit && \cp -rp /root/deploy/repo/deploy_kits/S1147_SAVE_THE_DATE /tmp/s1147kit && bash /tmp/s1147kit/install_S1147_SAVE_THE_DATE.sh`

**Undo:** `bash /tmp/s1147kit/undo_s1147.sh` — renewals_one.py back from `renewals_one.py.bak_S1147_a20dbd53`; dates already saved stay.
