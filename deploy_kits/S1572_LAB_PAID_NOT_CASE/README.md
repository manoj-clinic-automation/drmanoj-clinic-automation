# S1572_LAB_PAID_NOT_CASE (NK Pathology, session 761, 23-Dec-2026)

His 19:41: an Ayushman / TPA patient's test is sometimes billed in Labmate as a paid one (DTH OPD, DTH IPD paid) -- "it is a paid sample then". The DTH backlog's
case cards (`/finance/lab/register`) did not look at how Labmate billed a test: a paid test of the patient's IPD or name was ticked and counted in the case.
Now every Labmate line on a card says how Labmate billed it (Ayushman, TPA, DTH PAID, 1 NKP (Self)); a PAID bill is marked "Paid sample, not part of this case"
(staff: "पैसे देकर हुई जाँच, इस केस में नहीं गिनी"), is never ticked by itself, and is kept out of the case's Labmate figure, its IPD and the agreement of two
records; a statement line never pairs with it. The staff can still tick it from the slip. A case saved from the slips keeps what was saved.

One file of `/root/finance`: `lab_register.py` 01d5fa75 -> TO_PINS. Install: `publish S1572`. Undo: `bash undo_s1572.sh`. Every name and number here is made up.
The install prints, from a copy of the live lab.db, how many cases change stage (a case whose figure counted a paid test may go back to the slips).
