# S1724_LAB_BOTTLE_TESTS -- how many tests a box of bottled reagent gives, typed by the lab staff (NK Pathology, session 818, 29-Dec-2026)

His word, 29-Dec 20:49: "For the cost tests per bottle, give a system where they can add it."

- NEW `/root/finance/lab_bottles.py` -- `/finance/lab/tools/bottles`, in Hindi: every reagent on the purchase bills that comes in bottles, one box each: how many tests the whole box
  gives. No cost, price, vendor or bill is on it. New reagents on later bills stand there by themselves. One `lab_answer` row (kind `m_bottle`, who, when) for each number.
- A staff tool on "Who has what" (`lab_tools`): it starts with ranjit and sukhveer; its button comes on their home by itself.
- `/root/finance/lab_test_costs.py` 64407901 -> TO -- the Costs page: "Typed by the lab staff, for you to accept" first, with the cost it gives. No cost changes until he presses Use and
  Save. The later of his own number and theirs counts. "CK NAC", "CK MB" and "PPD" on a bill now find CPK, CPK-MB and the Mantoux test.
- `/root/finance/lab_door.py` 963d2788 -> TO -- one MOUNTS line.
- `/root/assetapp/assets.db` (the Scan App's) is only read.

Duty map: this is a tool given by login, not a dated duty: nothing is ever due or late, so no DUTY_MAP line. The walk asks for the button on each login's home and opens the page as each.

Proof: `walk_s1724.py` 94/94, control (the live files) red. Undo: `bash undo_s1724.sh`. No crontab change, no database change by the install.

check: crawl -- the page's doors are signed-in pages.
