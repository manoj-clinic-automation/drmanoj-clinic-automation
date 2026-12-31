# START HERE — SESSION 831 — written at the S828 close (the parent, Opus 5.6, full EOS), 31-Dec-2026 morning

**Project: Dr Manoj Clinic — Systems & Automation (the parent).** *Session 831 is RESERVED for the parent (session_next 832).* **Model: OPUS.** Do not stop him for a switch unless the work needs it (D1772).

**Counters at this close:** D1781 · F-2557 · kit (read `kit_next` at the take) · session 832. The board's live counters win.

**The open**
1. `OPEN_ROUTINE_v1_6` from the clone (the manifest's CURRENT row). First line of every reply: `PARENT chat · S831`. §4c the doctor (`https://followup.dr-manoj.in/finance/console/api/doctor?project=parent`, then `nk`, `sanj`, `scan`). §4d his For Claude list (`https://followup.dr-manoj.in/finance/tasks/api/state` → `lists[]` where `claude: true`; answer with `POST /finance/tasks/api/do {op:'my_reply', id, text}`). §4b the plan card: p15 next, the Help centre on hold.
2. **The day page** once a day (`python D:\Downloads\_kbtools\day_open.py --read`; run only when not today's, or after a publish).
3. **Pins:** S828's are all CONFIRMED by the 31-Dec bundle. Three of the parent's files carry other chats' later bytes: `expense_feed.py` 8d62ae1e and `group_revenue.py` 8b72a74e (NK S1748), `portal.py` 16f32977 (Scan App S1750); `darpan_home.py` 4eec3600 (Sanjeevni S1755). Read the newest bundle first (F-472): NK was still building on 31-Dec.
4. Work from `$HOME/s831` (`TZ=Asia/Kolkata`); remove it before the last call; the VM can be replaced overnight, so keep what matters in `03_WORKING_PAPERS\S831\`. **Never `git` in the device shell (F-2515). Never compile inside the repository — `PYTHONPYCACHEPREFIX` outside it (F-2535).** A database copy stays in the VM (D656). Read `kit_next` from the very version you write to.

## THIS SESSION'S WORK, in order
1. **His asks of the day first.**
2. **December's salary, from 1 January** — six steps on `https://followup.dr-manoj.in/register/salary`; go through the first with him. After the lock, read `https://followup.dr-manoj.in/finance/group/profit?m=2026-12`: December's staff lines should turn final after the 02:56 read (or his Re-read button), Arjun in thirds, Darpan 20,000.
3. **Reads owed:** (a) 'Leaving or staying' on S1753 — one question at 16:15 on a regular day, none at 19:00, none on a day she covers and punches (the Reception phone page's history); (b) Shavez's first balance ring (S1732); (c) the 29-Dec day check's two balance notes once the counter sheet is filled.
4. **NK's two for the parent (D1659):** the lab PC's Google Drive not running (amber); `/finance/api/lab/phone/put` crashed ×2 (doctor S2, project nk).
5. **F-2516** (the nightly's catch-up with the PC locked) · **F-2512** (`_health_state`'s Sunday rule) · Amir's phone alerts (no device subscribed — one line to Sanjeevni).
6. **Small, with the next kit that touches the file:** the Group boards' tabs take three rows on the phone; an open balance over 7 days as a `money-flags` doctor line; F-2511 (`walk_s1655.py`); OPEN_ROUTINE's next version carries D1772 (§4b point 2: a chat is not stopped to ask for a switch unless the work needs it) and names D1771 (Sanjeevni runs without an end of session; its live page is `claude/SANJEEVNI_NOW.md`).
7. The Call Console's next cut, only if the speed check still flags it.

## How the new parts work (so they are not rebuilt)
- **`expense_month`** is written only by `expense_feed.py` (02:56, and his *Re-read* button). A page never adds expenses up itself; a new expense = a new source in the feed, read from its owner's page. `expense_run` says which source failed; the last figures stand.
- **The staff map** is in the register: `salary_unit` (person → business), `salary_shared` (in thirds). A new person with no business shows as 'unplaced' on Net profit: ask him one word.
- **`/finance/group`** re-sums nothing (A-D166); `waiting()` names unread lab days on every board.
- **`stay_ask.py`** asks; `presence.py`, `phone_desk.py`, `cover.py` read its answer. Off: the switch on the Reception phone page, or `/root/finance/_off/S1747`.

## Carried (untouched unless said)
- The second reception phone as a check; S1620's BUSY lines; a once-only key per save needs a Fable plan first — don't build it. **The Help centre (p16/p17): HOLD — never raise it.**
- The Apps Script `dashboard/` mirror for the four mail guards of S804. Betadine sizes; Sceptre (ots:23); the 13 Hindi lines; the case pack's edits.
- NK's `ask_S756_parent_phone`; `planned_S818_website`; F-2379; "Arjundev"; F-2335; his PC from the Fold. F-2387 · D1539 · extra Sunday jobs · F-2152 · F-2268 · F-2229 · F-1848 · F-2135 · F-2431 · F-2499 (his wording for the tax page).
- `/root/deploy/s1631_acme_*.tgz`: delete after a clean renewal in February. His to delete: the `_to_delete_*` folders listed in START_HERE 809, and `D:\dr-manoj-git\_to_delete_S816\`.
- **His, on the card:** F-2472 (the ₹3,50,000); 5 licences without the current paper; 1a150 (the Doctor lines); 1a149 (`push_patient_mirror.py` key or retire).

**His standing words:** as START_HERE 828's, plus 30-Dec: "Arjun, cleaner shared, pravesh lab"; "Whenever she covers, she punches when she goes out. It is only the regular time she doesn't punch out."

**Standing rules:** as START_HERE 828's (D1708 – D1768), plus D1778, D1779, D1780. A loop that changes files is never piped into `head`.
