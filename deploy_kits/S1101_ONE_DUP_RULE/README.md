# S1101_ONE_DUP_RULE — one duplicate rule for every scan (Scan App S619, 06-Dec-2026; plan S616 v1.3 K1; F-1985)

**What changes, in his words:** whether two scans are the same paper is now decided by ONE rule, in one place, for the reading,
the after-the-fact checks, Approve, the checker's tap and the sorting desk. Staff are asked only when the rule truly cannot tell.

## The rule (`same_paper` in `/root/shared/scan_checks_s441.py`)
- Two kinds of paper are two papers: a bill, a statement, a stock voucher, a credit note, an estimate, a challan. Two statements of two months are two.
- Two read dealers that differ, two read bill numbers with no digit run in common, two read amounts more than 2 % apart, two read dates that differ → two papers (A-D220).
- The same bill number with a different total (even inside 2 %): on two different images it is the dealer's corrected re-issue → two papers, both kept, never asked; on the same image (or no image to compare) → one question naming both totals. Never set aside by the rule (Sanjeevni S617 point 1).
- ONE paper only when the dealer, the WHOLE bill number and the amount are read on both sides and all agree → set aside as before (D761: the clearer kept). Numbers that share only a part (a year) are asked about, never set aside.
- Anything else with something to go on (a number run of 2+ digits, an equal amount with both dealers read, the same image) → the one twin question (Scan ka kaam). Nothing to go on → two papers.
- A person's own answer is judged only by S1091's narrow rule (two kinds, two months): the broad rule never overrides a person. A pair a person called 'different' is never matched again.
- DRUG DEAL is a dealer's own name in this rule (fact f); the reader's own no-name list is unchanged.

## The files
| file | FROM | TO | change |
|---|---|---|---|
| `/root/shared/scan_checks_s441.py` | d6f78a0f | see TO_PINS | `run_pass` check 2/3 reads the rule (one exact edit + the two wording lines); one block before the main guard: `same_paper`, `s1091_apart` = the why of the rule's 'two' (S1091's start pass keeps its own narrow rule), `settle_differing_s826` reads the rule once the pass is applied, `s1101_pass` / `s1101_undo`; the main guard learns `s1101 check|apply|undo` |
| `/root/assetapp/asset_register.py` | 50f8efac | see TO_PINS | one appended block: S409's triple a reader of the rule (Approve, the reading, the desk's `hold_first`); an image look-alike at capture is **held** (`dup_why 'held: …'`, flag left empty — the desk's D710 hold and the month sums read it as before) until the paper is read, then the rule (two → the flag stays empty, `dup_why` says why, so the after-the-fact checks still judge the paper; else the amber); 10 minutes with no reading → the amber, as today; a sweep at most once a minute on any page |

## Proven (VM, the 06-Dec bundle)
- own walk `walk_s1101_app.py` **56/56** on the real scan app with a made-up database; control on the FROM bytes **39 red**; 14 mutants (one per clause of the rule, the whole-number test, the person's tap, the desk's 'same', the 'different' pair, the hold) all killed. A cold review (NOT SAFE: 3 MUST + 8 SHOULD) — every MUST and 7 SHOULDs built in.
- S1091 23/23 · S973 26/26 · S1052 14/14 · S754 0 failed · S826 26/26 on the TO bytes (S826's A7, a person's 'same' on two totals within 2 %, stays the person's).
- rehearsal `rehearse_s1101.sh` on a made-up root: dry · red at [4/6] · red at [5/6] · install · again · pass · pass again · undo · reinstall · undo refused · wrong FROM refused · old log ignored · new failure stops.

## Readers (Rule 0)
- **Sanjeevni:** `purchase_app` pass, `scan_register` row 7 and `porders.open_questions` read `bills.status / dup_of / kind / lane` and `scan_question` — the install changes no paper; the one-time pass's pharmacy papers are listed BEFORE it runs (the [5/6] line), and the copy pass proves the pharmacy rows that move are exactly that list. `scan_question`'s row shape is unchanged.
- **The parent:** `packs.py` reads `status<>'rejected'` — the pass's put-back list is told at the close.
- `dup_flag` is read only inside the scan app (fact i); 'held' lives in `dup_why`, so no reader sees a new flag value.

## Install — two lines, in this order
1. The kit (changes no paper; prints at [5/6] what the one-time pass WOULD do):
   `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1101kit && \cp -rp /root/deploy/repo/deploy_kits/S1101_ONE_DUP_RULE /tmp/s1101kit && bash /tmp/s1101kit/install_S1101_ONE_DUP_RULE.sh`
2. After the Sanjeevni chat has read the [5/6] list on the board: `bash /tmp/s1101kit/pass_s1101.sh` (copies assets.db first).

## Undo
`bash /tmp/s1101kit/undo_s1101.sh` — the pass's changes put back first (compare-and-set from its own `bill_audit` lines, `s1101_pass`; it reports what changed since and the rule's later answers it reopened), then the two files from `.bak_S1101_<old pin>`, the scan app restarted, held look-alikes shown as ambers once more after the restart.
