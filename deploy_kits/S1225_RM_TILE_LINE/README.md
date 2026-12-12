# S1225_RM_TILE_LINE — the portal tile's line (part 3 of 3, the Scan App's half)

Scan App, session 676, 12-Dec-2026. Mock-up v3 board 0 — https://claude.ai/artifact/Tu2kt6KQKyGKAzZFkLEKgR (FINAL, D1364) — and his
"Build here if possible" 06:38 IST. The portal's "Repair & maintenance" tile (kit S1224, the parent's files) carries one small line,
e.g. **2 unpaid · upkeep due 14-Dec**. This kit is where that line is read.

**What changes:** `GET /scanapp/rm/api/tile` → `{"ok": true, "line": "...", "unpaid": n, "due": "yyyy-mm-dd"}`.
- The same jobs the R&M page counts for that login: Dr Manoj whole; Shavez without the Dr MK personal entries.
- "N unpaid" (paid = a payment mode, a receipt paper, or the desk's own payment record — the page's own rule); the next recurring
  upkeep when it falls within 30 days ("upkeep due 14-Dec"), or "upkeep overdue" when it is past. Nothing to say = an empty line.
- Who: the quick log's own door — Dr Manoj; Shavez while rm.quick_on is ON (with R&M itself off for him: an empty line); nobody else
  (reception 403; not signed in → the sign-in).
- Read only: nothing stored, no table, no column, no setting.

**File:** `/root/assetapp/rm.py` 2206c95d (S1221) → TO in `TO_PINS.md5`. One counted edit (`make_s1225.py`): `block_s1225.py` before
the run section; `init` re-bound at load (F-2038) to add the address. K16 = "S1225".

**Proof (cloud workspace, a code-only pack, made-up 2031 rows):** walk 12/12 twice; control 9 red on S1221's file; 4 mutants killed
(Shavez past the quick log's door; Shavez counting the Dr MK jobs; no 30-day window; paid read from the payment mode alone, which
misses a receipt paper). The other kits' walks on the new file exactly as on S1221's (S1221 14/0 · S1223 15/0 · S1222 7/1 G1 · S1220
13/1 Q5 · S1213 15/0 · S1120 18/2 J2,R2 · S1059 53/2 U1,R4 · S1068 19/1 V2 · S1126 12 · S1131 5 · S1142 19 · S1077 17/1 P1 · S1124
14/3 O2,M3,X1 · S1150 18 · S1151 11 · S1153 13 — every red by design, as recorded at S1221). The live shape on a copy of the live
database at [3/6]. Rehearsal on a made-up root 11/11.

**One server line — with S1224 after it (the tile itself):**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1225kit /tmp/s1224kit && \cp -rp /root/deploy/repo/deploy_kits/S1225_RM_TILE_LINE /tmp/s1225kit && \cp -rp /root/deploy/repo/deploy_kits/S1224_RM_TILE /tmp/s1224kit && bash /tmp/s1225kit/install_S1225_RM_TILE_LINE.sh && bash /tmp/s1224kit/install_S1224_RM_TILE.sh`

**Undo:** `bash /tmp/s1225kit/undo_s1225.sh` — rm.py back from `rm.py.bak_S1225_2206c95d`; the tile then shows no line.

S1225_RM_TILE_LINE · Scan App S676 · 12-Dec-2026
