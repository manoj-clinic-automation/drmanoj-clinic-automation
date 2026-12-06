# START HERE — SESSION 637 — the Scan App chat (RESERVED at the S635 close, 06-Dec-2026, 16:2x IST)

*Written by the Scan App chat's S635 close (Opus 5.5, full EOS). The entry point of **the Scan App chat**. The project's custom instructions are `COMMON_START_HERE_PROMPT_v1_1`; the open is `OPEN_ROUTINE_v1.md`; the close `CLOSE_ROUTINE_v1.md`; every kit `BUILD_NORM_v1.md`.*

## 0 · The open

1. **637 is RESERVED** — take it on `board/_numbers` as the first act (a short merge key). Learn a counter from a refusal's version where you can; read the document whole only when a count must be known (F-1405, F-2033). **Take a kit number by a pinned write BEFORE naming its folder (F-2026).**
2. Connections · `day_open.py --read` once a day (re-run after a publish) · the canon gate · the last publish landed.
3. **The proofs (the 07-Dec bundle):** F-513 — `/root/assetapp/procroom.py` **4a45254d** (S1138; on fe021a8a S1137, on df82fa83 S1133); `renewals_one.py` 146fb889; `rm.py` fabfa286; `asset_register.py` de3707e7; `state_backup/assetapp_backup.py` d25a6e37; `scan_checks_s441.py` eb6ca742; `sorting_desk.py` ff415d21. The tables `proc_photo_part`, `proc_photo_reread` in the nightly database copy (read in the device VM only, D656).
4. **Ask nothing technical.** Nothing of his is open in this project but the items on `OWNER_TODO_LIVE` ⭐0 (the Scan App).

## 1 · The work — V4b-2, then V5, of `S624_VEHICLES_RENEWALS_PLAN.md` (mock-up v2 FINAL: https://claude.ai/artifact/JufALunn6HpgBJJq5Jrqi7)

**V4b-2 — the sorting desk's "looks like the X renewal" line.** When a newly scanned paper reads like a renewal (an insurance policy, a PUC, a licence, an AMC…), the desk shows one line: *this looks like the Scooty Insurance renewal — Yes, mark it done / Not this*. **Yes** opens S1130's Done ✓ form for that row (`/renewals?all=1#s1130x<id>`) with the paper picked (`renewals_one.add_paper(db, item_id, how="pick", …)` by its stamp) — it never closes a row by itself (A-D234). **Not this** hides the line for that paper. **`sorting_desk.py` (ff415d21, 4,873 lines) has 5 patches since its last whole read — read it WHOLE first (the newest bundle's bytes).** The match: the reading's words against `renewal_item.what` / kind and its open rows only; nothing guessed when nothing was read (A-D226). Rule 0: the desk's readers in every lane named and walked (Clinic, NK, Personal, pharmacy — a Personal paper is never shown to Shavez, S737). A visible way in on the page he lands on (A-D238).

**V5 — the 08:42 mail as a table.** `api/due` (renewals_one) also returns `html` (status · what · expires · Open · Done ✓, full links); the Janitor sends it as `htmlBody` (`Renewal_Nag.gs`: `MailApp.sendEmail(NAG_TO, d.subject, d.text)` → add `{htmlBody: d.html}`). **The Janitor is edited by Claude in the built-in browser** (he signs in; the editor's Monaco model set, saved, read back by every file's length; LEGACY runtime — ES5 only). The text stays the fallback.

## 2 · What S635 left (live)

- **The month bill slip by slip** (S1137, `procroom.py`): `read_slips()` (a prompt for one or more slips; claude_reader's key / state / cap / models / retries; `_record` not used — no paper's reading touched); the reading holds `slips` + the old flat keys; a photo read before S1137 (no `slips`) keeps the old one-slip screen; `proc_photo_part` (a part per slip, written only by his Save; voided and remade on a second Save); `proc_photo_reread` (an earlier reading kept); the Save at `/procroom/month/s1137/save` (`s1137_save`: rates onto the scan's own lines when his lines are its lines, else his lines replace the scan's, else a photo slip of that date; one scan one slip; a scan another photo holds only when the slip fits; the reading he saw is the reading saved — a hidden md5); `remove_photo` voids the parts' slips too; `--s1137-reread` (guarded per photo). October (photo 1) and November (photo 2) saved by him: Rs 5,300 · Rs 2,000; nothing waiting.
- **The way in** (S1138): "Check and save this month's bill" per unsaved photo at the top of the month page (`#s1138check`, `data-s1138`), "Open the month bill · saved ✓" once saved (`data-s1138saved`); "Saved total ₹… ✓" on a saved photo's screen.
- Kit folders `deploy_kits/S1137_MONTH_SLIPS/`, `S1138_MONTH_BILL_BUTTON/` — the walk harness (`walk_s1137_app.py` stubs `claude_reader._post`; `walk_s1138_app.py` = S1137's + W16–W17) and the stepwise rehearsal (`STEP=1..9`, one install per call) are the pattern for the next procroom kit. **`procroom.py` drift is 4 — read it WHOLE before its next kit.**

## 3 · Carried

F-1956 · F-2011 · his items on the board and in `OWNER_TODO_LIVE` (the Scan App ⭐0). The four unread board messages are for other chats (growth, nkpath ×2) and his own of 22-Oct (clinic growth images) — not this project's.

## 4 · Never (this work)

- close a renewal row without his tap (A-D234); guess a renewal from an unread paper (A-D226); show a Personal paper to Shavez (S737);
- edit `sorting_desk.py` before a whole read of the newest bundle's bytes; edit `claude_reader.py` (use its pieces);
- write a page address into a script (`&` arrives as `&amp;` — read it from a `data-` attribute, F-2033); build a save screen with no visible way in (A-D238);
- name a kit folder before its number is taken (F-2026); run a rehearsal in the background (F-2023).
