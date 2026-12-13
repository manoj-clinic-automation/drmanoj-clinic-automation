# START HERE — SESSION 684 — the Scan App chat (RESERVED at the S683 close, 13-Dec-2026, morning)

*Written by the Scan App chat's S683 close (Opus 5.5, full EOS). The entry point of **the Scan App chat**. Custom instructions: `COMMON_START_HERE_PROMPT_v1_1`; the open `OPEN_ROUTINE_v1_1.md`; the close `CLOSE_ROUTINE_v1.md`; every kit `BUILD_NORM_v1.md`.*

## 0 · The open

1. **684 is RESERVED** — take it on `board/_numbers` as the first act (a short merge key, ifVersion = the version read).
2. **A write that moves a counter is pinned only to a version that came back from a READ of `board/_numbers`** (F-2125: S683's own retried write gave a version, S682 had moved `kit_next` meanwhile, and S1248 was taken twice). A claims-only merge may use any version; a counter never.
3. Connections · the day page (14-Dec nightly; run `day_open.py --read` only when the page is not today's) · the canon gate (re-read each FAILED line: F-1940) · the last publish landed.
4. **Pins — DECLARED-PENDING to the 14-Dec bundle:** `/root/assetapp/staff_jobs.py` 62747d09 · `switches.py` 037ef40d · `scanapp_home.py` 5351b445 · `licences.py` afb59173; THE PARENT'S `/root/portal/portal.py` 3cc83689 · `tile_grants.json` v56 cd58f026 · `/root/finance/aaj_duties.json` 85b575a7 · `aaj_seed.py` 95eef21a · `owner_console.py` d841c472. Confirm each against the bundle.
5. Messages. Open asks: **messages/scanapp_S678_sanj** (Sanjeevni — a server-side sender for Namit's WhatsApp, kind 'renewal'); messages/scanapp_S677_parent (licence alerts on his morning list); messages/scanapp_S683_parent (told: S1245's five files, and the walk rule A-D285).

## 1 · The state

- **Sukhveer's jobs (D1379) — installed, SWITCHED OFF** (setting `sj.on` absent). His switch is on the one Switches card: https://followup.dr-manoj.in/scanapp/desk/month#s551switches ('Sukhveer's jobs'). Switching on writes `sj.since` (nothing before that day is late). Sukhveer's list line and the owner's Needs-you line follow the same switch. Pages: /scanapp/staff-jobs (owner) · /scanapp/staff-jobs/mine and /ginti (Sukhveer, Devanagari). If he reports anything after switching on: `staff_jobs.py` is one file, read it whole (1 patch since).
- **The Switches card (D1380):** `switches.py` — every scan-app switch registered in `REGISTRY` (20 in 5 areas) or by `switches.register(key, area, label, what)` from the kit that adds it; the net lists any `.on` / `_on` / `.many` setting or code key not registered (as 'not yet described'). **Every new switch a kit adds MUST register itself** — the walk of that kit checks the card shows it. Finance switches for the same work: Darpan's `gaadiyan.on` only, read only, with its page.
- **Go to:** the owner's own pages in '5 · Yours only' (Licences & agreements, Sukhveer's jobs); a manager's licences link stays in 4.
- **Licences without a paper** (his 07:54 list, given in chat): 12 'missing' + 3 'still to add' — he scans them through the scan app; nothing to build.

## 2 · What to do (in this order)

1. **K4 — Namit's WhatsApp** (scooty / bike insurance, 1 month and 7 days before; Variety Stationers' number; no tap) — only when Sanjeevni answers messages/scanapp_S678_sanj. The job is the scan app's `renewals_one.py` daily run.
2. Anything he reports on Sukhveer's jobs or the Switches card once he switches it on.
3. Licence alerts on his morning list (the parent's answer); Yuvika's challan matched against the kept order; the PCs' details; warranties' months.
4. F-2106 · F-1956 · F-2011; the 12-11 duplicate slips.

## 3 · Before any kit

- `rm.py` — nine patches since a whole read: read whole and consolidate first. `procroom.py` 3 · `stationery.py` 4 · `scanapp_home.py` 5 (mounts only — read whole before any non-mount edit).
- A finance copy only under the device session's home, removed after (F-752). Rehearsals step by step (the device shell ends background jobs at each call).
- A walk that compares a console section compares what is DRAWN, and builds today's before and after the new (A-D285, F-2126).
