# S1459_ENQUIRY_PART_READY -- NK Pathology, session 734, 18-Dec-2026

Seen live on the Enquiry (S1458) at 12:57: a report at reception was said to be "ready" though its bill holds tests that go outside. `lab_enquiry.py` now asks reception's own
hand-over rule (`lab_journey.still_to_come`): with a test still to come it says that some tests are ready and names the others; when that is not known it says to ask the lab.
One function, no other change.

Install: `bash /root/deploy/repo/deploy_kits/S1459_ENQUIRY_PART_READY/install_S1459_ENQUIRY_PART_READY.sh`
Undo: `bash /root/deploy/repo/deploy_kits/S1459_ENQUIRY_PART_READY/undo_s1459.sh`
