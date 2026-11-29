# S987_XRAY_TODAY_MONTH — the X-rays Today count card from the 1st (the parent, S549, 29-Nov-2026)

**His words:** 07:32 "should be from 1st of the month, whereas it is showing from 7th of November"; 07:36 "there is data of all xrays being done, that can solve the issue?"

**What changes (display only, his X-rays page, Today):** the count card's heading runs from the 1st of the month to the newest count. X-rays done and films on the slips are counted from the 1st (the slips hold every day). Films on the slips against the machine, and the gap, are counted from the month's first morning count (this month 06-Nov, the first count ever; from December the 1st) — said on the card. Its machine films equal the month's "Films used".

| file | FROM | TO |
|---|---|---|
| /root/finance/xray_place.py | d299a540 (S985) | see TO_PINS.md5 |

Proof on the server before placing: S985's walk green on the new file (against the pre-S985 code, rebuilt from `s985from/`), check_s987 green on the new file and red on the live one, on a COPY of the database.

**Install:** `cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s987kit && \cp -rp /root/deploy/repo/deploy_kits/S987_XRAY_TODAY_MONTH /tmp/s987kit && bash /tmp/s987kit/install_S987_XRAY_TODAY_MONTH.sh`
**Undo:** `bash /tmp/s987kit/install_S987_XRAY_TODAY_MONTH.sh --undo`
