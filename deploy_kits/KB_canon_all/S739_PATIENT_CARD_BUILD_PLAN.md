# S739 — THE PATIENT CARD, PAYMENTS AND LABMATE CORRECTIONS — the build plan

*NK Pathology chat, session 739, 19-Dec-2026 (opened 03:38 IST). The owner said "now you can proceed with the build" at 05:45 IST, after seven rounds on the drawing, and at 05:48 asked for the close, the build to be **session 740's**. **Nothing is built or installed yet. No kit number is taken.** A fresh chat, because four files, about 9,400 lines, must be read whole first. No patient name, number or ID here: a real case is written as day + Lab No.*

**The drawing (FINAL on his 05:45; the next-day group and "Add slip" on every patient added on his 05:45 and 05:48):** `https://claude.ai/artifact/DF2g743RQdU3KdjCo3ktHn` (10 boards, 360 px wide, made-up names). Its source: `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S739\S739_patient_card_drawing_source.tgz`. Read the boards before writing any page code. One hand edit of his (a narrower Amount box) was accidental: ignore it.

---

## 0 · THE STATE AT THE HANDOVER

- Session 739 closed EOS-light; the rulings are D1546 – D1551, the faults F-2324 – F-2329. Every other number is read on the board.
- The day's checks are on `D:\Downloads\_kbtools\DAY_OPEN_LATEST.txt` with S739's note. Publish landed 3ad03c15; canon gate 4595/0 GREEN; **the 19-Dec bundle (03:36) CONFIRMS every NK pin** of S732, S734 and S737: build on the bundle's bytes. The two mismatches (scan_register, claude_reader) are Sanjeevni's. The RED = the 03:10 nightly was cut after the manifest (no SSD mirror, PC state, sums for 19-Dec); the parent mended the guard (S1481) and it runs again from 07:30. Check once that it did.
- Project knowledge was not measured today (the first session's duty): still to do.
- No board message or tracker item waits for NK.

## 1 · WHAT HE FOUND (03:54 IST), CHECKED ON THE LIVE DATA

Read from his login over all 60 patient cards of 12 to 18 December.

1. **15-Dec Lab No. 7 (FNAC): his payment is in no statement.** Labmate holds amount 1,200, discount 1,200, net 0; reception made no entry. So `bal_of` is not open, `J._need` refuses every payment ("no balance on this bill"), and reception's chip says **"Paid"** (`W.pay_chip`: `net` 0 → "Paid") although nobody wrote any money. **He says it was paid: reception enters it when part 1 is live.** The only other full discount from 14 to 18 Dec was a DTH OPD bill (17-Dec No. 5), which is normal for DTH.
2. **18-Dec Lab No. 9:** amount 4,300, discount 1,500, paid 2,800 cash, 7:44 pm, Shivani. The card says only "₹2,800 paid" (`B.paid_words`). "What happened" has the cash, time and Shivani but **no discount line** (`J.timeline`).
3. **"Not in yet" is wrong on 56 of 57 cards that show it:** the report was already printed or ready. `B.readings` puts every empty result line into `wait`. What fills it: Labmate's section headings (HAEMATOLOGY, BIOCHEMICAL EXAMINATION, IMMUNOLOGY AND SEROLOGY, CHEMICAL / MICROSCOPIC EXAMINATION, HORMONE ASSAYS, IMMUNOASSAY, PROFILE, CULTURE, SPUTUM EXAMINATION, CLINICAL PATHOLOGY, CYTOLOGY, BIOCHEMISTRY, REMARK), profile names (CBC, DLC, LFT, KFT, Urine R/M) and lines this lab never fills (Mono, Baso, Immature, Myelo, AS, PDW, MPV, P-LCR, PCT, RDW-CV, RDW-SD, Casts, Bacteria, Others, Quantity). `B.got_of` counts the same lines, so the list says "10 of 36".
4. **A false high:** on 18-Dec No. 9 neutrophils stood at 100 ↑ while the other DLC lines were empty (most likely Labmate's own sum). A DLC that is not complete must not be judged or shown.
5. **"Not compared" mixes three things:** "Patient report" (typed reports, see §4) · results in words (blood group "B" against a "range" of "A", Rh, colour, transparency) · **urine results that are abnormal and not red:** pus cells 16–18 and FULL FIELD against 5–6, RBC 10–12 against Nil, albumin + / ++ / Trace against Nil, sugar ++ against Nil, ketone Present against NEGATIVE, crystals against NA. Labmate's "range" for specific gravity is the text Q.N.S.: no range.
6. **PS wording** "PS: not handed over yet" read as something else; "Something to correct?" stood inside the PS box.
7. **18-Dec No. 7:** reception 600, Labmate 550 (counted). The statement says CHECK; the patient card says nothing.
8. The PSNK stock shows −23: the number given was never entered (Dr Bhawna's `/finance/lab/b/ps`); the statement prints "PSDTH 0 in hand" where `/b/ps` says "none given yet".
9. The website still has Screen 4 at 2,500 (his price 2,950) and "Report Delivery Time: 24 hours" on every package; `nkpathology.com/login.php` is the patients' mobile-number login, not the admin's. The admin address is still asked of him.

## 2 · HIS RULINGS OF THIS SESSION (D1546 – D1551)

- **The money line:** the amount alone with the rupee sign, then "Discount ₹x", "Paid ₹x", "Balance ₹x", only what applies. No word "bill", no word "amount". Second line: cash or UPI · date, time · who took it.
- **Every payment is made at reception; collectors hand over there too.** No "Write a payment" for him or Dr Bhawna; they keep "Correct" (S1480's page).
- **Unpaid and full discount are two different things.** Unpaid = a balance, up to the whole amount; the patient may pay when he collects the report. A balance can be changed to a discount, part or full, by the flow that exists (Write off). Full discount = "₹900 Full discount", never "not paid".
- **A discount is authorised by Dr Bhawna or him.** Staff today write every discount on a paper slip and send it to the lab's WhatsApp group; that goes on.
- **The discount slip's photo: "Add slip" stays open to reception for EVERY patient they enter** (05:48), whatever the discount; an option, never asked for. Dr Bhawna may add one too. A small slip: it opens IN PLACE in the card with a visible Close, and the screen folds smoothly back. Once the discount is authorised the photo is not kept.
- **We go by the payment in our system.** Labmate's differences never clutter a patient's card.
- **Labmate's differences go to the lab staff** as a section of their own page, to be verified and corrected the same day; **what is not corrected the same day is listed to them the next day too**, for the morning's corrections.
- **PS:** "PS Yes" or "PS No", nothing more.
- **What happened** stays collapsed. Name, report, PS and money compact.
- **Results in words and reports kept on paper** are single lines under the others, in another style and background; no section of their own.
- **The staff payment card is in English only.** (Read as: this card, the slip card and the new lab section. The other staff pages stay Hindi till he says.)
- **Call buttons:** he and Dr Bhawna call Sukhveer and reception's mobile from the screen; staff call Dr Bhawna. He accepted that the phone's dialler opens with the number filled in.
- **Typed reports:** as many values as possible on the card.

## 3 · PART 1 — THE CARD, THE PAYMENTS, THE LAB'S CORRECTIONS

**Read whole first (drift over the line):** `lab_journey_web.py` bf9811a4 (3,849 lines, 10 changes) · `lab_journey.py` 1119ab83 (2,907, 6) · `lab_bhawna_pages.py` 01bed939 (1,248, 8) · `lab_activity.py` 52573a40 (1,364, 6). Bytes: the 19-Dec bundle `D:\Downloads\_kbtools\vps_code\code_nightly.tar.gz`. The folds of Book §2.7 rule 6 are considered then, not mixed into this kit.

Suggested as three kits, one after the other, each with its walk, red control, live look and undo:

**Kit A · The card** (`lab_bhawna_pages._patient`, `readings`, `got_of`, `judge`, `paid_words`, `pay_tag`; `lab_journey.timeline`)
- Head, report + PS and money in one compact box (boards 1, 2).
- `readings`: a heading or profile line (a code that is a group heading, or a line with neither unit nor range that has members under it; settle it by CODE from Labmate's master, never by name) is no result. An empty line is "Still to come" only while the report is not printed and only as a BOOKED TEST, not as a line. A printed report has no "Still to come", except a test that goes out (FSH, LH, E2, cultures), which `J.still_to_come` already knows. The count on the day list = tests complete of tests booked.
- DLC shown and judged only when complete.
- Words: compared with a small closed list (Nil / Negative / Absent / NA / Clear normal; +, ++, Trace, Present, Positive, Reactive out of range); counts given as a span ("16–18" against "5–6") by the upper number; FULL FIELD high. What cannot be judged: a plain line in the tinted style, never "Not compared" and never "read them yourself". Blood group and Rh are never judged.
- Timeline: the discount with its amount and time from Labmate's log (`lm_activity`; who = "staff login", since all share AAR), the payment as its own line, the slip added, the authorisation. Plain words, no "no edit after print".
- "Ask the lab to correct this report" is its own fold with three ready reasons (it keeps `REPORT_API` a:'fix'; it shows on the lab's pages as now).
- The call bar at the foot, on this card and the other lab pages.

**Kit B · Payments and discounts** (a new file, wrapping as `lab_payfix.py` does; `lab_journey.bal_take` / `_need`; `lab_journey_web.pay_chip`, `day_money`)
- Reception's "Receive payment": amount + balance, Cash, UPI, Paid by (Patient or the collector), Paid on, Save. English. **Open for any patient whatever Labmate says**, a fully discounted bill included; the money goes to the statement of "Paid on" and is counted once when Labmate later gets it too (F-2284's rule; `_twice`).
- `pay_chip`: never "Paid" when nothing was paid. Full discount → "Full discount".
- Full discount of a patient who is not DTH: on his and Dr Bhawna's card, "Authorise"; after it, "Authorised by …, date", with Undo. Waiting ones are counted on Dr Bhawna's home and his page. DTH (companies, and DTH OPD) is never asked.
- A part discount asks for Authorise only if a slip was added.
- **"Add slip" on every patient's row of reception's page, and in the entry form while the patient is being entered** (then it waits for the bill and joins it by the matcher); after a photo it reads "Slip ✓". A slip on a bill without any discount waits beside it and shows on Dr Bhawna's card: the discount may be typed into Labmate later.
- The slip's photo: shrunk on the phone before sending (about 150 KB), kept in `/root/labdata/slips/` (mode 700, never in the repository, never in the cloud workspace, not in any backup), served only to reception, Dr Bhawna and him; opens in place with Close; **deleted the night after the authorisation** (so Undo works the same day). One not authorised stays till it is; a slip on a bill that never gets a discount is deleted after 30 days.
- His words on the balance: "Change to discount" leads to the existing Write off.

**Kit C · Correct in Labmate** (the lab's page; `_check`; the push)
- One list of differences, worked out by the 2-minute matcher: payment (amount, cash / UPI, discount), booking slip, IPD or receipt number. What exists: `J` states `differs`, `wrong_entry`, `provisional` (lines 831–870) and `day_money` rows' `why`.
- On Ranjit's and Sukhveer's page, on top: **"left from <day>" first, then "today"**; each line: patient, Lab No., what, Reception's figure, Labmate's figure. It goes by itself when Labmate is corrected. "Labmate is right" sends it to reception to correct its own entry.
- Not corrected the same day → listed again the next day, until it is corrected (no cut-off; the owner sees the age).
- One reminder on their phones at 8 pm if any is open (the existing staff push, its hours and off switch).
- His Day check shows only what was still open at the day's end; Dr Bhawna's "Reception and Labmate differ" and the "Entry differs" alert give way to this list, so nobody is told twice.
- **This changes S1461's rule** ("paid, balance or DTH … never on the lab's page"): the lab staff see amounts, for these patients only. Told to him at 05:41, before his "proceed" of 05:45.
- A correction the list asked for is not flagged red in Labmate activity.

**Call numbers:** from the staff list on the server (`staff_easy.py` keeps mobiles in `staff_register.db`, the parent's: read only, a PLANNED line first), else a finance setting typed by him. Never in the repository, never printed. Which number is "reception's mobile" is to be read there, and asked of him only if it is not there.

## 4 · PART 2 — THE TYPED VALUES (kit D)

**Found and tested in this session** on his July copy of Labmate (`F:\ClinicBackup\99_ROUGH_WORKING_FOLDER\labmate data files\lab.mdb`), in the PC's own Linux shell only; the copy made there was deleted after.

- Where `resultvalue1.value1` says "Patient report", the text stands in the table **`Resultcomment`** (refno, code, comment; RTF). 2,153 of 2,153 typed results had it. `code` is stored with a trailing space; a bill may have more than one row for a code.
- The server's reader does not take this table (`lab_reader.WANT`). The FULL copies already on the server hold it, so **the lab PC's agent need not change**; the values then come with the full copy (about a minute after Labmate goes still, and every 15 minutes), not with the 20-second update. Settle whether that is soon enough before touching `lab_delta.py`.
- `access_parser` breaks on some memo fields: keep the reader's wrapper, and return `""`, not a text marker, on failure (an `<ERR>` string breaks the catalogue itself).
- The text is turned plain (drop fonttbl / colortbl / stylesheet groups, `\par` → new line, `\cell` and `\tab` → a space, `\'xx` → cp1252, and the "Width2Width5000" residue of tables), then read by a pattern per code:

| Code | Test | Read | Pattern |
|---|---|---|---|
| G08S03T02 | CRP | 342 of 346 | Patient Value = n |
| G06S01T35 | Vitamin D | 290 of 290 | 25 Hydroxy Vitamin D … n ng |
| G01S03T18 | HbA1c | 211 of 214 | Patient value = n |
| G01S03T24 | APTT | 201 of 212 | Patient value = n |
| G08S03T04 | RA factor | 182 of 183 | Patient's value = n |
| G06S02T03 | TSH | 110 of 112 | Patient's value = n |
| G06S02T10 | T3, T4, TSH | 104 of 106 | T3 = n, T4 = n, TSH = n |
| G07S01T01 · G01S03T37 | Vitamin B12 | 97 of 98 · 52 of 52 | B12 TOTAL n · Patient's value n |
| G06S02T12 | FT3, FT4, TSH | 33 of 38 (some have FT4 and TSH only: allow a missing part) | as T3 |
| G06S01T54 | Beta HCG | 24 of 24 | BETA HCG n |
| G08S01T20 | Dengue NS1, IgG, IgM | 182 of 192 (the rest say WEAKLY REACTIVE: add it) | words |
| G08S02T23 | Typhidot IgM, IgG | 207 of 208 (WEKLY POSITIVE) | words |
| G08S01T21 | a one-word test | 200 of 200 | words |
| G01S03T02 | PT | not measured | PT TEST = n Sec, PT CONTROL = n Sec |

- Most of those not read were blank forms (no value typed): said as "Still to come" or "On the printed report", never guessed.
- **Never read a number that is the range or the interpretation:** the pattern is anchored to the patient's value; a second number in the same place = not read. The range comes from the same text where it is printed, else from our own table per code, shown to Dr Bhawna once.
- GBP (G01S01T29), cultures (G09S01T01), FNAC, PAP, biopsy stay "On the printed report".
- **Before it goes live: the same count on the newest full copy, on the server, read only** (`live_look.py` prints counts per code, no value with a name). If a code reads under 95 % of its non-blank forms, it stays "On the printed report".
- Critical values (`lab_critical`): PT / INR, and the rest of her list, judged on these values too, only after Dr Bhawna has seen a week of them beside the paper.

## 5 · THE FAULTS (F-2324 – F-2329, the Fault Register has them)

1. A bill with net 0 took no payment and reception's card said "Paid" (§1.1).
2. "Not in yet" and "n of m" counted headings and never-filled lines (§1.3).
3. An incomplete DLC shown as 100 ↑ (§1.4).
4. Abnormal urine results stood under "Not compared", not red (§1.5).
5. The card hid the discount, the mode, and a difference reception / Labmate (§1.2, §1.7).
6. This chat told him twice what it had not looked at: that the discount stood in "What happened" (it did not), and that a typed value is "only on the printed report" (Labmate holds it). The rule: look in the source's own tables before saying a thing is not there.
(not ours) The nightly's guard took a cut run for a finished one (the parent's; mended by S1481 in another chat): only to be cross-referenced.

## 6 · THEN

START_HERE_SESSION_739's order stands after these kits: the website (its admin address) → changing a test's lab on screen → Dr Bhawna's report texts → the machines' repairs into Monthly expenses.

*Written by S739, 19-Dec-2026, for session 740.*
