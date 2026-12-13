# S1274_AMIR_PROOF_SHARED — Amir's pages fast, part 2 (Sanjeevni session 687, 13-Dec-2026)

His word 16:01 (Amir's pages fast). After S1266 the live check at 17:04 still showed ~4 s once per worker: the spine proof table his stage
needs (`stock_app._s446_proof` → `_s524_table`, ~1.8 s in the VM, ~4 s on the server) is kept in `_S446_PROOF_CACHE` inside ONE worker for
300 s. The S687 VM profile had missed it because the VM had no spine (F at the close: a profile without the spine is not live-shape).

- `finance/stock_app.py` 636b6148 → 49687127: one block appended. `_S446_PROOF_CACHE` reads through to / writes through to S1266's side file
  (`/root/finance/_cache/report_cache_s1266.db`, table `pc`): the same key, the same (time, table) value, the same 300 s test.
- `finance/report_warm_s1266.py` 14633879 → 7fea4e13: also calls `stock_app.s1274_warm` (a read-only `amir_stage`; entries older than 150 s
  rebuilt) every 2 minutes. No new cron line.
- VM, today's data + the 25-Nov spine: a worker whose own caches ran out opens steps 1/2/5/7 in 0.10–0.13 s with no spine table built.

Walk 8 cases (7 on the server: P8 runs Amir's day syncs, never there); the old files 4 red (3 on the server); mutants m1 P3 · m2 P4 · m3 P5 ·
m4 P7 · m5 P2/P3/P6, each red. S1266's walk stays 11/11 on the new file. Switch `/root/finance/_off/S1274_OFF`. Undo: `bash /root/deploy/repo/deploy_kits/S1274_AMIR_PROOF_SHARED/undo_s1274.sh`
