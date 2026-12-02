# S597 CLOSE REPORT — the Scan App chat, 02-Dec-2026 (for the assistant; CLOSE_ROUTINE_v1, A17 kept; full EOS)

**Connected:** `D:\Downloads`, `D:\dr-manoj-git`, `F:\ClinicBackup`; the device shell (one restart mid-session, 11:1x — the scratch survived); the System Board; the built-in browser (his login, read only — every kit read live after install); project knowledge.

| # | step | state |
|---|---|---|
| 0 | Numbers first | **DONE** — S597 at v3019; kits S1059 (v3020), S1068 (v3046, a first write refused), S1072 (v3063, a first write refused), S1077 (v3081); the close's at v3120 → 3121: D1233 – D1234 · A-D209 · F-1953 – F-1956; 605 reserved. |
| 1 | Archive | **DONE** — §S597 (v1.428). |
| 2 | Fault Register | **DONE** — §7.347 (v2.415): F-1953 – F-1955 CLOSED; F-1956 OPEN → the Scan App backlog. |
| 3 | KB Register | **DONE** — H1, §S597 (five pins DECLARED-PENDING; D1233 – D1234; A-D209). |
| 4 | Manifest + its four surfaces | **DONE** by the tool. |
| 5 | Runbook + START_HERE | **DONE** — §2C; `START_HERE_SESSION_605` (605 reserved). |
| 6 | OWNER_TODO_LIVE | **DONE** — the Scan App ⭐0 / ⭐1 / ✅ for S597. |
| 7 | Live pins + row + canon sums | **DONE** by the tool (or by hand if the mount flakes — F-1940 family; said below). |
| 8 | The board | **DONE** — one batch after `--place` (`_numbers` READY line); TAKE / PLACED / INSTALLED lines written as they happened; `s597_to_parent` (K4) at 12:1x. |
| 9 | The page's code | **Not touched.** |
| 10 | Papers | the brief, this report; the Book v22 (§29 R&M). |
| 11 | New live files (A12b) | `/root/assetapp/rm.py` (S1059 → S1077) and its `rm_*` tables in `assets.db`; slips under `uploads/rm_fuel/`; the four kits in `deploy_kits\`. |
| 12 | The publish gates | by the tool. |
| 13 | Publish | named to the owner. |
| 14 | Prompts | none. |
| 15 | Rules learned | A-D209; F-1953 (an installer's log check reads only the new server's lines); F-1955 (md5 read back on the PC before a committed file runs). |
| 16 | The four numbers | drift `rm.py` 3, `sorting_desk.py` 4, `asset_register.py` 5, `clinic_papers.py` 6 (both read whole at K1), `asset_machine.py` 1; dead 0; stale 0; folders `03_WORKING_PAPERS\S597\` owned; `$HOME/s597` device VM only. |
| 17 | Told another chat | the parent — K4 by `s597_to_parent` (built by its S601 as S1079); `renewals_one.py` read only, never changed. |
| 18 | Not done | the 03-Dec confirms; the first real refill (his or Shavez's); F-1956; his two R&M switches for Shavez. |

**The build (close_build.py):**
```
FROM: KB_Register_v5_430_S603close.md · KB_History_Archive_v1_427_S603close.md · Fault_Action_Register_v2_414.md · HANDOFF_RUNBOOK_2026-12-02_Session603close_v510.md · live_pins_S603close.txt · START_HERE_SESSION_597.md
TO:   KB_Register_v5_431_S597close.md · KB_History_Archive_v1_428_S597close.md · Fault_Action_Register_v2_415.md · HANDOFF_RUNBOOK_2026-12-02_Session597close_v511.md · live_pins_S597close.txt · START_HERE_SESSION_605.md
Archive v1.428: prefix 3,685,575 B = KB_History_Archive_v1_427_S603close.md a18db2e8 PROVEN; 3,690,454 B ffdb28cbf0495ed7ee4c44645d2546df
Fault v2.415: prefix 1,974,106 B = Fault_Action_Register_v2_414.md 7bb2faae PROVEN; 1,976,782 B 1194517ec0d43344b791c9d66a08a30c
Register v5.431: 3,335,044 B 50c106e93bbbcc2d641f4e090cb05109
Runbook v511: 541,342 B c498a9e27c01177ec33997c71f1c344b
START_HERE_SESSION_605.md: 3,912 B 34b2ce2b0b299ac4f79eb0002d28fad3
S597_BUILD_BRIEF.md: 1,594 B 4c00099e064e2b63a7523689a18dcb97
OWNER_TODO_LIVE: 448,911 B f75b8abe7586dff333793d740a175a2f
SCANAPP_SYSTEM_BOOK_v22_S597.md: 165,225 B 2d2bd25dc2aadc2c1fabb737c15dca21
```
