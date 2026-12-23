# START HERE — SESSION 765 — written at the S764 close (the parent, Opus 5.5, EOS-light), 23-Dec-2026 IST

**Project: Dr Manoj Clinic — Systems & Automation (the parent).** *Session 765 is RESERVED for the parent (session_next 766).* **Model: OPUS.**

**Counters at this close:** D1637 · F-2409 · A-D293 · kit 1575 (read it at the take) · session 766. The board's live counters win.

**The open**
1. `OPEN_ROUTINE_v1_4` from the clone. The first line of every reply is `PARENT chat · S765`.
2. The plan card, from his login: `GET https://followup.dr-manoj.in/finance/console/api/plan`. 17 of 20 done; next p16 (FABLE, 25-Dec) with F-2365's plan, then p15, p17. p16 is NOT this session's work unless he says so.
3. Work from `$HOME/s765` (`TZ=Asia/Kolkata`); remove it before the last call. **Never `git` in the device shell.** No kit is tested inside the repository (F-2247, F-2269).
4. `_numbers` is read with `as_file` and looked at with a script; a number is READ from the document just fetched, printed, then written (F-2255). The counters stand at its top, not inside `claims`.
5. **Pins (F-2267):** the bundle first. **Pending to the 24-Dec bundle:** S758's two (`/root/portal/calls_staff.py` 4a015463, `/root/finance/freshness_legs.json` d774446c) and the ten pinned files S1557 moved (ABSENT from the live folders); the Scan App's S1563 `portal.py` 3b9a5f4d and S1568 `shavez_home.py` 283fd8eb.
6. **F-2396:** `PC_STATE_BACKUP_LATEST` of 24-Dec reads OK → CLOSE F-2396. If not, read the run's log before anything else.
7. **Python:** the server is **3.9.25** (F-2291). A compare walk takes ONE snapshot of a live database for both sides (F-2366).
8. `GET /finance/api/whoami` first; the built-in browser may be signed in as a staff login.
9. **Hand every install as one line for Termius: `publish S####`** — it publishes AND installs. Give the PC line too (his 18-Dec word). Every kit file through the `.gitignore` test before it is named (F-2408).
10. A page that will be looked at is drawn from made-up patients and staff (F-2299), on every width he uses (F-2352) — **he uses the library mostly on the laptop**. Screens are checked by a sub-agent's look, text back (never a screenshot in the main chat). Before building on another project's file, read that day's placed / installed lines on the board (F-2367).

