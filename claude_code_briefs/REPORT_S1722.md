# REPORT S1722_LAB_COST_LIST (NK Pathology, session 818, 29-Dec-2026)

- The Costs page of the lab now opens on every test, one by one. For Dr Manoj and Dr Bhawna only.
- On top: the 63 tests done since April that have no cost, by kind, the busiest first, with a box to type each cost.
- The price we charge and the cost to us stand side by side in two boxes. Both can be changed there. There is one price list only.
- Beside a test stands what the last scanned purchase bill says, with a "Use" button. No cost in use was changed by this kit.
- Four Gaurav Scientific bills (30 Jul, 31 Aug, 29 Sep, 30 Oct) have only their last page scanned.

## For the chat
| live file (/root/finance) | FROM | TO, read back |
|---|---|---|
| lab_volumes.py | 17f0e289 | 027e8e6e |
| lab_costs.py | ad2177dd | 5e31e50d |
| lab_test_costs.py | new | 9b1aaa8b |

- Installed 20:21 IST under the build lock (released). clinic-finance restarted, healthz 200, the five doors 302 to an unsigned caller, the log clean.
- Walk 76/76; control (the live files alone) red, 22 of 76. Rehearsed on copies first: forced red at 5 put back, full pass, second run "already installed", undo.
- Backups: `lab_volumes.py.bak_S1722_17f0e289`, `lab_costs.py.bak_S1722_ad2177dd`. No database backup: the install changes no database.
- Undo: `bash /tmp/S1722_LAB_COST_LIST/undo_s1722.sh` (or the kit's own copy). Undo S1722 before S1721.
- Price: `lab_answer` `m_rate` through `lab_master.save`, the same as Tests and packages. Cost: `m_cost`. New kind `m_pack`: tests in a pack, only when typed.
- The Scan App's `assets.db` is read only (`bills` lane `lab_purchase`, `bill_items`). Nothing written, no file of that project touched.

## Assumptions the page states on its face
- A bottle in ml counts as 1 ml a test until corrected. VIDAS boxes count as 60 tests.
- A bill's figure leaves out controls, repeats and lost strips.
- Bill 2217: the Finova items are left out, as they were returned (the pen note on the bill).

## Not done, named
- The older price figures in the masters file were not merged or removed: the walk-in card differs on 3 tests, the website sheet on 20. His decision.
- No pack price yet for the electrolyte machine (reagents came free with it) nor for the blood counter's cost per CBC.
- No staff duty added or moved; DUTY_MAP unchanged.
