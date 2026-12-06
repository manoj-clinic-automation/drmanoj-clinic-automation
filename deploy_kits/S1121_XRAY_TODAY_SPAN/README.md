# S1121_XRAY_TODAY_SPAN — X-rays › Today: the month card's three figures over the same mornings (the parent, S626, 06-Dec-2026)

F-2018 (found at S622): on **X-rays › Today** the month card counted *X-rays* and *Films on the slips* from the 1st, but *Used by the
machine* only from the first morning counted this month. On 06-Dec it read **1 Dec to 3 Dec — X-rays 19 · films on the slips 20 ·
used by the machine 14**, so the films looked 6 short when they were not: the machine was first counted on 2-Dec.

## What he sees after
The card is headed with the machine's own days and all three figures cover them: **2 Dec to 3 Dec — X-rays 11 · films on the slips 12
· used by the machine 14 · gap 8×10 +1 · 11×14 +1** (on the 06-Dec copy). The note reads "The machine was first counted on Wed 02-Dec,
so all three figures start that morning; X-rays outside these days are in December so far, below." The *December so far* card (X-rays and
income from the 1st) is unchanged. When the first count of the month is on the 1st, nothing changes.

## File (the parent's)
| file | FROM | change |
|---|---|---|
| /root/finance/xray_place.py | 1456d932 (S1111 TO) | two exact edits in `_month_card` (made by `make_s1121.py`, each old text found exactly once) |
No crontab, no setting, no table. clinic-finance restarted.

## Proof
walk_s1121 13/13 on the 06-Dec database copy at three clocks (06-Dec 11:00 the fault's shape; 30-Nov 20:00 a whole month; 01-Dec
10:00 no span yet — card byte-equal), the page outside the card byte-equal at every clock, staff still 403; control 8/13 red on the
live code (W04, W05, W07, W09, W11). Mutant: the start day put back to the 1st — killed (W05/W07/W11). Cold review (sub-agent): SAFE, no MUST; built in: the
redundant slips edit dropped (the X-rays and the slips now come from one call over the machine's days) and the note's wording.
Rehearsal on a made-up root: dry,
install, again, undo, install, undo, red at 5, kill at 4, a traceback in the log, a drifted FROM.

## Install
His publish (`D:\dr-manoj-git\drmanoj-clinic-automation\PUBLISH_ALL.bat`), then on the server:
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1121kit && \cp -rp /root/deploy/repo/deploy_kits/S1121_XRAY_TODAY_SPAN /tmp/s1121kit && bash /tmp/s1121kit/install_S1121_XRAY_TODAY_SPAN.sh
Undo: bash /root/deploy/repo/deploy_kits/S1121_XRAY_TODAY_SPAN/install_S1121_XRAY_TODAY_SPAN.sh --undo
