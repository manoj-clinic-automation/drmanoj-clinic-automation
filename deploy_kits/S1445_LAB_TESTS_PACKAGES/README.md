# S1445_LAB_TESTS_PACKAGES
NK Pathology, session 732, 18-Dec-2026. Rates, packages, costs and monthly expenses as drawn (canvas 'Tests and packages', screens 1, 1b, 1c) and as ruled at 07:11 and 07:19.
- /finance/lab/tests : every test (rate, cost, sample, report time, how to take it, what to tell the patient, in use, only inside a panel) beside every package (tests, total count, MRP = the total of the rates, his price, profit). The two old short addresses open it; their old pages stand at ?old=1; /finance/lab/masters is as it was.
- /finance/lab/tests/costs : each package's cost and profit, the lowest first, on today's machines or with the EM200.
- /finance/lab/tests/expenses : the months since April: salaries, electricity (the ICICI bill, one third), internet, waste 900, AMC, breakdowns, replacement (only a machine still to be bought), the DTH lab apart with its switch; patients from Labmate; what each patient carries.
- One test is charged and counted once (F-2280): inside a panel, shared by LFT and KFT, four lipids = the profile. A/G ratio, VLDL and T4 have no rate and are not offered alone.
- The data step adds rows to lab.db's lab_answer (via S1445): the rates decided on 17-Dec and the 53 packages as drawn. Nothing is overwritten; undo_s1445.sh marks them undone.
- Seen by the owner and lab.masters.logins (Dr Bhawna) alone. Replaces S1432, withdrawn and never installed.
Pins: TO_PINS.md5; lab_door.py 750c6259 before.
