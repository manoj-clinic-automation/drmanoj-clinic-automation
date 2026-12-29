# OPEN ROUTINE — v1.6 — one open for every project (v1 adopted at S357, 26-Oct-2026; v1.1 at the Sanjeevni chat's S680 close, 12-Dec-2026 — D1374; v1.2 after the parent's S697 close, 14-Dec-2026 — F-2172)

**Applies to all four projects — the parent (Systems & Automation), Sanjeevni (Pharmacy & Marg), the Scan App (Papers & Bills), NK Pathology.** It replaces the open halves of `START_HERE_PROMPT_v10` (Phase 0, §1.5, the cap and the tranche), `SANJEEVNI_START_HERE_PROMPT_v1_1` §4 and `SCANAPP_START_HERE_PROMPT_v1` §4. Everything that proved a thing in those routines is still proved here — once a day by one tool, not by every chat by hand.

**Why v1.5 (the parent's S774 close, 25-Dec-2026, the doctor plan's D4; the owner's ruling D1659).** The clinic doctor is one standard for every check and every finding of every project (`CLINIC_DOCTOR_PROTOCOL_v1.md`). An open that does not read the doctor's open findings for its own systems starts blind to what broke yesterday. §4c below is the rule. Everything else is v1.4 unchanged.

**Why v1.4 (the parent's S720 close, 16-Dec-2026, D1474; his word 08:33 IST).** A clean-up of weeks needs every session of every project to follow one plan, to say which step is next and on which model, and to prompt him when a step needs Fable. §4b below is the rule. Everything else is v1.3 unchanged.

**Why v1.3 (the parent's S715 close, 15-Dec-2026, D1456).** The packs page is done (his word 16:56: the 25 card shops, the card and ICICI passwords), so §2 no longer reminds him of it. Everything else is v1.2 unchanged.
>
> **Why v1.2 (after the S697 close, 14-Dec-2026, his 'proceed' 12:51 IST).** The weekly auditor's report lands about 07:20 IST on Monday. A parent open before that found only LAST week's report, so run 15's asks reached no session for a week (AF-49, F-2172). §4's Monday line now checks the report's date and comes back for it. Everything else is v1.1 unchanged.

**Why v1.1 (S680, 12-Dec-2026, his OK 20:31 IST).** He typed Sanjeevni's reserved work into the Scan App chat; that chat saw the overlap and did it anyway (F-2117). Nothing on the screen named the chat, and no rule said stop. §1b below is the rule; §2 also gains S663's tracker line (his 'Issues & ideas' box, 11-Dec). Everything else is v1 unchanged.

**Why v1.** The nightly's reports, the canon gate, the pin pass, the SSD mirror, the cold kit and the folder counts were being re-read at EVERY session's open — four chats, several opens a day, the same files. The owner (26-Oct): *"it does nighty backup rechecks at very session start, not the first one of the day."* The checks are not fewer; they are done once, written to one page, and read by every later open of the day.

---

**Why v1.6 (the parent's S809 close, 29-Dec-2026, D1736).** The owner writes issues for Claude on his Tasks page, in the list 'For Claude', with photos and screenshots (S1703). An open that does not read that list leaves his issues unanswered. §4d below is the rule. Everything else is v1.5 unchanged.

## 0 · Connections — before anything else

`D:\Downloads` · `D:\dr-manoj-git` · `F:\ClinicBackup`. Report exactly what is connected; ask for what is missing by name; never work around a missing store. The device shell works and `F:` mounts in it (since S354); the file-transfer tools read and write all three. Never run `git` in the device shell — read `.git\refs\heads\main`, `.git\refs\remotes\origin\main` and `.git\logs\HEAD` as files (F-511, F-947, F-1019). A database copy carries patients: it stays in the device VM (`$HOME\...`), never in the cloud workspace (D656).

## 1 · FIRST ACT — the session number

From the System Board `board/_numbers`, by a version-pinned write, taking what the board says (a RESERVED number for this project if the last close reserved one) and saying it in the first line (NUMBERS_PROTOCOL_v1). Read the clock before writing (F-510). A refused write means another chat wrote first: re-read, take the next.

```
https://claude.ai/artifact/EtwtRpK4nAbmY98KB4yijk
```

## 1b · Which chat this is — the first line, every reply (D1374)

**Every reply's first line names this project in capitals and the session**: `SANJEEVNI chat · S680`, `PARENT chat · S6xx`, `SCAN APP chat · S6xx`, `NK PATHOLOGY chat · S6xx`. **Before doing his ask, match it to the board's RESERVED lines and the ownership table (common prompt §3).** If another project owns it, reply ONE line — *"This is <project>'s work; please paste it in the <project> chat"* — and do nothing, unless he says **"do it here"**. Read-only work is no exception. A fault found in another project's thing is still minted here (one F-series) and named to that project's backlog.

## 2 · The board

Every message with `read:false`; the tracker (`tracker/<id>` where `seen==false` — set `seen:true`; reply / status on your own items; his 'next' is his pick of work — S663); every note on a `board/<item>` document (query `updated` since the last close). What belongs to another project is left for it, quoted. *(The packs-page reminder of D713 ended on 15-Dec-2026: done, D1456.)*

## 3 · THE DAY'S CHECKS — ONCE A DAY

```
python D:\Downloads\_kbtools\day_open.py --read
```

The page `D:\Downloads\_kbtools\DAY_OPEN_LATEST.txt` holds the day's checks. **If it is from today, written after the nightly ran (03:10, or its catch-up time), and no publish and no new bundle have come since: read it and go on.** Otherwise run the checks (about ten seconds):

```
python D:\Downloads\_kbtools\day_open.py
```

What it settles, in one page: the nightly's five reports (exist · clock time · verdict; older than 24 h = RED) · the publish landed (`main` = `origin/main`, the last commit's time) · the canon gate from inside `KB_canon_all` (count; a mismatch HALTS work, D172/D188) · the CURRENT pin list against the newest bundle (match | mismatch | DECLARED-PENDING | not in the bundle | BLIND) · the database copy's age · the SSD (the newest KB mirror with size and file count; the newest cold kit and whether it is DUE at 7 days; the briefs) · the loose files at each root against the nightly's count. **A RED on the page is the session's first work; a WARN is read and judged.**

**The first session of the day also does, and writes one line onto the page so later sessions skip them:** the measure of project knowledge (`project_info` — ~25k tokens, once a day, never between) with the never-cited percentage from `D:\Downloads\_kbtools\PAPERS.html` · what no store holds (anything only in project knowledge → `01_RESCUED_FROM_PROJECT_KNOWLEDGE\S###_RESCUE\`, hashed) · the cold kit when the page says DUE · the sweep of anything loose into `_to_delete_S###\` with a `WHY_SAFE.txt` · the pin-list mismatch reconciled if there is one.

```
python D:\Downloads\_kbtools\day_open.py --note "project knowledge 1,559,806 B of 2,000,000; never-cited 55%; nothing only in project knowledge; cold kit not due"
```

A later session of the day reads the page and its notes and does none of this again — unless it publishes (re-run after the publish lands) or a new bundle arrives (01:35).

## 4 · This project's entry point

Read the `START_HERE_SESSION_###` the manifest marks CURRENT **for this project** (several are CURRENT at once, one per project — F-384 is about the row, not the rule), then its build brief. Tier 0 only: the manifest (from the clone) · this routine · the Register · the Fault Register's last section (the four numbers) · the Runbook's section for this project (§2A the parent · §2B Sanjeevni · §2C the Scan App · the NK Pathology chat's entry point) · `OWNER_TODO_LIVE.md`'s sections for this project · any open incident. Tier 1 on demand; Tier 2 never without a waiver (D34). **On a Monday, the parent also reads the newest `claude/AUDIT_RUN_*` (the weekly auditor runs at 07:00 IST; its report lands about 07:20) and takes its *For the builder* lines into the session's work; its close answers each** (AUDITOR_SEED_v2 §6). **Check the report's date (v1.2, F-2172):** if the newest is not dated today, this open came before it — say so in one line, and read it as soon as it lands (look again after 07:30, and before the session's first build or its close, whichever comes first). If the Monday's first parent session has already closed without it, the next parent open of the week reads it first.

## 4b · The project's plan list — before any work (v1.4, D1474)

**When this project has a live plan list** — the parent's is `claude/CLEANUP_PLAN_AND_PROGRESS.md` in its project knowledge; the other projects keep their own in the same shape (`ESTATE_CLEANUP_ROADMAP_2026-12-16.md` §6) — read it straight after the entry point:
1. The first row that is not DONE (and not on HOLD) is the day's step.
2. **The model.** The step needs **Fable** and this chat is on Opus → one line, before any work on it: *"This step needs Fable — please switch this chat to Fable before I start."* The step needs **Opus** and this chat is on Fable → one line that he can switch to save usage; go on with whichever he leaves.
3. **Three lines to him, every session:** Done n of N · Today: the step and its model · Remaining, and the next date he is needed.
4. His own asks of the day come first; the list waits and is re-dated at the close — a slipped date is not a fault.
5. The close edits the list (status, dates) and the next entry point names the next step and its model.

**When his Command console's 'Clean-up plan' card is live** (the parent's step 1b), the list is read and written there through the card's own door, and his marks on it (Hold · Do first · a note) are read first. A departure from a written build plan, or a new plan, is Fable's: stop and say so in one line.

## 4c · The doctor's open findings — read before the work (v1.5, D4)

**Straight after the entry point and the plan list, every project reads the doctor's open findings for its own systems** (the owning project of each system is the common prompt's §3 table; the shapes are `CLINIC_DOCTOR_PROTOCOL_v1.md` §3–§4):
1. **Until the findings table is live (D5):** `https://followup.dr-manoj.in/finance/packs/errors/api` read as data (every row is a finding by the protocol's §7: a 5xx with a cause, a 400 crash, a 405 or a POST 404 on a page a staff login reaches today is **S1**), plus the day page's RED and WARN lines and freshness's STALE legs.
2. **Once the table is live:** the Doctor card's data on his console (`doctor_finding`, `state` open or treated, `project` = this project), newest first.
3. **An S1 on this project's system is the session's first work** — unless he waives it in one line. An S2 goes into the session's order; an S3 into the backlog. **A fault the doctor names in another project's system is the parent's to fix** (D1659): the owning chat reads it, builds nothing for it, and carries on with its own features.
4. The open says what it read in one line: *doctor: n open (S1 a · S2 b · S3 c) for this project; first work: …*.

## 4d · His For Claude list — read before the work (v1.6, D1736)

**Straight after the doctor's findings, every project reads the owner's For Claude list:**
1. `https://followup.dr-manoj.in/finance/tasks/api/state` read as data on the signed-in tab (the owner's login, `whoami` manoj). The list is the one with `claude: true` (its id is `claude_list` in the answer). Take its lines that are open and have no reply yet; each carries its text, its time and any photos (`pics` — open a photo only in a sub-agent; never into the main conversation).
2. **A line belongs to the project its words name** (the pharmacy, Marg, Darpan, Amir → Sanjeevni; scans, papers, bills, renewals → the Scan App; the lab, Labmate, Dr Bhawna's reports → NK Pathology). **The parent answers every line that names no other project.** A line another project owns is left for that chat.
3. **Answer under the line**: `POST https://followup.dr-manoj.in/finance/tasks/api/do` with `{op: 'my_reply', id: <line id>, text: '<the answer>'}` — his phone rings 'Claude answered'. The answer is short, plain English: what was done, or what the session will do, or the one thing needed from him. A line that becomes work goes into the session's order like any other ask; the line is closed by him, never by Claude.
4. The open says what it read in one line: *For Claude: n open for this project (m answered now).* No line → nothing said.

## 5 · The four numbers

Drift · dead · stale · folders — read from the Fault Register's last section and the day page; **a number over the line is the session's first work unless he waives it in one line** (drift ≥ 5 patches since a whole read; dead ≥ 3 in one file; stale ≥ 3 closes; a loose file with no owner). The owner is told the number, never handed the measuring.

## 6 · Then the work

In the entry point's order. Ask him which ONE item to start only when the open's work (a RED, a number over the line, his open question) is done — and ask in one line. The standing rules of the working protocol (the project's custom instructions) govern every reply.

---

**Carried from v10 / v1.1 / v1 unchanged, so they are not lost:** the nightly depends on manojz being awake (a catch-up run is a run; read the time, not the date) · a project-knowledge document can be hashed (F-503); a re-keying with no survivor is a transcription (F-504) · the assistant's browser works, signed in as whoever last used it (read `/finance/api/whoami` before an owner-only or staff-only page; it never types credentials for him) · computer control on manojz is click-only · the switches (`/root/finance/_off/ALL_OFF`, `/root/marg_ingest/OFF`, `D:\Downloads\margsync\_off\ALL_OFF.txt`, `D:\SendToClinic\_off\ALL_OFF.txt` — the medical PC's does not stop capture) · ClickUp is parked (D17).

*OPEN_ROUTINE_v1.5 · S774 · 25-Dec-2026 (v1.4 · S720 · 16-Dec-2026; v1.3 · S715 · 15-Dec-2026; v1.2 · after S697 · 14-Dec-2026; v1.1 · S680 · 12-Dec-2026; v1 · S357 · 26-Oct-2026) · the next version is written when the routine changes, by whichever project changes it, and every project reads the version the manifest marks CURRENT.*
