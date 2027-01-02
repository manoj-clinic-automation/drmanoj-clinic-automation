# S1800_SCAN_REGISTER_ONCE — the purchase check's rules, every function written once (Sanjeevni S830, 02-Jan-2027; plan v2.1 step 5, file 3 of 5)

`scan_register.py`: 37 names stood more than once (93 definitions, the check page eleven deep); now one each. 7,525 → 6,681 lines. No screen, no figure and no door is changed.

- The purchase check reads from top to bottom: `check_body` = `_check_page` + six named parts; a part that fails is left out and the page stands.
- What holds a month's NEFT is one function, `s740_holding`. Before, `s740_pending` looked at which function had called it.
- One register, one list of Amir's corrections with its proof, one reading of the dealers' summaries. Dead code is gone.
- One wording shows where it was meant to: under rule B (not the rule in force) the note of the awaited credits also stands when the month is on hold.

Proof: side by side with the live file on the 2-Jan database, with made-up scans, dealer summaries and returns (6 sets; each month; both hold rules; releases; the taps; the reminders; twenty parts made to fail in turn): equal but for that note. Of eight faults put in on purpose the side by side found six; the other two are held by the walk (W11, W17). The installer repeats it on copies of the live databases. Walk 17/17, control 10/17. Undo: `undo_s1800.sh`.
