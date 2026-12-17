# START HERE — SESSION 732 — written at the S731 close (the NK Pathology chat), 17-Dec-2026, night

**Project: NK PATHOLOGY (the lab's chat).** Open in a fresh chat in this project, linked to manojz, **after the 18-Dec nightly (03:30)**. **Model: Opus.**

1. **The open:** the CURRENT `OPEN_ROUTINE` — connections; **session 732 is RESERVED for the NK Pathology chat** (a pinned write on `board/_numbers` as the first act). First line of every reply: **NK PATHOLOGY chat · S732**. Never run `git` in the device shell.
2. **Pins to confirm in the 18-Dec bundle:** `lab_journey` **391d6983** · `lab_activity` **d7d31afd** · `lab_finder` **ed29961a** · unchanged: `lab_door` e5ca54c6 · `lab_journey_web` e974c0f2 · `lab_bhawna` be5fe277 · `lab_masters_page` 8c07fb39 · `lab_critical` b6ce552d · `lab_collect` 66256b5c · `lab_staff` 8a26f7d6 · `lab_look` ad4af587 · `lab_alerts` 5eaef7a4 · `lab_staff_fast` 0b2fa3b9 · `lab_staff_push` 4747f00a. BLIND: `lab_reader` de9d69b8. The parent's: `bhawna_home.py` 9c65bf1c, `portal.py` c5ba9e2a, `staff_home.py` 81e571f3.
3. **Read first:** `claude/S731_MODULES_LIST.md` (project knowledge) · the Runbook §2N · the Book **v17** §1, §2, §5. **Then `lab_journey.py` WHOLE (drift 8), before any change.**

## 4 · The work: Dr Bhawna's modules, FINAL 21:53, 17-Dec (D1510 – D1514)

**The drawing is the contract:** `https://claude.ai/artifact/MRCY39XsWPzUCMk5eyy4VG` (13 screens; source `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S731\drawing\`, `gen.py` makes them). Ask him nothing it already answers. If Dr Bhawna wants a change he says it at the start.

**Kit 1 — her home + A and B (screens 1, 2, 3, 4, 5, 5b, 6).**
- *Home (1), the parent's `bhawna_home.py`: a PLANNED line first.* Five buttons with live figures; "pending from earlier days" and "older reports at reception" each open their own section; today's counts and earlier days' apart; Attendance and Sanjeevni cash open in place, closed at first; "to sign" goes.
- *Samples (2):* every sample of the day, two-line card, short test names, the whole card coloured by stage (in lab grey · readings yellow · printed blue · reception violet · given green), red edge = critical or urgent; five stage boxes = key, count and filter; the day before and after.
- *One patient (3):* readings in two columns, out of range first, short names; "PS: No / Yes"; the write box + "Send back to lab"; "Mark as signed (optional)" a small link (D1513); what happened, folded.
- *4* critical (Approve) and the reports she writes · *5* pending of earlier days · *5b* at reception, not collected, and find any old report · *6* PS: PSNK, PSDTH, give, used, spoilt.
- **The word "sheet" goes from the live pages too (D1514):** `lab_journey.py` "How many sheets?", `lab_journey_web.py` three lines of `ps_page`; "Lab / DTH" beside PS → PSNK / PSDTH on her PS page, her home's PS line, the day statement's foot — and that foot off reception's copy (D1511).

**Kit 2 — C (7, 8):** today's cash, UPI and total, patient by patient, older balances received, the day statement's button; the balance register; part payments. Saran as today, for her and him.
**Kit 3 — D, E, I (9 – 12):** bill changes and the day check · find a test or package, estimate, rates, packages, slips · DTH entries to complete, discharge register, corrections.
Until a part is live its button opens today's page.

**What the code holds already:** stages — `lab_bhawna.step`, `steps5`, `J.place_of`, `W._place(d, en=True)` · readings — `lab_bhawna.results`, `out_of_range`, `report_page` (`/finance/lab/report?k=`) · PS — the event `lab_handed` with value `ps`; `J.ps_state`, `ps_used_today`, `ps_spoilt_open` · money — `W.day_money(c, day)` (one sum with the statement; never a second) · balances — `/finance/lab/balances`, `balance_line` · send back — `lab_rep_check` kind `fix` (`report_api`), which the lab staff already see; "Back" on the desk is another thing, the event `sign_back`: one road, the first.
**Closed to her login today, to be opened for her:** the estimate, slip books (`may_rec`) · the day check, discharge register, corrections (owner only) · the morning list (`is_staff`). Give her rights of her own; never put her in `lab.staff.logins` or `lab.reception.logins` (phone alerts and the parent's homes read them). **No short test names exist yet:** a table of them, shown to him once in the kit's note.
**How:** the new pages in a NEW file mounted by `lab_door.py`, behind a switch (off = today's pages); her pages in English, the look `lab_look`. Shivani's seven pages and Sukhveer's two compared before and after, byte for byte but for the statement's foot. Walk, control red, mutants, the copy of the live lab.db (`live_look.py`), phone width, as ever. The speed: her desk took 1.7 s on 17-Dec; a new page under 0.5 s.

**After hers:** his own five · reception's C (English, without Saran) and E, the enquiry page · F, G, H assignable alone.

5. **NOT now:** the "Tests and packages" master and the package prices (D1502, D1515) — only on his word.
6. **Waiting on people:** 14-Dec Lab No. 7, synovial culture at MDC, expected 17-Dec · 16-Dec Lab No. 2, culture in our lab, 18-Dec · 16-Dec Lab No. 10, a PAP smear, no day given · 17-Dec Lab No. 6: FSH, LH, E2 not marked sent · Dr Bhawna: the PS given to the lab were never entered (in hand −16) · the DTH laptop's Drive (F-2263).
7. **Rules:** Labmate never written; no patient-bearing file through the cloud workspace; no name in the repository; a staff login is used to READ only; staff screens Hindi, his and Dr Bhawna's English, reception's C in English; nothing on the parent's files without a PLANNED line; a kit is tested from its copy outside the repository (F-2247); keep chat short; no technical questions to him. One kit, one publish, one server line at a time: `publish S####` from his phone, or `PUBLISH_ALL.bat` on his PC.

*Written at the S731 close, 17-Dec-2026, 22:0x IST.*
