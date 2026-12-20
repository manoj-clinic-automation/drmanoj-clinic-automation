# S1517_LAB_MONTH_REPORTS (NK Pathology, session 747, 20-Dec-2026; his 'proceed' of 18:48)

**The lab's monthly accounts, from 1-Apr-2026,** on the drawing v7 (S746_MONTH_REPORT_PLAN section 8, part a) and the trial run S747_PREFILL_DRY_RUN. His login only; a switch (off) shows them to Dr Bhawna.
- NEW `lab_month.py`: `/finance/lab/month` (my revenue of a month: by source, billed, discount, net, cash, UPI, due; DTH work done and ours; net revenue) . `/year` (+ Excel) .
  `/work` (all work, DTH by kind, the doctors, the money day by day beside the bank's UPI report) . `/patients` (+ Excel: every patient, nothing can be edited or removed) .
  `/due` (DTH receivable by the discharge register) . `/settings` (a sugar test Rs 10, DTH keeps 40 %, each from a month on; who sees the pages).
- `lab_door.py` a9686bea: one MOUNTS line (33). `lab_owner.py` 1667c390: the button "Monthly accounts" on his NK page.
- One sum: a day is `W.day_money` + the balances received that day, the day statement's own. A day read is kept in `/root/labdata/cache/month` (600) under a mark of
  everything it is made of; today is read afresh. The first opening reads the older days a few seconds at a time and says how far it is.
- NOT in it, and said on the pages: what is paid to outside labs, rebates, DTH's payments and TDS (they come with DTH's statements).
- Proof: `walk_s1517.py` (a made-up year worked out by hand; every day since 1-Apr on a copy of the live lab.db against its day statement and against plain SQL; five
  mutants red), `fold_look.py` (every other page unchanged; FOLD_CAME now also passes a value the kit changes on purpose), the 50 earlier walks (S1399 counts 33 mounts).

Install (the box): in Termius `publish S1517`. Undo: `bash undo_s1517.sh`. Every name and number in this kit is made up.
