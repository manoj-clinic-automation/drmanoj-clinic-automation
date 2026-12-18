# S1442_LAB_BALANCE_ONCE
NK Pathology, session 732, 18-Dec-2026, on his 'Proceed' (05:45) to the first fault of S732_REVIEW_BEFORE_BUILD.
A balance taken on our page stands on the day statement under "Balances received". When the same bill was then also marked paid in Labmate, its receipt held that money a second time and the drawer looked short, with no CHECK.
- lab_journey_web.py: `_twice`, `_less`, `_taken`; day_money and _late_lines count it once, on the day it came. The bill is measured as Labmate's log had it when the balance was taken, so a later discount is not read as money.
- Nothing else on the statement changes; no CHECK is added; Dr Bhawna's "yesterday" reads the same sum.
- Known limit: a cash balance marked ONLY in Labmate has no date there and stays on the bill's own day, as before.
- day_look.py (in the installer): the days since 14-Dec whose totals change, totals only.
Pin: lab_journey_web.py e974c0f2 -> TO_PINS.md5. Undo: undo_s1442.sh.
