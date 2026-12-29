# S1710_LAB_IPD_SERIES
NK Pathology, session 810, 29-Dec-2026. His 11:58: "Flagging of incorrect sequencing of IPD numbers ... 6,000 series was going on and one
patient was entered in 4,000 series without any flags or checks or warnings." (His rule of 10-Dec, S668: an out-of-sequence IPD is flagged.)

**Found:** an Ayushman sample, IPD 4372, logged at DTH on 27-Dec while the series ran at ~6,300-6,400. The check at entry
(`lab_journey.ipd_warning`) was silent because any number 'seen before' was never warned about -- with no date and no financial year,
though IPD numbers restart every 1 April. Its line was amber, a second Save took it, nothing was kept afterwards; Labmate's own IPD
numbers were never judged.

**Built:** NEW `/root/finance/lab_ipdseq.py`; `/root/finance/lab_door.py` 7074d086 -> TO_PINS (one MOUNTS line, after S1696).
- the series: this financial year's top of the last 30 days (reception's and DTH's entries + Labmate's DTH indoor bills), the highest
  number with two others within 100 below it.
- out of it: more than 150 above the top, or more than 400 below it and not seen on an earlier day of the 45 before (an admitted patient's
  earlier samples vouch; the same day never does).
- at entry: the amber line, now naming the series; Save again keeps it (as before).
- afterwards: a list (last 7 days) on https://followup.dr-manoj.in/finance/lab/pending and https://followup.dr-manoj.in/finance/lab/r
  (Hindi) and https://followup.dr-manoj.in/finance/lab/me (English) until the number is corrected (entry or Labmate: the line goes by
  itself) or someone says it is right (POST /finance/lab/ipdseq/do; NEW table lab_ipdseq_ok; an event ipd_series_ok).
- off: touch /root/labdata/_off/IPDSEQ_OFF.

Proof: walk_s1710 23/23, control (the live lab_door.py) red; S1696 21/21, S1685 12/12, S1683 10/10, S1666 24/24, S1679 18/18,
S1643 30/30 on the new files. check: none -- a page list the lab works itself; the doctor's 'errors' and 'crawl' checks read the pages.
Undo: undo_s1710.sh.
