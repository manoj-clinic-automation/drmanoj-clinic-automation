# S1722_LAB_COST_LIST -- every test's cost and price on one page (NK Pathology, session 818, 29-Dec-2026)

His words, 29-Dec 20:11: the tests without a cost, for the semi-automatic, electrolyte, hormones and so on, on the top or as a separate section, so that they can be
added; the rates of the tests to be editable; the scanned purchase bills give the current cost of the reagents. 20:13: one source of truth for the price we charge.

- NEW `/root/finance/lab_test_costs.py` -- the first view of `/finance/lab/tests/costs` (him and Dr Bhawna): the tests without a cost by kind, the busiest first; the tests
  whose last purchase bill says something else; every other test. A price box and a cost box on each, one Save.
  - ONE STORE: the price is written by `lab_master.save` as `m_rate`, the cost as `m_cost`, both in lab.db `lab_answer`, exactly as on Tests and packages. No second list.
    New there: kind `m_pack` = how many tests one pack gives, only when he corrects it.
  - The bills are the Scan App's `/root/assetapp/assets.db` (`bills` lane `lab_purchase`, `bill_items`), opened read-only. GST on top is spread over the bill. A bottle in ml is taken as
    1 ml a test until corrected; VIDAS boxes as 60 tests. A bill's figure is only shown; it is in force when he presses Use and Save. Without the file the page stands.
- `/root/finance/lab_costs.py` ad2177dd -> TO -- the address opens on that list; the packages as before on its second tab (`?v=packs`, `?m=em`).
- `/root/finance/lab_volumes.py` 17f0e289 -> TO -- a closed month that had no cost for a test takes the one typed since; a cost a month was closed with stays.

Proof: `walk_s1722.py` 76/76, control (the live files) red. Undo: `bash undo_s1722.sh`. No database is changed by the install, no crontab change. No staff duty is added or moved.

check: crawl -- the page's doors are signed-in pages.
