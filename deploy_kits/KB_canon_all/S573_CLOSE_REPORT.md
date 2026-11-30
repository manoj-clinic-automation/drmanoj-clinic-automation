# S573 CLOSE REPORT — the parent, Opus 5.5, 30-Nov-2026 17:1x → 18:2x IST (for the assistant; CLOSE_ROUTINE_v1, A17 kept; full EOS — S1018 live on manojz)

**Connected:** `D:\Downloads`, `D:\dr-manoj-git`, `F:\ClinicBackup`; the device shell; the board (read whole once at the take); the delete grant for `D:\dr-manoj-git` (18:0x, this session only).

| # | step | state |
|---|---|---|
| 0 | Numbers first | 573 TAKEN (reserved; v2771 → 2772); kit S1018 (v2772 → 2773) with PLANNED / INSTALLED lines; at this close D1173, A-D188, F-1846 – F-1849, 574 reserved (v2778 → 2779); the CLOSING line (v2780). |
| 1 | Archive | `archive.md` (§S573) → v1.398 by the tool. |
| 2 | Fault Register | `fault.md` (§7.317: F-1846, F-1847 closed before placing; F-1848 OPEN; F-1849 closed by rule) → v2.385. |
| 3 | KB Register | `reg_h1.md` (v5.401), `reg_sections.md` (no `/root` pin; three manojz files; D1173; A-D188). |
| 4 | Manifest | `man_narr.md`, `close.json` by `mk_close_s573.py` from S571's, on its own S571 canon. No extra canon paper. |
| 5 | Runbook and START_HERE | `rb_section.md` from the CURRENT Runbook's (v480) §2A; `start_here.md` → `START_HERE_SESSION_574.md` (section 8 first; A0 the server half; A AF-43). |
| 6 | Pin list | the tool makes `live_pins_S573close.txt` (no new server row). |
| 7 | MD5SUMS_ALL / the gate | the tool, at `--place`. |
| 8 | Brief | `brief.md` → `S573_BUILD_BRIEF.md`. |
| 9 | OWNER_TODO_LIVE | `todo.md` (the code store tidies itself; the server half next; DONE S573). |
| 10 | Board | `_numbers`: TAKEN, S1018 PLANNED / INSTALLED, this CLOSING line; READY after placing. `_page` not written (nothing for him to do). |
| 11 | Project knowledge | `START_HERE_SESSION_574.md`, `S573_BUILD_BRIEF.md`, `S573_CLOSE_REPORT.md` (canon bytes); `START_HERE_SESSION_573.md` out. |
| 12 | Kits | `deploy_kits/S1018_KIT_ARCHIVE/` — placed; live on manojz by the file tools. |
| 13 | Publish | NAMED: `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat` (the S573 records + the kit; nothing follows on the server). |
| 14 | Memory | the background pass. |
| 15 | Loose files | `03_WORKING_PAPERS\S573\` owned; the VM's `$HOME/s573` removed; the repository root's `D:\Downloads\margsync\_config` folder to the backlog (F-1848's neighbour, START_HERE 574 B). |
| 16 | Not done | the first nights' proof (01-Dec ZIPPED, 02-Dec removal) · the server half (D1172) · AF-43 · F-1848 · F-1817 his look. Sanjeevni told: its old kits are archived too (its next open reads `KIT_ARCHIVE_INDEX.txt`). |

**The build (close_build.py):**
```
FROM: KB_Register_v5_400_S571close.md · KB_History_Archive_v1_397_S571close.md · Fault_Action_Register_v2_384.md · HANDOFF_RUNBOOK_2026-11-30_Session571close_v480.md · live_pins_S571close.txt · START_HERE_SESSION_573.md
TO:   KB_Register_v5_401_S573close.md · KB_History_Archive_v1_398_S573close.md · Fault_Action_Register_v2_385.md · HANDOFF_RUNBOOK_2026-11-30_Session573close_v481.md · live_pins_S573close.txt · START_HERE_SESSION_574.md
Archive v1.398: prefix 3,567,900 B = KB_History_Archive_v1_397_S571close.md bd770616 PROVEN; 3,571,324 B a56c1f671fa6f0525eb97ea1ead7aa41
Fault v2.385: prefix 1,889,326 B = Fault_Action_Register_v2_384.md 3a7bef25 PROVEN; 1,892,218 B ba770d04ed2d1a9724d60306c1118b36
Register v5.401: 3,136,548 B 3a450939a226207b08982656452a8b50
Runbook v481: 497,152 B de6cb7cfd9a8350a40807c9e67714a60
START_HERE_SESSION_574.md: 6,350 B e9c92974053a7fb12439285dd59c8368
S573_BUILD_BRIEF.md: 1,372 B 43c89a235bf082ae945079819bc34ac2
OWNER_TODO_LIVE: 421,594 B c13f395dc077b20e6abb3fe14e9f197b
```
