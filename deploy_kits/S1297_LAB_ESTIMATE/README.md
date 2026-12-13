# S1297_LAB_ESTIMATE — reception's Estimate tab, kit 6 part a (NK Pathology, session 698, 14-Dec-2026)

**Why.** His mock-up V6_Estimate and rulings of 13-Dec (20:13 · 20:17 · 20:23): reception prices tests, his MKA sets
and the NK packages for a patient, with his discount, the fasting rule, the report time and when the sample is taken,
and prints it on A5. The tab was greyed ("next step") on `/finance/lab/r`.

**What changes.**
- `lab_journey_web.py` 39f83a89 → TO (one block appended): `GET /finance/lab/r/estimate` — MKA sets row (discount
  applies) · "often together" (the commonest 2–4 item sets on the last 90 days' bills; bulk and cancelled bills out; a
  profile's members not counted) · search · the package accordion (Full body · Fever · Diabetic · Thyroid · other; the
  MRP struck, the offer, % saved, "no other discount") · the estimate with Discount 10/20/30 % on tests and MKA sets only
  · Fasting (10–12 h) · report time (the longest item) · when: now · tomorrow 7–9 · a date · Home collection · Print A5
  (HP) prints the estimate alone. The tab is a link on every reception page. The page writes nothing. "बुक करें" is
  greyed until part b.
- `lab_masters_page.py` 21c52f6a → TO (one block appended): **F-2156** — a row with one source is labelled "only
  Labmate has a rate" (or the card / the website), never "all sources agree"; est rows carry the website's fasting mark,
  packages their section. `seed_mka()` at [5/6] writes the five MKA sets (RAM 1,300 · A 1 1,700 · PP3 4,400 · A1 plus
  3,200 · VBHP 4,550 — tests and set totals from "CAMPS PLANNING 2024.xlsx", MK PATH PANELS) as `lab_answer` rows,
  only for a set with no answer yet; he changes them on the Packages tab.

**Proof.** `walk_s1297.py` 14/14 (the old files: 1/14); the S1291 walk 22/22, S1293 16/16, S1295 8/8 on the new files;
`control_s1297.py` 8/8 red (seven mutants each red on its own check + the old files). Labmate never written.
**Undo:** `bash undo_s1297.sh` (both files back; the MKA rows it wrote undone).
