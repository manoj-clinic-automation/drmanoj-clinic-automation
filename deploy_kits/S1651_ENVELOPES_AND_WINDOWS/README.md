# S1651_ENVELOPES_AND_WINDOWS — Scan App S786, 26-Dec-2026

**What it does (C9 · C11 · C12 of `S780_STATIONERY_REVIEW.md`):**

- **C9 — the X-ray envelopes counted right.** Each X-ray study's size is its **newest** `xf_study` row, as the parent's
  `xray_film` reads it (the old reader took every size a study ever had: on the 26-Dec copy, 4 slips of the last 30 days
  counted large that are small now). A slip whose studies have no size is counted **small** and said, never dropped. A Free
  X-ray (no slip; the desk's answer or Check karein's "free X-ray") is one small envelope. On the count's own day, the count's
  moment (`stationery_count.ts`) cuts the day by `slip.logged_at`: X-rays after the count are counted, those before are not;
  a count entered for a past day cuts at that day's end, as before.
- **C11 — one 30-day window.** "Last 30 days" is `day > today − 30` on every reader; the four that took 31 days
  (Used a month on the list, NK books given, booking slips used, the history's "Went out") now agree with the rest.
- **C12 — the envelope history's "In stock now" = the page's**, with "less N X-rays since dd-mm" (and, when they happen,
  "N without a film size, counted small", "N free X-rays"). Live before the kit: history 277 / 386, page 237 / 376.

**Files:** NEW `/root/assetapp/stk_env.py` (mounted last, from `stk_sets.mount`, one guarded block — if it cannot load,
everything runs exactly as before; the walk proves it with `--no-env`) · counted edits on pinned bytes:
`stationery.py` 4b37e1c0 (3: the two envelope calls pass the counts' moments; S1364's reader takes and ignores them) ·
`stk_sets.py` 2cdd8ffc (2: the window, the mount) · `stk_give.py` 777b0e90 · `stk_history.py` 2405bf7d ·
`stk_numbers.py` d4ac9c1c (1 each: the window). `stk_books.py` f1d01d35 and `stk_counts.py` 06072f94 must be unchanged.
Reads the parent's finance.db read only: slip, slip_item, xf_study, xray_noslip_answer, record_check, xray_filing (ids,
days, times). No data step, no switch, no new door.

**Install (the server):** `publish S1651` — or after the PC's publish:
`cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1651_ENVELOPES_AND_WINDOWS/install_S1651_ENVELOPES_AND_WINDOWS.sh`

**Undo:** `bash /root/deploy/repo/deploy_kits/S1651_ENVELOPES_AND_WINDOWS/undo_s1651.sh` (the `.bak_S1651_*` copies back,
`stk_env.py` moved aside, the scan app restarted).

**Proof:** `walk_s1651.py` 20/20 with the kit's files; 10/10 without `stk_env.py` (as before, the page whole); the live files
(the control) 17 red; 8 mutants red (one equivalent mutant noted and replaced). `walk_s1649` 15/15, `walk_s1648` 15/15,
`walk_s1646` 39/39, `walk_s1642` 42/42 on the new files, the same as on the live ones. Reader on the real 26-Dec finance copy
(device VM only): last 30 days small 128 → 132, large 32 → 28; since 15-12 small 40, large 10 (= the live page).
Rehearsal on a made-up root: see the close report.

**check:** none — no new door; the stationery page and history doors are already under the doctor's errors and crawl checks.
