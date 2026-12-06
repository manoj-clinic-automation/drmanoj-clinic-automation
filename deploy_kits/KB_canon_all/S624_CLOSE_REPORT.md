# S624 CLOSE REPORT — the Scan App chat, 06-Dec-2026 (for the assistant; CLOSE_ROUTINE_v1, A17 kept; EOS-light)

**Connected:** `D:\Downloads`, `D:\dr-manoj-git`, `F:\ClinicBackup`; the device shell; the System Board; Google Drive and Gmail (read only); project knowledge; the Design artifact type.

| # | step | state |
|---|---|---|
| 0 | Numbers first | **DONE** — 624 at v3289 → 3290 (reserved); the close's pinned write at v3290 REFUSED (others had written); counters re-read at v3313 (whole — F-2019 b); D1273 · F-2019 at v3313 → 3314. No A-D, no kit, no reservation (S627, open, took V1 = S1120). |
| 1 | Archive | **DONE** — §S624 (v1.449). |
| 2 | Fault Register | **DONE** — §7.368 (v2.436): F-2019 CLOSED (own). |
| 3 | KB Register | **DONE** — H1, §S624 (no file; D1273). |
| 4 | Manifest + its four surfaces | **DONE** by the tool. |
| 5 | Runbook + START_HERE | **DONE** — §2C (v532); `START_HERE_SESSION_627` (627 open — V1 under way). |
| 6 | OWNER_TODO_LIVE | **DONE** — the Scan App ⭐0 / ⭐1 / ✅ for S624. |
| 7 | Live pins + row + canon sums | **DONE** by the tool (or by hand if the mount flakes — F-1940 family; said below). |
| 8 | The board | **DONE** — take; the close line `s624_closing` at v3314; READY, `_page`, `_claude_status` in one batch after placing. |
| 9 | The page's code | **Not touched.** |
| 10 | Papers | the brief, this report, `S624_VEHICLES_RENEWALS_PLAN.md` (new in canon), `S624_MOCKUP_NOTES.md` (working papers only). |
| 11 | New live files (A12b) | none. The mock-up canvas is an artifact (its link in the plan). |
| 12 | The publish gates | by the tool. |
| 13 | Publish | named to the owner. |
| 14 | Prompts | none. |
| 15 | Rules learned | F-2019: an ownership line in an entry point is checked against COMMON_START_HERE §3 before it is written. |
| 16 | The four numbers | drift `rm.py` 3 (read whole before V1 — S627's), `renewals_one.py` (read whole before V4); the rest as at S623; dead 0; stale 0; folders owned. |
| 17 | Told another chat | S627 (the Scan App's own, open) by `s624_closing` and START_HERE_627: V1 is theirs; F-2019. |
| 18 | Not done | V2 – V5; the first proofs of the 07-Dec bundle; F-2011; F-1956; his items on the board. |

**The build (close_build.py):**
```
FROM: KB_Register_v5_451_S622close.md · KB_History_Archive_v1_448_S622close.md · Fault_Action_Register_v2_435.md · HANDOFF_RUNBOOK_2026-12-06_Session622close_v531.md · live_pins_S622close.txt · START_HERE_SESSION_624.md
TO:   KB_Register_v5_452_S624close.md · KB_History_Archive_v1_449_S624close.md · Fault_Action_Register_v2_436.md · HANDOFF_RUNBOOK_2026-12-06_Session624close_v532.md · live_pins_S624close.txt · START_HERE_SESSION_627.md
Archive v1.449: prefix 3,768,477 B = KB_History_Archive_v1_448_S622close.md 926a6b61 PROVEN; 3,770,596 B 061ad4130493f9889220a9aec781d2ef
Fault v2.436: prefix 2,031,160 B = Fault_Action_Register_v2_435.md 88cedbec PROVEN; 2,032,364 B ff74fdabc1baf5960f4ce623486751e0
Register v5.452: 3,449,905 B c2c9a9dbd69e0dad68219735910e2881
Runbook v532: 567,610 B 87a903abc1984eeed446d488cd785e42
START_HERE_SESSION_627.md: 3,798 B 5dffdbfe49e5fb93271469ce0f522b5e
S624_BUILD_BRIEF.md: 1,598 B 6d472edc788d0069dde3dc5687c58f0c
OWNER_TODO_LIVE: 467,393 B a6571e2cba9d8dfd8f02b1c2d925f40e
```
