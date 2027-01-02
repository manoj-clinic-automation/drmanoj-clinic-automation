# S1799_PURCHASE_ONCE — the purchase file, every function written once (Sanjeevni S830, 02-Jan-2027; plan v2.1 step 5, file 2 of 5)

`purchase_app.py`: 27 names stood more than once (69 definitions, up to seven deep); now one each. 11,103 → 10,402 lines. No screen, no figure and no door is changed.

- The match of a scan against a bill reads from top to bottom: `_rematch` > `_rematch_papers` > `_rematch_once` > `_rematch_links`; `_match_s439` holds the pairing rules, `_why_s439` names the reason's rules in their order.
- One lock gate, one payment table, one `_pay_rows`. Nine functions and two retired pages that nothing called are gone. The main block stands at the end, so `purchase_app.py rematch` loads the whole file.

Proof: side by side with the live file on the 2-Jan database and made-up scans (pages of four logins, the doors, Marg's reports pushed again, the pass from nothing, with its switch off and with a failing reading): every answer and table equal. Of three faults put in on purpose the side by side found two; the third (one dealer, two number series) is held by the walk (W08). The installer repeats it on copies of the live databases. Walk 16/16, control 14/16. Undo: `undo_s1799.sh`.
