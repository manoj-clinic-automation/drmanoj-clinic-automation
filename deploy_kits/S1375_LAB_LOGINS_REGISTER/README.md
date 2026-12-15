# S1375_LAB_LOGINS_REGISTER (the parent, S715, 15-Dec-2026)
Read from Ranjit's own login: all his lab pages open, but 'Meri attendance' answered "No access" (his portal login is ranjit, the staff register
knows him as Ranjeet / ranjeet), and 'Aaj ka kaam' opened on "this list has not begun".
- data_s1375.py names the lab logins on their own register rows (sukhveer, ranjit, sandeep, surendra, vikky): only when exactly one active person
  fits and the row's login name is empty or his own first name; audited in the register's audit_log; undo puts back what stood there.
- staff_home.py: the 'Aaj ka kaam' button is drawn only when the person has a started list.
Proof: walk_s1375.py 7/7 (control 6/7), jsdom, S1369 19/19, S1373 9/9 on the new file; rehearsal.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1375_LAB_LOGINS_REGISTER/install_S1375_LAB_LOGINS_REGISTER.sh
