# S1808_DARPAN_FLOW_ONCE — Darpan's page and the purchase flow, every function written once (Sanjeevni S830, 02-Jan-2027; plan v2.1 step 5, the last two files)

`darpan_kal.py` (2,774 → 2,696 lines; 5 names stood 18 times, the order tab eight deep) and `order_flow.py` (2,648 → 2,508 lines; 8 names stood 23 times, the pages' bar six deep). One definition each now. No screen, no wording and no door is changed.

- Darpan's order tab = `_s485_tab` + seven parts in one list (`_tab_one_list`, `_tab_system`, `_tab_road`, `_tab_check`, `_tab_hold`, `_tab_book`, `_tab_look`). A part that fails is left out and the tab stands.
- The seven purchase pages = the bar + the month line + that page's own dress (`S1060_DRESS`). A step that fails is left out.
- `groups()` = the tracker's reading, then the order book over it.

Proof: side by side with the live files on the 2-Jan database, the clock stopped at six moments of the order day, six logins, every page and the saving doors: about 1,180 answers and tables each time, all equal. Twenty-four parts made to fail in turn: equal (one reader that cannot fail was forced to, and only there the answers differ). Of twelve faults put in on purpose the side by side found eight, the walk the other four. The installer repeats it on copies of the live databases. Walk 16/16, control 9/16. Undo: `undo_s1808.sh`.
