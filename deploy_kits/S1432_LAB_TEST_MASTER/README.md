# WITHDRAWN at the S730 close, 17-Dec-2026 (F-2280): never installed; its installer now installs nothing. The test master is built anew (D1502).

# S1432_LAB_TEST_MASTER (NK Pathology, session 730, 17-Dec-2026)
His 'yes' 01:08 on the drawing (canvas 5f4e36d2, boards PackRates and PackRatesPhone), and: every test of the rates page and of his Excel lists in it.
- NEW /root/finance/lab_master.py: 'Tests and packages' at /finance/lab/rates and /finance/lab/packages. Rates, samples and report times of every test;
  packages and sets beside them; add a test by a few letters; the MRP is the total of the rates and is never typed. One Save, all or nothing (a:'ms_save').
- NEW /root/finance/lab_test_list.py: the list: one name a test, its words, its keys elsewhere, its sample. Made from the rates page, the walk-in card, the
  website, the outsource list, the 2021 DTH list, the May-2026 master. A rate from an old list is only offered on a button.
- lab_door.py: one MOUNTS line, before lab_masters_page (which stays the engine; its full page stays).
- Store: lab_answer, as before; NEW kind m_test. Data step: the confirmed packages' MRPs written once. The report time is read by the journey at once; the
  sample and the place are kept, and shown to staff by the next kit, once confirmed.
Walk 13/13 (the old files red), 7 earlier walks green (S1301's in today's words: a typed MRP gives way to the total). Undo: undo_s1432.sh.
