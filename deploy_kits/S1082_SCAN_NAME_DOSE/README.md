# S1082_SCAN_NAME_DOSE — Sanjeevni, S602, 02-Dec-2026 (the owner's word 14:29 IST: "do what is required")

**The fault:** Yogendra's bill B-0379 (01-Dec, ₹3,549) prints "DOLONEX INJ"; Marg and the order line say "DOLONEX 2 ML INJ".
`order_track.name_score` asks the numbers in both names to agree, so the one pairing (`match_lines`) made no pair. Read by every reader
of it: the stock figure counted the 63 vials reception tapped as nothing ("tapped 63, NOT on the scanned bill — counts nothing" — the
bill over the tap, D1037), his Purchase orders page listed the bill line "not on the order", and the 02-Dec system list ordered 63 again.

**The change (one file, Sanjeevni's own):** `/root/finance/order_track.py` (S958 TO c8b1659a) — one block at the end wraps `match_lines`:
after its own pairing, an order item and a bill line both left unpaired are ONE medicine when every word but the strength / volume is
the same (pack and form words dropped as `med_names` does), the bill prints no number the item does not, there is no form / variant /
size clash — and the item is the only such item left on that order and the line the only such line left on that bill. Nothing the old
pairing made changes. Switch: setting `order.scan_dose_pair` (`0` = as before). Any fault: the old pairing alone.
The stock record's own 10-minute cron and the 'not on the order' judge (S950) take it up by themselves.

**Proven:** `walk_s1082.py` 7/7 (the B-0379 case pairs; two strengths on the order or two bare bill lines: no guess; another printed
strength never; no new pair across PLUS / SP / CAP-TAB / GEL / another strength; every old pair the same; the switch). Control on the live
file 2/7 red. Mutant (the only-one guard removed) killed — it paired one bill line to two strengths. Rehearsal 9/9. At install, [5/6]
reads B-0379 from the live scan store on a copy and refuses unless DOLONEX 2 ML INJ pairs.

**Checked, no kit:** TOLIVANT PLUS (none came on the 30-Nov order) — reception's card shows a medicine once even when "Dobara order karo"
and the system list both carry it (order_s778: "on the card already"), and the next order settles the old line ("ordered again").

**Install:** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1082kit && \cp -rp /root/deploy/repo/deploy_kits/S1082_SCAN_NAME_DOSE /tmp/s1082kit && bash /tmp/s1082kit/install_S1082_SCAN_NAME_DOSE.sh`
**Undo:** `bash /root/deploy/repo/deploy_kits/S1082_SCAN_NAME_DOSE/undo_s1082.sh`
