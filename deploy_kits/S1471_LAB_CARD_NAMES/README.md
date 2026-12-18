# S1471_LAB_CARD_NAMES -- NK Pathology, session 734, 18-Dec-2026

His 16:39: "FSH, LH, E2 ... CBC, these names also need change for our patients' cards. Search all tests also."

- `lab_one_exam.CARD`: every test in use in 24 months by its short name on the patients' cards, the day statement and the bookings. Met by Labmate's name, never by a code.
- A test not in the list keeps Labmate's name. The registers (Ayushman / TPA) keep the full names.
- What is judged by a name (which lab, whose report, the hours) is judged as before: walk_s1471 N3 holds it over every test.
- Dr Bhawna's cards: FSH and LH stood under wrong codes and were never met; put right.

Install: `bash /root/deploy/repo/deploy_kits/S1471_LAB_CARD_NAMES/install_S1471_LAB_CARD_NAMES.sh`
Undo: `bash /root/deploy/repo/deploy_kits/S1471_LAB_CARD_NAMES/undo_s1471.sh`
