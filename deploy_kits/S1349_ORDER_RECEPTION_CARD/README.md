# S1349_ORDER_RECEPTION_CARD — counts for reception's order card (Sanjeevni S703, 15-Dec-2026)

The parent's S706 ask 1 (his word 14-Dec 21:41–21:53, 15-Dec 05:13); his word 05:25–05:29 in the Sanjeevni chat: reception keeps
'Order ka maal nahi aaya — call karo' as it is (ask 2 not done). Shivani's portal home (the Clinic chat draws it) gets one read-only door:

    GET /finance/porders/api/reception_card
    -> {ok, kit, day, send_wa, send_call, scan, late, frozen, url_home, url_order, url_scan, url_late}

Counts only — never a supplier's name or a phone number; nothing written (no cron pass). Each count is the one her own screens show:
send_wa + send_call = her home's 'Order karna hai' (wa_plan's queue / no WhatsApp number + withdrawn), scan = 'Bill scan karna hai',
late = 'Order ka maal nahi aaya — call karo'. A count that cannot be read is null. Any login of the Purchase orders unit may read it.

- `finance/porders_s454.py` c02556f8 → TO (TO_PINS.md5): one block appended.
- Walk 11 (R1 shape · R2 = her home's counts · R3 nothing written · R4 held · R5 not signed in · R6 a fault is null · R7 no names or
  numbers · R8 links · R9a–c WhatsApp / call split); without the block 10 red; mutants m1–m5, each with a case only it turns red.
- Undo: `bash /root/deploy/repo/deploy_kits/S1349_ORDER_RECEPTION_CARD/undo_s1349.sh`

With this kit (no file of the box): `claude_code_briefs/DUTY_MAP.json` v31 → v32 (a6b57c4f) — the `duty` text of `amir.batch_fix` and
`darpan.sell_first` reworded in plain English for his console (the parent's S706 ask 3); live at the git pull. Ask 4 needed nothing:
order_day_watch's push already carries its page (`url`), which the portal's one service worker turns into `data.url`.
