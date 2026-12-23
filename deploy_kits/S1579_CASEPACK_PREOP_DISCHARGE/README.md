# S1579_CASEPACK_PREOP_DISCHARGE -- pre-op and discharge from the OT library (the parent, S765, 23-Dec-2026; D1636 kit 3 of 3)

His 'Go' 23:07 IST after S1578 went live. One file: `/root/wa/casepack/casepack_page.html` c91fcc7c (S1578's) -> TO, one more style + script block before `</body>`. Needs S1575. No restart.

- **Pre-op orders tab:** above the pre-op sheet (unchanged), a card from the library for the kind chosen on the OT list tab: investigations, pre-op orders ('as TPA' and 'same' written out), and the THR planning checklist for a THR. Every line editable for this patient; WhatsApp, Copy, Print, and 'Put into the pre-op sheet' (under a marker; a second put replaces it).
- **Discharge tab (new, after Post-op):** his nine discharge sets as chips; each medicine with how often, quantity and its Hindi line; days; advice. Every line editable for this patient (the library itself is changed on his library page); add and remove medicines. A Hindi line he has not ticked in the library says 'not yet checked'. WhatsApp to the patient, Copy, Print.
- Not saved with the case yet (the case's own save is unchanged); the texts go out as he sends them.
- If the library cannot be read, both say so; the pre-op sheet and post-op sheet work as before.

Proof: walk_s1579_browser.py 20/20 beside the real ot_library on made-up data (390, 1024, 1366 px), its control (S1578's page) red; the library unreachable: both say so, the sheet stays. walk_s1579.py on the box 11/11, control 6/11. Screens looked at by a sub-agent. The installer rehearsed.
