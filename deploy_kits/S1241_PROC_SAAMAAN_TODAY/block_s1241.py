# ================================================================ S1241_PROC_SAAMAAN_TODAY (the Scan App's S679, 12-Dec-2026, his report 20:45: slip 1719, a B/E fibre
# slab done today, had no 'Saamaan' on the slips desk). The cause, read live: Docterz's report of the day had come in, it had no procedure
# line for that patient's ID, so fin_day marked the slip confirmed=False -- 'nahi hua' -- and Kal ke procedures, the desk's door and Fill now
# all left it out. Docterz's word is the NEXT morning's judge, not the same day's: a slip of TODAY is never judged by it (S1236's own
# promise: 'available as soon as he makes the slip'); and a slip whose saamaan is already saved is never hidden, whatever Docterz says.
# Earlier days keep the S637 rule (Docterz confirms) for slips not saved. One wrapper on fin_day; morning_view, save_morning, the day door
# and Fill now read through it. Read only; no table, no data step.
K_S1241 = "S1241"
_s1241_fin_day_was = fin_day


def fin_day(day, usable):                                            # noqa: F811 -- S1241: today never 'nahi hua'; a saved slip never hidden
    fd = _s1241_fin_day_was(day, usable)
    try:
        if not fd.get("ok"):
            return fd
        today = _today().isoformat()
        db = None
        for s in fd.get("slips") or []:
            if s.get("confirmed") is not False:
                continue
            if str(day) >= today:
                s["confirmed"], s["s1241"] = None, "today"
                continue
            if db is None:
                db = AR.get_db()
            if saved_use(db, s["ref"])[0] is not None:
                s["confirmed"], s["s1241"] = None, "saved"
    except Exception as ex:                                          # noqa: BLE001 -- the old judgement stands
        print("procroom S1241: %s" % ex, file=sys.stderr)
    return fd


