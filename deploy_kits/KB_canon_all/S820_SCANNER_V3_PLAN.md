# S820 — the phone scanner v3: build plan from the FINAL mock-up (30-Dec-2026, his "Final" 09:03 IST)

**The specification is the mock-up v5.1** — `https://claude.ai/artifact/3pcMqhZqdyGWAhA677Qa6z` (artifact version 1798601542-a9d4;
copy `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S820\S820_SCANNER_MOCKUP_v5.html`). His rulings during the look (06:17–09:03):
staff never choose a page size (06:21) · tapping a lane opens the camera (06:46) · Choose photo and PDF/file move onto the camera
(06:46) · Challan / Summary are add-ons after the lane, as today, on the camera (06:51) · "Pharmacy" reads **Sanjeevni** (06:51) ·
the File button goes straight to the stamp, as today's PDF button, with the phone's own picker between (09:01). The numbers behind it:
`S820_SCANNER_ANALYSIS.md` (485 scans: pharmacy 7 in 10 clean; clinic half and NK a quarter saved as the whole photo — the A4 papers).

The build is **OPUS's**, a fresh Scan App chat, `BUILD_NORM_v1`. Nothing here is built; nothing live changes until his switch.

## 1 · Decisions (made; not for his review)

1. **A NEW file, `/root/assetapp/scanner_full.js`, beside the old one.** `scanner_widget.js` b936f0f3 stays byte-for-byte: it serves
   SEVEN surfaces (intake + renewals + R&M in the scan app; staff_ledger, finance_app ×3 pages, surgery_cases in finance —
   `doctor_core.WIDGET_SURFACES`). The new file is loaded by the intake only, behind a switch; the other six run as today. No PLANNED
   line is needed for them because their file does not change; the close tells the parent all the same (D646 spirit).
2. **The same mount contract.** `scanner_full.js` reads `window.SCANNER_CONFIG` exactly as the old file does (`uploadUrl`,
   `fileField`, `uploadFields` incl. `lane` / `challan` / `summary` / `bill_month`, `nameBase`, `backUrl`, `slipJsonUrl`, `cvUrl`,
   `expectAspect` / `expectLabel` / `expectTol`, `blurMin`), posts the same multipart upload, shows the same stamp slip. The
   server side (`intake_scan_submit`, the S441 queue's doors, the duplicate checks, the reader) is NOT changed.
3. **Copied, not re-invented:** the OpenCV helpers (`cvFindQuad`, `quadFromContours`, `quadFromPaper`, `cvWarp`, `cvUpright`,
   `autoDetect` as the second opinion with `arOK`), the blur stop (`sharpS618`, `blurRefuseS618` with `blurMin`), the upload
   queue and stamp rendering (S441 `enqueue` / `enqueueFile` / `pump` / `renderStamps` / retry on `online`) and the PDF assembly
   are lifted from `scanner_widget.js` as they are, under the same names. The kit's proof compares each copied function's text
   to the old file's (byte-equal, less indentation) so nothing proven is re-written. New code is the screen and its flow only.
4. **Switches, on his Switches card (switches.py, the one card — his standing rule):**
   - `scan.v3` — the new scanner on the intake (default OFF at install). Off → today's page, untouched.
   - `scan.v3_auto` — auto-capture (default ON when v3 is on); off → the shutter button only.
   - `scan.v3_old_link` — "Purana scanner" link on the new camera for the first week (default ON); it opens today's page.
5. **Page size: none chosen, ever.** The lane's `expectAspect` hint stays as the second opinion only (it is the 1:1.41 of every
   sheet). The live finder follows whatever paper is there — landscape half-sheets (most Sanjeevni bills) or portrait A4.

## 2 · The intake page (asset_register.py `intake()`), under `scan.v3`

- The card's order: the lane/month line first ("Clinic bill · December 2026 — mahina badlo"), then "Yeh kaagaz kiska hai?" with the
  lane grid. Lane label **Sanjeevni** for key `pharmacy` (the key, the lane in the database, Sanjeevni's readers: unchanged; only
  the word on the button, the lane line and the stamp slip). Personal expense → Dr MK / Dr Bhawna as today, then the camera.
- **A lane tap opens the camera** (sets `intake_lane` as today, then calls `scannerFull.open()`); no "Open camera" button, no
  challan / summary buttons on the card. The old `_challanSet` / `_summarySet` / `_laneLine` page functions stay and are what the
  camera's chips call — so `uploadFields.challan` / `summary` behave exactly as today (one cancels the other; both reset after Save).
- v3 OFF → the page renders as today, byte-for-byte (the switch is read server-side; the old widget is loaded).

## 3 · The screens (the mock-up, screen by screen)

