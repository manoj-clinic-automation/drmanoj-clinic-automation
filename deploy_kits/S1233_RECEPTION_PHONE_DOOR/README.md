# S1233_RECEPTION_PHONE_DOOR — Sanjeevni S670, 12-Dec-2026 — the Scan App's ask (board message scanapp_S673_sanj)

**What it is for.** The Scan App's owner page for the stationery demand order to Variety Stationers has a button *Send from the reception phone*, shown switched off. This kit gives that button somewhere to go: the same reception-phone road the supplier payment messages and order messages take.

**The door.** `finance/supplier_msg.py` 3740f4a8 → 6cd349da: ONE block appended at the end; nothing above it is changed.
- `POST /finance/api/supplier-msg/queue` with `{kind, vendor, to, text}`, from Dr Manoj's login (the page runs in his browser). It answers `{ok, id, status:'queued'}`. The same kind, supplier and text within 10 minutes answers the first message's id with `already:true`. A refusal answers `{ok:false, error, message}`: `off`, `not_allowed`, `kind`, `vendor`, `text`, or `no_number`.
- `GET /finance/api/supplier-msg/status?id=N` answers `{ok, id, kind, status, queued_at, sent_at, error}`. Status is one of queued, sent or failed.
- Settings: `supplier_msg.ext_kinds` (default `stationery`), `supplier_msg.ext_senders` (default `manoj`), `supplier_msg.ext_on` (absent or `1` = on, `0` = shut).
- The number comes from the Scan App, which keeps its own vendors' numbers. It is checked as a phone number, stored on the row for the phone, and never answered back, printed or audited (this file's NUMBERS RULE).
- The phone takes the row through `/next` and `/done` like any other message; a failed one is retried after 30 minutes, as a payment message is.

**Proof (device VM: the 12-Dec bundle's /root/finance, a copy of the 12-Dec database; the module mounted on a bare Flask app exactly as `purchase_app.init` mounts it).** The walk has 8 cases:
- **A** queued.
- **B** a repeat answers the same id.
- **C** a non-sender is refused.
- **D** a kind not on the list is refused.
- **E** no usable number is refused.
- **F** the switch off refuses.
- **G** the phone's "sent" shows on the status door.
- **H** no answer carries the number.

New 8/8; the live file 7 red (the control). Mutants m1 (any login) → C, m2 (any kind) → D, m3 (number answered back) → H, each red. The installer was rehearsed on a made-up root.

**For the Scan App:** post to the door from the owner's page. Before switching its button on, put a PLANNED line on the board for joining it, as its message says.

Install (one line; keeps running if the window closes; output also in `/root/deploy/S1233_install.log`):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1233kit && \cp -rp /root/deploy/repo/deploy_kits/S1233_RECEPTION_PHONE_DOOR /tmp/s1233kit && : > /root/deploy/S1233_install.log && (setsid nohup bash /tmp/s1233kit/install_S1233_RECEPTION_PHONE_DOOR.sh > /root/deploy/S1233_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1233_install.log)`

Undo: `bash /root/deploy/repo/deploy_kits/S1233_RECEPTION_PHONE_DOOR/undo_s1233.sh`
