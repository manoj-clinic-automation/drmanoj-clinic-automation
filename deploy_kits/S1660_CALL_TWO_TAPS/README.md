# S1660_CALL_TWO_TAPS — the Call Console's Call button: two taps, no pop-up

*The parent · S788 · 26-Dec-2026 · Opus 5.5 · his 'yes' 12:11.* `/root/portal/calls_console.py` a6a1ce85 → TO_PINS.

**Before (read live from his login, 12:1x):** 17 Call buttons on `/portal/console`; each asked a yes/no pop-up first — which his Claude-app browser cannot answer, so no call was placed and nothing was said.
**Now:** the first tap turns the button yellow — "Tap again to call" (6 seconds); the second tap places the call (his phone rings first, then the patient is joined). A second tap within 0.7 s is not taken; the button is locked while the call is placed, then comes back as it was with the server's words. A number from abroad is told, as before. The house pattern of S818's Done / Not a patient. One CSS line (`button.sure`) for the yellow. Nothing else changes.

**Proof.** `walk_s1660.py` 12/12 (the page template read from the file and parsed by Jinja; callBack() run in node with a made-up button, fetch and clock); the live file 4/12 (CONTROL: the pop-up). `rehearse_s1660.sh` 13/13. Restarts clinic-portal once (seconds). On the box without node the walk reads the page (5 checks) and the control still goes red.

**check: crawl** (the page's addresses unchanged).

Install: `publish S1660` (Termius), or after the double-click: `cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1660_CALL_TWO_TAPS/install_S1660_CALL_TWO_TAPS.sh`
