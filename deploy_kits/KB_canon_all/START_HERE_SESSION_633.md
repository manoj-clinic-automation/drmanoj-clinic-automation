# START HERE — SESSION 633 — the Scan App chat (RESERVED at the S631 close, 06-Dec-2026, 13:5x IST)

*Written by the Scan App chat's S631 close (Opus 5.5, full EOS). The entry point of **the Scan App chat** — the parent's and Sanjeevni's chats have their own. The project's custom instructions are `COMMON_START_HERE_PROMPT_v1_1`; the open is `OPEN_ROUTINE_v1.md`; the close `CLOSE_ROUTINE_v1.md`; every kit `BUILD_NORM_v1.md`.*

## 0 · The open

1. **633 is RESERVED** — take it on `board/_numbers` as the first act (a short field; the document is at its cap — keep every line short). Learn a counter by a query that matches nothing or by a refusal's version, never by reading the document whole (F-1405). **Take a kit number by a pinned write BEFORE naming its folder (F-2026).**
2. Connections · `day_open.py --read` once a day · the canon gate · the last publish landed.
3. **The proofs first (the 07-Dec bundle):** F-513 — `/root/assetapp/renewals_one.py` **146fb889** (S1131; through S1130 ff3a02f1), `rm.py` **fabfa286** (S1131; on S1126 e3e22ff5), `asset_register.py` de3707e7, `state_backup/assetapp_backup.py` d25a6e37, `scan_checks_s441.py` eb6ca742, `sorting_desk.py` ff415d21. **The tracker script's first own run (07-Dec 13:00–14:00 IST):** `rm.tracker_last` on a database copy, or the scooty's page read live.

```
https://followup.dr-manoj.in/scanapp/rm/vehicles/scooty
```

## 1 · The work — V4b-2, then V5, of `S624_VEHICLES_RENEWALS_PLAN.md` (the FINAL mock-up v2 is the specification: https://claude.ai/artifact/JufALunn6HpgBJJq5Jrqi7)

**V4b-2 — the sorting desk's "looks like the X renewal" line.** When a newly scanned paper reads like a renewal (an insurance policy, a PUC, a licence, an AMC…), the desk shows one line: *this looks like the Scooty Insurance renewal — Yes, mark it done / Not this*. **Yes** opens S1130's Done ✓ form for that row (`/renewals?all=1#s1130x<id>`) with the paper picked (`renewals_one.add_paper(db, item_id, how="pick", …)` by its stamp) — it never closes a row by itself (A-D234). **Not this** hides the line for that paper. **`sorting_desk.py` (ff415d21, 4,873 lines) has 5 patches since its last whole read — read it WHOLE first (the newest bundle's bytes).** The match: the reading's words against `renewal_item.what` / kind and its open rows only; nothing guessed when nothing was read (A-D226). Rule 0: the desk's readers in every lane named and walked (Clinic, NK, Personal, pharmacy — a Personal paper is never shown to Shavez, S737).

**V5 — the 08:42 mail as a table.** `api/due` (renewals_one) also returns `html` (status · what · expires · Open · Done ✓, full links); the Janitor sends it as `htmlBody` (`Renewal_Nag.gs`: `MailApp.sendEmail(NAG_TO, d.subject, d.text)` → add `{htmlBody: d.html}`). **The Janitor is edited by Claude in the built-in browser** (he signs in; the editor's Monaco model set, saved, read back by every file's length; LEGACY runtime — ES5 only). The text stays the fallback.

## 2 · What S631 left (live)

- **Renewals Done ✓** (S1130, `renewals_one.py`): each open row a Done ✓ form — renewed (the new expiry pre-filled, after the old; `renew_item(source="done")`), paper to come, not renewing (refused on source `rm`); the paper scan (`/renewals/one/paper/<id>/scan`, the scan app's scanner) · file (20 MB, pdf / image, `uploads/renewals/`) · pick (datalist `s1130bills`, the last 200 bills) · later; the "Paper to come" box (`id=s1130come`); tables `renewal_done`, `renewal_paper`; a paper opened by `/renewals/one/paperfile/<pid>`. Live: 31 open rows.
- **Vehicle papers** (S1131, `rm.py`): Open or "not on file"; Done ✓ → the Renewals row's form (`#s1130x<id>` opens and scrolls). RC and PUC not on Renewals (his).
- **S890's walk B4** looks for "Mark renewed" — 27/28 is expected; read B4 with "Done ✓".
- **Drift:** `renewals_one.py` 2 since S631's whole read; `rm.py` 4 since S629's (read whole before its next kit); `asset_register.py` 3; `sorting_desk.py` 5; `claude_reader.py` 6; `clinic_papers.py` 6; `scan_checks_s441.py` 2.

## 3 · Carried

F-1956 (R&M "Paid?" vs the desk's payment mark) · F-2011 (a reader's "unreadable" line) · his items on the board and in `OWNER_TODO_LIVE` (the Scan App ⭐0). The board document is at its cap — keep lines under ~120 characters.

## 4 · Never (this work)

- close a Renewals row but by a person's Done ✓ — the desk's Yes opens the form, nothing more (A-D234);
- touch `sorting_desk.py` before reading it whole; show a Personal paper's hint to Shavez;
- send more than a device's last four out of his Google account; print or store the renewals token anywhere but its Script Property and the box's file;
- put a registration number, a phone or a token into the repository (F-185) — walks use made-up endings and `PUT-THE-TOKEN-HERE`;
- run a rehearsal in the background (F-2023); name a kit folder before its number is taken (F-2026).