## WORK 1 — THE OT ORDER-SET LIBRARY, KIT 1 (D1636) — his word given: build
**Sources, in this order:** the screens canvas `https://claude.ai/artifact/6oNfSN16hUVECUYHP9M7cM` (page "OT library": phone 1–5, laptop 6–8 — what he OK'd; read its `project/*.dc.html` with `read_file`); his rulings page `https://claude.ai/artifact/AxH86VNpjhuxsmhrMbvjG4` (slug 509a174d…: the `M` master list, the 48 `picks`, the brands / kits / discharge sets defaults; `x_*` edits override, none at 21:2x); the log `03_WORKING_PAPERS\S758\OT_MEDICINES_ROUND1_ANSWERS.md`; the live OT engine in `/root/wa/casepack/casepack_page.html` (OT_BASE, OT_ABX1/2, OT_TIER, OT_GA, OT_VIRAL, OT_INFIL, OT_PROCS, otBuild — about lines 940–1010 of the 23-Dec bundle).
**K1 = the library alone; nothing in the case pack changes:**
- One store (new tables in `finance.db`, or its own db — the builder's call): items written once with a stable id, a kind (injection, tablet, spray, fluid, consumable) and the brand per kind of patient (TPA and paying · package and Ayushman · "in our store"), every brand change kept in a history; sets of kind base / GA / viral / operation / infiltration pack (THR only) / THR and TKR extras (opt for paying, package, Ayushman) / kit / discharge / vendor / investigations / pre-op orders / ward / THR checklist / emergency; lines with a count per kind of patient ("—", "opt", a number) and, for discharge, a Hindi line.
- **Seeded from his rulings page** exactly (the four columns TPA · Paying · Package · Ayushman); the Hindi lines as drafted on screen 3 and 7; brands as on screen 6.
- **His edit page** (his login only): laptop as screens 6–8 (side menu: Brands · OT lists by operation · The kits · Before surgery · Ward · Discharge sets · Vendor sets · Emergency), phone as screen 5. He can change and add brands; edit, create, copy and remove discharge sets; create and edit kits ("used for": package always + Ayushman by choice, or ticked on a case); create vendor sets for any operation. Two taps, never confirm().
- **The tile** "OT library" in his portal's Surgery folder (`/root/portal/portal.py` — build on 3b9a5f4d, S1563's; PLANNED line first is not needed, it is the parent's, but read the Scan App's block in it).
- **The read door for the Scan App**, as promised on the board (`messages/parent_S764_to_scanapp_ot_library_door`): `GET /finance/ot/api/library` → `{version, updated_at, kits:[{id,name,used_for,items:[{item_id,name,qty}]}], brands:[{item_id,generic,kind,brand_tpa_paying,brand_package,store_brand}], vendor_sets:[{id,operation,items}]}`; owner / manager logins, read-only. Read the board for the Scan App's answer first; add a field it asks for.
- Walk, control red, mutants, rehearsal as every kit. Then **K2** (the case pack's OT tab: four kinds incl. Package, OT-kit items marked, optional rows, infiltration THR-only, vendor set with the operation, brands from the library) and **K3** (pre-op and discharge tabs with Hindi lines) — each on his word after the one before is live.

## WORK 2 — PROOFS, ONE LOOK EACH (carried from S764's entry point)
- **S1557:** the 24-Dec bundle holds none of the 35 moved files; nothing in the logs asks for them.
- **S1560 / S1561:** the 08:00 mail of 24-Dec carries 55 legs; on Monday 28-Dec the staff call list does not warn for Sunday.
- **Carried from S757:** a new consultation report from HIS PC (S1548 / S1550); S1546's hand-back at an absence; the reception phone's 21:00 line and lock; F-2354 (`03_WORKING_PAPERS\S743\marks\_days.md`, to 27-Dec).

## PARKED — the OPD refusal form (D1636)
Designed on the screens canvas, page "OPD refusal form" (portal "OPD forms"; clinic ID → name; side; injury or diagnosis from today's Docterz visit / a search with Hindi wording / common picks; printed alone on his A4 pad 4 in from the top, 3 in from the left, 4.75 in wide, four signature boxes; saved under the clinic ID). His source: `03_WORKING_PAPERS\S764\OPD consent.docx`. Not built until he unparks it.

## Small, one look each
- NK Pathology's `ask_S756_parent_phone`: two lab lines spoken by `phone_alert.py` on the reception mobile, after S1554 has run some days. Not urgent.
- NK's `nkpath_S744_parent_review` (1): the lab's `/root/labdata/*.py` are NOT in `code_nightly.tar.gz` — one include line in the bundle (the .py only, never lab.db).
- The Monday audit: AF-51, AF-42 `return_flagged`. F-2379: the surgery pages' Call button rings the person's own mobile. The login "Arjundev" on the Tasks staff list. F-2335, F-2331, F-2340 with the kit that touches their file. From 1 January December's salary through the six steps, then F-1947 CLOSED.
- His PC from the Fold (D1615): only when he has the Windows password or names a morning (`03_WORKING_PAPERS\S757\WINDOWS_PASSWORD_MORNING_LIST.md`).

## Carried
- F-2387: `phone_desk.py` holds ONE phone. Darpan's order card after Sanjeevni's read door (D1539). Extra Sunday jobs, on his word. Sandeep / Surendra / Vikky's homes. Bhati's review. The Help centre's outline (PROPOSED, needs his eye with p16). Shavez in every stock count: ON HOLD (F-2200).
- F-2152 · F-2268 · F-2227 · F-2229 · GST (first message 07-Jan-2027) · F-1848 · F-2135.
- His to delete: `D:\dr-manoj-git\_to_delete_S727\`, `_to_delete_S738\`, `_to_delete_S755\`, `D:\Downloads\_to_delete_S755\`, `D:\Downloads\ClaudeCowork\S722\`, `D:\Downloads\ClaudeCowork\S754\` (empty), `D:\Downloads\ClaudeCowork\_to_delete\`.

**His standing words:** as START_HERE 764's + 23-Dec evening: the library mostly on the laptop; brands changeable and new ones addable; discharge sets, kits and vendor sets creatable; the Scan App's OT store reads, never writes.

**Standing rules:** as START_HERE 764's + D1636 · two clean-up installs a day · no new feature in a clean-up kit · no patient name, number or ID in canon or the repository · D656 · his browser cannot answer confirm() / prompt().
