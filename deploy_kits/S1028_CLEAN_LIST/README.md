# S1028_CLEAN_LIST — kit S1028 · 01-Dec-2026 · the parent's session 582 · D1187 / the S574 plan's K6 (clean the list)

**What it does** (his ruling 13-Nov: the WhatsApp reports are not pursued; the plan he passed 29-Nov 20:15 IST, "K6 · Clean the list"):
- **WhatsApp items leave every staff login's Check karein** (reception, Shavez …) and so the red bar's count. They stay in his WhatsApp inbox;
  the doctors' Check karein and his console's Check karein line keep them.
- **An X-ray with no photo** (truly missing by the one rule, `xray_match`, since S1025) leaves reception's Check karein and stands on Shavez's
  for 30 days (then the doctors' only — he is never left a standing bar of old items he cannot settle) and on the doctors' always, with its answers *File baad mein daalenge* / *X-ray nahi hua*. Reception keeps Report baaki's X-ray list and the 15:00 / 18:00
  push for the uploads.
- **The re-judge** of every open X-ray and blood item is the live rules themselves (S1023, S1025): each list is worked out afresh on every read.
- Nothing deleted, nothing answered, no table, no crontab line, no setting. On the 01-Dec copy (counts only): reception's list 141 → 3 (X-ray
  files apart), Shavez 143 → 14, his own unchanged (143 + the 6 files).

**File** (FROM → TO in `TO_PINS.md5`; `make_s1028.py` remakes it from the live bytes and must equal the kit's): `/root/finance/records.py`
7c2f63dc (one appended block, `_floor_items` overridden once more).

**Proof:** `walk_s1028.py` — the real finance modules on a copy of the database (counts only), the control on the live file RED; `rehearse_s1028.sh`
on a made-up root. Cold review SAFE TO INSTALL and second look SAFE (their SHOULDs built in; one left to the backlog: a Report baaki
"X-ray nahi hua" mark is not read by Check karein). The installer runs the walk again on the server on a fresh copy of the database before placing (removed after).

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1028kit && \cp -rp /root/deploy/repo/deploy_kits/S1028_CLEAN_LIST /tmp/s1028kit && bash /tmp/s1028kit/install_S1028_CLEAN_LIST.sh`
**Undo:** `bash /tmp/s1028kit/undo_s1028.sh` (refused if a later kit changed records.py).
