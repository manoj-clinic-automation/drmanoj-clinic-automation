# S1106_PAPER_KIND — the paper's kind, in every lane (Scan App S619, 06-Dec-2026; plan S616 v1.3 K2; mock-up v1.1 FINAL; F-1986)

**What changes, in his words:** the system writes what kind of paper it is from the reading, in every lane; a pharmacy dealer's month
summary scanned on any lane moves to the Pharmacy lane by itself; the sorting desk shows a paper it could not read first, says so, and
suggests nothing; an estimate is never offered as "a bill that covers challans".

| file | FROM | change |
|---|---|---|
| `/root/assetapp/asset_register.py` | 6c3fae9d (S1101) | one appended block: (rule 4) a reading that says estimate / quotation writes `doc_kind 'estimate'` (kind 'Estimate' on the pharmacy lane, never 'Pharmacy') unless the paper has its own kind or a person decided; (rule 6) a CLINIC-lane draft the reader may read, with a Marg dealer's name, NO bill number, and not a supplier the owner already accepts on the clinic lane, is read once more by S754's recogniser — a statement moves to Pharmacy as kind 'Summary' by itself (audited 'relane' + 'summary'); anything else keeps its first reading exactly and the 'no' is recorded (never asked again); a person's decision (desk, lane, kind, reception's 'stay') always wins; never an accepted paper or a scan Sanjeevni has linked; switch `read.summary_every_lane` = off; `s1106_heal` / `s1106_undo` |
| `/root/assetapp/sorting_desk.py` | b099bd36 | the list: "not read — look at the paper" first, then "estimate slip — not a bill", then the rest; no covers box for an estimate; a paper not read has no hint and no suggested place, and offers Read it again and the fallback door "Dealer's month summary → Pharmacy" (the Pharmacy lane, kind Summary, read again as a summary); one appended block + exact edits to the page (the door and its kind shown only for a paper not read) |
| `/root/shared/scan_checks_s441.py` | 30bd84d2 (S1101) | the "pharmacy / stay" question only for a BILL of a Marg dealer (A-D219) — one exact edit |

## Proven (VM, the 06-Dec bundle + S1101's TO)
- own walk `walk_s1106_app.py` **37/37** with node + jsdom (the desk page in a browser), **34/34** without (the server); control on the FROM bytes 16 red (14 without node); 17 mutants: 16 killed, 1 equivalent (the accepted-paper guard is held twice). A cold review (NOT SAFE: 5 MUST + 11 SHOULD) — every MUST and 9 SHOULDs built in (the NK / Personal lanes left alone; reception's 'stay' a person's decision; no accepted or linked paper re-kinded; the edit form keeps 'Estimate'; 'not read' only for nothing read, or a pharmacy dealer's name with no number, date or lines; the recogniser asked once per paper; the heal calls it directly with a budget of 20; the door's re-read after the commit; undo respects a person's later move and puts the header back).
- S1101 56/56 · S1091 23/23 · S973 26/26 · S1052 14/14 · S1059 55/55 · S754 0 failed · S826 green on the TO bytes. S1072's walk: 21/10 on FROM and TO alike (an old harness; the same before and after).
- rehearsal `rehearse_s1106.sh` on a made-up root (see its summary line).

## Readers (Rule 0)
- **Sanjeevni:** their readers select `kind='Pharmacy'`, so a paper re-kinded 'Estimate' leaves Amir's list, the provisional lines, the order book and their pass with no edit on their side; a moved summary is read by their row 7 as any Summary. The install changes NO paper; the heal's ids are listed first ([5/6]).
- **The parent:** `packs.py` (S1100) reads `lane / subgroup / doc_kind / challan_state / to_accountant / bill_month / status` — every existing value keeps its meaning; a new 'Estimate' kind appears only on the pharmacy lane.
- No `scan_question` row shape changes (`porders.open_questions`).

## Install — two lines
1. `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1106kit && \cp -rp /root/deploy/repo/deploy_kits/S1106_PAPER_KIND /tmp/s1106kit && bash /tmp/s1106kit/install_S1106_PAPER_KIND.sh`
2. After the [5/6] list is on the board: `bash /tmp/s1106kit/pass_s1106.sh` (copies assets.db first; marks the estimates; reads the listed summaries again — at most 20 Claude calls).

## Undo
`bash /tmp/s1106kit/undo_s1106.sh` — every estimate mark and every move put back (compare-and-set, from its own audit lines), then the three files from `.bak_S1106_<old pin>`, the scan app restarted.
