# S1146_PHYSIO_MONTH — the parent, S640, 06-Dec-2026 (built as S638's S1143; renumbered — S1143 is the Scan App's)

**Why.** F-2037 and his mock-up v6 FINAL ("Okay", 19:03 IST, plan `S638_MORNING_ENTRIES_PLAN.md` §3): Bhati has no single view of his
month — which days are matched with reception, which are still baaki or differ.

**What.** `/root/finance/physio_book.py` 7a4b7280 (S1135's TO) → TO (`TO_PINS.md5`), one appended block (`blk_physio_s1146.py`):
a fourth tab **Mahina** beside Clinic · Home visit · Baaki din, at `/finance/physio/book/month[?ym=YYYY-MM]`. Every day of the month
up to today, from the floor: his clinic slips (count · Rs), reception's figure (`clinic_physio_day`, read only), the verdict from
`s1066_month` / `s1066_status` / `s1066_words` (the one reader the day sheet and the report use), and — for a home-visit keeper or a
doctor — that day's home visits and home money received. Red rows: Baaki · Farak · Cash / UPI alag · Date dekhiye. A day opens its
sheet. Month ‹ › from the floor's month to this month. Missing slip numbers inside a day (`missing_slips`) below. Same gate as the
book. Writes nothing; no table, no setting, no other file.

**Proof.** `walk_s1146.py` 27/27 on a copy of the 06-Dec database through the real doors (Bhati, a clinic-only maker, the doctor),
every figure compared with the module's own readers and SQL; the control (live code) 4/27; 4 mutants killed (red rows dropped,
Ghar shown to everyone, a day dropped, a Monday shown without its Sunday). Cold review (sub-agent): 1 MUST (a Monday judged with its Sunday showed only its own slips) + 4 SHOULDs built in (red rows counted in the month line, no gap walk over a 500-number span, no flash or second marked tab, Mahina once on every page). Rehearsal on a made-up root: dry · install · again · undo · install · undo · red at [5/6] ·
kill at [4/6] · a traceback in the log · no mount line · a drifted FROM.

**Install (one server line):**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1146kit && \cp -rp /root/deploy/repo/deploy_kits/S1146_PHYSIO_MONTH /tmp/s1146kit && bash /tmp/s1146kit/install_S1146_PHYSIO_MONTH.sh`

**Undo:** `bash /root/deploy/repo/deploy_kits/S1146_PHYSIO_MONTH/install_S1146_PHYSIO_MONTH.sh --undo`
