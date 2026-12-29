# REPORT S1724_LAB_BOTTLE_TESTS (NK Pathology, session 818, 29-Dec-2026)

- The lab staff have a new page, "बोतल के टेस्ट". It lists the 12 reagents on the purchase bills that come in bottles, with one box each: how many tests the whole box gives.
- Ranjit and Sukhveer have its button. Dr Manoj gives it to others, or takes it away, on "Who has what".
- No cost, price, vendor or bill is on the staff's page.
- What they type stands first on the Costs page, "Typed by the lab staff, for you to accept", with who, the day and the cost it gives. No cost changes until Use and Save are pressed.
- Live since 20:58 IST.

## For the chat
- Live files, read back on the box: NEW `/root/finance/lab_bottles.py` 9863077c · `/root/finance/lab_test_costs.py` 64407901 -> d78bb6f7 · `/root/finance/lab_door.py` 963d2788 -> 10eebf96 (one MOUNTS line).
- Walk 94/94; the control (the live files before) 16 of 94 red. Rehearsal on a copy: forced red restored, full pass, "already installed", undo exact.
- Backups: `lab_test_costs.py.bak_S1724_64407901`, `lab_door.py.bak_S1724_963d2788`. No database changed by the install. clinic-finance restarted once, healthz 200, lock released.
- Checked from his login after the install: the tools of ranjit and sukhveer carry `bottles`, those of sandeep and shivani do not; the staff's page 200, 12 reagents, no rupee sign; Costs, Volumes, Who has what 200.
- NOT seen with my own eyes: the button on Ranjit's and Sukhveer's own home, as their homes cannot be previewed from his login. The list that draws it says yes for both; the walk asserted the list, not the drawn home.
- Data: `lab_answer` kind `m_bottle`, key = the bill item, field `tests`. The later of `m_pack` (his) and `m_bottle` (theirs) counts for the figure shown.
- "CK NAC", "CK MB" and "PPD" on a bill now find CPK, CPK-MB and Mantoux (A).
- Wording: Devanagari, as every lab staff page (D1623), not the Roman script of CLAUDE.md rule 12.
- DUTY_MAP: no line. It is a tool given by login; nothing in it is ever due or late.
- Left out: the CBC machine's reagents. A CBC uses several of them, so one number each does not give its cost. The CBC already has a cost.
- Undo: `bash undo_s1724.sh`, before any undo of S1723.
