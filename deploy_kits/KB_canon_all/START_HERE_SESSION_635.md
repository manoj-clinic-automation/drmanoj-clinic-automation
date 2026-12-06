# START HERE — SESSION 635 — the Scan App chat (RESERVED at the S633 close, 06-Dec-2026, 14:5x IST)

*Written by the Scan App chat's S633 close (Opus 5.5, full EOS). The entry point of **the Scan App chat**. The project's custom instructions are `COMMON_START_HERE_PROMPT_v1_1`; the open is `OPEN_ROUTINE_v1.md`; the close `CLOSE_ROUTINE_v1.md`; every kit `BUILD_NORM_v1.md`.*

## 0 · The open

1. **635 is RESERVED** — take it on `board/_numbers` as the first act (a short key; the document is large — keep lines short). Learn a counter from a refusal's version, never by reading the document whole (F-1405). **Take a kit number by a pinned write BEFORE naming its folder (F-2026).**
2. Connections · `day_open.py --read` once a day · the canon gate · the last publish landed.
3. **The proofs (the 07-Dec bundle):** F-513 — `/root/assetapp/procroom.py` **df82fa83** (S1133, on 3344e279 S913); `renewals_one.py` 146fb889; `rm.py` fabfa286; `asset_register.py` de3707e7; `state_backup/assetapp_backup.py` d25a6e37; `scan_checks_s441.py` eb6ca742; `sorting_desk.py` ff415d21. **A live read of his Procedure room page** (a sub-agent in the built-in browser — read `/finance/api/whoami` first; it must be his login, not a staff one; F-2030): December's B-0402 opens in place (`#w402`), the rate boxes, Stockinette in rolls.
4. **Ask nothing technical. One open question is his:** were his 02-Dec Stockinette counts (10 each, 3" and 2") metres (now 1 roll) or rolls? If rolls, a one-line correction through his count form, or a guarded data line.

```
https://followup.dr-manoj.in/scanapp/procroom?ym=2026-12
```

## 1 · The work — the month bill slip by slip (F-2029), on mock-up v2 (his "final" 14:15 06-Dec; the specification): https://claude.ai/artifact/NJhiayKGWox6Q3VQiD1f6i — section "The month bill"

**The cause (read at S633 from the photos and the desk):** Yuvika's WhatsApp month photo shows 2–3 handwritten ESTIMATE slips side by side (no number, no GST; each dated, with lines "N) item — amount"). `procroom.read_photos` → `claude_reader.read` (one bill per call) reads it as ONE slip; `match_paper` joins one scan; `check_photo` writes one scan's rates or one photo slip. October photo 1 ("yuvika october.jpeg"): slips 06-10 (Mediplast 2 = 400 · Ams exam gloves 1 = 320 · Gloster 4" 7 = 1,610) · 16-10 (Gloster 5" 5 = 1,200 · zig zag 2 = 300 · Glassvan 23 No 1 = 320) = B-0176 · 25-10 (Gloster 4" 5 = 1,150); now ONE photo slip (proc_slip 7, dated 06-10, Gloster 4" merged 12). November photo 2 ("YUVIKA NOV FINAL MONTH.jpeg"): 13-11 (Gloster 5" 6 = 1,440) = B-0318 · 16-11 (Stockinette 3" 10 m 1 = 410 · zigzag 1 = 150) = B-0333; now checked against B-0333 only, Rs 560.

**The build (one kit, `procroom.py` only — the Scan App's; `claude_reader.py` NOT edited):**
- **Read slip by slip:** a new reading function in procroom using claude_reader's own pieces (`_db`, `ensure`, `state`, `_block`, `_key`, `MODELS`, `setting`, `calls_today`, `cap`, `_count_call`, `_post`, `_json_from`, `_record`) — the pattern of `claude_reader.read_summary` — with a prompt for ONE OR MORE slips: `{"slips":[{"date","items":[{"name","qty","unit","rate","amount"}],"total"}]}`. Stored in `proc_photo.read_json` with `slips` AND the old flat keys (`items` = all slips' lines, `bill_date` = the first, `total_amount` = the sum) so every old reader of a photo still works.
- **A part per slip:** new table (e.g. `proc_photo_part`: photo_id, n, day, bill_id, bill_created_at, slip_id, checked_at, voided_at). Each part joined to its scan by date (± a day) and lines (`match_paper` / `fits` per part), never one scan to two parts.
- **The check screen (his month end, `/procroom/month?ym=…&photo=…`):** one block per slip — date, its scan (or "not scanned"), the lines with qty and rate — and ONE Save for the photo: per part, rates onto its scan's lines (or its lines replaced when he changed them), or a photo slip of that date; the photo's old single photo slip voided (kept). "Read the photo again" · "+ a slip the reader missed".
- **The month row:** one row per slip; the total = the parts; "On the desk, not in these photos" only for scans no part took. A month whose photo is checked leaves none of its slips "waiting".
- **Data at the install:** photos 1 and 2 re-read slip by slip (two paid calls on the box, printed; the reader's state checked first); nothing saved for him — he presses Save once per month (October, November). Name it to him in the brief.
- **Walk on the box's live versions** (the bundle's asset_register / sorting_desk are older: overlay de3707e7 / ff415d21 from S1109 / S1106's kits, renewals_one / rm from S1131's) — `_post` stubbed with made-up answers (a two-slip and a three-slip photo); the control on the live file must go red, every new-function call through `getattr` (F-2030); S831's walk (22/2: S6, G1), S913's, S1133's 13 must stay as they are.

**Then:** V4b-2 (the desk's "looks like the X renewal" line — `sorting_desk.py` read WHOLE first, 5 patches) and V5 (the 08:42 mail as a table) of `S624_VEHICLES_RENEWALS_PLAN.md`, as START_HERE_633 set them.

## 2 · What S633 left (live)

- **S1133_PROC_SLIP_INPLACE** (`procroom.py` df82fa83): on his page a waiting dealer slip opens in place (`#w<bid>`, form → `/procroom/s1133/paper` = the desk's `save_lines(owner=True)` + `set_rates`); every counted line a rate box (`/procroom/s1133/rates`; a box left at the paper's own rate changes nothing; blank → the paper's rate). Step 2 "fill it here". Data step done once (`proc.s1133_rolls`): Stockinette 3"/2" "(10 m roll)", unit roll; slip 7's line 10 m @41 → 1 roll @410; B-0333's unit; the 02-Dec counts 10 → 1 roll; "glostar"/"glaster" on the four Fibrecast sizes.
- Kit folder `deploy_kits/S1133_PROC_SLIP_INPLACE/` (make, block, template, walk, live shape, rehearsal) — the pattern for the next kit.

## 3 · Carried

F-1956 · F-2011 · his items on the board and in `OWNER_TODO_LIVE` (the Scan App ⭐0). The four unread board messages are for other chats (growth, nkpath ×2) and his own of 22-Oct (clinic growth images) — not this project's.

## 4 · Never (this work)

- call a Yuvika paper a bill — it is an estimate slip; join one scan to two slips of a photo, or count a slip twice (the photo's and the scan's);
- save a re-read month for him — he presses Save; a re-read never deletes a checked result before his Save (the old kept, voided at his Save);
- edit `claude_reader.py` (6 patches, read whole before ever editing) — use its pieces; spend a paid call in a walk;
- name a kit folder before its number is taken (F-2026); run a rehearsal in the background (F-2023).
