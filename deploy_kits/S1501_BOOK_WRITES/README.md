# S1501_BOOK_WRITES (Sanjeevni, S742, 20-Dec-2026) -- plan V2 kit 6b: one hand writes an order line's state
His "Ok" 05:13 on `S742_KIT6_PLAN_v2` and 05:44 ("publish this kit now, today"). **Installed OFF: nothing anyone sees changes.**
1. **order_book.py** -- `project()`: the order book's own answer written into the columns the old writers filled (the bill's own packs by
   stock_figure.carried and porders._s628_packs, as detect_supplies wrote them), never over a value already there, never on a line reception
   marked missing or he marked never came; complete orders closed by porders' own door; each write kept in `order_book_write` for the undo.
   The book is built first when it is over 12 minutes old (the cron's lock shared).
2. **porders.py** -- while setting `book.writers_off` is 1, detect_supplies (its three rounds and the S952 scan repair) gives way to
   `order_book.project`; the name list still learns. Taps, his never-came and his Hub picks write as before.
**The switch (Wednesday 23-Dec at the earliest, after three clean nights of the check S1500 added):**

    bash /root/deploy/repo/deploy_kits/S1501_BOOK_WRITES/switch_s1501.sh on

It refuses while the nightly check is not clean. `switch_s1501.sh off` turns it back; `switch_s1501.sh state` shows it.
**Proof:** walk_s1501.py 15/15 on the 20-Dec copies (switch off = the old pass exactly, 75 lines; switch on: 72 lines as the old pass wrote
them, 3 where the book reads the bill Marg's match missed or put elsewhere -- MATCH_AGREE's own cases); old files 6 red; mutate_s1501.py 10/10;
171 pages as him, Darpan and Shivani with two weeks written by the book: only ONKET DT (F-2132) differs; Python 3.9.25; rehearsal.

**From the phone (Termius):**

    publish S1501
