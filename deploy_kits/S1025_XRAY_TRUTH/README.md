# S1025_XRAY_TRUTH — kit S1025 · 30-Nov-2026 · the parent's session 580 · D1182 K1 + K2 + K3 + the K4 carry (D1188)

**What it does** (the S574 plan he passed 29-Nov 20:15 IST, `S574_XRAY_BLOOD_FLOW_PLAN.md` K1–K3, K4's two leftovers):
- **One "filed" rule (K1).** NEW `/root/finance/xray_match.py`: an X-ray day (a live X-ray slip, or a Docterz X-ray line with no slip)
  is FILED when a photo of that patient was filed from **3 days before to 14 days after** it — nearest first, **one photo for one
  X-ray day**. A filed day takes a further photo only dated 0..+2 days from it or on the date of a photo it already has (its other
  films): a follow-up X-ray weeks later is never swallowed and keeps its "no slip" card. A picture still in the filing is matched the same way to the days still unfiled:
  planned (or a parked one already given its ID) = *being filed*; parked with an ID = *issue*. Every reader asks it:
  Check karein (`records.xray_items`), the date strip and S836's pairs (`check_screens`), "X-ray hua, parchi nahi" (`nox_items`:
  a photo the rule gives to one of his X-ray days is no card), Report baaki (`slip_log.xray_pending`), the X-ray list's photo link
  (`clinic_lists.photo_map`), the Parchi desk's card A (`xray_noslip`: a photo of one of his X-ray **slip** days is no card; a
  Docterz-only day keeps its card — the card is about the missing slip), the 3 pm / 6 pm count (`xray_photo_nudge`), and the
  'Kal ki X-ray' / evening messages through the strip. The S752/S772/S782/S787 filing helpers are untouched.
- **Aaj ka kaam (DUTY_MAP v27).** `alisha.xray_photo` cannot run python: `xray_match.py --refresh` (crontab `# S1025_XRAY_MATCH`,
  every 10 min 07:00–22:50) rewrites table `xray_day_state` in one transaction; the line trusts it while under 30 minutes old (leaving
  out days filed and days being filed, as Check karein and the nudge do) and,
  when older, keeps the days it last called filed and adds the old two-day rule (safer than the old rule alone, which would bring
  back the very days K1 settles). `alisha.check_blood` / `sukhveer.blood_mail` take S1023's rules (14-day window; Check karein's
  line starts when late — end of day, after 5 pm the next day 11:00 — and keeps 30 days; Sukhveer looks back 30, lab-missed 14).
- **Nothing stuck inside (K2).** (a) A filing planned more than 24 h ago is re-planned ONCE at the next filing run (planned_at now,
  verdict marked "· S1025 re-plan", the picture handed to the mailbox again — it fetches by Drive id; table `xray_replan` keeps
  when). Still planned 24 h later it is STUCK: no longer on its way (the day shows as missing again) and a red **"Filing ruki hui
  hai"** item goes to the owner and Shavez. Shavez (or the owner) answers **"Dekh liya"**: it leaves Shavez's list and red bar; the
  owner keeps it until the picture is filed or leaves the plan. A picture whose record is already filed, or answered (below), is never
  re-issued; a picture given its ID from the check folder starts its plan's clock when it goes back to planned. (b) A picture
  answered *not an X-ray* / *not in Docterz*, or explained (pg:), is never on its way — parked or planned. (c) If the X-ray list cannot be built,
  Check karein shows a red **"X-ray list nahi ban payi — Claude ko batayein"** (counted by the red bar too), one log line (the
  error's kind and place only), and the strip reads a due unfiled X-ray as *pending*, never *not due*. If the match itself cannot
  be built, no screen breaks: the strip reads every due unanswered day *pending*, S836's pairs name nobody, the lists use their
  old rule, each with a log line.
- **Digits only (K3).** The X-ray slip and the three blood doors (blood page, walk-in blood test, a no-ID report's pick) accept a
  clinic ID of digits — or exactly a patient the master knows (one lettered ID exists: the reserved WALK-IN). The no-ID path is
  untouched; `_clean_id` is unchanged for its other callers; the Parchi desk's S844 guard stays in front. The 3 old lettered X-ray
  slips stay in the desk's S844 box (no data change).
- **K4 carry.** The date strip's blood *in* looks 14 days after the test (`records.S1023_AFTER`).

**Files** (FROM → TO in `TO_PINS.md5`): `/root/finance/records.py` b335b03b · `check_screens.py` 45b5269d · `slip_log.py` ad871a14 ·
`clinic_lists.py` d9f0d29b · `xray_photo_nudge.py` 20823798 · `xray_noslip.py` b5f2c2c8 (S1002's) · `freshness_legs.json` 21dd3539
(S1013's; + the health leg **"x-ray match table"**: red when no good refresh for 30 minutes inside 07:00–22:30 or the newest failed,
silent at night — `xray_match.state.json`'s `watch_from_iso`) · NEW `xray_match.py`; one crontab line; two small tables
(`xray_day_state` — made EMPTY as the installer's first step, before any gate, kept on a red and on undo — and `xray_replan`). `make_s1025.py` remakes the six TO files and the
map from the FROM files byte for byte. **The map ships as the repository file itself**: `DUTY_MAP_v27.json` → 
`claude_code_briefs/DUTY_MAP.json`, `DUTY_MAP.md` → `claude_code_briefs/DUTY_MAP.md` (live at the box's own pull; `check_s1025.sh`
is a read-only checker that need not be run). Until the installer has run, the X-ray photo line reads UNREAD (no table yet); from its first
step on, the empty table reads as stale and the line takes the old two-day rule.

**Proof (device VM, the 30-Nov 03:19 copy, clock pinned 30-Nov 12:00):** `walk_s1025.py` 49/49 (made-up 9999xxxx IDs; every reader
on the same days; the readers agree on all 384 due X-ray days since 23-Sep; the re-plan, once, then stuck at +25 h — the 2 real
planned rows included; the forced fault; the three map lines at 60 clock times; REWRITE fit; the K3 doors through Flask); the
control on the FROM files RED; 34 mutants killed; S1022 29/29, S1023 29/29, S1002 34/34 on the new set; `rehearse_s1025.sh` 13/13.
Two independent reviews came back NOT SAFE; every item they raised is built in (follow-ups, the stuck item's answer, the match-fault
guard, 'being filed' on the fresh table, the first-step table, answered planned pictures, the no-slip list's second photo, the
id-given clock, the health leg).

**One line** (after his publish):
`cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1025kit && \cp -rp /root/deploy/repo/deploy_kits/S1025_XRAY_TRUTH /tmp/s1025kit && bash /tmp/s1025kit/install_S1025_XRAY_TRUTH.sh`
**Undo:** `bash /tmp/s1025kit/undo_s1025.sh` (refused if a later kit changed a file; xray_match.py kept aside, the crontab line out,
the two tables stay; to undo the map put `DUTY_MAP_v26.json` back as `claude_code_briefs/DUTY_MAP.json` and publish).
