# START HERE — SESSION 767 — written at the S765 close (the parent, Opus 5.5, full EOS), 24-Dec-2026 IST

**Project: Dr Manoj Clinic — Systems & Automation (the parent).** *Session 767 is RESERVED for the parent (766 is NK Pathology's, 768 the Scan App's; session_next 769).* **Model: OPUS.**

**Counters at this close:** D1650 · F-2419 · A-D293 · kit 1594 (read it at the take) · session 769 (766 NK, 768 the Scan App). The board's live counters win.

**The open**
1. `OPEN_ROUTINE_v1_4` from the clone. The first line of every reply is `PARENT chat · S767`.
2. The plan card, from his login: `GET https://followup.dr-manoj.in/finance/console/api/plan`. 17 of 20 done; next p16 (FABLE, 25-Dec) with F-2365's plan, then p15, p17. p16 is NOT this session's work unless he says so.
3. Work from `$HOME/s767` (`TZ=Asia/Kolkata`); remove it before the last call. **Never `git` in the device shell.** No kit is tested inside the repository (F-2247, F-2269).
4. `_numbers` is read with `as_file` and looked at with a script; a number is READ from the document just fetched, printed, then written (F-2255, F-2411). The counters stand at its top, not inside `claims`. Messages between projects live in the collection `messages/` (e.g. `messages/scanapp_S763_to_parent_master_gaps`).
5. **Pins (F-2267):** the bundle first. **Pending to the 25-Dec bundle:** `/root/finance/ot_library.py` aa3a4ac9 (S1593) and `/root/wa/casepack/casepack_page.html` c4800be8 (S1582).
6. **Python:** the server is **3.9.25** (F-2291) and runs several workers: a one-time change at a first opening goes under BEGIN IMMEDIATE and is re-checked inside it. A compare walk takes ONE snapshot of a live database for both sides (F-2366).
7. `GET /finance/api/whoami` first; the built-in browser may be signed in as a staff login.
8. **Hand every install as one line for Termius: `publish S####`** — and the PC line too. Every kit file through the `.gitignore` test and `NO_PHONE_NUMBERS.py` before it is named (F-2408).
9. A page that will be looked at is drawn from made-up patients and staff (F-2299), on every width he uses — **he uses the library mostly on the laptop**. Screens are checked by a sub-agent's look, text back (never a screenshot in the main chat).

## THE OT LIBRARY AS IT STANDS (S1575 – S1593, D1636, D1641, D1642)
- **Code:** `/root/finance/ot_library.py` (store, his page `/finance/ot`, doors `/finance/ot/api/state`, `/do`, `/library`), `ot_library_seed.py` (used once); mounted from `aaj_kaam.py`; the case pack's blocks `s1578-otlib`, `s1579-otlib2`, `s1580-store` in `/root/wa/casepack/casepack_page.html` (read from disk, no restart).
- **Tables in finance.db:** `otl_meta`, `otl_item`, `otl_item_hist`, `otl_set`, `otl_line` (+ `brand`, `alt`), `otl_change`, `otl_brand`, `otl_merge`, `otl_store_link`. The library's version was 72 at this close.
- **His edits are DATA, made through his own door** (`POST /finance/ot/api/do`, his login): never a kit for a wording or a link.
- **The Scan App** reads `GET /finance/ot/api/library` (kits, brands[].brands, vendor_sets, merged{}, store_links{}) and `otl_store_link` mode=ro (its S1592). A field it asks for is added, never one taken away (board line first).

## WORK 1 — WHAT HE ASKED AND IS STILL OPEN
- **Betadine lotion and scrub, two sizes each:** he adds them, or names them — then add as brands/sizes of the two items through his door.
- **Sceptre (ots:23):** waits for his word; one tap on "From the OT store".
- **The Hindi lines left unticked** (13 carried from DTH at 03:5x, the capsule lines): his to tick; never ticked for him.
- **The case pack:** the pre-op card's and the discharge tab's edits saved with the case (his earlier ask); a Copy button beside the vendor box's WhatsApp; the store lines' links show as 'in our OT store' once the Scan App's counts carry them.

## WORK 2 — PROOFS, ONE LOOK EACH
- The 25-Dec bundle holds `ot_library.py` aa3a4ac9 and `casepack_page.html` c4800be8.
- `/finance/ot/api/library` still answers with every key; the Scan App's counts door `own[]` holds only Sceptre and the implants.
- **Carried from S764:** S1557's 35 moved files absent from the bundle; on Monday 28-Dec no Sunday warning; a new consultation report from HIS PC; S1546's hand-back; the reception phone's 21:00 line and lock; F-2354 to 27-Dec.

## Small, one look each
- NK Pathology's `ask_S756_parent_phone` (two lab lines spoken on the reception mobile). NK's ask: the lab's `/root/labdata/*.py` into `code_nightly.tar.gz` (the .py only).
- The Monday audit: AF-51, AF-42. F-2379. The login "Arjundev". F-2335, F-2331, F-2340 with the kit that touches their file. From 1 January December's salary.
- The OPD refusal form: PARKED (D1636) until he unparks it. His PC from the Fold (D1615): only with the Windows password.

## Carried
- F-2387: `phone_desk.py` holds ONE phone. Darpan's order card (D1539). Extra Sunday jobs. Sandeep / Surendra / Vikky's homes. Bhati's review. The Help centre's outline with p16. Shavez in every stock count: ON HOLD (F-2200).
- F-2152 · F-2268 · F-2227 · F-2229 · GST (first message 07-Jan-2027) · F-1848 · F-2135.
- His to delete: `D:\dr-manoj-git\_to_delete_S727\`, `_to_delete_S738\`, `_to_delete_S755\`, `D:\Downloads\_to_delete_S755\`, `D:\Downloads\ClaudeCowork\S722\`, `D:\Downloads\ClaudeCowork\S754\` (empty), `D:\Downloads\ClaudeCowork\_to_delete\`.

**His standing words:** as START_HERE 765's + 24-Dec: one medicine, many brands and sizes; DTH (1)/(2)'s Hindi is the pattern, कैप्सूल on capsules; English in chat, Devanagari Hindi on staff screens; the OT store follows his list, never the other way.

**Standing rules:** as START_HERE 765's + D1641, D1642 · two clean-up installs a day · no new feature in a clean-up kit · no patient name, number or ID in canon or the repository · D656 · his browser cannot answer confirm() / prompt().
