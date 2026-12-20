# S1520_LAB_TICK_ALL (NK Pathology, session 747, 20-Dec-2026; his 20:28)

661 patients of the centres since April have no slip number; a collection charge waits for where the sample was collected. Ticking them one by one is too much.
- `lab_month.py` f2cf4a9f -> TO_PINS. `/finance/lab/month/charge?c=*`: every centre's patients of a month with no slip number, together: Tick all, or one centre's; untick
  those who came to our lab; one tap for "Collected at the centre", one for "Given at our lab". The months stand on top with how many still wait in each.
- The same "Tick all" on each list of one centre's own page. A tick can be changed or taken back there: the patient then stands where the slip says, or waits again.
- At most 1,000 patients in one tap, and more is refused and said (S1518 left out those after 500 without a word). Each tap is kept with who and when, as before.
- How a day is read is unchanged, so the days kept on the disk are used as they are: no long first opening.

Install (the box): in Termius `publish S1520`, after S1518. Undo: `bash undo_s1520.sh`. Every name and number in this kit is made up.
