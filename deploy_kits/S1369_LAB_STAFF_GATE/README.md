# S1369_LAB_STAFF_GATE (the parent, S715, 15-Dec-2026)
**Sukhveer and Ranjit** (read from Sukhveer's own login, 16:49):
- finance_app.py's front gate asked for a pharmacy role on /finance/lab/..., so every lab page and door sent the lab's own staff back to their
  home. Now a login NK Pathology itself names (its lab staff, collector, centre and DTH lists, read through NK's own functions) passes that gate
  for /finance/lab/... only. No role is granted; every lab page keeps its own door.
- Their home: parts switched off for a person are no longer drawn (Sukhveer saw Dr Bhatia, DTH lab and Subah ki list); the tick beside Aaj ka
  kaam is counted from his own list (it stood there with work open); Report baaki shows its number (its own blood-only door); the lab link and
  each patient row open the staff's list, not Dr Bhawna's pages; when the lab list does not come the card says so.
- Meri attendance has the Home bar (sukhveer, ranjit).

**Darpan** (the owner, 16:45): the cash line names the oldest pending day and opens it; '<- Portal' on Stock milaan, its count page and the
Vaapsi Desk; the Daily Sale tile off his portal (the page stays). F-2204: Shavez's bar on the two Stock milaan pages too.

Files are made on the box from the live bytes (make_s1369.py). Proof: walk_s1369.py 19/19 (control 5/19, five mutants red); walk_s1369_js.js 8/8
(control 2/8, jsdom); rehearsal dry / red4 / red5 / install / again / undo / drift.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1369_LAB_STAFF_GATE/install_S1369_LAB_STAFF_GATE.sh
