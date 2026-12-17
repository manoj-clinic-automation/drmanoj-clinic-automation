# START HERE — SESSION 731 — written at the S730 close (the NK Pathology chat), 17-Dec-2026

**Project: NK PATHOLOGY (the lab's chat).** Open in a fresh chat in this project, linked to manojz. **Model: Opus.**

1. **The open:** the CURRENT `OPEN_ROUTINE` — connections; **session 731 is RESERVED for the NK Pathology chat** (take it on `board/_numbers` by a pinned write as the first act). First line of every reply: **NK PATHOLOGY chat · S731**. Never run `git` in the device shell.
2. **Pins to confirm in the 18-Dec bundle or later:** `lab_journey` **391d6983** · `lab_activity` **d7d31afd** · `lab_finder` **ed29961a** · unchanged: `lab_door` e5ca54c6 · `lab_journey_web` e974c0f2 · `lab_bhawna` be5fe277 · `lab_masters_page` 8c07fb39 · `lab_critical` b6ce552d · `lab_collect` 66256b5c · `lab_staff` 8a26f7d6 · `lab_look` ad4af587 · `lab_alerts` 5eaef7a4 · `lab_staff_fast` 0b2fa3b9 · `lab_staff_push` 4747f00a. BLIND: `lab_reader` de9d69b8. The parent's: `portal.py` c5ba9e2a, `staff_home.py` 81e571f3.
3. **Read first:** the Runbook **§2N**, the Book **v16** §1 and §2.3.

## 4 · The work

**A · FIRST: the modules (D1509). His words, 17-Dec 18:15:** *"I want you to make a list of what all modules of NK pathology are available to all of us because now they are pretty stable. And then we will decide what modules Dr. Bhavna and I need because I find that many are missing features in Dr. Bhavna's portal for NK pathology. Some things are yet missing, such as what is the live status of today's payments, the cash and the UPI. And Dr. Bhavna cannot see what readings have been put in, at what stage the sample is."*

1. **The list, short and in plain words, for him to look at:** one row a module, one column a person (him · Dr Bhawna · reception · the lab · collectors and centres · DTH), a tick where it is open to that person **and a tile or card leads there**, a hollow mark where the page opens but nothing on that person's home leads to it. The last one is the likely cause of "missing". Sources: the Book v16 §1; `GET https://followup.dr-manoj.in/finance/lab/api/modules` (16 modules, `who` on each); the tiles really shown, from `portal.py`, `tile_grants.json` and `bhawna_home.py` in the newest bundle (the parent's, read only).
2. **He decides** which modules he and Dr Bhawna need. Every answer he can see: names and screens, no technical choice.
3. **Dr Bhawna's gaps, drawn first, then built on his word:**
   - **Today's payments, live:** cash, UPI, balance, patient by patient. Already there: `/finance/lab/statement` is open to her login and holds today's cash and UPI; her home shows only yesterday's total (`bhawna_home` → `money`).
   - **Readings put in:** for each of today's samples which tests have a result and the values, critical ones marked. The data is in lab.db (`lm_results`, 20 seconds after Labmate is saved); her `/finance/lab/report?k=` shows one report, nothing lists the day.
   - **The stage of each sample:** booked → in the lab → some readings in → all in → printed → OK → at reception → given; or at Agilus / MDC / Charak, with the day. `J.place_of` and the result lines know it; her desk shows only the unfinished ones in groups.
   - One page for the day may answer all three: each sample one card, stage, readings, money. Her pages are English, the look is `lab_look`.

**B · Then:** the DTH laptop (F-2263: its Drive opened by a person, then `S1420_LAB_DELTA_FAST`'s job signed again, with `python3 -B`) · Ranjit's and Sukhveer's pages read from their logins · Dr Bhawna's word on limits for CSF and other fluid counts · her report texts (D1435, mock-up first).

**C · NOT now — the "Tests and packages" master (D1502):** designed and drawn, built later, on his word only. All of it: project doc `claude/S730_TESTS_PACKAGES_MODULE_LIST.md`; the drawing `https://claude.ai/artifact/QCLs37HnppmLXpRdS7Am15` (its costs are wrong till redrawn, F-2279); its source `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S730\drawing\`. Kit S1432 is withdrawn. Open in it: a change of lab "only until" a date (proposed by Claude) · serum proteins ₹450 or ₹400 · Dr Bhawna on the Mantoux dose and 31 samples · the website logins (he is getting them; never in chat). Of his packages only his own 10 sets are unconfirmed.

5. **Waiting on people:** 14-Dec Lab No. 7, synovial culture at MDC, expected 17-Dec · 16-Dec Lab No. 2, culture in our lab, 18-Dec · 16-Dec Lab No. 10, a PAP smear: Dr Bhawna has given no day yet · 17-Dec Lab No. 6: FSH, LH, E2 not yet marked sent to Agilus at the close · Dr Bhawna: one alert, the PS sheets' first issue, one spoilt sheet.
6. **Rules:** Labmate never written; no patient-bearing file through the cloud workspace; no name in the repository; a staff login is used to READ only, nothing tapped in another's name; staff screens Hindi, his and Dr Bhawna's pages English; nothing on the parent's files without a PLANNED line; a kit is tested from its copy outside the repository (F-2247); keep chat short; no technical questions to him. A page where he decides is drawn first and shows only what is left (D1501). Costs: him and Dr Bhawna only (D1506). **He runs the publish on his PC** (`PUBLISH_ALL.bat`, his 17:43), then one line on the server.

*Written at the S730 close, 17-Dec-2026, 18:4x IST.*
