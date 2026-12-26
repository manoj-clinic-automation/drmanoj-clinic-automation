# S1657_LEDGER_SELFTEST_ADVANCES — F-2436, and the Loans view's corrected count

*The parent · S788 · 26-Dec-2026 · Opus 5.5.* `/root/staff_ledger.py` a2f0984b → TO_PINS.

1. **F-2436:** the selftest's advances checks (85 and SL6's two) read the old page at `?view=all`, where S1335 moved it; one new check reads S1335's one-person page when `ledger_advances.py` is beside the ledger. 343 checks, green with it and without it (it was red at 85 with it — that is why the nightly keeps the ledger's neighbours off its path, D1672).
2. **Found by the walk:** `loans_view()` set 'corrected entries not counted' (`reversed`) outside its loop — only the last person got the count, and with no tranche at all it raised `UnboundLocalError`, so S1335's page fell back to the old page. Now every person's count, and an empty ledger is quiet.

No route, rule or saved data changes. **No restart** — the service keeps its copy until its next restart; the nightly self-test (03:55, the Doctor card's `selftests`) reads the file new.

**Proof.** `walk_s1657.py` 3/3 (A: the fixed-clock selftest with `ledger_advances.py` importable, and S1335's page never falling back; B: without it; C: every person's corrected count + an empty ledger) — the live file 1/3 (CONTROL). `rehearse_s1657.sh` 10/10.

**check: selftests** (unchanged; it reads 343).

Install: `publish S1657` (Termius), or after the double-click: `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1657_LEDGER_SELFTEST_ADVANCES/install_S1657_LEDGER_SELFTEST_ADVANCES.sh`
