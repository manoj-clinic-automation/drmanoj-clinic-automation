# S1263_PCS_FRESHNESS_LINE — the Clinic PCs page says whether each PC is up to date (Sanjeevni session 685, 13-Dec-2026)

His ask D1352 (10-Dec 06:05) and his OK on the wording 13:51. F-2099 (the page's hand-written facts went stale).
- THE PARENT'S `/root/finance/pc_kits.py` dcbc2f1c → TO (board `planned_S685_pcs`): an "Up to date?" line on each card —
  Medical (its own heartbeat: agent, kit files, internet; last night's kit check), Reception and Dr Manoj's PC (last night's
  check), Lab (its agent's version). The Medical kit label read from the kit itself; the stale Wi-Fi note corrected. Read only.
- Sanjeevni's `D:\Downloads\margsync\MargPull\pipeline_status.py` 31aad5e6 → TO on Dr Manoj's PC (placed by the file tools,
  backup beside it): the 10-minute report to the server also carries those facts (`pcs_fresh`). Nothing else changed.
Walks: page 13 cases (old file 13 red; mutants m1 P9 · m2 P2 · m3 P7 · m4 P10 · m5 P3 · m6 P13 · m7 P6 · m8 P4);
reporter 8 cases (old file 8 red; mutants p1 Q3 · p2 Q4 · p3 Q6 · p4 Q5). The fixtures are made up — no real number.
Undo: `bash /root/deploy/repo/deploy_kits/S1263_PCS_FRESHNESS_LINE/undo_s1263.sh`; the PC side: copy back
`pipeline_status.py.bak_S1263_31aad5e6` beside it.
