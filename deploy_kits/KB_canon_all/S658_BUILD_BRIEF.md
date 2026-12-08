# S658 — BUILD BRIEF (the owner's paper) — the NK Pathology chat, 08-Dec-2026

**What you asked:** an analysis of all the lab data the server database needs now and what keeps it fed — the discharge Excel, the rate lists, the packages, the TAT sheet and the other lab Excels in the SHAVEZ folder, the website — and then to finalise it, with the previous session's plan, for the Opus session to build from.

**What came of it:**
- **The analysis** (`S658_LAB_DATA_POPULATION_ANALYSIS.md`): twelve tables, each with where it is seeded from, how many rows, what feeds it afterwards. Everything is reachable now except the 2024–2025 Labmate files on the lab PC (a signed job fetches them) and your new discharge workbook (your one drag into Drive). The TAT sheet is `OUTSOURCE LIST.xlsx` in the SHAVEZ folder. The website was read live: 35 packages, 5 profiles, 104 tests — and it disagrees with the May master in 15 places, including a ₹1 Fasting Blood Sugar and a ₹0 Albumin on the booking page.
- **The build plan, FINAL v1.2** (`S658_NK_BUILD_PLAN_FINAL.md`): nine kits in order — K1 the reader + old files, K2 the discharge download, **K3 the lab staff app** (morning list, UHID asked, discharge stamp), **K4 the reception app** (hand-over and counter taps), K5 the price/TAT/package masters, K6 your day page, K7 the month reports and the December pilot, K8 the agent, K9 the closing button. Every technical choice is made; you see mock-ups, wordings and priorities only.
- **Your rulings are in it:** Screen 4 ₹2,950; the website's individual rate list comes down; DTH pays the walk-in card; the typed DTH statements are not loaded (November and December are read once as the pilot comparison); receipt numbers only from 1 November 2026; admissions come from Labmate, the discharge Excel moves to the server once; the app asks for UHID.

**What waits on you:**
- Drag `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S657\AYUSHMAN_TPA_DISCHARGE_FY_v2.xlsx` into the Drive folder of the old discharge file (K2 reads it there).
- Your web vendor: take the individual rate list down; Screen 4 → ₹2,950; fix Fasting Blood Sugar (₹1) and Albumin (₹0).
- Publish: `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat` (papers only).

**Next (this project, session 659, Opus):** K1 — the old Labmate files to the server and the reader; then K2's mock-up for your OK.
