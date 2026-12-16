# S1422_LAB_DOCTOR_REPORTS
NK Pathology, session 725, 16-Dec-2026. His 18:11: FNAC, PAP smear and biopsy are reported outside Labmate -- register them there so the
server catches them, and find the road to reception. Agilus is printed in our lab; MDC and every other lab send a hard copy to reception.
1. The staff book the test in Labmate as always (it has them all: FNAC G20S02T01 . PAP G05S01T27 . HISTOPATHOLOGY TISSUE G20S01T01).
2. It stands on Dr Bhawna's desk ('Your reports to write') and home; for the staff it reads 'with Dr Bhawna'. She may give a day.
3. 'Report ready' (hers or the lab's): on the lab's Reports tab -> 'given to reception' -> reception's own till it is given.
4. Agilus: 'Agilus report printed' on the lab's page -> the same road. MDC / others: no button in the lab; reception marks the paper received.
A bill with an FNAC and other tests: the others are given, the FNAC stays on her desk. New event in lab_event: made. Setting
lab.doctor.reports (a pattern) may change which tests are hers. Earlier walk with new words: walk_s1408 C3.
Files: lab_journey.py a34f8348 -> 627b34f5 . lab_journey_web.py 4a19a0fa -> fd6ff510 . lab_bhawna.py 2a10e48b -> 67bd5885. Undo: undo_s1422.sh.
