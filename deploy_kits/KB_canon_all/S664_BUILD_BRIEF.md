# S664 — BUILD BRIEF (the owner's paper) — the NK Pathology chat, 08/09-Dec-2026

**What you asked:** finish naming the tests on your discharge register; switch the lab staff app on; tell you what Labmate holds (results with units, print and reprint times, the user log); and design the whole sample-to-report flow for reception, the lab, Dr Bhawna, DTH and the collection centres.

**Now live:**
- **Your discharge register and its Excel** name each lab visit's tests from Labmate's own lists, grouped under the package billed (2,061 of 2,101 visits; 13 codes left unnamed out of 7,549 items): https://followup.dr-manoj.in/finance/lab/discharge
- **The masters page** shows a Labmate rate of ₹0 as "—", and it no longer counts as a difference (152 such items): https://followup.dr-manoj.in/finance/lab/masters
- **The lab staff app is switched on** for Ranjit and Sukhveer, with a "Lab" tile on their portal (the morning list, the discharge with its stamp number). The login is "ranjit"; the app now uses that name.
- The lab's backup restore test passed at 03:20.

**What Labmate holds (found this morning):** every result with its normal range, and units in the test list; when each report was first printed and last reprinted; a user log since March (who, which PC, what, when, with the bill's amount at that moment). It never records a report being handed over. **Most work is done under one shared login (AAR)**, so the log cannot yet say which person did what. Your booking-slip numbers are not in Labmate today. Details: `S664_LABMATE_DATA_FINDINGS` in the project.

**Designed with you (mock-up v5, your build basis):** https://claude.ai/artifact/46e4jNkwzZgwp2d2vVcKPW — the slip number gives the sample's origin; DTH has no money fields; reception confirms receipt and gives the Lab No.; lab OK / Not OK; one PS tap per report (only at the lab and the DTH lab); "given to reception" from the lab or "arrived" from reception; Dr Bhawna alerted for each sample, with tabs Desk & alerts · Snapshot · PS; your snapshot leads with late reports. The reception tests-and-packages section is planned (`S664_RECEPTION_BOOKING_PLAN`).

**Waiting on you:** tell me which Labmate box the booking-slip number goes into (after you ask the staff). Decide whether each staff member gets their own Labmate login.

**What comes next (session 665, Opus):** complete the lab database (results with units, print and reprint times, the activity log), make the lab PC send a fresh copy every 15 minutes and keep Google Drive running, then build the apps.

**Publish:** `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat` (records only; nothing follows it).
