# S1427_LAB_TEST_FINDER
NK Pathology, session 728, 16-Dec-2026. His "MOCKUPS OK" 20:23 (canvas "NK outside tests: one search box").
- NEW `/finance/lab/test` (lab_finder.py): one search box over 66 tests -- NK, Agilus (with the number for the hand-filled form), MDC / Charak;
  sample, report day, payment. A line to it under the tabs of reception's Samples and Estimate, the collection app, the lab's pending page.
- The same list tells the journey which lab a test goes to and its days: a culture says MDC, not Agilus; Anti CCP is ours, 1.5 hours; the
  "where . by when" form opens on that lab; Charak is in it. A person's "in our lab" stands above the list
  (his report 20:41: such a row still said Agilus). A time agreed on the rates page stands above the list's.
- Rates page: the walk-in card's price, or the outsource list's (named so), in the rows it could not meet by name; different = "Left to
  decide", and out of the "Labmate's rate is right on every row" button. The Estimate keeps its rate until he decides. A decided rate shows in
  the search by itself.
- Dr Bhawna's home: a test that goes out and nobody marked as sent is listed ("Goes to MDC . not marked sent"); it stood in neither list.
- PSA 3540, insulin 3192, folic acid 3522: his numbers; not printed in Agilus's 2025 list. Iron studies 3533HD: Agilus's 2024 list.
Earlier walks changed by design: s1291 W22, s1295 Q1 Q7 (a culture is known as outside without the map), s1297 E9 (culture 72 h), s1399 G6 (14 mounts).
lab_bhawna.py was read whole before this change. Undo: undo_s1427.sh.
