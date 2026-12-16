# S1422_XRAY_EVENING_DUE (the parent, S726, 16-Dec-2026) -- last evening's X-rays on Shivani's morning list, on his ruling of 17:20
An evening X-ray was 'due' only at 15:00 the next day (S834), so the one whose morning work it is (Shivani) never saw it in the morning. Now it falls due at **08:00** the
next day. The day's own morning X-rays stay due at 15:00 (Alisha files them in the evening).
`/root/finance/slip_log.py` 66479539 -> TO_PINS (Report baaki). `claude_code_briefs/DUTY_MAP.json` bc165b8f (v37) -> v38: alisha.xray_photo's due_sql and wording only; the
map is read from the repository, so it is live at the git pull. The kit carries only its pin.
**Kept on purpose:** Check karein (`records.py`) asks about a missing photo at 15:00 as before; the 15:00 / 18:00 push (`xray_photo_nudge.py`) counts the same either way.
From 15:00 on every list is what it was.
**Proof:** walk_s1422.py 8/8 (the old hour goes red); installer rehearsed.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1422_XRAY_EVENING_DUE/install_S1422_XRAY_EVENING_DUE.sh
