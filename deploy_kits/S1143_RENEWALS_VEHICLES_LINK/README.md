# S1143_RENEWALS_VEHICLES_LINK — Renewals → Vehicles

Scan App, session 639, 06-Dec-2026. His word 18:45 IST: from his portal he goes Scan app → Renewals → the vehicles.

**What changes:** https://followup.dr-manoj.in/scanapp/renewals opens with one **Vehicles ›** link above the list (the owner only — the
vehicles' papers are his), to https://followup.dr-manoj.in/scanapp/rm/vehicles. Nothing else of the page moves; with R&M absent the
link is simply not drawn.

**File:** `/root/assetapp/renewals_one.py` f4ef5c61 (S1142; read WHOLE at S639) → a20dbd53 (`TO_PINS.md5`). One counted edit
(`make_s1143.py`): the block (`block_s1143_renewals.py`) before the CLI — `section_top` drawn as before with the link above it;
`init()` registers it after the block has run, so no other line changes. No table, no data step.

**Proof:** walk 6/6 on the real app (made-up rows), twice; control 2 red on the live file (A0 · L02 · L03 · L04 green on both, by
design); a mutant killed (a manager shown the link); the other kits' walks today = with the kit: S1130 20 · S1131 5 · S890 27/1 (B4,
as before) · S1140 18 · S1141 10 · S1142 19 (and the installer runs S1120 · S1124 · S1126 too); rehearsal on a made-up root (3 parts);
the live shape at [3/6] draws the list on a COPY of the live database for the owner (one link, the Vehicles page 200) and each manager
(no link).

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1143kit && \cp -rp /root/deploy/repo/deploy_kits/S1143_RENEWALS_VEHICLES_LINK /tmp/s1143kit && bash /tmp/s1143kit/install_S1143_RENEWALS_VEHICLES_LINK.sh`

**Undo:** `bash /tmp/s1143kit/undo_s1143.sh` — renewals_one.py back from `renewals_one.py.bak_S1143_f4ef5c61`.
