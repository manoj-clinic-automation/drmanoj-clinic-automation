# S1054_NOID_XRAY_PHOTO — the parent, S590, 01-Dec-2026 (his "ok build" 20:23 IST)

**Why:** an X-ray-only patient (not in Docterz) gets an X-ray parchi with **no clinic ID** at the parchi desk — her name only (first
made on 01-Dec, parchi 1637, 20:19). Her photo reaches X-ray check under that name with no ID, and the photo card offered only
patients with an ID — no button fitted.

**What it does (check_screens.py, one appended block):**
- **The photo settles itself** (inside `s787_auto`, which runs before every filing plan; S1054 goes first) only when certain: the
  file name carries no number and is not a child's; the film has been read and prints no known patient's ID; the photo's day is
  over (the day's Docterz lines are in); exactly ONE no-ID X-ray parchi of that day or the 3 days before has the same name, word for
  word; every open photo of the person is certain on that same parchi; and nobody the clinic knows by an ID has a name like it.
  A photo a person already marked "not in Docterz" keeps that answer; only its explanation is added. Closed exactly as the "Parchi bana di" tap closes a photo not in Docterz (`xf:` no_docterz + `pg:` explained,
  "slip made — parchi N"), by `system · S1054` — so it leaves Check karein, the date strip's "dikkat" and the owner's
  "Not in Docterz" list together.
- **Not certain:** the photo card lists the no-ID X-ray parchis of those days, a like name on top — "Parchi N · ID nahi", tag
  "Naam milta hai · ID nahi"; a tap and "Haan, daalein" link it the same way, by the person. Such a row's id is `P<slip id>`,
  never a clinic ID: `answer()` takes it and never hands it on.
- Any fault: the cards, the list and the plan exactly as before.

**File:** `/root/finance/check_screens.py` 0903ee34 → `TO_PINS.md5` (`make_s1054.py` remakes it from the live bytes).

**Reviews:** cold review — 2 MUST (a sister photo closed unchecked; an unread film taken as "no ID") and 3 SHOULD (registered
patients, the wider name window, the day not over; a person's answer kept) built in and walked. Second look: SAFE TO INSTALL; its SHOULD (a parchi already holding a photo is never used by itself again) built in.

**Proof:** `walk_s1054.py` 22/22 on a copy of the 01-Dec database with made-up parchis and pictures (certain case closes; a number in
the name, two parchis of the name, an ID patient with the name, a child's name, a parchi after the photo's day, a film not read
yet, a day not over, a sister photo with a number, a registered patient of the name, a film printing a known ID, a later photo for a parchi already holding one — never by itself;
a photo a person marked "not in Docterz" closes with the person's answer kept; the card's rows, the check, the link, a second tap, a stray `P` id refused, the old answers as
before, the page words); control (the live file) RED 14/22 at W01. On the real copy: 0 no-ID X-ray parchis before today, so the
install's settle touches only the new case. `rehearse_s1054.sh` 11/11 on a made-up root.

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1054kit && \cp -rp /root/deploy/repo/deploy_kits/S1054_NOID_XRAY_PHOTO /tmp/s1054kit && bash /tmp/s1054kit/install_S1054_NOID_XRAY_PHOTO.sh`

**Undo:** `bash /tmp/s1054kit/undo_s1054.sh` (refused if a later kit changed the file). Answers already written stay (record_check).
