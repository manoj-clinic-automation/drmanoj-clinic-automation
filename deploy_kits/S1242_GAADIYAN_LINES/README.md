# S1242_GAADIYAN_LINES — the lines on the lists for Darpan's 'गाड़ियाँ' card (the Scan App's session 679, 12-Dec-2026)

K3 of the gaadiyan plan (S678_DARPAN_GAADIYAN_PLAN.md) · his 'go' 21:08 · D1370 · PLANNED planned_S678_gaadiyan (the parent's files).

- **Darpan's list:** one line **गाड़ियाँ** right after Gaadi ki jaanch — e.g. "गाड़ियाँ — महीने की जाँच — आज भरनी है · PUC: वेंटो · मरम्मत: 1",
  Kholiye › to the card. Read from the card's own door (/finance/monthjobs/gaadiyan/api/line); hidden while the card is OFF.
- **Once he switches the card ON:** the old **Gaadi ki jaanch** line goes quiet (its SQL reads the switch) and **Kaagaz ki yaad** says nothing
  (its door reads the switch) — their work is on the card. While OFF both carry on exactly as today.
- **His console:** manoj.gaadiyan — "Darpan's vehicles: N open" (repairs and shortfalls Darpan reported, plus the month's check not saved
  by the 3rd); opens the card, where each line has ठीक हो गई (Fixed). 0 while the card is OFF.

Files (counted edits by make_s1242.py on the box's own bytes): finance/month_jobs.py c8200bff · finance/aaj_duties.json 5c3247bc ·
finance/aaj_seed.py 91c9d3ef → TO_PINS.md5. Walk 37 cases (S1239's 22 + S1240's 7 + 8); the old files red (control); mutants m1 (the line door
names no figure while OFF) · m2 (the old check line not quiet) · m3 (the line placed at the end) · m4 (Kaagaz not quiet) each red.
Undo: `bash /root/deploy/repo/deploy_kits/S1242_GAADIYAN_LINES/undo_s1242.sh`