**A · Camera, full screen.** A fixed overlay over the page (the page's bars hidden), the video `object-fit: cover`, portrait, the
stream asked at 3264×2448 (as the cvScan path does today). Top-left: the lane pill ("Sanjeevni bill", "· challan" / "· summary" when
set). Top-right: **📄 File** and **✕ Band** (Band closes the overlay back to the card; pages in the stack are kept and asked about:
"N page bina save ke — chhodein?"). Under the pill: the chips **📄 Challan hai?** and, on the Sanjeevni lane only, **📋 Summary hai?**
(orange when on). Hint line under them. Bottom: the stack (bottom-left, with its green count) or, while empty, the **🖼 Gallery**
tile; the round shutter (centre); **💾 Save (N page)** (bottom-right, green) once a page exists.

**B · The live outline.** Every ~150 ms a 360-px frame (CV_LIVE) through `cvFindQuad`; the quad drawn on a canvas over the video:
yellow dashed while it moves, **red dashed with "Thoda peeche — poora kaagaz dikhao" when any corner is within 3 % of the frame edge
or outside** (no capture in that state, auto or manual — the manual shutter says "Pehle thoda peeche"), green solid when steady.
"Steady" = every corner moved < 1.5 % of the frame width over the last 1.2 s. Not found: "Thoda hilao… kinare dhoondh raha hoon".

**C · Capture.** Auto (`scan.v3_auto` on): steady for 1.2 s → the ring fills (1.6 s) → capture; the shutter button always captures
at once (when not red). The full-resolution frame → `cvFindQuad` at CV_DETECT → `cvWarp` + `cvUpright` → `blurRefuseS618` (a
blurred page is refused with today's words and a retake) → the page drops into the stack (the flash, the slide to the corner, the
count). The camera stays open; hint "Page N aa gaya — agla page rakho, ya Save". When the full-resolution finder fails but the live
outline was green, the live quad (scaled) is used; when both fail, the whole photo is kept and the page is marked "poori photo —
Adjust se kaato" in the review (today's behaviour).

**D · Save from the camera.** `💾 Save (N page)` = today's `camsave`: the pages into one PDF, `enqueue`, the queue uploads with
retries, the stamp card over the camera (big number, "kaagaz par likho", N page · lane · time), the chips reset, the camera already
on the next paper. A duplicate verdict shows as today (red card, "Yeh bill pehle scan ho chuka — wahi number likho").

**E · Review (tap the stack).** Header "‹ Camera · N page"; the grid of pages with numbers; tap one → the tool row **Kinare ·
Ghumao · Phir se · Pehle · Hatao** (corners = today's adjust stage with the loupe, on the page's source photo; rotate 90°; retake
= back to the camera for that slot; move earlier; delete). Above Save: the same two chips. **💾 Save karo — N page, ek bill**;
**＋ Camera se** / **🖼 Gallery se**. Drag-to-reorder is not built (the mock-up's "Pehle" button is the reorder).

**F · Gallery.** `<input type=file accept="image/*" multiple>`: each picture through the same `autoAddCV` road → a page in the stack.
**G · File.** `<input type=file accept="application/pdf,image/*">`: the phone's picker; the file → `enqueueFile` → the stamp, as
today's PDF / file button; the camera stays.

Staff words exactly as the mock-up (Roman Hinglish); the owner's login sees the same screen (the staff screen is the screen).

## 4 · Kits

- **K1 `scanner_full.js` + the intake under the switch** (`asset_register.py` intake(): the switch read, the card's two orders, the
  lane label, the lane-tap open; `switches.py`: the three switches; the new file served at `/scanapp/static/scanner_full.js?v=`
  by the same route style as `scanner_widget_js`). Installed OFF. Nothing a staff member sees changes at install.
- **K2 (after his look at the live screen with the switch on for his login only):** any wording he changes — the mock-up's rule:
  his edits are followed line by line.

Files read whole first (drift): `asset_register.py` 421aaeac (S1729, written once — the intake section 3591–3760), `switches.py`
690fce30, `scanner_widget.js` b936f0f3 (the source of the copied functions). No other project's file.

## 5 · Proof before the publish is named

1. **The copied functions byte-equal** to `scanner_widget.js`'s (a script lists each function's text from both files).
2. **A jsdom execution walk with a camera stub** (the item carried from S789): `getUserMedia` replaced by a made-up stream of
   drawn frames (a landscape half-sheet; a portrait A4 that first overflows, then fits; a blurred page; nothing on the desk); the
   walk proves: red + no capture while off-frame; green + auto-capture when steady; the manual shutter refused while red; the
   blur refusal; the stack count; Save → one multipart POST with the same fields today's Save sends (compared field for field
   against the old widget driven through the same stub); the chips set and reset `uploadFields`; Gallery and File roads; Band
   with pages. OpenCV.js runs in jsdom with a WebAssembly-capable node — if the box lacks node (F-2490, S1679's lesson), the
   walk runs on the PC in the device VM and the installer does NOT run it (it checks the file's hash and the page only).
3. **The intake page walk (python, the real app on a made-up root):** v3 off → the page byte-equal to today's; v3 on → the card
   order, the Sanjeevni label, no Open camera button, the new script tag; the four logins; the challan/summary doors unchanged.
4. **Real photos:** before the switch goes on for staff, 10 photos of NK and clinic A4 bills from Shavez's S21 FE (he sends them
   to the Scan App chat's Drive folder, not through the chat) are run through `cvFindQuad` on the PC: the found quads drawn and
   looked at by a sub-agent; the corner-inside rule tuned on them. This is the one thing needed from him before staff use.
5. Controls: the old widget through the same stub (no red state, no auto-capture) → the new walk red; a mutant with the
   off-frame rule removed → red.
6. `check: crawl` (the intake and the new static address) + the doctor's scan-widget check extended to the new file (tell the
   parent: a second row for `scanner_full.js` in `WIDGET_SURFACES` — the parent's file, a line on the board).

## 6 · Roll-out (his switches, his word)

Install OFF → `scan.v3` on for his login only (the switch's `for` field, as `desk.mobile` has) → his look on the phone → K2 if
wording changes → ON for reception → a week with "Purana scanner" one tap away → the link off → later the same file offered to
renewals and R&M by their own switch keys (the finance app's five surfaces are the parent's call).

*S820 · the Scan App chat · Fable 5.1 · the plan for an Opus build; the mock-up v5.1 is the specification.*
