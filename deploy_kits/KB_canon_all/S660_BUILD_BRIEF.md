# S660 — BUILD BRIEF (the owner's paper) — the NK Pathology chat, 08-Dec-2026

**What you asked:** build the discharge register page exactly as the mock-up you approved.

**What is now live (your publishes and server lines today):**
- **Your discharge register:** https://followup.dr-manoj.in/finance/lab/discharge — your login only. Pick a financial year (or any dates), Ayushman or TPA, "not yet paid only", or find a patient by name, IPD or UHID. Four tiles; three tabs:
  - **Register** — each admission one line; press **+** to see its lab visits (date, tests, amount, how it was matched). No bill numbers anywhere.
  - **Not yet paid** — patient-wise; the "in physical register? Haan / Nahi" column fills once the lab staff app is built.
  - **Matching report** — the lists to look through: 341 admissions with no visit found, 366 IPD numbers only in Labmate, 78 matched by name only.
- **Download Excel (this view)** — the same filters; one sheet per year and scheme, visits grouped under each admission, a Pending sheet per year.
- Every figure was checked against the database at install: 2023-24 360 admissions · 2024-25 431 · 2025-26 409 · 2026-27 366.

**Test names on the visits:** shown from Labmate's own description where it gives one (e.g. "HB,TLC,DLC", "LIVER FUNCTION TEST"); the rest still show Labmate's code. Two attempts to name them all refused themselves at the server check and put everything back — nothing was harmed. Naming the rest comes with K5, which reads Labmate's test lists in full.

**What comes next (session 661, Opus):** K3 — the lab staff app; mock-ups of its two Hindi screens first, for your look.

**Waiting on you:** nothing new. Unchanged: your web vendor's three fixes; the Labmate "other ref no." rule for the lab staff.

**Publish:** `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat` (records only; nothing follows it).
