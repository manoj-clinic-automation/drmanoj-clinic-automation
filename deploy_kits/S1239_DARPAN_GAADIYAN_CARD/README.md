# S1239_DARPAN_GAADIYAN_CARD — Darpan's 'गाड़ियाँ' card in Devanagari (the Scan App's session 679, 12-Dec-2026)

His 'final' 19:43 12-Dec on mock-up v4 https://claude.ai/artifact/HgW88RiUnNPrFeGxXU61VB · D1370 · D1371 · A-D279 · PLANNED planned_S678_gaadiyan.

- One page https://followup.dr-manoj.in/finance/monthjobs/gaadiyan with four parts: the monthly check · PUC · service · repairs.
- The monthly check: one tap per vehicle ('सब ठीक ✓' / 'कुछ कमी'); the items show only on 'कुछ कमी', tapped red; a repair box.
  Cars (Carnival, Vento, Wagon R): 13 items, stepney and jack-paana on every car (his 20:24); scooty and bike: 7. Saved in S687's own check tables
  (the old Aaj line darpan.vehicle_check is answered by the same save); the saved card as the mock-up.
- PUC: from the Renewals row's own reminder (7 days by rule). Service: the vehicle's upkeep item on the Renewals list, 15 days before
  (assets.db read only). Repairs and shortfalls: one new table mj_gaadi_issue, open until 'ठीक हो गई' (Darpan) or Fixed (the owner).
- Doors for the parent's lists (next kit): GET .../gaadiyan/api/line · GET .../gaadiyan/api/owner · POST .../gaadiyan/theek (form or JSON).
- INSTALLED SWITCHED OFF (mj_setting gaadiyan.on): Darpan gets 'not started' and the old pages; the owner sees the preview and the switch.
- Not in this kit: the PUC new-date and service-done buttons (K2) · the Aaj lines (K3, the parent's files) · Namit's WhatsApp (K4).

File: `finance/month_jobs.py` 77a1b16d → TO (TO_PINS.md5) — one block appended. Walk 22 cases (a copy of finance.db + a made-up assets.db);
old file red (control); mutants m1 (a line raised twice) · m2 (switch on by default) · m3 (no service window) · m4 ('कुछ कमी' with nothing) each red.
Undo: `bash /root/deploy/repo/deploy_kits/S1239_DARPAN_GAADIYAN_CARD/undo_s1239.sh`
