# S1083_BILL_FLAG_NO_GATE — Sanjeevni, S602, 02-Dec-2026 (the owner 15:02 IST)

**His words:** "In Darpan's aaj ki order, the system order ... the order abhi okay nahi hua, order kisi dealer ko nahi gaya. There is no place
to okay it in his mobile. Secondly, pehle ye faisle — do galat bill — is those medicines which were ordered without any generated order.
They arrive without any generated order. It happens sometimes, so it cannot be labeled as galat order. It has to be flagged but not as
galat order."

**Why the OK was shut:** order_road.pending counted the open bill lines (S950: a medicine on a dealer's bill that was not on the order, or
a quantity that differs — ZYLORIC B-0370, XQ-10 B-0376 today) as decisions before Darpan's OK; his OK button read "OK karo (pehle 2 faisle)".

**What changes (four files, Sanjeevni's own):**
- `order_road.py` (S1033 TO e0f1ea9c) — one block at the end: `pending` counts D1053's old lines and reception's raises only. The bill
  lines stay flagged but never gate the OK. Switch: setting `order.bill_lines_gate_ok` (`1` = as before).
- `order_d1053_msg.py` (S1064 TO 302c239f) — words only: "came without an order" / "बिना ऑर्डर आई" (was "not on the order" / "ऑर्डर में
  नहीं थी"); his page "Bills not matching an order (N) — came without an order, or a quantity differs"; the push to him and Darpan
  "Bill not matching an order" / "बिना ऑर्डर / फ़र्क वाला बिल" (never "wrong bill").
- `porders_s454.py` (S1033 TO bd31046a) — the bill page's title "Bill check" / "बिल जाँच" (Keep / Send back as before).
- `darpan_kal.html` (S1081 TO) — the bill lines in their own box "Bina order / farak wale bill (N) — dekhiye", each "Bina order aaya" or
  "Bill mein farak", out of "Pehle ye faisle"; the Marg-sheet fold's header "बिना ऑर्डर / फ़र्क वाले बिल — देखिए".

**Proven:** `walk_s1083.py` 7/7 on the 02-Dec copy (6/6 without node; W07 draws the box in node): the gate counts the decisions only;
the switch; the words; his page; no "wrong bill" in any push or title; Darpan's box drawn apart, a real decision still "Pehle ye faisle (1)".
Control on the live files 5/6 red. Rehearsal on a made-up root 9/9 (node off the PATH, as the server).

**Install:** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1083kit && \cp -rp /root/deploy/repo/deploy_kits/S1083_BILL_FLAG_NO_GATE /tmp/s1083kit && bash /tmp/s1083kit/install_S1083_BILL_FLAG_NO_GATE.sh`
**Undo:** `bash /root/deploy/repo/deploy_kits/S1083_BILL_FLAG_NO_GATE/undo_s1083.sh`
