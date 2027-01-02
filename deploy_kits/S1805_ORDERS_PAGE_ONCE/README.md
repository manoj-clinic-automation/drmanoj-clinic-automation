# S1805_ORDERS_PAGE_ONCE — reception's order and bill screens, every function written once (Sanjeevni S830, 02-Jan-2027; plan v2.1 step 5, file 4 of 5)

`porders_s454.py`: 16 names stood more than once (40 definitions, the order page five deep); now one each. 4,859 → 4,571 lines. No screen, no wording and no door is changed.

- Order karna hai = `_order_page` + the red box + the sent record + the lines to send back, or reception's one-line-a-dealer screen in its place. A part that fails is left out and the page stands.
- Aaj ka bill kaam: one list of groups (`s736_model`), one page.
- The fourteen hooks this file sets on other order files stay (crons run without them, so moving them would change what the crons do); the head of the file names them.
- Only when a part fails: one dealer's screen now keeps the parts that still work, and reception's home no longer shows the parked month's link.

Proof: side by side with the live file on the 2-Jan database, the clock stopped at six moments of the order day (sheet in, locked, final, Darpan's list, late orders, as it stands), with the flow on and off, the phone silent, ordering held; the pages of five logins, the taps, the nightly pass: every answer and table equal. Seventeen parts made to fail in turn: equal but for the two above. Of nine faults put in on purpose the side by side found five, the walk the other four. The installer repeats it on copies of the live databases. Walk 13/13, control 8/13. Undo: `undo_s1805.sh`.
