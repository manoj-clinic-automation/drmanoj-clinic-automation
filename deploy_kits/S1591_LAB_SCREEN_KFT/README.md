# S1591_LAB_SCREEN_KFT (NK Pathology, session 761, 24-Dec-2026)

His 04:20: "If we take out the protein AG ratio albumin from the kidney block, so that has to be a KFT profile in the lab made. So that KFT profile should be one
which is used only for the screens, because independent KFT profile should contain these tests." His 07:29: "And the kft profile to be created for screen
packages without the proteins?"

Labmate already has the two: G00S02T13 (KIDNEY FUNCTION TESTS - KFT, the Screens' block) and G00S06T11 (KIDNEY FUNCTION TESTS, booked on its own). Our agreed
list said the Screens' block held the four protein tests (so Labmate matched it and the page asked nothing), and KFT alone did not.
`/root/finance/lab_test_list.py` a0e99c85 -> TO: G00S02T13 = urea, creatinine, sodium, potassium, ionic calcium; G00S06T11 = the same + total proteins,
albumin, globulin, A/G ratio. LFT for the Screens (G00S02T14) keeps the proteins, so a Screen prints them once.
`/root/finance/lab_labmate.py` 46178ca3 -> TO: both kidney blocks are always checked, so the For Labmate page's 'Tests inside packages' asks support for both.
The names stay as they are: Labmate prints a block's name as the heading on the patient's report.

Install: `publish S1591`. Undo: `bash undo_s1591.sh`. Proof: walk_s1591 36/36, control red, 28 mutants red.
