# S1240_GAADIYAN_PUC_SERVICE — the buttons on Darpan's 'गाड़ियाँ' card (the Scan App's session 679, 12-Dec-2026)

K2 of the gaadiyan plan (S678_DARPAN_GAADIYAN_PLAN.md) · his 'build' 20:42 · D1370 · D1371 · PLANNED planned_S678_gaadiyan.

- **PUC:** under each PUC ending, "नई तारीख (कब तक)" + **नया PUC बन गया**. The date must be after today and after the old PUC's date. The
  Renewals row is renewed (renewals_one.renew_item: the old row closed as history, a new row with the new date, source 'gaadiyan'); the line
  leaves the card. Darpan enters the PUC date only (D1371) — never insurance or RC.
- **Service:** under each service due, "मीटर (km)" + **सर्विस हो गई**. The Renewals row is renewed to today + its own 'every N months'
  (6 for a car's service); R&M's upkeep sync follows a renewed row. The km is kept. The bill is scanned at reception as before (its amount
  goes on the vehicle's job, by the owner — never on Darpan's screen).
- Every tap kept in finance.db (mj_gaadi_done) and shown on the owner's console door (/gaadiyan/api/owner) under 'Closed this week'.
- A row no longer open or not the card's: refused ('यह लाइन पहले ही हट चुकी है'); a second tap changes nothing.
- The card stays SWITCHED OFF until his tap.

File: `finance/month_jobs.py` 7e5295bc → TO (TO_PINS.md5) — three counted edits in S1239's block (the PUC row, the service row, the console's
closed list) + one block appended. Walk 29 cases (S1239's 22 + 7); the old file (S1239's) red (control); mutants m1 (a PUC date not after the
old one taken) · m2 (any row taken as a PUC) · m3 (km not in figures taken) · m4 (service renewed to today) each red.
Undo: `bash /root/deploy/repo/deploy_kits/S1240_GAADIYAN_PUC_SERVICE/undo_s1240.sh`
