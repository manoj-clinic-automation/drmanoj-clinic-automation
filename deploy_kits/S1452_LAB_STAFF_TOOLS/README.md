# S1452_LAB_STAFF_TOOLS
NK Pathology, session 734, 18-Dec-2026. The staff's price tools, each a module with its own list of logins (finance setting lab.tool.<id>.logins), his words of 09:04 - 09:08.
- /finance/lab/tools : who has what, one tap gives or takes (his login). First: Shivani, Alisha, Shavez. The button comes on the person's home by itself (/finance/lab/api/tools.js, loaded by home_foot.py and portal.py).
- /finance/lab/tools/rates : the A4 rate list from the test master; the staff's copy with the vial, the patients' without (?for=patient).
- /finance/lab/r/estimate : home collection with its charge and locality; fasting and report time as the test master has them, "not confirmed" where nobody has confirmed; the four "sample when" buttons work in Chrome again.
- /finance/lab/tools/ask : a home collection outside the area; Dr Manoj or Dr Bhawna answers, the first answer stands. /finance/lab/tools/home : the limit, the charge, the free packages, the localities, the lines that are true.
- /finance/lab/tools/why : what to tell the patient.
Switch: take a login off on /finance/lab/tools. Table: lab_home_visit in lab.db. Undo: undo_s1452.sh. Labmate is never written.
