#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""aaj_seed.py -- S493_LISTS_2 (parent; session 298, 07-Oct-2026). What the staff's 'Aaj ka kaam' lists START from.

PEOPLE is the owner's own mock-up, exactly as he left it on 07-Oct-2026 (claude.ai artifact 5TWb5CicYU953a2ZD4MYdW, read back
08:0x IST): who has a list, which lines, his wording, his order, which are switched on. It is only the START: once he changes
anything on his panel (/finance/aaj) the change lives in the table aaj_cfg and is laid over this file -- his word wins, this
file fills in what he has not touched. It is a .py file, not .json, because the repository's .gitignore drops *.json.

What the owner never edits lives here too, and is never taken from what a page sends:
  ENGINE     a line's working: which duty (or duties) of claude_code_briefs/DUTY_MAP.json / aaj_duties.json decide whether it
             is due ('src'; default: the duty of the same id), the page it opens when that is not the duty's own ('door' --
             '{since}' is the day of the oldest piece of that work, so the line lands on the job itself), a second line of help.
  DUE        a duty whose own SQL can never fall to nothing, re-asked for this list (see each).
  FLOOR      NOTHING BEFORE 01-OCT-2026 (the owner, 06-Oct-2026): the dated tables the floor is laid under, each with the
             expression that dates a row. aaj_kaam.py shadows each with a TEMP view on its own read-only connection, so the
             duty map's SQL runs unedited and sees only rows on or after the floor. The setting aaj.from moves the day.
  NO_HOLD    see there: the second guard, for work no view catches.
  OWNER_DROP the two tables of the OWNER'S OWN lines that he also ruled off for September (the clinic money flags, the
             physiotherapy days); his other lines stay on S487's floor (01-Sep), so nothing he must still close is hidden.
  SEPT       September, for him only: five things, each asked of the unfloored database with a date before the floor.
  LOGINS     a login that works another list (the desk's two people and its shared login work the Reception list).
"""
VERSION = "S493 seed 1"                      # + S1695: shavez.match_check on (his morning task)
FLOOR_DEFAULT = "2026-10-01"

FLOOR = {
    "clinic_day_revenue": "business_date",       # the counter sheet, the morning match's first pass
    "clinic_money_flag": "business_date",        # the morning match's flags
    "clinic_money_day": "business_date",         # the checker's check of a matched day
    "clinic_physio_day": "business_date",        # the physiotherapy days
    "day_entry": "business_date",                # the pharmacy day (Bhati's sale check, Darpan's cash)
    "blood_order": "day",                        # blood tests with no report
    "slip": "day",                               # X-ray slips with no photo
    "xray_filing": "CASE WHEN day <> '' THEN day ELSE substr(planned_at, 1, 10) END",   # X-ray files with no clinic ID
    "stock_spot_check": "business_date",         # the returns desk: shelf counts
    "identity_dispute": "business_date",         # the returns desk: name / ID
    "stock_spot_roster": "day",                  # Darpan's spot count
    "mi_bill_chain": "day",                      # a gap in Marg's bill numbers
    "stock_voucher_line": "substr(made_at, 1, 10)",   # the count's vouchers
    "slip_adjust": "substr(made_at, 1, 10)",          # a slip's discount / free / cancel waiting for a pass
    "supplier_msg": "substr(queued_at, 1, 10)",       # a supplier's payment message not sent
    "purchase_order_line": "substr(arrived_at, 1, 10)",   # goods arrived, bill not in Marg
    "order_sheet_line": "COALESCE(reorder_day, line_date)",   # a medicine to order
    "amir_claim": "substr(raised_at, 1, 10)",         # a claim on a supplier
    "claim_line": "substr(raised_at, 1, 10)",         # a count shortage to answer
    "export_watch": "day",                            # the purchase pair not exported
    "purchase_salt_task": "substr(done_at, 1, 10)",   # salt corrections waiting for the salt-wise list
    "stock_count_plan": "CASE WHEN status = 'picked' THEN substr(picked_at, 1, 10) ELSE due_from END",   # the full count's Sunday
}
# NOT UNDER A VIEW, ON PURPOSE: purchase_order and purchase_bill. Another duty asks of them 'is this already done?' (an order
# drafted, a bill come), and a view would hide a 30-Sep answer to a 2-Oct question -- it would MAKE work. The two duties that
# list them are floored in their own SQL instead:
# REWRITE  duty id -> (the exact piece of the duty map's SQL, what it becomes; '{floor}' is the floor's day). If the piece
#          is not in the map's SQL exactly once (the map has moved), the duty is UNREAD -- never shown unfloored.
REWRITE = {
    # S645 (F-1024): S619_ORDER_TRACKER (22-Oct) rewrote the order duties' SQL. The staff floor's view of purchase_order_line
    # keeps only lines whose goods ARRIVED on or after the floor, and these three duties look for lines where nothing came:
    # each reads main.purchase_order_line. The two that list orders also take the floor on the CTE o, beside its own
    # order.track_since. If the map moves again a piece stops fitting and that line is UNREAD -- never shown unfloored.
    "reception.order_arrival": ("FROM purchase_order WHERE status IN ('sent','received') AND substr(created_at,1,10) >= (SELECT since FROM cfg)), w(id, d, k) AS (SELECT id, d0, 0 FROM o UNION ALL SELECT id, date(d,'+1 day'), k + (CASE WHEN instr((SELECT skip FROM cfg), ',' || substr('SUNMONTUEWEDTHUFRISAT', 1 + 3 * CAST(strftime('%w', date(d,'+1 day')) AS INTEGER), 3) || ',') > 0 THEN 0 ELSE 1 END) FROM w WHERE k < (SELECT days FROM cfg)), due(id, dd) AS (SELECT id, MIN(d) FROM w WHERE k >= (SELECT days FROM cfg) GROUP BY id), L AS (SELECT l.order_id AS oid, l.packs AS packs, l.supplied AS supplied, COALESCE(l.missing,0) AS miss, (l.billed_qty IS NOT NULL AND COALESCE(l.billed_bill_no,'') <> '') AS billed, ((l.supplied IS NOT NULL OR COALESCE(l.missing,0) = 1) AND COALESCE(l.arrived_by,'') <> 'marg') AS tapped FROM purchase_order_line l",
        "FROM purchase_order WHERE status IN ('sent','received') AND substr(created_at,1,10) >= '{floor}' AND substr(created_at,1,10) >= (SELECT since FROM cfg)), w(id, d, k) AS (SELECT id, d0, 0 FROM o UNION ALL SELECT id, date(d,'+1 day'), k + (CASE WHEN instr((SELECT skip FROM cfg), ',' || substr('SUNMONTUEWEDTHUFRISAT', 1 + 3 * CAST(strftime('%w', date(d,'+1 day')) AS INTEGER), 3) || ',') > 0 THEN 0 ELSE 1 END) FROM w WHERE k < (SELECT days FROM cfg)), due(id, dd) AS (SELECT id, MIN(d) FROM w WHERE k >= (SELECT days FROM cfg) GROUP BY id), L AS (SELECT l.order_id AS oid, l.packs AS packs, l.supplied AS supplied, COALESCE(l.missing,0) AS miss, (l.billed_qty IS NOT NULL AND COALESCE(l.billed_bill_no,'') <> '') AS billed, ((l.supplied IS NOT NULL OR COALESCE(l.missing,0) = 1) AND COALESCE(l.arrived_by,'') <> 'marg') AS tapped FROM main.purchase_order_line l"),
    "shavez.order_followup": ("FROM purchase_order WHERE status IN ('sent','received') AND substr(created_at,1,10) >= (SELECT since FROM cfg)), w(id, d, k) AS (SELECT id, d0, 0 FROM o UNION ALL SELECT id, date(d,'+1 day'), k + (CASE WHEN instr((SELECT skip FROM cfg), ',' || substr('SUNMONTUEWEDTHUFRISAT', 1 + 3 * CAST(strftime('%w', date(d,'+1 day')) AS INTEGER), 3) || ',') > 0 THEN 0 ELSE 1 END) FROM w WHERE k < (SELECT days FROM cfg)), due(id, dd) AS (SELECT id, MIN(d) FROM w WHERE k >= (SELECT days FROM cfg) GROUP BY id), L AS (SELECT l.order_id AS oid, l.packs AS packs, l.supplied AS supplied, COALESCE(l.missing,0) AS miss, (l.billed_qty IS NOT NULL AND COALESCE(l.billed_bill_no,'') <> '') AS billed, ((l.supplied IS NOT NULL OR COALESCE(l.missing,0) = 1) AND COALESCE(l.arrived_by,'') <> 'marg') AS tapped FROM purchase_order_line l",
        "FROM purchase_order WHERE status IN ('sent','received') AND substr(created_at,1,10) >= '{floor}' AND substr(created_at,1,10) >= (SELECT since FROM cfg)), w(id, d, k) AS (SELECT id, d0, 0 FROM o UNION ALL SELECT id, date(d,'+1 day'), k + (CASE WHEN instr((SELECT skip FROM cfg), ',' || substr('SUNMONTUEWEDTHUFRISAT', 1 + 3 * CAST(strftime('%w', date(d,'+1 day')) AS INTEGER), 3) || ',') > 0 THEN 0 ELSE 1 END) FROM w WHERE k < (SELECT days FROM cfg)), due(id, dd) AS (SELECT id, MIN(d) FROM w WHERE k >= (SELECT days FROM cfg) GROUP BY id), L AS (SELECT l.order_id AS oid, l.packs AS packs, l.supplied AS supplied, COALESCE(l.missing,0) AS miss, (l.billed_qty IS NOT NULL AND COALESCE(l.billed_bill_no,'') <> '') AS billed, ((l.supplied IS NOT NULL OR COALESCE(l.missing,0) = 1) AND COALESCE(l.arrived_by,'') <> 'marg') AS tapped FROM main.purchase_order_line l"),
    "reception.bill_scan": ("FROM purchase_order_line l WHERE l.order_id = o.id) AND NOT EXISTS (SELECT 1 FROM purchase_order_line l WHERE l.order_id = o.id AND NOT (COALESCE(l.missing,0) = 1 AND COALESCE(l.arrived_by,'') <> 'marg'))) AND NOT (EXISTS (SELECT 1 FROM purchase_order_line l WHERE l.order_id = o.id AND l.billed_qty IS NOT NULL AND COALESCE(l.billed_bill_no,'') <> '') AND NOT EXISTS (SELECT 1 FROM purchase_order_line l",
        "FROM main.purchase_order_line l WHERE l.order_id = o.id) AND NOT EXISTS (SELECT 1 FROM main.purchase_order_line l WHERE l.order_id = o.id AND NOT (COALESCE(l.missing,0) = 1 AND COALESCE(l.arrived_by,'') <> 'marg'))) AND NOT (EXISTS (SELECT 1 FROM main.purchase_order_line l WHERE l.order_id = o.id AND l.billed_qty IS NOT NULL AND COALESCE(l.billed_bill_no,'') <> '') AND NOT EXISTS (SELECT 1 FROM main.purchase_order_line l"),
    "amir.bills_answer": ("AND b.bill_date >= '2026-09-01' AND", "AND b.bill_date >= '{floor}' AND"),
}
FIRST_OF = {"clinic_day_revenue": ("clinic_register_day", "business_date")}   # a day is a counter-sheet duty only since the sheet exists (S487)
OWNER_DROP = ("clinic_money_flag", "clinic_physio_day")

DUE = {
    # The map asks for every unanswered roster row up to today. The roster carries an unanswered item into the next
    # roster and never closes the old row, so that count cannot reach zero. The job is TODAY'S count: today's roster.
    # S958 (Sanjeevni, his word 26-Nov 10:22): and the doctor's open Count-now asks (Abhi ginti) -- on Aaj ka kaam, not only on the count screen.
    "darpan.spot_count": "SELECT COUNT(*) AS n, MIN(d) AS since FROM (SELECT day AS d FROM stock_spot_roster WHERE answered_at IS NULL AND day = date('now','localtime') "
                         "UNION ALL SELECT substr(at,1,10) AS d FROM stock_watch_ask WHERE done_at IS NULL AND COALESCE(mode,'next')='now')",
}

# AND WHERE NO VIEW CATCHES IT: a line whose oldest piece of work is dated before the floor is HELD BACK from staff (his panel
# says so) -- except these, whose job is yesterday's, today's or this month's by its nature however far back the first gap
# lies (the day they carry is where a gap began, or the first of the month -- not the day of a piece of old work).
NO_HOLD = ("shavez.sale_report", "shavez.closing_stock", "bhati.availability", "shavez.month_reports",
           "darpan.paper_renewal")   # S687: a paper is due NOW, however early its reminder day fell

LOGINS = {"alisha": "reception", "shivani": "reception", "reception": "reception"}
VIEW_AS = {"reception": "alisha"}             # whose eyes the owner borrows to see a shared list

ENGINE = {'alisha.counter_sheet': {'door': '/finance/clinic/register/{since}'},
 'darpan.cash_handover': {'door': '/finance/darpan/kal/{since}', 'name_day': 'Kal ka'},   # S1369 (the owner, 15-Dec-2026 16:45): the line names the oldest pending day and opens it
 'rec.docterz_morning': {'how': 'Reception PC par Docterz se report nikaliye. Wo apne aap server par chali jaati hai. Follow-up log: Docterz jo date apne aap dikhata hai (aaj se ek mahina) wahi rehne dijiye aur export kijiye -- date badalne ki zaroorat nahin.',   # S507
                         'src': ['reception.docterz_consultation', 'reception.docterz_followup']},
 'rec.match': {'door': '/finance/clinic/match/{since}', 'src': ['alisha.match_first_pass', 'alisha.match_flags']},
 'reception.night_counter_sheet': {'door': '/finance/clinic/register/{since}', 'how': 'Raat ko rah jaaye to kal subah bhar dijiye.'},
 'reception.night_exports': {'how': 'Follow-up log: Docterz jo date apne aap dikhata hai (aaj se ek mahina) wahi rehne dijiye aur export kijiye -- date badalne ki zaroorat nahin. Raat ko rah jaaye to kal subah yahi pehla kaam hoga.'},   # S507
 'shavez.docterz_watch': {'how': 'Reception se dono report abhi nikalwaiye.',
                          'src': ['reception.docterz_consultation', 'reception.docterz_followup']},
 'shavez.match_check': {'door': '/finance/clinic/match/{since}'},
 'bhati.physio_register': {'door': '/finance/physio/book?day={since}'}}   # S553: his register's clinic tab on the day

PEOPLE = [{'key': 'bhati',
  'pos': 1,
  'name': 'Bhati',
  'who': '',
  'step': 1,
  'step_label': 'Turn on first',
  'on': True,
  'note': '',
  'lines': [{'id': 'bhati.availability',
             'hi': 'Aaj aayenge? Haan ya nahin bataiye',
             'en': 'Says whether he is coming today. Reception reads it.',
             'when': 'first',
             'on': True,
             'opens': 'Petty book'},
            {'id': 'bhati.sale_check',
             'hi': 'Sanjeevni ki bikri jaanchiye: Sahi hai ya Galti hai',
             'en': "Checks each pharmacy day against Darpan's paper and the Marg sheet.",
             'when': 'first',
             'on': True,
             'opens': 'Medical sale check'},
            {'id': 'bhati.physio_tick',
             'hi': 'Physiotherapy ka hisaab dekhiye: Theek hai',
             'en': "Ticks each physiotherapy day's figures that reception wrote.",
             'when': 'first',
             'on': True,
             'opens': 'Petty book'},
            {'id': 'bhati.petty_today',
             'hi': 'Aaj ka petty kharcha book mein likhiye, bill ki photo ke saath. Kharcha na hua ho to bhi Ho gaya dabaiye',
             'en': "Today's petty expenses are in the petty book, or there were none.",
             'when': 'day',
             'on': True,
             'opens': 'Petty book'},
            {'id': 'bhati.petty_cash_match',
             'hi': 'Haath ka petty cash book se milaiye',
             'en': 'Petty cash in hand agrees with the book.',
             'when': 'day',
             'on': True,
             'opens': 'Petty book'},
            {'id': 'bhati.physio_register',                       # S553 (14-Oct-2026): the owner's word, 05:43 IST
             'hi': 'Physio slips register mein likhiye — reception ke hisaab se nahin mil rahi',
             'en': 'Bhati: physiotherapy slips of a day not entered in his register, or not agreeing with reception. Opens that day.',
             'when': 'day',
             'on': True,
             'opens': 'Physiotherapy'}]},
 {'key': 'sukhveer',
  'pos': 2,
  'name': 'Sukhveer',
  'who': '',
  'step': 1,
  'step_label': 'Turn on first',
  'on': True,
  'note': '',
  'lines': [{'id': 'sukhveer.blood_mail',
             'hi': "Blood report baaki hai: lab se mail karaiye, phir 'Mail kar diya' dabaiye",
             'en': 'Gets each pending blood report mailed by the lab.',
             'when': 'day',
             'on': True,
             'opens': 'Report baaki'}]},
 {'key': 'shavez',
  'pos': 3,
  'name': 'Shavez',
  'who': '',
  'step': 2,
  'step_label': 'Turn on second',
  'on': True,
  'note': '',
  'lines': [{'id': 'shavez.sale_report',
             'hi': 'Kal ki marg sale report nikaliye',
             'en': "Yesterday's bill-wise sale report from Marg, before sales start.",
             'when': 'first',
             'on': True,
             'opens': 'Aaj ki reports'},
            {'id': 'shavez.closing_stock',
             'hi': 'Kal ka marg closing stock Marg se nikaliye',
             'en': "Yesterday's closing stock from Marg.",
             'when': 'first',
             'on': True,
             'opens': 'Aaj ki reports'},
            {'id': 'shavez.match_check',
             'hi': 'Morning match: kal ka din band kijiye',
             'en': "Closes yesterday's morning match on one pass -- his job alone.",
             'when': 'first',
             'on': True,                                    # S1695 (the owner, 27-Dec-2026 12:08/13:30): Shavez's morning task, one pass; was off (S1361)
             'opens': 'Morning match'},
            {'id': 'shavez.docterz_watch',
             'hi': 'Reception ki Docterz report nahin aayi: unse nikalwaiye',
             'en': "Reception's missed Docterz reports, shown to Shavez as a reminder.",
             'when': 'first',
             'on': False,                                   # S1361: reception's own job; its own alert
             'opens': 'Docterz Revenue',
             'why': "Reception's own job. Suggested off here so one job sits with one person."},
            {'id': 'shavez.staff_register_approve',
             'hi': 'Staff register: attendance / chhutti ki entry approve kijiye',
             'en': 'Approves the staff-register days reception entered.',
             'when': 'day',
             'on': True,
             'opens': 'Staff Register'},
            {'id': 'shavez.slip_adjust_check',
             'hi': 'Parchi par chhoot / free / cancel: dekh kar pass kijiye',
             'en': 'Slip discounts, free and cancellations waiting for his pass.',
             'when': 'comeup',
             'on': True,
             'opens': 'OPD & X-ray/Proc Slips'},
            {'id': 'shavez.bill_chain_gap',
             'hi': 'Bill number ki series tooti hai: likhe hue dinon ki sale report dobara nikaliye',
             'en': "A gap in Marg's bill numbers: re-export the sale report of the days named.",
             'when': 'comeup',
             'on': True,
             'opens': 'Aaj ki reports'},
            {'id': 'shavez.supplier_messages',
             'hi': "Supplier ko NEFT ka message nahin gaya: 'Bhejo' dabaiye",
             'en': "Backup: sends a supplier's NEFT message the reception phone did not send.",
             'when': 'comeup',
             'on': True,
             'opens': 'Vendor payments'},
            {'id': 'shavez.week_cheque_register', 'hi': 'Cheque register check kijiye', 'en': 'Cheque register checked.', 'when': 'week', 'on': True, 'opens': 'Vendor payments'},
            # S1361 (15-Dec-2026, the owner's 'Suggestions are ok' 11:12): the weekly 'purchase orders' and 'slip audit' ticks left the list
            {'id': 'shavez.month_reports',
             'hi': 'Mahine ki Stock valuation report nikaliye (1 se 7 tareekh)',
             'en': '1st to 7th: Stock valuation as on the last day of the month before.',   # S1361: Stock expiry retired (D822)
             'when': 'month',
             'on': True,
             'opens': 'Aaj ki reports'},
            {'id': 'shavez.mahine_ka_kaam',
             'hi': 'Mahine ka kaam: checklist poori kijiye',
             'en': 'The month-end checklist for the accountant pack.',
             'when': 'month',
             'on': True,
             'opens': 'Mahine ka kaam'},
            {'id': 'shavez.day_check',
             'hi': 'Din ki galtiyan: Docterz aur parchi theek kijiye',
             'en': "S640 (D776): the day's corrections -- Docterz lines and parchi lines, each named; shown only when there are some.",
             'when': 'first',
             'on': True,
             'opens': 'Day check'},
            {'id': 'shavez.attcorr_check',                     # S650 (D786, 25-Oct-2026): after reception saves
             'hi': 'Attendance correction check kijiye',
             'en': "After reception saves: checks the month's attendance corrections against the signed sheet.",
             'when': 'first',
             'on': True,
             'opens': 'Staff Register'},
            {'id': 'shavez.procroom_morning',                  # S652 (25-Oct-2026): the Scan App's door (S648) says how many days wait
             'hi': 'Kal ke procedures: kit bhariye aur Save kijiye',
             'en': "Yesterday's procedure slips: fills the kit used on Kal ke procedures and saves (every day still open since 1 October).",
             'when': 'first',
             'on': True,
             'opens': 'Kal ke procedures'},
            {'id': 'shavez.check_karein',                      # S757 (D875, 09-Nov-2026): photos and lab reports waiting
             'hi': 'Check karein: X-ray photo aur lab report dekhiye',
             'en': "X-ray photos with no patient yet, and lab reports that came with no blood slip -- one queue on his PC.",
             'when': 'first',
             'on': False,                                   # S1361: the red Check karein bar is on every page of his
             'opens': 'Check karein'},
            {'id': 'shavez.xray_film_count',                       # S688 (31-Oct-2026): the owner's X-ray film log (films left)
             'hi': 'X-ray film ginti: reception nahi hai to aap likhiye',
             'en': 'Stand-in: the morning film count, when reception has not saved it by 11:00.',
             'when': 'day',
             'on': True,
             'opens': 'X-ray film'},
            {'id': 'shavez.xray_film_order_8x10',                       # S688 (31-Oct-2026): the owner's X-ray film log (films left)
             'hi': '8×10 film mangwaiye — 1 box',
             'en': 'The 8×10 films left last under 10 days and no spare box: order one box. The page it opens says if a bill is still to be scanned.',
             'when': 'comeup',
             'on': True,
             'opens': 'X-ray film log'},
            {'id': 'shavez.xray_film_order_11x14',                       # S688 (31-Oct-2026): the owner's X-ray film log (films left)
             'hi': '11×14 film mangwaiye — 1 box',
             'en': 'The 11×14 films left last under 10 days and no spare box: order one box. The page it opens says if a bill is still to be scanned.',
             'when': 'comeup',
             'on': True,
             'opens': 'X-ray film log'}]},
 {'key': 'amir',
  'pos': 4,
  'name': 'Amir',
  'who': '',
  'step': 2,
  'step_label': 'Turn on second',
  'on': False,
  'note': '',
  'lines': [{'id': 'amir.purchase_exports',
             'hi': 'Purchase ki do report nikaliye: Item-detail aur Bill-wise (1 tareekh se aaj tak)',
             'en': 'On a day he comes: the purchase pair from Marg.',
             'when': 'first',
             'on': True,
             'opens': 'Amir ka kaam'},
            {'id': 'amir.bills_answer',
             'hi': 'Har purchase bill par jawab dijiye: Theek hai, ya kya galat hai',
             'en': 'Answers every purchase bill: correct, or what is wrong.',
             'when': 'day',
             'on': True,
             'opens': 'Amir ka kaam'},
            {'id': 'amir.arrival_bill_entry',
             'hi': 'Maal aa gaya hai: bill Marg mein daaliye',
             'en': 'Goods have arrived: keys the bill into Marg.',
             'when': 'comeup',
             'on': True,
             'opens': 'Amir ka kaam'},
            {'id': 'amir.count_vouchers',
             'hi': "Stock voucher Marg mein daaliye, phir 'entered' lagaiye",
             'en': "Enters the stock count's vouchers in Marg, stage by stage.",
             'when': 'comeup',
             'on': True,
             'opens': 'Amir ka kaam'},
            {'id': 'amir.rate_entry',
             'hi': 'Marg ke item master mein selling rate daaliye',
             'en': 'Puts a selling rate in Marg for an item that has none.',
             'when': 'comeup',
             'on': True,
             'opens': 'Amir ka kaam'},
            {'id': 'amir.salt_list',
             'hi': 'Salt wise item list Excel mein nikaliye',
             'en': 'After salt corrections: the salt-wise item list from Marg, as Excel.',
             'when': 'comeup',
             'on': True,
             'opens': 'Amir ka kaam'},
            {'id': 'amir.full_count_sunday',
             'hi': 'Poori stock ginti ke liye Sunday chuniye',
             'en': 'Picks a Sunday for the full stock count when one falls due.',
             'when': 'comeup',
             'on': True,
             'opens': 'Amir ka kaam'},
            {'id': 'amir.own_correction',
             'hi': 'Meri entry galat thi: Marg ki agli export ka intezaar',
             'en': "His own correction, waiting for Marg's next export.",
             'when': 'comeup',
             'on': False,
             'opens': 'Amir ka kaam',
             'why': 'A wait, not a job. Suggested off.'},
            {'id': 'amir.scan_files',
             'hi': 'Scan ho chuke bill dekhiye (chahein to file lijiye)',
             'en': 'Scanned bills Marg does not have yet. Optional for him.',
             'when': 'comeup',
             'on': False,
             'opens': 'Amir ka kaam',
             'why': 'Optional; nothing is asked of him. Suggested off.'}]},
 {'key': 'reception',
  'pos': 5,
  'name': 'Reception',
  'who': 'Alisha, Shivani',
  'step': 3,
  'step_label': 'Turn on third',
  'on': True,
  'note': '',
  'lines': [{'id': 'reception.attcorr_print',                  # S650 (D786, 25-Oct-2026): from the 1st, until she saves
             'hi': 'Attendance correction sheet print kijiye',
             'en': "From the 1st: prints the month's attendance correction sheet; each staff member ticks and signs.",
             'when': 'first',
             'on': True,
             'opens': 'Staff Register'},
            {'id': 'reception.attcorr_enter',
             'hi': 'Sign wali sheet se tick bhariye aur Save kijiye',
             'en': "Enters the signed sheet's ticks on screen and saves.",
             'when': 'first',
             'on': True,
             'opens': 'Staff Register'},
            {'id': 'rec.docterz_morning',
             'hi': 'Kal ki Docterz report rah gayi hai: abhi nikaliye (Consultation aur Follow-up)',
             'en': "Yesterday's Docterz reports did not reach the server. The trackers and the revenue page wait on them.",
             'when': 'first',
             'on': True,
             'opens': 'Docterz Revenue',
             'why': 'Two lines today (one per report), joined into one job.'},
            {'id': 'alisha.counter_sheet',
             'hi': 'Kal ka counter sheet rah gaya hai: abhi bhariye (cash / UPI / card)',
             'en': "Yesterday's counter sheet was not filled at night.",
             'when': 'first',
             'on': True,
             'opens': 'Docterz daily collection'},
            {'id': 'rec.match',
             'hi': 'Morning match: kal ka hisaab milaiye, har flag ki wajah likhiye',
             'en': 'Morning match for yesterday, with a reason on each flag.',
             'when': 'day',
             'on': False,                                # S641 (the owner, 24-Oct): Din ki galtiyan does this job now; the page stays
             'opens': 'Morning match',
             'why': 'Two lines today (first pass, flags), joined into one job.'},
            {'id': 'reception.staff_register',
             'hi': 'Staff register: attendance / chhutti ki entry kijiye',
             'en': 'Enters attendance and leave days in the staff register.',
             'when': 'day',
             'on': True,
             'opens': 'Staff Register'},
            {'id': 'reception.medicine_orders',
             'hi': 'Dawa ka order kijiye apne app se',
             'en': "Orders medicines from Darpan's order sheet: WhatsApp or call, then 'Order ho gaya'.",
             'when': 'day',
             'on': True,
             'opens': 'Purchase orders'},
            {'id': 'alisha.xray_photo',
             'hi': 'X-ray photo baaki hai: folder mein daaliye',
             'en': 'Puts the X-ray photo of each X-ray slip in the folder.',
             'when': 'day',
             'on': True,
             'opens': 'Report baaki'},
            {'id': 'reception.order_arrival',
             'hi': 'Order ka maal nahi aaya — supplier ko call kijiye',            # S647: the owner's wording, 25-Oct
             'en': "An order's goods have not come: calls the supplier.",
             'when': 'comeup',
             'on': True,
             'opens': 'Purchase orders'},
            {'id': 'reception.bill_scan',
             'hi': 'Bill scan karna baaki hai',
             'en': 'A bill received earlier still has no scan.',
             'when': 'comeup',
             'on': True,
             'opens': 'Purchase orders'},
            {'id': 'reception.scan_questions',
             'hi': 'Scan ka sawaal: photo dekh kar bataiye',
             'en': 'Answers a question about a scan, one at a time.',
             'when': 'comeup',
             'on': True,
             'opens': 'Purchase orders'},
            {'id': 'alisha.check_blood',
             'hi': 'Blood test likha tha, report nahin aayi: lab se mangwaiye',
             'en': 'A blood test with no lab report after 2 days.',
             'when': 'comeup',
             'on': True,
             'opens': 'Check karein'},
            {'id': 'alisha.check_xray_files',
             'hi': 'X-ray file ka clinic ID nahin mila: sahi ID lagaiye',
             'en': 'An X-ray picture the system could not place.',
             'when': 'comeup',
             'on': True,
             'opens': 'Check karein'},
            {'id': 'reception.night_exports',
             'hi': 'Jaane se pehle: aaj ki Docterz ki dono report nikaliye',
             'en': "Before leaving: today's two Docterz reports.",
             'when': 'night',
             'on': True,
             'opens': 'Docterz Revenue'},
            {'id': 'reception.night_counter_sheet',
             'hi': 'Jaane se pehle: aaj ka counter sheet bhariye (cash / UPI / card)',
             'en': "Before leaving: today's counter sheet.",
             'when': 'night',
             'on': True,
             'opens': 'Docterz daily collection'},
            {'id': 'reception.week_float',
             'hi': 'Chhutta (float) giniye aur Rs 2,500 poora kijiye',
             'en': 'Change float counted and topped up.',
             'when': 'week',
             'on': True,
             'opens': ''},
            {'id': 'reception.week_pathology_register',
             'hi': 'Pathology register ko Report baaki se milaiye',
             'en': 'Pathology register tallied against Report baaki.',
             'when': 'week',
             'on': True,
             'opens': 'Report baaki'},
            {'id': 'reception.month_new_register',
             'hi': 'Naya register 1 tareekh ko shuru kijiye',
             'en': 'New physical register started on the 1st.',
             'when': 'month',
             'on': True,
             'opens': ''},
            {'id': 'reception.day_check',
             'hi': 'Din ki galtiyan: Docterz mein theek kijiye',
             'en': "S640 (D776): the day's corrections in Docterz (add, payment mode, patient not found), each named; shown only when there are some.",
             'when': 'first',
             'on': True,
             'opens': 'Day check'},
            {'id': 'reception.xray_film_count',                       # S688 (31-Oct-2026): the owner's X-ray film log (films left)
             'hi': 'X-ray film: machine mein kitni film bachi hain, likhiye (dono size)',
             'en': "Each morning: the films left on the Fuji machine's screen for 8×10 and 11×14, one Save.",
             'when': 'first',
             'on': True,
             'opens': 'X-ray film'}]},
 {'key': 'darpan',
  'pos': 6,
  'name': 'Darpan',
  'who': '',
  'step': 4,
  'step_label': 'Turn on last',
  'on': True,
  'note': '',
  'lines': [{'id': 'darpan.cash_handover',
             'hi': 'Kal ka cash: kitna diya aur kisko diya, likhiye',
             'en': "Each morning: yesterday's cash handed over, and to whom.",
             'when': 'first',
             'on': True,
             'opens': 'Kal ka hisaab'},
            {'id': 'darpan.spot_count',
             'hi': 'Aaj ki ginti: list ke item gin kar likhiye (Doctor sahab ke bhi)',
             'en': 'Counts the items on his list -- spot mornings and the doctor\'s asks.',
             'when': 'first',
             'on': True,
             'opens': 'Stock milaan'},
            {'id': 'darpan.order_review',
             'hi': 'Aaj ka order dekhiye aur pakka kijiye',
             'en': 'Order days: looks at the order list and confirms it per supplier.',
             'when': 'first',
             'on': True,
             'opens': 'Kal ka hisaab',
             'why': 'Sleeps while ordering is on his own Marg sheet, as it is today.'},
            {'id': 'darpan.order_sheet',
             'hi': 'Order sheet TEXT mein dobara save kijiye (pichhli file nahin padhi gayi)',
             'en': 'His last order sheet could not be read: save it again as text.',
             'when': 'comeup',
             'on': True,
             'opens': 'Kal ka hisaab'},
            {'id': 'darpan.amir_claims',
             'hi': 'Amir ke claim: supplier se baat kijiye',
             'en': 'Chases the supplier for each claim Amir raised on a bill.',
             'when': 'comeup',
             'on': True,
             'opens': 'Kal ka hisaab'},
            {'id': 'darpan.count_claims',
             'hi': 'Bina bill? Har line ka jawab dijiye',
             'en': 'Answers each count shortage you marked to pursue.',
             'when': 'comeup',
             'on': True,
             'opens': 'Stock milaan'},
            {'id': 'darpan.count_sunday_yes',
             'hi': 'Amir ka chuna Sunday: Theek hai?',
             'en': 'Says yes or no to the Sunday Amir picked for the full count.',
             'when': 'comeup',
             'on': True,
             'opens': 'Stock milaan'},
            {'id': 'darpan.desk_shelf_counts',
             'hi': 'Vaapsi Desk: shelf gin kar bataiye',
             'en': 'Counts the shelf for a flagged return.',
             'when': 'comeup',
             'on': False,
             'opens': 'Vaapsi Desk',
             'why': 'Held off for now: the Vaapsi Desk page it opens still shows September. Switch it on when that page starts from 1 October.'},
            {'id': 'darpan.desk_identity',
             'hi': 'Vaapsi Desk: bill ka naam / ID sahi kijiye',
             'en': 'Settles a bill whose name and clinic ID disagree.',
             'when': 'comeup',
             'on': False,
             'opens': 'Vaapsi Desk',
             'why': 'Held off for now: the Vaapsi Desk page it opens still shows September. Switch it on when that page starts from 1 October.'},
            {'id': 'darpan.home_meds',                       # S687 (31-Oct-2026): the owner's monthly jobs for Darpan
             'hi': 'Home medicines — ginti',
             'en': 'From the last 7 days of the month: what is left at home of each medicine on your list; the page works out what to order.',
             'when': 'month',
             'on': True,
             'opens': 'Home medicines'},
            {'id': 'darpan.vehicle_check',                       # S687 (31-Oct-2026): the owner's monthly jobs for Darpan
             'hi': 'Gaadi ki jaanch — kaagaz, stepney, jack aur paana',
             'en': "Month end: each vehicle's papers, and the stepney and jack on Wagon R and Vento -- Hai / Nahi.",
             'when': 'month',
             'on': True,
             'opens': 'Gaadi ki jaanch'},
            {'id': 'darpan.expiry_clear',                       # S687 (31-Oct-2026): the owner's monthly jobs for Darpan
             'hi': 'Expiry ki safai',
             'en': "Month end: each expired line of Sanjeevni's newest expiry list -- returned to the supplier, destroyed, or not found.",
             'when': 'month',
             'on': True,
             'opens': 'Expiry ki safai'},
            {'id': 'darpan.paper_renewal',                       # S687 (31-Oct-2026): the owner's monthly jobs for Darpan
             'hi': 'Kaagaz ki yaad',
             'en': 'A vehicle paper inside its reminder time (pollution 7 days, insurance 1 month, RC 45 days) until you enter the new date.',
             'when': 'comeup',
             'on': True,
             'opens': 'Kaagaz ki yaad'}]}]

SEPT = [
    {"id": "sept.bill_gap", "en": "Bill gap of 8 and 9 Sep: one sale bill and one credit note are missing from the chain",
     "door": "/finance/reports/aaj", "tile": "Aaj ki reports",
     "sql": "SELECT COUNT(DISTINCT day) AS n, MIN(day) AS since FROM mi_bill_chain WHERE (gap_before <> '' OR gap_inside <> '') AND day < '{floor}'"},
    {"id": "sept.count_vouchers", "en": "Count vouchers of the September count (they stay inside Amir's own flow)",
     "door": "/finance/amir", "tile": "Amir ka kaam",
     "sql": "SELECT COUNT(*) AS n, MIN(made_at) AS since FROM (SELECT l.count_id, l.round_no, l.kind, l.batch_no, MIN(l.made_at) AS made_at "
            "FROM stock_voucher_line l GROUP BY l.count_id, l.round_no, l.kind, l.batch_no) b WHERE substr(b.made_at, 1, 10) < '{floor}' AND NOT EXISTS "
            "(SELECT 1 FROM stock_voucher_entered e WHERE e.count_id = b.count_id AND e.round_no = b.round_no AND e.kind = b.kind AND e.batch_no = b.batch_no "
            "AND TRIM(COALESCE(e.marg_voucher_no,'')) <> '' AND e.id = (SELECT MAX(e2.id) FROM stock_voucher_entered e2 WHERE e2.count_id = b.count_id "
            "AND e2.round_no = b.round_no AND e2.kind = b.kind AND e2.batch_no = b.batch_no))"},
    {"id": "sept.returns_ok", "en": "Counter returns waiting for your OK", "door": "/finance/approvals", "tile": "Sanjeevni Medicos", "duty": "manoj.returns_ok"},
    {"id": "sept.cash_received", "en": "Darpan's cash to mark received", "door": "/finance/darpan/kal", "tile": "Kal ka hisaab",
     "sql": "SELECT COUNT(*) AS n, MIN(business_date) AS since FROM darpan_kal_day WHERE handed_p IS NOT NULL AND received_at IS NULL AND business_date < '{floor}'"},
    {"id": "sept.purchases_final", "en": "September's purchases to finalise", "door": "/finance/purchase/page/hub", "tile": "Marg Purchases",
     "sql": "SELECT CASE WHEN EXISTS (SELECT 1 FROM purchase_month WHERE month = substr(date('{floor}','-1 day'), 1, 7) AND status = 'final') THEN 0 ELSE 1 END AS n, "
            "date('{floor}','-1 day','start of month') AS since"},
]


# ---- S1041 (01-Dec-2026, Sanjeevni session 585, kit S1041_BILLS_BESIDE_ATTENDANCE; the owner's 'mockups ok' 12:42 IST on
#  https://claude.ai/artifact/UtHKcD163QFzFkaqdwpa5U) -- on the 1st reception (Alisha, Shivani) gets the month's bill-wise purchase list
#  beside the attendance correction sheet: its print line right under the sheet's print line, its milan line right under the ticks line.
#  Each is decided by its duty in aaj_duties.json (kind 'fetch', from the statement's own door /finance/porders/bws/api/line).
def _s1041_place():
    rec = next((p for p in PEOPLE if p.get("key") == "reception"), None)
    if rec is None:
        return
    ids = [ln.get("id") for ln in rec["lines"]]
    for after, line in (("reception.attcorr_print", {"id": "reception.bws_print",
                                                       "hi": "Mahine ke bill ki list print kijiye",
                                                       "en": "From the 1st: prints the month's bill-wise purchase list to match with a pen against the paper bills.",
                                                       "when": "first", "on": True, "opens": "Purchase orders"}),
                        ("reception.attcorr_enter", {"id": "reception.bws_mark",
                                                       "hi": "Bill milan: jo bill alag mile, woh likhiye aur Darpan ji ko bhejiye",
                                                       "en": "Marks the bills that differ from the paper, then sends the month to Darpan.",
                                                       "when": "first", "on": True, "opens": "Purchase orders"})):
        if line["id"] in ids:
            continue
        i = ids.index(after) + 1 if after in ids else len(ids)
        rec["lines"].insert(i, line)
        ids.insert(i, line["id"])


_s1041_place()
# ---- S1041 end ---------------------------------------------------------------------------------------------------------------------------


# ---- S1043 (01-Dec-2026, Sanjeevni session 585, kit S1043_BILLS_DONE_LINE; the owner 14:05 IST) -- after reception sends the month to
#  Darpan, one green line says so on reception's list (under the milan line); Darpan's list gets his line (open, then green once he has seen).
def _s1043_place():
    for key, after, line in (("reception", "reception.bws_mark", {"id": "reception.bws_status", "hi": "Mahine ke bill: milan ki sthiti",
                                                                   "en": "After she sends the month to Darpan: one green line that it is done, and whether Darpan has seen it.",
                                                                   "when": "first", "on": True, "opens": "Purchase orders"}),
                             ("darpan", "darpan.order_review", {"id": "darpan.bws_check", "hi": "Mahine ke bill: reception ka milan dekhiye",
                                                                "en": "Sees reception's milan of the month's bills and says Dekh liya; then one green line.",
                                                                "when": "first", "on": True, "opens": "Purchase orders"})):
        p = next((x for x in PEOPLE if x.get("key") == key), None)
        if p is None:
            continue
        ids = [ln.get("id") for ln in p["lines"]]
        if line["id"] in ids:
            continue
        p["lines"].insert(ids.index(after) + 1 if after in ids else len(ids), line)


_s1043_place()
# ---- S1043 end ---------------------------------------------------------------------------------------------------------------------------


# ---- S1044 (01-Dec-2026, Sanjeevni session 585, kit S1044_BILLS_LINE_AMIR; the owner 14:18 IST) -- Amir's list gets the bill check's
#  green line, right after his purchase exports line.
def _s1044_place():
    p = next((x for x in PEOPLE if x.get("key") == "amir"), None)
    if p is None:
        return
    ids = [ln.get("id") for ln in p["lines"]]
    if "amir.bws_status" in ids:
        return
    p["lines"].insert(ids.index("amir.purchase_exports") + 1 if "amir.purchase_exports" in ids else len(ids),
                      {"id": "amir.bws_status", "hi": "Mahine ke bill: milan ki sthiti",
                       "en": "After reception sends the month to Darpan: one green line that the check is done, and Darpan's look.",
                       "when": "first", "on": True, "opens": "Purchase orders"})


_s1044_place()
# ---- S1044 end ---------------------------------------------------------------------------------------------------------------------------


# ---- S1080 (02-Dec-2026, Sanjeevni session 602, kit S1080_DUTY_FROM_FLOW; F-1931 -- PLANNED on board/_numbers v3094) ---------------
#  reception.order_arrival and shavez.order_followup are counted from order_flow.groups() (DUTY_MAP v29 reads the table order_flow_due,
#  written by order_flow_due.py, which counts no order dated before the staff's floor aaj.from). Their S645 floor pieces no longer
#  exist in the map's SQL: kept, they would make both lines UNREAD ('no longer fits'), so they go. Every other REWRITE stays as it was.
for _s1080_id in ("reception.order_arrival", "shavez.order_followup"):
    REWRITE.pop(_s1080_id, None)
del _s1080_id
# ---- S1080 end ---------------------------------------------------------------------------------------------------------------------------


# ---- S1185 (08-Dec-2026, Sanjeevni session 654, kit S1185_ALERT_ROAD; the owner's 'All ok' 06:42 IST on
#  https://claude.ai/artifact/PzM685iq93kSFB5g6ks6Zg -- PLANNED on board/_numbers planned_S654_S1185) -- a pharmacy alert (a pack changed,
#  a wrong strength) for Darpan, Amir or reception stands FIRST on that person's list until their step is done. Each is decided by its duty
#  in aaj_duties.json (kind 'fetch', from the alert road's own door /finance/sanjeevni/alerts/api/line, field mine_open).
def _s1185_place():
    for key, line in (("darpan", {"id": "darpan.pharm_alerts", "hi": "Dawa alert dekhiye",
                                  "en": "Darpan: a pharmacy alert of his (a box to check, a pack or strength) -- until he taps it.",
                                  "when": "first", "on": True, "opens": "Dawa alert"}),
                      ("amir", {"id": "amir.pharm_alerts", "hi": "Dawa alert: Marg mein theek kijiye",
                                "en": "Amir: a Marg correction an alert asks of him -- closes only when Marg shows it right.",
                                "when": "first", "on": True, "opens": "Dawa alert"}),
                      ("reception", {"id": "reception.pharm_alerts", "hi": "Dawa alert dekhiye",
                                     "en": "Reception: a pharmacy alert from a bill scan -- until she taps it.",
                                     "when": "first", "on": True, "opens": "Dawa alert"})):
        p = next((x for x in PEOPLE if x.get("key") == key), None)
        if p is None:
            continue
        ids = [ln.get("id") for ln in p["lines"]]
        if line["id"] in ids:
            continue
        p["lines"].insert(0, line)


_s1185_place()
# ---- S1185 end ---------------------------------------------------------------------------------------------------------------------------


# ---- S1242 (12-Dec-2026, the Scan App's session 679, kit S1242_GAADIYAN_LINES; D1370 -- PLANNED on board/_numbers planned_S678_gaadiyan) --
#  Darpan's one 'गाड़ियाँ' line, right after his Gaadi ki jaanch line. Decided by its duty in aaj_duties.json (kind 'fetch', the card's own door
#  /finance/monthjobs/gaadiyan/api/line, field n): hidden while the card is switched OFF; once ON, Gaadi ki jaanch and Kaagaz ki yaad go quiet.
def _s1242_place():
    p = next((x for x in PEOPLE if x.get("key") == "darpan"), None)
    if p is None:
        return
    ids = [ln.get("id") for ln in p["lines"]]
    if "darpan.gaadiyan" in ids:
        return
    p["lines"].insert(ids.index("darpan.vehicle_check") + 1 if "darpan.vehicle_check" in ids else len(ids),
                      {"id": "darpan.gaadiyan", "hi": "गाड़ियाँ",
                       "en": "One card for the vehicles: the month's check, PUCs ending, services due, repairs -- shown once the owner switches it on.",
                       "when": "comeup", "on": True, "opens": "Gaadi ki jaanch"})


_s1242_place()
# ---- S1242 end ---------------------------------------------------------------------------------------------------------------------------

# ---- S1245 (the Scan App S683, 12-Dec-2026, under PLANNED planned_S683_staffjobs; mock-up XA5FWDLgtbYxWQ7YHMdMJK board Jobs: 'याद: जिस दिन
#  काम है, उस सुबह आपकी लिस्ट में सबसे ऊपर आएगा'): Sukhveer's 'महीने के काम' line -- aaj_duties.json's sukhveer.staff_jobs (kind fetch, the
#  Scan App's /scanapp/staff-jobs/api/line: n and text) -- FIRST on his list, in 'Sabse pehle'. Shown only when a job is due or late.
def _s1245_place():
    p = next((x for x in PEOPLE if x.get("key") == "sukhveer"), None)
    if p is None:
        return
    ids = [ln.get("id") for ln in p["lines"]]
    if "sukhveer.staff_jobs" in ids:
        return
    p["lines"].insert(0, {"id": "sukhveer.staff_jobs", "hi": "महीने के काम",
                          "en": "His jobs: the Monday diesel %, the monthly stationery count, battery care -- shown on the day one is due, "
                                "until it is done (once you switch it on for him on Staff jobs).",
                          "when": "first", "on": True, "opens": "महीने के काम"})


_s1245_place()
# ---- S1245 end ---------------------------------------------------------------------------------------------------------------------------
