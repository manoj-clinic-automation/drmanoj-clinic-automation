# S1425_LAB_TEST_STILL_TO_COME
NK Pathology, session 728, 16-Dec-2026. F-2260 (and F-2246).
Why: "given" on a bill with a culture only ASKED whether the culture was given too; a wrong OK took it off every list (seen 18:57 on a bill of
16-Dec). Labmate itself knows: the result line of a test not done is EMPTY; a long result stands as the words "Patient report" (148 printed
bills of December read: 5 cultures with the words, 2 empty, the two that were truly outside).
- "दी ✓": no question. A slow or outside test with no result stays on every list by itself ("अभी बाकी URINE CULTURE . लैब में"); the rest is given.
  The question is kept only where Labmate's result lines of the bill are not here.
- "रिपोर्ट आ गई" on that card means the REST came; on the row of the awaited test it means that test.
- "कहाँ है . कब तक": which test (ticks, when the bill has more than one), where, by when. Two labs at once: each with its own day and its own button.
- Our own culture: once its result is in Labmate and printed after the rest was given, the row says "तैयार . लैब से लेनी है" by itself.
- FNAC / PAP / biopsy are never judged by Labmate: they wait for Dr Bhawna's "Report ready".
- /finance/lab/api/balance_line: + patient_n, patient_p (what its page starts with).
Events: srl_sent / in_lab may carry {"tests", "what"}, out_back / made {"tests", "what"}, part_left {"codes"}; without them everything reads as before.
One-time step: 16-Dec no. 2 back on the list for its culture; others of the kind only counted (seed_s1425.py).
Pins: lab_journey.py 0fbe0ef0 -> fedb9e02 . lab_journey_web.py fd19a4d4 -> b21f1326. Undo: undo_s1425.sh.
lab_journey_web.py was read whole before this change (S728). Walk 16/16; the old files red; eleven mutants red.
