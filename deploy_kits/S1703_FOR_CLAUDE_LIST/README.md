# S1703_FOR_CLAUDE_LIST — a list on his Tasks page that Claude picks up and answers (the parent, S809, 29-Dec-2026)

His words, 11:31 and 11:52 IST: *"In the notes and message app make a way so claude can pick up my issues from there, answer only below"* — the app being *"Tasks in my portal"* — and *"Add feature to include photos, screenshots also, and build it."*

`/finance/tasks` (S1519, `task_desk.py` d723feb5, `task_desk.html` fefc53c2 → TO_PINS):
- **For Claude** — a list in his Mine, made once for the login `manoj` (setting `tasks.claude_list`), placed last so Voicenotes still land on his first list. A list he removes is not made again.
- An issue there is **one line**, its own line breaks kept (up to 2,000 characters); other lists still make one line per line.
- **Photos and screenshots** on any of his lines: the camera button (now shown in Mine too), **Ctrl+V** of a screenshot on the PC, up to eight, and *add a photo* on an open line afterwards (new table `my_pic`; the first stays in `my_item.photo` so *Give to staff* and the 60-day sweep work as before; the sweep spares every photo of an open line).
- **Claude's answers** under the line, always visible, newest last (`my_reply`; op `my_reply` on `/finance/tasks/api/do`, the owner's door — Claude writes it from his signed-in page). Each answer rings his phone ("Claude answered").
- A **Voicenote** that starts *"Claude, …"* lands on the list, the word taken off.
- Jobs, messages, the staff lists and the counts: unchanged (the 29-Dec copy read through both files: identical but the version word).

**How Claude reads it** (every session's open, every project): on the signed-in tab, `GET https://followup.dr-manoj.in/finance/tasks/api/state` → the list with `claude: true`; each open line with no answer is the session's work; answer with `POST /finance/tasks/api/do {"op":"my_reply","id":<line>,"text":"…"}` — "On it — session ###" first when it needs work, the result when done. Photos: `GET /finance/tasks/api/photo?id=<id>` (read by a sub-agent).

Install (phone): `publish S1703` — or after PUBLISH_ALL.bat on the PC:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1703_FOR_CLAUDE_LIST/install_S1703_FOR_CLAUDE_LIST.sh`
About a minute; restarts clinic-finance once. Undo: `bash /root/deploy/repo/deploy_kits/S1703_FOR_CLAUDE_LIST/undo_s1703.sh`.

**Proof (offline, the 29-Dec copy, in the device VM):** `walk_s1703.py` 23/23 green — A01–A17 on a made-up finance.db, B01–B04 on the live copy (his page, every line of his own lists, three staff lists). Control (the live files): 19 red. Rehearsal of the installer on a made-up root: install, ALREADY INSTALLED, forced red at [4/5] and [5/5] put back.

**check: none** — the Tasks page's doors are read by the 05:45 login walk as before; Claude's open reads the list itself.
