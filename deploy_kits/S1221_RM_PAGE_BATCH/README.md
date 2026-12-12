# S1221_RM_PAGE_BATCH — the R&M page reworked, and the batch entry (part 2 of 3)

Scan App, session 676, 12-Dec-2026. The owner's 'Looks right' 22:41 IST 11-Dec on mock-up v3 — https://claude.ai/artifact/Tu2kt6KQKyGKAzZFkLEKgR,
boards 2 'the R&M page reworked' and 3 'Batch entry' are the specification (D1364) — and his 'Go' 02:05 12-Dec. His words 21:44–22:18:
all machines and vehicles, easy and clutter free, everything inline and collapsed, entries from the page too, a batch entry.

**What changes — https://followup.dr-manoj.in/scanapp/rm**
- One totals line: this month · last 12 months (R&M jobs and the machines' Service-log rows).
- **+ Log a service** (the quick log) · **+ Batch entry** (opens at the top) · + Job with a bill / estimate · a search box (machine,
  person or work — the groups with a match open, the rest hide).
- **Needs attention**, collapsed, amber: unpaid jobs (mark paid ›), papers without a job (make its entry ›), upkeep due within 30 days
  (done — log it ›); the unpaid total on its line.
- **Machines** in the quick log's seven groups, collapsed, each with its 12-month spend; a machine opens inline: its history (jobs and
  service logs, newest first; 12 shown, the machine's page for older) and **+ Log a service** inline — the quick log's own save, which
  comes back to this page with that machine open and the green line.
- Four tiles: By month · Recurring upkeep · Technicians · Vehicles — fuel & km.
- **The page as it was** stays one tap away — 'The list view' (/rm?view=list, and its filters); By month and Recurring upkeep open there.
  The machine block's 'All repairs' link (/rm?machine=…) opens that machine on the new page.
- **Batch entry**: rows of date · machine · work done (typed or picked; comma for more; a word not on the machine's list kept as 'Other')
  · done by (a saved name fills its mobile) · mobile · parts · service · paid by · how · slip. A date typed or a payer chosen copies down
  to the rows below; an empty row is ignored; 'dd-mm' is this year (last year when ahead of today). **All rows saved or none** — a
  refusal names the row ('Row 2: …') and keeps what was typed. Each row is the quick log's own save (S1220).
- On a UPS / inverter from the Batteries page (S1223), its services show under it; the inline entry has the battery box ('New battery
  fitted — record it on the Batteries page').
- Who: as today — Dr Manoj whole; Shavez without the Dr MK personal entries while rm.on is ON; the entry and the batch only while
  rm.quick_on is ON for him. Nothing new is stored.

**File:** `/root/assetapp/rm.py` 329848ce (S1223) → TO in `TO_PINS.md5`. One counted edit (`make_s1221.py`): `block_s1221.py` before the
run section; page_main (the old one kept for the list view), QUICK_TPL (one counted anchor) and init RE-BOUND at load (F-2038).

**Proof (cloud workspace, a code-only pack, made-up 2031 rows):** walk 14/14 twice; control 13 red on S1223's file; 4 mutants killed
(a batch that saves the good rows of a refused batch; the old page always; every row read from the last row — a real fault found and
fixed while building; a UPS's job not shown under its UPS). The page driven in a headless browser: 13/13 (groups, search, inline entry and its return, masked mobile, the
batch's copy-down, totals and save). The other kits' walks: S1223 15 · S1213 15 · S1126 12 · S1131 5 · S1142 19 · S1150 18 · S1151 11 ·
S1153 13 green; S1077 P1 and S1124 O2/M3/X1 red as before; **new by design**: S1120 R2, S1059 U1/R4, S1068 V2, S1220 Q5 read the old
page's sections on /rm — each of those walks pointed at /rm?view=list is fully green again (S1120 19/1 J2 · S1059 55/0 · S1068 20/0 ·
S1220 14/0); S1222 G1 red since S1223. The live shape on a copy of the live database at [3/6]. Rehearsal on a made-up root.

**One server line:**
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1221kit && \cp -rp /root/deploy/repo/deploy_kits/S1221_RM_PAGE_BATCH /tmp/s1221kit && bash /tmp/s1221kit/install_S1221_RM_PAGE_BATCH.sh`

**Undo:** `bash /tmp/s1221kit/undo_s1221.sh` — rm.py back from `rm.py.bak_S1221_329848ce`; services already saved stay as R&M jobs.
S1221_RM_PAGE_BATCH · Scan App S676 · 12-Dec-2026
