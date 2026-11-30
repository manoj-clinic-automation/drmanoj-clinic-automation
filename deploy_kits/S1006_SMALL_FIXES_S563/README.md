# S1006_SMALL_FIXES_S563 — five small fixes (the parent, S563, 30-Nov-2026)

**After S1004** (its slip_adjust is this kit's FROM). No new page, no new table. One data change: the seven waiting entries on void slips are closed (below). clinic-finance restarted (seconds).

1. **The seven that waited for ever.** A waiting chhoot / Free (no money moved) on a slip that was later made VOID is closed: the installer marks those entries 'replaced' (checked by 'auto', noted "slip void (S1006)"; `void_pending.py`; the ids written to `/root/finance/s1006_void_ids.txt` as the record — --undo finds them by their note). The list's own "Hatao" now takes a slip's waiting chhoot back too (noted "slip void (Hatao)"). **A waiting radd or cash given back on a void slip stays on his list**: money left the drawer, and he decides it. His list, the month page's pending sums and Shavez's Aaj-ka-kaam count then agree; the code also leaves any void slip's entry out of the list and the sums. On the 30-Nov copy: 19 pending, 7 on void slips, 12 on his list.
2. **F-1775 — the "X-ray & procedures" leftovers.** The headings read "Procedures" (the procedures list), "X-ray list" (the X-ray list), "Procedures & prices" (the prices sheet). A save on his X-rays page's Prices tab without JavaScript, and its Add form, come back to `https://followup.dr-manoj.in/finance/slips/xray?tab=prices&kind=xray` (the forms drawn inside the X-rays page carry `from=xp`). The month page's "the X-rays list" link and its X-ray revenue head go to the X-ray list.
3. **F-1785.** `cert_land` reads `VirtualHost` / `vhRoot` / `vhssl` / `keyFile` / `certFile` in any case. `phone_check.py` waits 420 s (was 240) for the clinic doctor; a second tick still stands aside while one runs (its lock).
4. **F-1774.** `code_bundle.py`'s DEPLOY_ALLOW names `root/deploy/cert_doctor.py` — the nightly code bundle carries it from tonight, and its pin can be confirmed.

| file | owner | FROM | TO |
|---|---|---|---|
| /root/finance/slip_log.py | the parent | 2f8867bd (S998) | the list's Hatao takes the slip's waiting entries back |
| /root/finance/slip_adjust.py | the parent | 45bc8be5 (S1004) | pending() and the pending sums leave void slips out; month_rows reads the slip's state |
| /root/finance/clinic_lists.py | the parent | f24aea0c | the heading per list |
| /root/finance/owner_sheets.py | the parent | 5c6d94f1 | the heading; `from=xp` inside the X-rays page; _back to the X-rays page |
| /root/finance/month_read.py | the parent | d4e5cb02 | the two X-rays links |
| /root/finance/phone_check.py | the parent | d881a873 | 420 s |
| /root/wa/cert_land.py | the parent | 0d7c6942 | any case |
| /root/state_backup/code_bundle.py | the parent | 2f474dba | one allow-list line |

**Proof (device VM):** walk_s1006 34/34 on the TO (made-up slips; the pages drawn through their own routes; cert_land on a made-up LiteSpeed config); the control — the live files as they are — red (14/34); live_s1006 on the 30-Nov database copy 6/6 (on the box it also reads the web server's own config and checks cert_doctor.py passes the bundle's own secret scan, read only); S1004's walk 74/74 and S998's 49/49 on the TO set; rehearse_s1006 19/19 (the data repair and its undo included). Cold review and second look by sub-agents: no MUST; every SHOULD fixed before placing (Shavez's count, the Hatao path, cert_land's other keys, the live check's teeth, the repair's undo without its file, money-moved entries kept for him). The installer repeats walk, control and live check on a copy of the live database before placing anything.

**Install (any hour):** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1006kit && \cp -rp /root/deploy/repo/deploy_kits/S1006_SMALL_FIXES_S563 /tmp/s1006kit && bash /tmp/s1006kit/install_S1006_SMALL_FIXES_S563.sh`
**Undo:** `bash /tmp/s1006kit/install_S1006_SMALL_FIXES_S563.sh --undo`
**Known limits:** a page open before the install keeps its old forms until reloaded; the Prices tab's in-place (JavaScript) saves were already right and are unchanged.
