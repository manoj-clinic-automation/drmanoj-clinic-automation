# S1745_ONE_EXPENSE_FIGURE (the parent, session 828, 30-Dec-2026; D1768)
The last step of S824_EXPENSE_SINGLE_SOURCE_PLAN: the pages that showed a month's X-ray expenses by their own reading now read expense_month, as Net profit does.
- finance/xray_place.py 84bea742 -> TO: films, papers, AMC and batteries come with the page from the table; the browser asks the Scan App for the films' sizes alone, and its silence costs only those lines (F-2545).
- finance/month_read.py d712b5e7 -> TO, month_page.html 06b0999b -> TO: the console's month view -- the X-ray's expenses are the table's rows (films bought); films used stay as information, their worth said, not added.
- finance/group_revenue.py 4899b6da -> TO: the Group board says to which day the shop's cash and UPI run when that is past Marg's last sale day.
- A month the table does not hold is read as before. The packs' income sheet carries no expense: nothing to switch there.
- Proof: walk_s1745.py 14 (the control 10 red), broken copies caught, both pages run in a real browser with the Scan App answering, answering otherwise and down.
