# S1613_PETROL_FORM_FIX — the staff petrol page saves again (the parent, S767, 25-Dec-2026)

His photo 11:35 IST: staff entering the scooty's petrol got **405 Method Not Allowed**.

**Cause (the parent's own fault, kit S1486 of 19-Dec).** The petrol page `https://followup.dr-manoj.in/scanapp/rm/vehicles/log`
(Shivani, Alisha, the reception login, Shavez, the owner) sends its two forms (petrol; the bike's meter) to an address held in the
page's template under the name `self`. In the template language `self` is reserved for the template itself, so the live page
read `action="<TemplateReference None>"`, and every Save went to `/scanapp/rm/vehicles/<TemplateReference None>` — the vehicle
page, which takes no posts — and was refused with 405. No petrol and no bike meter has been saved from that page since 19-Dec
(the scooty's page shows its last fill on 18-Dec). S1486's walk posted straight to the address, not where the form posts, so it
never saw it.

**The repair.** `/root/assetapp/rm.py` d56f5ada (S1486's) → TO: the name `self` → `me` in the template (twice) and in its
render call (once). Nothing else. The Scan App's file (PLANNED on the board, take_S767_kit6).

**Proof.** `walk_s1613.py` = S1486's walk (25) + G1–G4: both forms' own address is the page itself for the manager, the owner and
reception; a Save sent where the form sends it is taken (302, one more fill); the meter's form too; 29/29 on the real app with a
made-up database. Today's file: G1–G3 red (it reproduces the 405 road). `rehearse_s1613.sh`: dry, red at 4 and 5, a dead service,
a Traceback in the log, install, again, undo, undo again, a changed rm.py.

**Install.** Phone or PC, in Termius: `publish S1613`. After a double-click of `PUBLISH_ALL.bat`:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1613_PETROL_FORM_FIX/install_S1613_PETROL_FORM_FIX.sh`.
Undo: the same line with ` --undo`.
