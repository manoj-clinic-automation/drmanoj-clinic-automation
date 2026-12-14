# S1325_SWITCHES_WHAT_WENT_OUT — 'What went out' on his Switches card (Scan App S700, 14-Dec-2026)

His word 10:03 IST ("messages mockup - can build") on the FINAL mock-up FNkGRC9TtmVZ4dXPNzaL1Q. Its four message texts (Namit's insurance
reminder, the stationery order, Yuvika's procedure-room order, a licence vendor's renewal ask) already go out word for word; the one new
thing is **What went out** — "a short list on your Switches card: date · to whom · sent or waiting".

- `/root/assetapp/switches.py` 037ef40d (S1248) → de3b978b — THREE counted edits: `sent_rows()` (the reception phone's outbox, Sanjeevni's
  `supplier_msg` in finance.db, read ONLY; the scan app's kinds `renewal`, `stationery`, `procroom`; the last 30 days, newest first, 20 at
  most; vendor, kind, status, times — never the number or the text) · the card's list above "Claude reading" · `card()` passes it.
  States: sent (green) · waiting (amber) · not sent (red) · skipped (grey). No outbox to read → the card exactly as before.
- His card only (The month page and the scan-app home); a manager sees no card. No data step. assetapp restarted. VERSION stays S1247
  (the earlier walks unchanged); the marker is `switches.S1325`.

Proof: walk on the real app 10/10 (twice in the installer); control on today's file 4 red as they must (A1, W1, W4, W8); mutants m1–m6
each red; the earlier walks (S1248, S1247, S1324, S1216) the same today and with the new file; live shape on a copy of the live database
with the live outbox read only; rehearsal on a made-up root 11/11.

One line (VPS):

```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1325kit && \cp -rp /root/deploy/repo/deploy_kits/S1325_SWITCHES_WHAT_WENT_OUT /tmp/s1325kit && bash /tmp/s1325kit/install_S1325_SWITCHES_WHAT_WENT_OUT.sh
```

Undo: `bash /tmp/s1325kit/undo_s1325.sh` (switches.py back from `.bak_S1325_037ef40d`, restart).
