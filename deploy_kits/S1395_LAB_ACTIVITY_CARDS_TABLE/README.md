# S1395_LAB_ACTIVITY_CARDS_TABLE — NK Pathology, session 709, 15-Dec-2026

His "build" 20:38 on the canvas *Labmate activity watch* v5 (boards Cards and Phone): https://claude.ai/artifact/RGJRxtPVq6sSz6s6Pqz45r

| what | from | to |
|---|---|---|
| `/root/finance/lab_activity.py` | b8735d52 (S1393) | 8dec318a — **the card** (today's and the still-waiting ones): pink band with why it is flagged and Labmate's code; grey login · PC · date, time; the patient in normal letters with the ID once (an ID typed into the name is taken out), lab no and date; the doctor without degrees; the amber box — what was done and its stage (before values / after values, before print / after the report was printed), the change, "Same tests" in green; "Labmate now" only when the bill differs; **the bill's day** line by line with the flagged step in red and its login; OK / Check. **NEW `/finance/lab/activity/table`**: search (name, lab no, ID), from–to, status (Waiting / OK / Check / All); **login first** — All · AAR Staff · BHA Dr Bhawna · MGR Dr Manoj with counts; then the codes with their full forms and counts; one row per change, newest first: when · login · PC, code + full form, patient, the change + Same tests + stage + a one-line timeline, OK / Check; **OK all shown** (two taps) through NEW `POST /finance/lab/api/activity_mark_many` (owner and Dr Bhawna only, ≤ 500 keys, each checked). A link "All changes — table" on the cards page. |

Walk `walk_s1395` 8/8 (the old file 2/8); mutants m1–m5 red; every earlier lab walk green (`walk_s1363` in its S1395 edition: the new card's words and buttons; `walk_s1393` superseded — its words were the one-line card's). Undo: `undo_s1395.sh`.

One server line:
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1395kit && \cp -rp /root/deploy/repo/deploy_kits/S1395_LAB_ACTIVITY_CARDS_TABLE /tmp/s1395kit && : > /root/deploy/S1395_install.log && (setsid nohup bash /tmp/s1395kit/install_S1395_LAB_ACTIVITY_CARDS_TABLE.sh >> /root/deploy/S1395_install.log 2>&1 &) ; sleep 2 ; tail -f /root/deploy/S1395_install.log
```
