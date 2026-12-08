# S657 — BUILD BRIEF (the owner's paper) — the NK Pathology chat, 08-Dec-2026

**What you asked:** the discharge file by financial year, Ayushman and TPA apart, each admission collapsible with its pathology visits under it (matched on name and IPD), the pending payments per year patient-wise for the staff's check against the physical register — and then: why Excel at all, keep it in one database on the server and take Excel of any period from it.

**What came of it:**
- **A workbook by financial year** on your PC (`D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S657\AYUSHMAN_TPA_DISCHARGE_FY_v2.xlsx`): Ayushman and TPA tabs for each year, a pending tab for each year with a Haan / Nahi column, a summary. Every admission and rupee of the old file carried; formulas checked. It is now the **starting data** for the database, not the staff's working copy.
- **Labmate read on the server** (three lines you pasted; nothing printed but table names and counts): the bill table, the IPD field and the companies are understood. Staff typed the IPD a dozen ways and left it blank on a third of DTH bills — the server reads all the ways and marks name-only matches "check".
- **Found:** the server's Labmate copy has bills only for July–December 2023 and 2026. **2024 and 2025 are in old Labmate files on the lab PC** — fetched once at the start of the next session.
- **Decided (your words):** one database on the server is the record of admissions, bills and payments; Excel is only a download of a period you pick — each admission one line, its visits (date, tests, amount) under it, no bill numbers.

**What waits on you:**
- Drag `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S657\AYUSHMAN_TPA_DISCHARGE_FY_v2.xlsx` into the Drive folder of the old discharge file (the database's starting data; use this instead of last night's file).
- Publish: `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat` (papers only).

**Next (this project, session 658, Opus):** the old Labmate files to the server, the lab database, and the download page — shown to you as a mock-up first; one server line from you to install.
