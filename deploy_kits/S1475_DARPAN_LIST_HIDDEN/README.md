# S1475_DARPAN_LIST_HIDDEN (Sanjeevni, S718, 18-Dec-2026) -- the system's list off Darpan's order page; the OK with its own date
The owner, 18:48: continue the "no order recorded" message, but hide the system's list of medicines from Darpan's page. (The fault: parent_S736_sanj_darpan_order (1).)
**Setting** orderwatch.box 1 -> 0 (the old value kept in s1475.was). orderwatch.on stays 1: the 17:00 push goes on, to him and Darpan.
**darpan_book.py:** tab() gives ok_day and ok_today. The lock itself is unchanged: it goes by the newest sheet, so an OK'd list never reopens by itself.
**darpan_kal.html:** an OK of an earlier day reads as the last order's OK with its own date, and the empty list says the new Marg sheet has not come. Today's OK reads as before.
**Not in this kit:** the medicines that need a look, answered before the OK (after V2 kit 6, with the new home's door).
**Proof:** walk_s1475.py 12/12, the old files 8 red; page_s1475.js 10/10 (node, a build proof), the old page 4 red; 12 mutants all red; rehearsal on a made-up root.

**From the phone (Termius):**

    publish S1475
