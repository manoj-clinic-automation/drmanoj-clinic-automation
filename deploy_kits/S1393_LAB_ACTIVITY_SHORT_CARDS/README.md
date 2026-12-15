# S1393_LAB_ACTIVITY_SHORT_CARDS — NK Pathology, session 709, 15-Dec-2026

His word 20:01 on Nusrat's card: the charge was ₹5,000 both times — why is it flagged; and the card is far too long. Supersedes S1392 (placed, never installed).

| what | from | to |
|---|---|---|
| `/root/finance/lab_activity.py` | 45084826 (S1391) | **Flag:** a booking amount reduced (BR) is red only when the money really goes down — on its own line, on the next bill line, or (none after it) in the bill as Labmate has it now; a receipt amount changed (CR) only when the receipt goes down. Changes are read against the previous BILL line, never a print or report line (whose test field holds results). **Card:** one "What was done" line — e.g. "Booking amount reduced — discount ₹0 → ₹1,050; bill ₹5,050 → ₹4,000 (next bill entry 16:01)", or "… — tests same, amount same"; the tests list and the money-at line are gone; "Labmate now: …" only when the bill differs. **Names:** short — CBC, ESR, RA factor, CRP, B12, Vit D, Urine R/M … |

Walk `walk_s1393` 8/8 (the old file 1/8); mutants m1–m4 red; every earlier lab walk green (`walk_s1363` in its S1393 edition: Hb, Creatinine, HbA1c). Undo: `undo_s1393.sh`.

One server line:
```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1393kit && \cp -rp /root/deploy/repo/deploy_kits/S1393_LAB_ACTIVITY_SHORT_CARDS /tmp/s1393kit && : > /root/deploy/S1393_install.log && (setsid nohup bash /tmp/s1393kit/install_S1393_LAB_ACTIVITY_SHORT_CARDS.sh >> /root/deploy/S1393_install.log 2>&1 &) ; sleep 2 ; tail -f /root/deploy/S1393_install.log
```
