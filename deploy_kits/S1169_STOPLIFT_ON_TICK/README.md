# S1169_STOPLIFT_ON_TICK — the "Stop lifted" message on the road his daily messages take

**Sanjeevni session 649 · 07-Dec-2026 · F-2057 (note_S648_for_649, his word 14:17 IST).**

S1164 (installed 11:41) lifts a stop he set when Darpan orders the medicine again on a newer Marg sheet, and tells him. On 07-Dec its first live pass lifted CHEXID D and LINVIZ 600 6T; the "For your information" lines on his Purchase orders page are there, but **neither message reached his phone** — no clinic-app notice, no ntfy — while every other Sanjeevni message (owner_notice, "clinic app: manoj 2/2") arrives daily.

**Why.** S1164 sent the message straight from the lift (`owner_notice.deliver` called inside `lift_by_sheet`) — no row in `owner_notice`, no retry, and the only record an audit line written after the lift's commit (its outcome is printed at this kit's [5/6]). Every message that does reach him goes another way: a row in `owner_notice`, sent by the five-minute tick (`owner_notice.py tick`, cron `# S702`), its road and result recorded (`how`), tried again up to 12 times within a day.

**What changes.** `finance/order_s778.py` 1af64e87 → 9a8238b6, one block before `__main__`:
- `_s1164_tell` is redefined: the message is **queued** as an `owner_notice` row — key `stoplift:<row>` (UNIQUE: one per lift), kind `stoplift`, title "Stop lifted: <item>", the same words as S1164's. The tick sends it within five minutes on the owner road and records how. Nothing is sent from the lift itself.
- `resend_s1169(con)`: the lifts of the last day (rows `keep` answered by `sheet:<line>`) that have no `owner_notice` row are queued once, with the stop's own date from the audit. The install's data step calls it once — the two 11:41 messages go again, marked "Sent again".
- Any fault queuing: the lift stands, the cards as before. `owner_notice.py` is not changed (its table only). Switch `s778.lift_by_sheet = 0` still stops everything (S1164).

**Proof.** `walk_s1169.py` 10/10 on the 07-Dec copy with today's kits laid over (S1164's scene: a made-up Marg sheet of today, the two Nov stops re-made); the control on the live files 8/10 red; a mutant (no "already has its row" check, INSERT OR REPLACE) killed by X7/X8; the rehearsal on a live-shaped root (the two rows lifted by the old code, as on 07-Dec). Every message in the walk goes to a stub file; the tick's lock and off-folder are the walk's own.

**Install** (one line, on the server):
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1169kit && \cp -rp /root/deploy/repo/deploy_kits/S1169_STOPLIFT_ON_TICK /tmp/s1169kit && bash /tmp/s1169kit/install_S1169_STOPLIFT_ON_TICK.sh
```
[5/6] prints what S1164's own record says about each 11:41 message, then queues the two again; [6/6] waits up to 7 minutes for the tick and prints how each went.

**Undo:** `bash /root/deploy/repo/deploy_kits/S1169_STOPLIFT_ON_TICK/undo_s1169.sh` (queued messages stay — they are his).
