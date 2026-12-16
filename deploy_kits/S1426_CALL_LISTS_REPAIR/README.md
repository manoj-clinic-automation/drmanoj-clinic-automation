# S1426_CALL_LISTS_REPAIR (the parent, S727, 16-Dec-2026) -- the small repair of the call lists, on his 19:23 and his 'go' 19:36
**1 · The order.** His Call Console listed the oldest first in every follow-up section (sorted by colour, then the due date upwards). Now the latest due date on top;
within one day the not-called first. (The staff page was turned by S1421.)
**2 · A family on one mobile.** The list kept ONE row a number. Now a patient is his mobile and his name (finance.db patient_ref, read only): each has his own row, his own
clinic ID and his own visits; another of the family coming no longer takes him off; 'not coming' filed for one leaves the other; one man in two spellings stays one
row. Where two wait on one number, each row says 'Same number: ...' -- one call is about both. The patient list unreadable = as before, never a wrong ID.
**3 · June's rows.** Eight follow-ups due in June, sent back once, could be cleared only by a filled call sheet (none read since 30-Jun). The engine now clears a sent-back
row more than 60 days old, and the page leaves out what the tracker itself calls 'Expired Unresolved'.
**4 · Alisha's 'Grace period -- not reached'** left in patients reached on an earlier day. Out; her home's line counts the same people (`grace_left` on /api/line).
**Files:** calls_console.py b75e6cb6, calls_staff.py d62e23b9, processor.py c3d00749, reception_home.py 7c8e06ce -> TO_PINS.md5.
**Not in this kit:** his rules for a successful call, the whole list without the 120 limit (plan step p14).
**Proof:** walk_s1426.py 16/16 with six controls; rehearsed: dry, red at 4 and 5, install, again, undo, undo again, drift.
The engine is tested with its own Python (/root/followup_tracker/venv, 3.11): the first run on the server, 20:0x on 16-Dec, stopped at [3/5] because the portal's is older and cannot open it. Nothing had been placed.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1426_CALL_LISTS_REPAIR/install_S1426_CALL_LISTS_REPAIR.sh
