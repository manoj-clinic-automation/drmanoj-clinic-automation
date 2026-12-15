# S1361_SHAVEZ_LIST_TRIM (the parent, S712, 15-Dec-2026)
Shavez's Aaj ka kaam, read line by line on 15-Dec:
- **Out:** the weekly 'purchase orders' (never ticked in ten weeks) and 'slip audit' (no such page) ticks. **Off** (his panel can turn them
  on again): the morning-match check (the day check took it over, S641), the Docterz reminder (reception's own job), Check karein (the red
  bar is on every page of his).
- **Monthly:** asks for Stock valuation only. Stock expiry was retired on 24-Oct / D822, so the line could never clear (DUTY_MAP v34).
- The **cheque register** tick opens Vendor payments.
- **Filled late:** a morning entry answered after its own day reads '+4d' on the 7-morning strip, 'filled late -- Mon 14-Dec' on the day page,
  and his console names who and how many (14-Dec 16:11-16:12: Shavez, 12 lines of earlier mornings).
- The month page no longer calls unmatched slip lines 'a question for Shavez': nobody is asked them.
- Data, audited: record_setting xray_chase_from 2026-11-01 (three October X-rays off every list); the 08-10 Nov sale-report ask closed.
Files made on the box from the live bytes (make_s1361.py). Proof: walk_s1361.py 14/14 (control 4/14 on the box, 3/14 with the old map).

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1361_SHAVEZ_LIST_TRIM/install_S1361_SHAVEZ_LIST_TRIM.sh
