# ESTATE CLEAN-UP ROADMAP — all four projects — a dated proposal, 16-Dec-2026

**Made by the parent's S720 (Fable) on the owner's word of 08:40 IST.** Reading only. **Each project's own chat owns its plan and its dates; this page only lays the four side by side so that they do not collide.** Sanjeevni's own plans (plan V2, its consolidation architecture plan) and NK's work of this morning stand as they are — nothing here replaces them.
All figures are from the 16-Dec bundle (03:22 IST), measured with one tool for every project: `D:\Downloads\ClaudeCowork\03_WORKING_PAPERS\S720\tools\chain_map.py`. NK's three files changed this morning (S1398, S1399) are newer than the bundle.

---

## 1 · WHERE EACH PROJECT STANDS

| Project | Code re-written on top of itself | The heaviest files | Stage |
|---|---|---|---|
| **The parent** | 103 pieces, 157 re-writes, deepest 6 | `records.py`, `owner_console.py`, `owner_notice.py`, the portal home, `xray_film.py` | Reviewed and planned today. Installs 16–27 Dec (`claude/CLEANUP_PLAN_AND_PROGRESS.md`). |
| **NK Pathology** | 38 pieces, 69 re-writes, deepest 9 (before this morning) | `lab_journey_web.py` 32 re-writes (9 deep) · `lab_masters_page.py` 18 (6 deep) · `lab_journey.py` 12 | Two files consolidated this morning (S719). Three files remain. |
| **The Scan App** | 88 pieces, 147 re-writes, deepest 11 | `rm.py` 43 (11 deep) · `stationery.py` 36 (9 deep) · `asset_register.py` 21 (7 deep) · `procroom.py` 13 · `licences.py` 9 | **Not reviewed yet.** |
| **Sanjeevni** | 247 pieces, 366 re-writes, deepest 12 | `scan_register.py` 60 (11 deep) · `amir_day.py` 43 (12 deep) · `order_rules.py` 41 · `purchase_app.py` 38 (7 deep) · `porders_s454.py` 24 · `order_flow.py` 15 · `order_today.py` 14 · `marg_billwatch.py` 13 · `darpan_kal.py` 12 (7 deep) — 34 files in all | Its own plan V2 and consolidation architecture plan are under way in its chat. |

## 2 · THE ONE RULE THAT SETS THE CALENDAR

**Only one project installs clean-up changes at a time** (his word, 15-Dec 21:09). Reviews and plans install nothing, so they can run on any day beside another project's installs. A project's ordinary work (Sanjeevni's plan V2 kits, a new page) is not clean-up and is not held by this rule.

## 3 · THE SUGGESTED CALENDAR

| When | Who installs clean-up | What | Model |
|---|---|---|---|
| **16–27 Dec** | **The parent** | Call Console speed · the common home frame · Shivani's and Alisha's homes · the folds · unused files · timed jobs (its own list) | Opus 5.5 |
| any day 18–22 Dec (no installs) | — | **The Scan App's review**, in the Scan App chat: the same measures, its own one page and build plans | **Fable** |
| any day before 28 Dec (no installs) | — | **Sanjeevni's consolidation architecture plan** finished and checked in its chat | **Fable** for the plan and its check |
| **28–31 Dec** | **The Scan App** | `rm.py` · `stationery.py` · `asset_register.py` · `procroom.py` · `licences.py` with `claude_reader.py` · the small ones · the old backup file out — about 7 installs | Opus 5.5 |
| **1–2 Jan** | **NK Pathology** | `lab_journey.py` (already at its line) · `lab_journey_web.py` · `lab_masters_page.py` — 3 installs; and its question whether five jobs need to run every 2 minutes through the night | Opus 5.5 |
| **3–11 Jan**, or when plan V2 is complete, whichever is later | **Sanjeevni** | Its folds in the order its own plan sets — about 14 installs. Suggested: one small file first to prove the method (`porders.py` or `order_today.py`), then the heavy ones | Opus 5.5 |
| mid-January | — | The whole estate measured again with the same tool; the numbers before and after, one page | Opus 5.5 |
| after the parent's step 14 | the parent | The Call Console's list taken straight from the server (a change of source, its own plan) | **Fable** for the plan, Opus 5.5 for the build |

NK and the Scan App may swap, and either may take a free day earlier, if the board shows no other project installing.

## 4 · WHEN FABLE IS NEEDED — the whole estate

1. The Scan App's review (one session).
2. Sanjeevni's consolidation architecture plan and its check (in its chat).
3. The plan for the Call Console's list from the server (the parent).
4. Any builder who must depart from a written plan stops and says so in one line.
Everything else — every build, every fold, every close, the re-measure — is Opus 5.5.

## 5 · THE SAME METHOD EVERYWHERE

- Measure first (`chain_map.py <file> --full`), read the file whole.
- **Before any fold, check which function is really in use** — a route, a list built when the app starts, or another file's saved copy may still hold an OLDER one (`S720_CLEANUP_BUILD_PLANS.md`, section C, step 0).
- One file a kit; no new feature in a clean-up kit; the pages saved before and compared after, character for character; `.bak` kept; a one-line undo.
- Two installs a day at most.
- Touching another project's file: a PLANNED line on the board first.

## 6 · WHAT EACH CHAT IS ASKED TO DO (told through the board, 16-Dec)

Keep **one live list of its own** in its own project knowledge, in the same shape as the parent's (`CLEANUP_PLAN_AND_PROGRESS`): the steps in order, the model for each, a suggested date, a status. At every open: say which step is next and on which model, **ask him to switch when the step needs Fable and the chat is on Opus**, and give the progress in three lines (done · today · remaining). At every close: update the list.

## 7 · FOUND ON THE WAY, FOR THE OWNING CHATS

- **Sanjeevni:** `/finance/amir` 1.6 s and `/finance/porders` 0.85 s from his login · eight tables over 2,000 rows with no index (`stock_snapshot` 32,151, `mi_run` 12,959, `s577_shelf_gap` 9,966 …) · 14 tables no code names.
- **Everyone on the finance app:** one request waits 1–2 seconds a few seconds after every five-minute mark (measured 08:10, 08:15, 08:20). The parent is finding the job; several five-minute jobs are Sanjeevni's.
- **NK:** five jobs every 2 minutes day and night (3,600 runs a day).
- **The Scan App:** `licences.py` re-binds one route four times; `asset_register_BACKUP_S158_pre_sso.py` sits in the live folder.

*ESTATE_CLEANUP_ROADMAP_2026-12-16 · a dated proposal, not a live list (D202): each project's live list is its own.*
