# S1238_PROC_ORDER_YUVIKA — the procedure-room order to Yuvika from his page (Scan App S677, 12-Dec-2026)

**His word:** 17:57 IST 12-Dec (reorder; "automated WhatsApp message to Yuvika through our WhatsApp channel on reception phone, and as
copy block"), plan final 17:59; Sanjeevni opened its door for kind 'procroom' at 18:19 (board message sanjeevni_S670_procroom).

## What he sees
- **His Procedure room page** — https://followup.dr-manoj.in/scanapp/procroom : when any product is under its reorder level, **Order
  from Yuvika** (under *Fill now*): the order message ready — "Dr Manoj Agarwal Clinic — procedure room order", the date, one line per
  product with a suggested quantity (twice the reorder level less the stock now, at least 1) — editable; **Send from the reception
  phone** (on his tap only; Queued → Sent ✓) and **Copy the message**. No rate anywhere in it. Each order is kept (Orders kept: date ·
  copied / sent). Yuvika's number comes from the Vendors page; without one the send button stays off and says so.

## How
`/root/assetapp/procroom.py` 76bb58fb (S1236) → ONE appended block (`block_s1238.py`, `make_s1238.py`): `s1238_order` on his page;
`POST /procroom/order/keep` (owner) → table `proc_wa_order` (additive); the script posts to Sanjeevni's door
`/finance/api/supplier-msg/queue` {kind 'procroom', vendor 'Yuvika Surgicals', to, text} from his browser and reads its status. No data step.

## Proof
`walk_s1238_app.py` 9/0 twice (10/0 with `--js`, the tap under node); the control on the live file 6 red; mutants (no keep first ·
wrong kind · no quantity rule) each red; S1236, S1133, S1137, S1138's own walks the same today and with the new file; `rehearse_s1238.sh`.

## Install (one server line)
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1238kit && \cp -rp /root/deploy/repo/deploy_kits/S1238_PROC_ORDER_YUVIKA /tmp/s1238kit && bash /tmp/s1238kit/install_S1238_PROC_ORDER_YUVIKA.sh
```
## Undo
```
bash /tmp/s1238kit/undo_s1238.sh
```
