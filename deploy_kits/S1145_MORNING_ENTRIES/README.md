# S1145_MORNING_ENTRIES — the parent, S641, 07-Dec-2026 (kit taken by S638 at v3422)

**Why.** His words 06-Dec 17:54 – 19:03 (D1296), mock-up v6 FINAL ("Okay" 19:03), plan `S638_MORNING_ENTRIES_PLAN.md` §1: the staff keep missing the morning entries (the X-ray film count was saved on 4 of 30 November days). Each person gets one card of their own morning lines; a line turns green only on the real entry or a "Kal kuch nahi hua" tap (A-D241).

**What.** `/root/finance/aaj_kaam.py` cd232b1c (the 07-Dec bundle's bytes) → TO (`TO_PINS.md5`): one appended block (`blk_aaj_s1145.py`) that mounts the NEW `/root/finance/morning_entry.py` after Aaj ka kaam's own init — no finance_app.py edit; a mount failure leaves Aaj ka kaam exactly as before.
- `/finance/subah` — the signed-in staff's card (Roman Hinglish). Reception logins (shivani, alisha, reception): Docterz reports (none on a Monday) · Register (kal ka) · X-ray film count · Scooty · Bike + today's meter · X-ray photos · Blood report baaki · Genset (last). Shavez: Scooty · Bike · Service / repair · Kal ke procedures · Genset. Shared lines close for both. One wide "kuch nahi hua" tap per card.
- Readers (read only, never a second sum): aaj_kaam's own duty lines (`rec.docterz_morning`, `alisha.counter_sheet`, `reception.xray_film_count`, `alisha.xray_photo`, `alisha.check_blood`); `/root/assetapp/assets.db` opened `mode=ro` for `rm_vfuel`, `rm_vreading`, `rm_fuel` (the genset of `rm.genset_asset`), `rm_job` / `rm_job_paper`; the Scan App's own door `/scanapp/procroom/morning/api/open` asked in the person's browser.
- "Kal" = the last card day's noon to this noon (a Monday covers Saturday afternoon + Sunday). No card on a Sunday or a clinic holiday. A missed vehicle / genset / repair line stays with its date.
- His views (owner only): `/finance/subah` (a choice of the two cards, read only), `/finance/subah/strip` (last 7 mornings: on time · late · missed), `/finance/subah/day/<date>`.
- Writes: `morning_answer` (taps) and `morning_mark` (first moment a line was seen done) — through short connections of their own, never the app's shared one. Settings `morning.on` = on, `morning.from` = the install day.
- Not here (later kits): the alerts and his 11:30 message (S1149), the home tile's two lines and the Aaj-ka-kaam fold.

**Proof.** `walk_s1145.py` 36/36 twice on a copy of the 07-Dec database through the real doors, a made-up assets.db in the Scan App's shapes; control (the live code) 2/25. Mutants: the noon cut (6 red), the wide tap (1 red), /seen open to all (1 red); two equivalent. Cold review (sub-agent): 3 MUST + 8 SHOULD — all built in (a late answer on a carried line marked; writes off the shared connection; staff logins never read as owner; /seen Shavez only; a bad date 404; past vehicle lines read when no page saw them; times normalised; undo checks the pin). Rehearsal on a made-up root: dry · install · again · undo · install · undo · red at [5/6] · kill at [4/6] · a traceback · no mount line · a stray file · a drifted FROM. Dry run of this installer on the 07-Dec shape: walk 36/36, control red.

**Install (one server line):**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1145kit && \cp -rp /root/deploy/repo/deploy_kits/S1145_MORNING_ENTRIES /tmp/s1145kit && bash /tmp/s1145kit/install_S1145_MORNING_ENTRIES.sh`

**Undo:** `bash /root/deploy/repo/deploy_kits/S1145_MORNING_ENTRIES/install_S1145_MORNING_ENTRIES.sh --undo`
