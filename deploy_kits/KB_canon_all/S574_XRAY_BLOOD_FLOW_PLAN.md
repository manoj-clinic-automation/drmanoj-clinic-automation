# S574 — X-ray photos and blood reports: the whole flow, the problem, the plan (NO BUILD)

*The parent, S574, 30-Nov-2026 20:xx IST. His words 19:58: "refine this, and Check karein should boldly come up, opening directly in the part where it's to be attended, additional to current flow; same issue also affects blood reports — do a thorough study first, analyse the entire flow and the problem and list your plan, don't build now."*
*Evidence: the 30-Nov nightly code bundle (records.py, check_screens.py, slip_log.py, xray_filmdate.py, xray_photo_nudge.py, xray_day_messages.py, parchi_desk.py, aaj_seed.py, owner_console.py, clinic_lists.py) read by a sub-agent; the 30-Nov 03:19 database copy measured in the device VM, counts only. No patient name, number or clinic ID in this paper.*

## 1 · The flow today, in one page

**X-ray photo.** Reception saves the photo into Drive *Clinic Records / X-ray inbox*. Every few minutes the mailbox script asks the server for a plan (`/finance/records/api/xray-plan`), moves/renames the files in Drive, then reports back (`api/xray-done`), which writes the photo onto the patient's record. The photo's **day** comes from the camera time (else Drive's modified time); its **clinic ID** from the one number in the file name. It is filed automatically only when that day has an X-ray slip or a Docterz X-ray line for that ID. Anything else is parked in the check folder for the film reader (OCR of date/ID on the film, every 30 min) or a person on **Check karein** (`/finance/checks`).
A patient-day counts as **filed** only when a photo is dated **from the X-ray day to 2 days after**; past its due time (15:00 same day, or next day for evening X-rays) it becomes **pending**.

**Blood report.** The blood slip makes an order. The mailbox posts each lab mail (`/finance/slips/api/lab-report`) and its PDF (`/finance/records/api/lab-file`) separately; mails with no ID go to the no-ID list, matched by name to an order of the last 7 days, else by hand on Report baaki. An order is **pending** when no lab report for that ID arrives **from the order day to 7 days after**.

**Where staff see it.** Check karein (`/finance/checks`), Report baaki (`/finance/slips/pending`), the slips desk strip, Aaj ka kaam lines, the 09:30 / 15:00 / 18:00 / 19:00 pushes (all of which open the *top* of a page, never the item), and his console.

## 2 · What the numbers say (17-Sep to 30-Nov)

| | total | pending |
|---|---|---|
| X-ray patient-days | 406 | **26** (Sep 12 · Oct 4 · Nov 10) |
| Blood orders | 103 | **3** (23-Nov, 27-Nov ×2) |

**The 26 pending X-rays:**
- **15 — false: the photo IS filed**, but dated 1–2 days *before* the slip (Sep) or 5–14 days *after* (a late re-upload, or a picture answered by hand that files on the day it was first seen). The 0..+2 window misses them.
- **7 — the picture was uploaded but sits parked**, waiting for a person on Check karein (some since September); in 3 the slip carries words in the clinic ID box, so nothing can ever match them.
- **1 — stuck inside the system**: given an ID by staff on 09-Nov, still "planned" three weeks later (one more like it from 24-Nov shows as "on its way").
- **3 — genuinely no picture anywhere** (13-Nov ×2, 21-Nov): not uploaded, or the X-ray was not done.

**Blood:** all 3 are genuinely without a report (no PDF anywhere either). Blood is healthy *today*, but it carries the same structural faults (below), which have produced stuck items before.

**Also found:** of the 18 parked X-ray pictures, **12 were already answered** ("not in Docterz") yet stay parked, blocking their patient-day as "issue"; only 6 truly wait for a person. **114 WhatsApp items** (Sep–Nov) sit open on the check list though he ruled on 13-Nov not to pursue WhatsApp reports. 10 lab mails with no ID remain unplaced.

## 3 · Why (the causes, by place in the code)

1. **One-way, 2-day photo window** (`records.XRAY_FILED`, `xray_items`, `check_screens._has_photo`, `slip_log.xray_pending`, the nudge): a photo a day early or a week late never closes the X-ray; it even raises a false "X-ray taken, no slip".
2. **"Planned" never swept** (`records.xray_done`): a plan whose file vanished, or a done-call that failed, stays "on its way" forever and silences the missing item and the nudge.
3. **Answered pictures stay parked** ("not in Docterz", "not an X-ray"): they keep showing "issue" and hide the real state.
4. **Exact-day match** for the first filing; a re-exported photo without camera time waits for the film reader, which reads each picture once.
5. **Words accepted in the clinic ID box** (`slip_log._clean_id`): such slips can never be matched.
6. **No age limit, "asked" comes back every 3 days**, Check karein and Report baaki start counting at different times (2 days vs same evening) — the same item says different things on different screens.
7. **Blood: moving a report to the right patient updates the PDF but not the report record** (`check_screens.answer` "ln:", `records.checks_answer` "lab_id") — the right patient's order stays pending though his PDF is filed.
8. **Blood window** order day..+7 only; no-ID mails auto-matched only within 7 days.
9. **Silent failures**: a query error returns nothing; one exception drops ALL X-ray items, so past-due X-rays read "not due".
10. **Nothing comes up boldly**: every push and card opens the top of a page; staff must find the item themselves.

## 4 · The plan (kits in this order; nothing built until his word)

**K1 · The truth of "filed" (X-ray).** One shared rule used by every screen and push: a patient-day is filed when *his* photo is filed from **3 days before to 14 days after** the X-ray day (nearest first; a photo counts for one X-ray-day only). Same window for "on its way" and "issue". Clears the 15 false pendings and the false "no slip" cards. *Proof: the 30-Nov copy — those 15 turn filed, nothing filed turns pending.*

**K2 · Nothing stuck inside.** (a) A plan "on its way" more than 24 h is re-planned once, then shown red to him and Shavez as "stuck in filing" (never silent). (b) An answered picture leaves the parked state (it no longer blocks its patient-day). (c) An error in the check list shows a red line instead of emptying it. Clears the 2 stuck filings and the 12 answered-but-parked pictures.

**K3 · Clinic ID only digits on X-ray and blood slips.** The slip form refuses words in the ID box (the existing "no ID / name only" path stays); the 3 old slips go to Shavez's existing desk box once to be given their ID.

**K4 · Blood, the same discipline.** (a) Moving a report to the right patient moves the report record too (fixes cause 7, and re-settles past moves). (b) Report window **1 day before to 14 days after** the order; no-ID auto-match over 14 days. (c) Check karein and Report baaki use ONE start rule and ONE age rule. (d) Items older than 30 days leave staff lists and go to his and Shavez's list (as X-ray already does at 7 days).

**K5 · Check karein comes up boldly (his ask; additional to the present flow).** For every staff login with open work: a **bold red bar at the top of every staff screen** (slips desk, Aaj ka kaam, portal home) — "Check karein: N kaam baaki" — and the pushes (09:30, 15:00, 18:00, 19:00) **open Check karein at the first item to attend, scrolled to and highlighted** (X-ray picture → the picture with its patient choices; blood → that report; missing X-ray → that patient-day with Upload / X-ray nahi hua). Done items drop off at once; the bar disappears when nothing is left. The same for him on his console (one line, opens at the item). **Mock-up first for his look** — this is a screen.

**K6 · Clean the list.** The 114 WhatsApp items leave the staff check list (his 13-Nov ruling; they stay in his WhatsApp inbox); after K1–K4 a one-time re-judge of every open X-ray and blood item; the few truly missing go to Shavez's list as "upload or X-ray nahi hua".

**Order:** K1 + K2 + K3 (one server kit, the X-ray truth) → K4 (blood) → K5 mock-up for his look, then build → K6 with the last kit. Each: walk with a control, cold review + second look, his publish + one server line.

**Files touched (all the parent's):** `/root/finance/records.py`, `check_screens.py`, `slip_log.py`, `clinic_lists.py`, `xray_photo_nudge.py`, `xray_day_messages.py`, `parchi_desk.py`, `aaj_seed.py` / `aaj_floor.py`, `owner_console.py`. No Scan App or Sanjeevni file. The mailbox Apps Script is not changed.

## 5 · What he will see after
- Pending X-rays fall from 26 to the few truly missing; each says exactly what is needed.
- Nothing shows "on its way" for more than a day without telling him.
- Staff see one bold bar; one tap lands on the exact thing to do.
