# S1593_OT_STORE_LINK — the OT store's lines linked to his list (the parent, S765, 24-Dec-2026)

His word 07:10 IST, relayed by the Scan App (board `messages/scanapp_S763_to_parent_master_gaps`): many OT store lines have no entry in his master
list to pick, and the two projects do not coordinate by themselves.

| file | from | to |
|---|---|---|
| /root/finance/ot_library.py | f00f3313 (S1583) | see TO_PINS.md5 |

* **Table** `otl_store_link(ots_key TEXT PRIMARY KEY 'ots:<id>', item_id TEXT NOT NULL, at TEXT, by_whom TEXT)` in /root/finance/finance.db, exactly
  as the Scan App asked; made empty at the first opening. The Scan App's kit S1592 reads it read-only and links by itself. A merge re-points it.
* **His page** https://followup.dr-manoj.in/finance/ot gets **From the OT store**: the store lines not yet in his list (from the Scan App's counts
  door `own[]`; implants and K-wires left out), each with **Add as new item** (made under the right shelf: injections, IV fluids, sutures, consumables)
  or **Match** to an item of his list; **Unlink** takes two taps. Every link is in the item's history.
* **The read door** /finance/ot/api/library keeps every key and adds `store_links`.
* Undo puts the file back; the table stays with any link he made.
* Proof in the build: walk_s1593 15/15 (made-up data and a copy of today's finance.db), control red 0/15; the browser walk 15/15 at 1366 and 390 px
  (srv_s1593.py, a made-up counts door); S1582's 25/25 and S1583's 22/22 browser walks green on the new file; the store door down: the page stands and
  says so; the rehearsal on a made-up root.
