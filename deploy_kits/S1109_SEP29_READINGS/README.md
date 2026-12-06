# S1109_SEP29_READINGS — the 29-Sep readings, and a number is never an item (Scan App S623, 06-Dec-2026; plan S616 v1.3 K3; F-1999)

**What changes, in his words:** the scan app never again saves a line whose "name" is only a number (like "3096065" or "1.00") as an
item; the first day's papers (29-Sep, B-0060 to B-0101) lose their junk lines; B-0086 (Gunina) is read again and carries Marg's
spelling of the supplier; B-0100 (the 2023 electrical bill) goes to his sorting desk as a clinic draft, for him to place.

| file | FROM | change |
|---|---|---|
| `/root/assetapp/asset_register.py` | 063af088 (S1106) | one appended block: (1) the reader guard after every reading — a number-only line is taken out of the reader's answer before the fill and out of `bill_items` and the stored reading after it (the Sarvam road too), audited `s1109_number_line`; a paper left with no items has its reading marked to be read again, at most twice. Only that shape — the short real names (MEG QCS, Q2-7 CAP, BIO D3 MAX, D.F.O 4X GEL …) are never touched. (2) `s1109_pass` (check / apply) and `s1109_undo` for the 29-Sep batch. |

## What the 06-Dec copy showed (read in the PC's shell, counts only)
- Of 249 scans Sanjeevni compares with Marg, the only number-only lines are B-0086's two "3096065" — Marg names both BIO D3 MAX
  (Gunina bill 72975, spelt "GUNINA PHARMACEUTICALS PVT LTD" in Marg; the scan read "CUNINA …").
- Deepam's A0001575 paper carries four "1.00" lines and one "33BRC-06" in the reading (Sanjeevni's order book shows them as 10 events
  'came without an order'); the pass removes them from our two stores; the book's own events are Sanjeevni's (their B6).
- B-0100 is not paired with any Marg bill.

## Proven (PC shell, the 06-Dec bundle + S1106's live bytes)
- own walk `walk_s1109_app.py` **12/12** twice; control on the FROM bytes **11 red** (all but the app loading); 3 mutants, 3 killed
  (a wider number pattern, the read-again cap, the Marg-pairing guard).
- S1106 34/34 · S1101 56/56 · S1091 23/23 · S973 26/26 · S1059 55/55 · S754 0 failed · S826 green on the new file; S1052 13/14 on
  the old and the new file alike (its P9 needs /root/finance — green on the server).
- rehearsal `rehearse_s1109.sh` on a made-up root **13/13** (dry, forced reds at [4/6] and [5/6], install, again, pass, pass again,
  undo, reinstall, undo refused, wrong FROM, old / new server log).

## Readers (Rule 0)
- **Sanjeevni:** their book and compare read `bill_items` (falling back to the reading): the junk lines leave both; B-0086's lines
  become what the reader names (or nothing). No table or column of theirs is touched; `purchase_scan_link` only read (B-0100's guard).
- **The parent:** `packs.py` and `month_read.py` read lane / kind / status: B-0100 becomes a clinic draft (kind Consumable) — one
  paper, on his desk.

## Install — two lines
1. `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1109kit && \cp -rp /root/deploy/repo/deploy_kits/S1109_SEP29_READINGS /tmp/s1109kit && bash /tmp/s1109kit/install_S1109_SEP29_READINGS.sh`
2. After the [5/6] list is on the board: `bash /tmp/s1109kit/pass_s1109.sh` (copies assets.db first; one Claude call for B-0086).

## Undo
`bash /tmp/s1109kit/undo_s1109.sh` — every row the pass changed put back (from `s1109_before.json`), then the file from
`.bak_S1109_063af088`, the scan app restarted.
