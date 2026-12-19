# S740 — PHONE ALERTS FOR DR BHAWNA, AND THE NK PATHOLOGY APP ON HER iPHONE — the plan as settled on 19-Dec-2026 (17:48 – 18:05). NOT BUILT: his word to start is awaited.

**His words:** every new sample booked at reception, urgent samples, the assistant's own suggestions (17:48) · reception's entry has not the full data, Labmate's entry joins it (17:51) · reception does not tick tests (17:52) · reception does have the origin, from the slip book's number, DTH and IPD, so a better urgent message (17:56) · the NK Pathology logo on the messages (17:59) · a tap should open in the NK app (18:02) · the logo is in his Downloads (18:03).

## 1 · The alerts (names made up)

| Alert | When | Text | Opens |
|---|---|---|---|
| New sample | once, when Labmate's entry is in | "New sample · from Dr Anju · Lab No. 8 / Kavita Rao · LBC · 11:32 am" | the patient's card |
| Not in Labmate | 45 minutes after reception's entry | "Lab No. 8 not in Labmate yet · from Dr Anju / Slip 8044 · received 11:32 am" | today's samples |
| **Urgent** | at once, from reception's entry, with its origin | "URGENT · Lab counter · Lab No. 9 / Slip 8284 · received 11:40 am by Shivani" · "URGENT · from Dr Mehta · Lab No. 12 / Slip 7915 …" · "URGENT · DTH OPD · Lab No. 5 / Slip 7742, receipt R-4412" · "URGENT · DTH Ayushman, IPD 5012 · Lab No. 3 / Sita Devi · last tested 17 Dec" (the name from an earlier bill of that IPD) · "URGENT · DTH TPA, IPD 5041 · Lab No. 6 / First sample of this admission" | the patient's card |
| Urgent, details | once, when Labmate joins | "URGENT · from Dr Mehta · Lab No. 12, details / Asha Verma · CBC, Creatinine · Dr Mehta" | the patient's card |
| Urgent, not ready | past its time | "URGENT, still not ready · Lab No. 9 / Rohan Saxena · due 1:30 pm, 20 min late" | the patient's card |
| A report she writes | on booking | "FNAC for you · Lab No. 7 / Asha Verma · Dr Manoj · received 12:10 pm" | the patient's card |
| Discount to approve | when it starts to wait | "Discount ₹580 to approve · Lab No. 4 / Kavita Rao · bill ₹1,950, paid ₹1,370 · slip added" | the patient's card |
| Payment differs | open 30 minutes: to her and to him; reception and the lab see it at once | "Payment differs · Lab No. 9 / Reception ₹420, Labmate ₹480" | the patient's card |
| Report late | an hour past the promised time | "Report late · Lab No. 3 / Imran Sheikh · Sputum AFB · promised 3:32 pm" | the patient's card |
| The day | 8:30 pm, joined with the evening list | "Lab today: 24 samples, 22 printed / ₹18,450 cash, ₹22,600 UPI · 2 pending · 1 discount to approve" | her home |

**Rules.** Each once, within about 2 minutes. An urgent sample sends only the urgent alert. Critical and urgent at any hour, the others 7 am – 10 pm. DTH included, the sugar series not. No mobile number; the patient's name does show on the lock screen (told to him). A sample counts once, whichever entry came first (on 19-Dec Labmate was first by hours; on 16 to 18-Dec reception was first, usually by 5 to 35 minutes). What exists stays: critical value, off-time DTH result, a home collection outside the area, a flagged Labmate change.
**Her on/off page:** one switch an alert, "one alert every 30 minutes: 5 new samples, 1 urgent", "Send a test alert".
**Reception:** one large **Urgent** button; the test buttons under it go (0 of 56 entries since 14-Dec were marked urgent). Sukhveer, Dr Bhawna or he can tap Urgent on the patient later. Sukhveer and Ranjit get the same urgent message in Hindi.

## 2 · The NK Pathology app

iPhone ignores a message's own icon and shows the icon of the Home Screen app that sends it. So NK Pathology becomes its own app: own manifest, name "NK Pathology", the red NK drop on white, its start page her home `/finance/mine`. Lab alerts go to that app alone (nothing twice), the Clinic app keeps the clinic's. A tap opens inside the NK app on the right page; its Home goes to her NK home. The staff's Android phones and his stay in the Clinic app and get the NK logo as the message's icon. She does once: Safari → Share → Add to Home Screen → open → sign in → Allow alerts (iOS 16.4 or newer).
**The logo:** `D:\Downloads\Marketing-Media\canva chatGPT\NK logo.png` (2475 × 3500, transparent; the drop is the whole drawing). Ready on white, 512 / 192 / 180 px: `03_WORKING_PAPERS\S740\nk_icon_512.png`, `_192`, `_180`. The look was shown to him (a sketch).

## 3 · The build, two installs

1. **The alerts, the Urgent button, her on/off page** — NK's own files: `lab_alerts.py`, `lab_staff_push.py`, `lab_activity.py` (the 20:30 list), reception's form in `lab_journey_web.py`, a new file for the new alerts and her page. They go through the parent's `/root/portal/ring_common.push_user(user, payload)` (called, not changed), so till the app is there they come through her Clinic app.
2. **The app** — the parent's `portal.py` (manifest `/portal/manifest.webmanifest`, `/portal/push/status`, `/portal/push/lab.js`, the subscription around line 2060) and `ring_common`: a PLANNED line and the parent's word first. A push must reach only the NK app's subscription.

Origins: `J.FAMILIES` (slip ranges) and `J.KIND_EN`. One sent-once table each, as `lab_push_sent`, `lab_staff_sent`, `lab_act_sent`. Off switch: PUSH_OFF and her own switches.
