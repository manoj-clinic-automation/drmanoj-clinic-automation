# S1403_SHIVANI_HOME (the parent, S722, 16-Dec-2026) -- clean-up step 4: Shivani's own home
**What.** At sign-in Shivani gets her own home (his FINAL 10:46, mock-up v11) in place of the tiles: one Call Console line (today's and the grace period's
follow-up calls as connected / called / total), the missed calls as narrow strips (today red, earlier days yellow with the date), WhatsApp in one folded line,
Subah ki entries and Aaj ka kaam opening in place, the Lab daily statement (Today / Yesterday) with the lab pages, the Sanjeevni order in one line, Scan, Slips,
nine pages, the rest under 'Aur'. Her old tiles stay one tap away ('Saare tiles'). The pages she opens carry the way back.
**Files.** NEW `/root/finance/reception_home.py` (served at /finance/mine through the common frame) . `/root/portal/home_frame.py` 83992b2a -> her rows .
`/root/portal/calls_staff.py` 5b645bd0 -> one read-only door, GET /portal/console/staff/api/line (counts only, kept 60 s) . `/root/portal/portal_push.py` ea029b44 ->
the alert bar's script also serves a login with a ringing phone on its own home (else her call alert would stop renewing itself).
**Also.** Parvesh has left: that portal login is switched off (clinic_users.set_active, signed out everywhere). --undo leaves it off.
**Nobody else's screen changes.** Proof: walk_s1403.py 18/18 (everybody else's portal, register and finance answers equal, byte for byte).
**Off / on at once:** `touch /root/finance/_off/S1403` . `rm -f /root/finance/_off/S1403`

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1403_SHIVANI_HOME/install_S1403_SHIVANI_HOME.sh
