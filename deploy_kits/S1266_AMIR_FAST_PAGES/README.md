# S1266_AMIR_FAST_PAGES — Amir's pages fast (Sanjeevni session 687, 13-Dec-2026)

His word 16:01: "if Amir's issue can be fixed, then go ahead." Analysis: `claude/S687_AMIR_SLOW_PAGES.md`.

Measured live 15:45–16:03: Amir's step pages 0.5–0.8 s warm, **6–11 s** on a cold hit; his stock board 5.7 s cold. Cause: the stock-check
report every one of his pages needs (`stock_app._report_cached` → `_pad_report_data`, ~20,000 small reads) was kept inside ONE gunicorn
worker (the service runs two), for 600 s at most, thrown away on every Marg feed — and `_pad_family` ran before the cache was even asked.

- `finance/stock_app.py` 5d83a852 → 636b6148: one block appended. `_report_cached` keeps the SAME report (same function, same input stamp,
  same root, same 600 s bound) in `/root/finance/_cache/report_cache_s1266.db`, shared by both workers; any fault there → the old road.
  `amir_stage`, `amir_day` and every page are untouched.
- `finance/report_warm_s1266.py` (new): every 2 min 08:00–21:58 (cron `# S1266_AMIR_FAST_PAGES`) builds the report before he asks.
  Opens finance.db READ-ONLY; logs only when it builds (`/root/finance/logs/report_warm_s1266.log`).
- Expected: his pages ~0.1–0.2 s, no multi-second stalls; other finance pages no longer queue behind his.

Walk 11 cases in the device VM (10 on the server: C9 runs Amir's day syncs, never there); the old file 7 red (6 on the server); mutants
m1 C5 · m2 C6 · m3 C7 · m4 C8 · m5 C11, each a unique red. Every probe a fresh process (a fresh worker), its own database copy, pushes stubbed.
Rehearsed on a made-up server: dry · install · again (ALREADY INSTALLED) · undo · drift (stops at [2/6]) · forced red at [4/6] and [5/6] (put back).
Switch `/root/finance/_off/S1266_OFF` (or ALL_OFF) → the old road exactly. Undo: `bash /root/deploy/repo/deploy_kits/S1266_AMIR_FAST_PAGES/undo_s1266.sh`
