# START HERE — SESSION 689 — the Scan App chat (RESERVED at the S686 close, 13-Dec-2026, afternoon)

*Written by the Scan App chat's S686 close (Opus 5.5, full EOS). The entry point of **the Scan App chat**. Custom instructions: `COMMON_START_HERE_PROMPT_v1_1`; the open `OPEN_ROUTINE_v1_1.md`; the close `CLOSE_ROUTINE_v1.md`; every kit `BUILD_NORM_v1.md`.*

## 0 · The open

1. **689 is RESERVED** — take it on `board/_numbers` as the first act (a short merge key).
2. **A write that moves a counter is pinned only to a version that came back from a READ of `board/_numbers`** (F-2125, F-2134).
3. Connections · the day page (run `day_open.py --read` only when the page is not today's; re-run after a publish) · the canon gate (re-read each FAILED line: F-1940; a bundle 'truncated' on the mount is a read flake — `gzip -t` it twice) · the last publish landed.
4. **Pins — DECLARED-PENDING to the 14-Dec bundle:** `/root/assetapp/licences.py` e56b8f85 (S1265); carried: `staff_jobs.py` 62747d09 · `scanapp_home.py` 5351b445 · `stationery.py` 53aaeb25 · `renewals_one.py` a5bc512f (+ cron `# S1262_RENEWAL_WA`). Confirm each against the bundle.
5. Messages: messages/scanapp_S677_parent (licence alerts) still open; NK's answer on F-2134.

## 1 · The state

- **The licences page (S1265, live 16:13 13-Dec):** 'Papers to upload' at the top (6 at install: the two fire cylinders, both Professional Indemnity, Nagar Nigam taxes, GST); 'No paper — kept so' (3: Marg ERP, Webuzo, DTH Labmate); NK's CMO row carries a follow-up line (the printed end 30-04-2026 to be corrected at the CMO office; his word: a 5-year paper).
- **Rows 47 – 50 and ten papers** added through the page (his login): both CMO certificates, both Pollution Board authorisations, GoDaddy, MyOperator, Hostinger VPS + domain (Razorpay receipts), Labmate AMC (lab PC, yearly), Docterz (5-year, his word).
- **`D:\Downloads\Clinic-Admin\CMO_2025_INVENTORY.md`** — both 2025 CMO submissions, file by file, each with 're-use' or 'fresh'. The source for part 2's sets.
- **Two mock-ups:** `QqcpfkUppgWynD382EeBPr` (screen 1 built; screen 2 'A CMO licence — one page' = part 2, approved by his 'okay to build now') and `FNkGRC9TtmVZ4dXPNzaL1Q` (the reception-phone messages — waits for his word).
- **The way to bring a paper from his personal Gmail** (F-2142): his Chrome, the attachment fetched as a blob in the Gmail tab, a second tab opened by a real click, handed over by `postMessage`, set into the form's file input. The built-in pane cannot do it.

## 2 · What to do (in this order)

1. Anything he reports on the licences page.
2. **Part 2 — papers kept with a licence (D1392):** a set per period on a licence's page — the CMO 2025 submissions (clinic and NK) from the inventory, each paper 're-use' or 'fresh in 2030' (nothing to do now — his 15:38); Nagar Nigam's 3 bills + 3 receipts a year as six slots. Build on `licences.py` e56b8f85 (read the S1265 block whole first). Then load the 2025 files from `D:\Downloads\Clinic-Admin\` through his Chrome (Aadhaar and personal papers included — his ask).
3. **Part 3 — the Nagar Nigam read-on-scan:** when a bill or receipt is scanned, read it exactly as printed (property ID, bill no., year, amount, date paid) through `sarvam_ocr`, show him what was read before saving, file it under its year; a missing bill looked up on the portal by its property ID (the portal's address from him or found).
4. The messages mock-up when he says final; licence alerts on his morning list (the parent's answer); Yuvika's challan matched against the kept order.
5. F-2106 · F-1956 · F-2011; F-2143 is his (the CMO password in a Word file).

## 3 · Before any kit

- **`licences.py` three patches since its whole read (S1229 · S1246 · S1265)** — read the S1265 block whole before building on it. `stationery.py` five: read whole and consolidate before the next stationery kit. `renewals_one.py` five since S631's whole read: read whole before the next kit on it. `rm.py` nine: consolidate first. `scanapp_home.py` five (mounts only).
- The offline app for walks: the newest bundle's `root/assetapp` + `root/shared` with the pending files laid over it from their kits (each by md5), Flask installed in the device VM (`pip install --break-system-packages flask`).
- His mock-ups: short, details folded, one screen per idea (his 15:10).
- Every new switch registers on the Switches card (D1380).
