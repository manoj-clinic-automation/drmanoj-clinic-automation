# S1281_LAB_JOURNEY_INSTALL1 — install 1 of the NK lab journey (kits S1281 · S1282 · S1283 · S1284)

*NK Pathology, session 692, 13-Dec-2026. His "go" 21:17 on mock-up v6 (`46e4jNkwzZgwp2d2vVcKPW`, "all seems sorted out
now" 20:41); the plan `S691_NK_JOURNEY_BUILD_PLAN_v1` §1–§2. One install for reception + lab, live when he decides
(A-D265). No patient name or number in this kit.*

**What it builds.**
- **S1281 · the server** — `/root/finance/lab_journey.py` (NEW): reception's minimal entry (`lab_sample`), the match
  to Labmate by machine + date + Lab No. with the slip / IPD / receipt as the second check (`lab_match`: matched ·
  provisional · differs · wrong entry · waiting · not entered at reception), every tap of the journey (`lab_event`),
  the collection staff's balances (`staff_balance`), the pre-signed sheets (`lab_ps`), the slip books (`lab_book`,
  `lab_slip_cancel`) and the alerts (`lab_alert`). Due time = received + the longest test's time (the masters page's
  agreed time, else the keys card: CBC 2 h · LFT / KFT / Lipid 3 h · TSH 4 h · cultures 48 h · SRL by Labmate's report
  days), Urgent = half, after 18:00 → next morning 10:00. Alerts: due + 30 min → Dr Bhawna + reception; due + 1 h →
  the owner; a slip / IPD that differs → Dr Bhawna; a Req. No on a DTH indoor bill → the owner (red). The cron
  `# S1281_LAB_JOURNEY` runs every 2 minutes and does nothing while the switch is off. Labmate is never written.
- **S1282 · reception** (`/finance/lab/r`, Hindi with English field names): Samples — Lab / Centre | DTH (OPD · IPD
  paid · Ayushman · TPA), Lab No. suggested from the last one, the slip's origin on screen, Cash + UPI + Balance (never
  for DTH), Urgent with an indicative time; every row shows where the report is (लैब में / देर · छपी · रिपोर्ट आ गई ·
  दी ✓ to whom); "सही करें" on a slip that differs. Reports — hand-over by name (DTH → Sandeep, Surendra; Dr Mehta /
  Dr Bhatia → Vikki, Ranjit; Dr Anju → Alisha, Shivani; Lab counter → मरीज़; others in a list); a centre's balance
  onto that staff's account until paid at reception; a counter balance asks Cash / UPI / नहीं लिया. Slip books — the
  first number names the book; find a slip; a cancelled slip. Estimate greyed (kit 6).
- **S1283 · the lab** (`/finance/lab/pending`): the list by due time — देर हो गई · 30 मिनट में due · आज बाद में ·
  बाहर भेजे (SRL); "छपी नहीं" red, "छपी ✓" green, OK / Not OK only on printed rows; the report tab: "रिसेप्शन को दी"
  (+ PS); "PS खराब". The morning list gains the tab bar while the journey is on.
- **S1284 · the desk and his check** — `/finance/lab/desk` (Dr Bhawna, English): alerts, every sample in the lab with
  its timeline, sign (optional), differences; `/finance/lab/desk/ps`: in hand, the Issue button at 20, spoilt to
  approve, every PS used, the month. `/finance/lab/check` (the owner): the day's patients, reception vs Labmate, rows
  red / amber / green, the Ayushman sugar bulk only as a count.

**Files.** NEW `lab_journey.py`, NEW `lab_journey_web.py`; `lab_door.py` 95fb7a8b → TO (one mount block). The
morning list and the old reception / slips pages are NOT changed: while the switch is on, their routes are led to the
new pages from the mount (`lab_journey_web._wrap_old`). The parent's portal files are not touched.

**The switch.** `lab.journey.on` is not set by the install — staff see the old pages exactly as today, the owner
previews the new ones. Live on his word: `bash golive_s1281.sh on` (sets `lab.journey.on` = 1, `lab.journey.since`,
reception logins shivani · alisha · shavez, the desk login bhawna); `off` puts every old page back.

**Proof.** `walk_s1281.py` 19/19 through the real Flask mount with the live lab_staff / lab_reception / lab_discharge
on a made-up lab.db (the switch both ways · every entry and refusal · the six match states · "सही करें" · due times ·
the three pages · OK / hand-over / PS · hand-over by name and the balances · the tick once · the desk and the timeline
· the roles on the api · his check · slip books · Labmate unchanged) · `control_s1281.py` 15/15 mutants red ·
`live_s1281.py` on a copy of the live lab.db at [5/6], counts only.

**Install:** his publish, then the one line in the installer's header. **Undo:** `bash undo_s1281.sh`.
