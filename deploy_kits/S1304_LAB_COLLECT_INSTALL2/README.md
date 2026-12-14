# S1304_LAB_COLLECT_INSTALL2 — install 2 of the NK lab journey (NK Pathology, session 701, 14-Dec-2026)

**Why.** His word 06:05 14-Dec: kits 7 · 9 · 8 of `S691_NK_JOURNEY_BUILD_PLAN_v1` "all 3 together"; his 06:11: the
collectors are Ranjit · Vikki · Shavez · Surendra · Shivani · Alisha; the centres are covered by Vikki · Ranjit · Surendra ·
Alisha · Shivani, any of them; Sandeep and Surendra both work the DTH lab (no fixed staff), on a phone or the DTH lab PC.
Drawn from the mock-up v6 frames V6_HomeJob · V6_Centre · V6_DTHStaff and the board V6_Next A.

**What changes.** NEW `/root/finance/lab_collect.py`; `/root/finance/lab_door.py` e4bd4209 → f83a8e98 (one block appended
that mounts it, as S1281's). Nothing else: `lab_journey_web.py`, `lab_journey.py`, Labmate untouched.
- **S1304 home collection** — `/finance/lab/r/home` (reception's Home tab; Dr Bhawna, the owner): home bookings by day and
  time, allot to a collector, seen · collected · arrived; `/finance/lab/c` Home — his jobs only: tap-to-call (number masked on
  screen), the map, "देख लिया", Cash/UPI/Balance (the total checked), "सैंपल लिया" offline-safe (the phone keeps the tap and its
  time). Not allotted 2 h before / not seen by the time / not collected an hour after → reception + Dr Bhawna, once.
- **S1305 centre staff** — `/finance/lab/c`: slip from the centres' books (next number suggested), money, Urgent →
  "NK को देना है" → NK's status → "दी"; रिपोर्ट (reports handed to him by name); हिसाब (his balance account).
- **S1306 DTH staff** — `/finance/lab/dth`: OPD (slip + receipt) · IPD paid · Ayushman · TPA (IPD), the batch sent with a
  named carrier, every row's state at NK, "वार्ड को दी".
- Reception's Samples: "रास्ते में" — one tap "आ गए → Lab No." fills the card; a home booking shows its collector and fills his
  payment; Save links the entry (by the tap, the same slip or the same IPD). A centre / DTH entry also links straight to
  Labmate's bill (slip = Req. No, or the IPD) — so the apps work with or without reception's entry (his 06:11 question).
- The portal's Lab tile (`/finance/lab/subah`), once live: a collector or a centre's staff → his app, Sandeep → the DTH app
  (Surendra's app carries a DTH tab); reception, Dr Bhawna, the lab staff as before.
- **THE SWITCH stays OFF**: `golive_s1304.sh on` on his word (needs install 1's `lab.journey.on` = 1 too).

**Proof.** `walk_s1304.py` 22/22 on the new files (the old lab_door 1/22); the S1291 · S1293 · S1295 · S1297 · S1301 · S1302 ·
S1303 walks green on the new files; `control_s1304.py` 9/9 red (eight broken rules, each red on its own check, + the old
file). **Undo:** `bash undo_s1304.sh`.
