# S1466_LAB_URINE_RM -- NK Pathology, session 734, 18-Dec-2026

His 14:00: "PHYSICAL EXAMINATION, CHEMICAL EXAMINATION, MICROSCOPIC EXAMINATION this is Urine RM test, so should display in apps like this".

- `lab_one_exam.py` (new): the parts of one examination under one name: Urine R/M, Stool R/M, Semen analysis; body fluids by their heading. Only sugar or albumin: "Urine sugar", "Urine albumin".
- Used by the cards, reports, statement and Dr Bhawna's pages (`lab_journey.tests_of`), bill changes (`lab_activity`: UR/M, C, M), the DTH lists (`lab_staff`, `lab_discharge`).
- The test list: "Urine R/M" and "Stool R/M" once each; "Urine / Stool physical examination" are the same test and stand no more. Also on a booking and its slip. No rate changes.
- A tap kept earlier for one of the three parts still stands.

Install: `bash /root/deploy/repo/deploy_kits/S1466_LAB_URINE_RM/install_S1466_LAB_URINE_RM.sh`
Undo: `bash /root/deploy/repo/deploy_kits/S1466_LAB_URINE_RM/undo_s1466.sh`
