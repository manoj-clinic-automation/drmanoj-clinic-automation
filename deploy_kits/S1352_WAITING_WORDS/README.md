# S1352_WAITING_WORDS (the parent, S706, 15-Dec-2026)
His report 04:48 and his word 05:58: the wording on his console's **Waiting on staff**.
1. The shared reception list showed as a bare "Reception" beside "Alisha", and Shivani nowhere. Now it reads **"Reception (Shivani · Alisha)"** -- the people who work that list (escalate.py, display only).
2. Before anyone has punched, the section's summary said "0 flagged · 0 coming up · 32 on time". Now: **"32 open · nobody has punched yet"**. Once someone is in, the old words stand.
3. The Bhati line said "has not said if he is coming for 0 days (last answer before 15-Dec)". Now: **"Bhati has not said whether he is coming today (no answer since 15-Dec)"** -- DUTY_MAP.json v32 -> v33, that one line's wording only (no due_sql, no other duty); live at the git pull.
Already done by Sanjeevni (S1349, DUTY_MAP v32): the two lines with internal codes (Amir's batch fix, Darpan's sell-first). Reception keeps the late-order line (his ruling 05:28).
Files: /root/finance/escalate.py 0c3ad615 -> e57e96b8 . claude_code_briefs/DUTY_MAP.json a6b57c4f -> 2933d0b3 (the map itself is in claude_code_briefs/; the kit carries only its pin -- .json is never kept in a kit). clinic-finance restarted.
Proof offline (rehearsed): walk_s1352.py 7/7 (control on today's file 2/6); S1268's and S1267's walks give the same result on the new file as on today's.

**The one line (VPS):**

    cd /root/deploy/repo && git pull --ff-only && bash /root/deploy/repo/deploy_kits/S1352_WAITING_WORDS/install_S1352_WAITING_WORDS.sh
