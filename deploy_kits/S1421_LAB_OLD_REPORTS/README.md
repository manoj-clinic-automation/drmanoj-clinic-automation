# S1421_LAB_OLD_REPORTS
NK Pathology, session 725, 16-Dec-2026. His 17:24: six old reports lie with the lab, reception's list showed only some. His 17:34: for
a report not at the counter everyone must see where it is (our lab, MDC, Agilus) and the day it is expected.
Why: a report of before the start counted as given unless someone had tapped otherwise; one Labmate never printed could not be put back;
a 'given' could not be taken back; a bill whose blood tests were given took its culture off every list.
- Reception, Reports (his 17:48, 17:50): two counts on top -- at reception / not yet there. Today's at reception (patients . DTH), today's
  not yet there, then ONE list of the older ones, oldest first, each marked: at reception, or where it is and by when. A report is
  reception's own from 'received' (the lab's hand-over or their own tap) till it is given; printed alone is 'printed, take it from the lab'.
  The tab's number and the home card's reports_waiting count what is at reception. Any old report is found by day + Lab No.
- 'Given' on a bill with a slow test asks whether that test was given too; if not, it stays on the list as 'the rest given'.
- The lab's page and Dr Bhawna's desk carry the same list; her home shows 'At MDC . by 17 Dec'.
- New events in lab_event: in_lab, out_back, part_left; srl_sent now carries {"lab", "due"}. No table changes. Setting lab.out.labs
  (default MDC,Agilus) names the outside labs.
- Earlier walks with new words for the same thing: walk_s1291 W22, walk_s1408 C1 C2 D1, walk_s1418 R1 R2 R3, walk_s1345 and walk_s1350 R2 R9.
Files: lab_journey.py ccd87f05 -> a34f8348 . lab_journey_web.py 68a865c6 -> 4a19a0fa . lab_bhawna.py d63024d4 -> 2a10e48b. Undo: undo_s1421.sh.
17:58 first try: every walk green, placed, put back by the installer: one 'Traceback' in the finance log within seconds of the restart,
not shown. The installer now reads the log by log_look.py: says the page, file and error; only an error in the lab's own files puts
the old files back, another page's is named and left.
