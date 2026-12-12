# S1235_STATIONERY_ORDER_SEND — the demand order goes from the reception phone (Scan App S677, 12-Dec-2026)

**His word:** 17:37 IST 12-Dec — "Stationery order message work done by Sanjeevni, complete it now". The button was on his mock-up
https://claude.ai/artifact/XA5FWDLgtbYxWQ7YHMdMJK (board Order, FINAL) and shown switched off since S1215, waiting for Sanjeevni's door
(kit S1233_RECEPTION_PHONE_DOOR, live 17:3x 12-Dec).

## What he sees
- **Demand order — Variety Stationers** — https://followup.dr-manoj.in/scanapp/stationery/order : **Send from the reception phone** is
  live when Variety Stationers has a WhatsApp number on the Vendors page (otherwise it stays off and says so). One tap: the order is
  kept first (as Copy and Print do), then the message goes to the reception phone's queue; the line under the button says *Queued …*,
  then *Sent from the reception phone ✓* when the phone has sent it (or why not, with *Copy and send it* as the way round). The kept
  order shows *sent*.

## How
`/root/assetapp/stationery.py` 460d3792 → three counted edits (`make_s1235.py`): the button and its line; its script (the order kept
with how 'sent', then ONE POST from his browser to `/finance/api/supplier-msg/queue` {kind 'stationery', vendor, to, text}, then the
status read from `/finance/api/supplier-msg/status` every 15 s); the page hands it the supplier's name and its number
(`supplier_phone`, the Vendors page, read only). Nothing of Sanjeevni's touched (board line planned_S677_door). No data step.

## Proof
`walk_s1235_app.py` 8/0 twice; the control on the live file 4 red as it must; with `--js` (cloud, node) the page's own script run with a
stub page and fetch: the order kept first, ONE POST with kind/vendor/number/message, then 'Sent … ✓' — 9/0; mutants (no keep first ·
wrong kind · no number) each red; S1215, S1229, S1217, S1216's own walks the same today and with the new file; `live_s1235.py` on a
copy of the live database; `rehearse_s1235.sh` on a made-up root.

## Install (one server line)
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1235kit && \cp -rp /root/deploy/repo/deploy_kits/S1235_STATIONERY_ORDER_SEND /tmp/s1235kit && bash /tmp/s1235kit/install_S1235_STATIONERY_ORDER_SEND.sh
```
## Undo
```
bash /tmp/s1235kit/undo_s1235.sh
```
