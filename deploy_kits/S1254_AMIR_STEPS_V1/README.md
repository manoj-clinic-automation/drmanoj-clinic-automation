# S1254_AMIR_STEPS_V1 — Amir's steps: each opens with its own work (Sanjeevni session 681, 13-Dec-2026)

His points 09:48 (Amir's pages long and confusing; the STOCK ISSUE date; the BRUTAFLAM "bina batch" RECEIVE) and 09:57 (Bill entry);
his "ok build" 10:05 on mock-up https://claude.ai/artifact/YUW2TsQBPwgG71c3sLrhNV v1. Needs kit S1253_SCAN_LINK_GAYAB first.

- **Every step opens with its own work.** The Marg sudhar card (70–93 % of every page before) is drawn on step 3 (Marg sudhar) only;
  steps 2, 4, 5, 6 carry one red line to it while it holds his work.
- **Step 3 order:** the one-time jobs first, then the batch vouchers, then the rest.
- **STOCK ISSUE card:** "Tareekh: aaj ki (dd-mm-yyyy)" and "N din se baaki" — the old "STOCK ISSUE · 27-11" was the day of the owner's
  Write off tap, not the voucher's date (the voucher judge takes any voucher on or after it).
- **Batch vouchers as pairs** (`expiry_watch.py`): each card = a RECEIVE and its ISSUE, same items, same order, side by side, ONE button
  "Dono voucher daal diye" (table `s1254_fix_tap`); a one-sided remainder is its own card. A tap folds the card until the next Batch Stock
  judges it; a judgement newer than the tap shows it again if still open. "Check step mein Batch Stock" (the old text said step 4).
- **Off Amir's pages:** "Wapsi baaki" (returns waiting for a dealer's credit note — information; the owner's day page keeps it).
  The month's pack and the NEFT sheet → Band, folded under "Kaagaz".
- **Bill entry (step 2):** S1253's "Marg ki report se bill gayab" card (Marg mein hai · Dobara daala · Hata di thi); a
  "Marg mein pehle se hai" button on each scan (it leaves the list until the next report; still missing → back, marked).
- **Band (7):** while anything is open, "Aaj baaki hai" (each line opens its step), then "Pehle poora karein" or "Jaisa hai waisa band
  karein" — written as any close; its audit row says `asis` with the open list.
- **Amir's stock page** (`stock_amir.html`): when vouchers, salts, rates and renames hold nothing open, "Baaki kaam" comes first and the
  finished record folds under "Ho chuka"; `#rest` scrolls to it.

Not in this kit: BRUTAFLAM's two spellings in Marg (A0OFZ009 printed on every Gunina bill; AOOFZ009 typed) — the open pair moves stock
the right total but into the typed spelling; the batch-spelling rule is a separate repair.

Walk: 12 cases on a copy of finance.db. Old files 11 red (the control). Mutants m1–m9, each red on a case only it turns red
(m1 D2 · m2 D3 · m3 D4 · m4 D6 · m5 D8 · m6 D9 · m7 D10 · m8 D7 · m9 D12).
Switch: `/root/finance/_off/S1254_OFF` (or ALL_OFF) — the pages as before.
Undo: `bash /root/deploy/repo/deploy_kits/S1254_AMIR_STEPS_V1/undo_s1254.sh`
