# S736 — CLOSE REPORT (the parent, Opus 5.5, full EOS) — 18-Dec-2026 17:21 → 21:0x IST

**Connected:** `D:\Downloads`, `D:\dr-manoj-git`, `F:\ClinicBackup`, the device shell (`$HOME/s736`); the System Board; the built-in browser (the owner's login; Darpan's, signed in by the owner, 20:00 – 20:25, reading only). No credentials typed.

| # | step | state |
|---|---|---|
| 0 | Numbers first | **DONE** — v4670 → 4671: D1538–D1540; F-2313–F-2316; 738 RESERVED (session_next 739). |
| 1 | Parts | **DONE** — `mk_close_s736.py`, on top of the S734 close. |
| 2 | Build | see the build log below. |
| 3 | KB Register | H1; §S736 (five files DECLARED-PENDING; D1538–D1540). |
| 4 | Archive | §S736 appended; prefix proven by the tool. |
| 5 | Fault Register | §7.477: four closed, one open. |
| 6 | Runbook | §2A: item S736 inserted; the take line → 738; pins line; held-close line. |
| 7 | Entry point | `START_HERE_SESSION_738` (supersedes 736's). |
| 8 | Brief | `S736_BUILD_BRIEF` (three places). |
| 9 | OWNER_TODO | the parent's ⭐0 refreshed; ✅ DONE AT S736 added. |
| 10 | Manifest | narrative + rows + status + end line, by the tool. |
| 11 | Pins | `live_pins_S736close.txt`, by the tool. |
| 12 | Kits | three, published, installed, read live. |
| 13 | Publish gates | `.gitignore` test + the number gate, by the tool. |
| 14 | Board | one batch: `s736_ready`; this chat's own lines deleted (A-D263); plan step p12 moved to 19-Dec. |
| 15 | Project knowledge | entry point, brief, close report, the checklist v4 by file; the superseded ones out. |
| 16 | Publish named | `D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat`, or `publish` in Termius — records only, nothing follows it. |
| 17 | What was NOT done or not checked | **No save of Darpan's home has been seen live:** the saves were walked on a copy; his own first use is tomorrow. The orthotic answer was tested with made-up data only. **A heavy weekday morning has not been measured after S1479;** the recorder covers it till 19-Dec 21:35. Why two jobs hold the lock for seconds was read in the code for one (`xray_match.py`), not for `order_rules.py`. The weights are read back on the box, but not yet after a restart of the machine. The 19-Dec bundle has not been read. The hand-over to Shavez was again not seen to its end. The salary flow was not touched. |

**The build (close_build.py):**
```
FROM: KB_Register_v5_560_S734close.md · KB_History_Archive_v1_557_S734close.md · Fault_Action_Register_v2_544.md · HANDOFF_RUNBOOK_2026-12-18_Session734close_v640.md · live_pins_S734close.txt · START_HERE_SESSION_736.md
TO:   KB_Register_v5_561_S736close.md · KB_History_Archive_v1_558_S736close.md · Fault_Action_Register_v2_545.md · HANDOFF_RUNBOOK_2026-12-18_Session736close_v641.md · live_pins_S736close.txt · START_HERE_SESSION_738.md
Archive v1.558: prefix 4,204,587 B = KB_History_Archive_v1_557_S734close.md a6d258f4 PROVEN; 4,207,547 B a1226c5f9a369b0b9a6ce26559e70819
Fault v2.545: prefix 2,289,973 B = Fault_Action_Register_v2_544.md 25d2bb01 PROVEN; 2,292,878 B bd42af5413b9592b3f8737b439c83d36
Register v5.561: 4,038,917 B 0091363552320d21c9537f2fdf37591f
Runbook v641: 683,764 B de73d00ed82b4142ea323473b3753145
START_HERE_SESSION_738.md: 7,764 B f24b9ad6b73c34a1c20c1246773504a5
S736_BUILD_BRIEF.md: 1,333 B 05f3e22aa7125b5d87b3ede9a192622d
OWNER_TODO_LIVE: 562,321 B f04fe3ad71849ac88d79464b4a6ea2d8
```
