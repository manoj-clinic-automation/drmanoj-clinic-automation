# S1766_NK_DTH_SOURCES (NK Pathology, session 829, 31-Dec-2026)

**His words, 31-Dec-2026 12:31:** "First, retrieve the data which is there for these patients and what has been marked paid in the Excel sheets, and then use that data as a reference ... And this,
which I have provided to you, should then match things much better than your present match."

A line of a statement that the day, the name and the rupees leave open is now matched, only when exactly one stay answers:
1. by the discharge day and the rupees;
2. by the discharge Excel, which has the case paid for that very month;
3. by the day of the lab bill (the Excel's own column "Lab bill dates", for the lines it took from DTH's monthly statement) and the rupees;
4. by Labmate's bills of that name that together make the rupees.
The page says which it was. A line with bills in Labmate but no line in the discharge register shows the bills. Nobody is marked paid before the Confirm button, as before.

| file | from | to |
|---|---|---|
| finance/lab_dthread.py | 05ccd447 | see TO_PINS.md5 |

Undo: `undo_s1766.sh`.
