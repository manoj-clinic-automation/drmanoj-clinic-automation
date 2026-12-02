"""make_s1066.py -- S1066_PHYSIO_DAY_SHEET (S598, 02-Dec-2026): physio_book.py = its exact FROM bytes + one exact edit + its block;
aaj_duties.json = its exact FROM bytes with the one duty bhati.physio_register rewritten (wording, door, one read-only SELECT).
usage: python make_s1066.py <from_dir (flat)> <blocks_dir> <out_dir>"""
import hashlib, json, os, sys
FROM = {"physio_book.py": "9c3442d6e328fe0d8bd751762c1ee4d6", "aaj_duties.json": "bae92eed89068632227bffc35ac5fe9a"}
EDITS = {"physio_book.py": [("href='/finance/physio/book?tab=home'>‹ Ghar ke patient</a>", "href='/finance/physio/book?tab=home'>‹ Home visit</a>")]}
PAIR = ("s.day BETWEEN (CASE WHEN strftime('%w', r.business_date) = '1' AND date(r.business_date,'-1 day') < COALESCE((SELECT value FROM setting "
        "WHERE key = 'physio_book.sunday_alone_from' AND value <> ''), '9999-12-31') AND NOT EXISTS (SELECT 1 FROM clinic_physio_day q WHERE "
        "q.business_date = date(r.business_date,'-1 day')) THEN date(r.business_date,'-1 day') ELSE r.business_date END) AND r.business_date")
SUM = ("(SELECT COALESCE(SUM(s.amount_p),0) FROM physio_session s JOIN physio_course c ON c.id = s.course_id WHERE c.kind = 'clinic' "
       "AND s.voided_at = '' AND s.mode = '{MODE}' AND " + PAIR + ")")
SQL = ("SELECT COUNT(*) AS n, MIN(r.business_date) AS since FROM clinic_physio_day r WHERE r.business_date >= COALESCE((SELECT value FROM "
       "setting WHERE key = 'physio_book.from' AND value <> ''), '2026-10-01') AND r.business_date < date('now','localtime') AND "
       "(COALESCE(r.cash_p,0) <> " + SUM.replace("{MODE}", "cash") + " OR COALESCE(r.upi_p,0) <> " + SUM.replace("{MODE}", "upi") + ")")
DUTY = [("hi", "Physio: {since} se din ki sheet reception se nahi mil rahi -- us din ki slips likhiye"),
        ("how_hi", "Button us din ki sheet kholta hai. Har slip ka number, patient (Clinic ID ya naam + mobile) aur Cash / UPI likhiye, "
                   "phir ek baar Save. 'Baaki din' mein saare purane din hain. Din reception se milte hi yeh line apne aap hat jaati hai."),
        ("en", "Bhati: physiotherapy days from {since} not entered in his register, or not agreeing with reception"),
        ("door", "/finance/physio/book?day={since}"), ("sql", SQL)]


def duty_text(s):
    i = s.index('"id": "bhati.physio_register"')
    j = s.index('"ok_hi"', i)
    old = s[i:j]
    new = old
    for k, v in DUTY:
        a = new.index('"%s": ' % k)
        b = new.index(",\n", a)
        new = new[:a] + '"%s": %s' % (k, json.dumps(v, ensure_ascii=False)) + new[b:]
    if s.count('"id": "bhati.physio_register"') != 1:
        sys.exit("REFUSED aaj_duties.json: the duty is not there exactly once")
    return s[:i] + new + s[j:]


def main(fd, bd, od):
    os.makedirs(od, exist_ok=True)
    for n, h in FROM.items():
        with open(os.path.join(fd, n), "rb") as fh:
            b = fh.read()
        if hashlib.md5(b).hexdigest() != h:
            sys.exit("REFUSED %s: FROM is %s, expected %s" % (n, hashlib.md5(b).hexdigest()[:8], h[:8]))
        s = b.decode("utf-8")
        if "S1066" in s:
            sys.exit("REFUSED %s: S1066 already there" % n)
        if n.endswith(".py"):
            if not s.endswith("\n") or '\nif __name__ == "__main__":' in s:
                sys.exit("REFUSED %s: no final newline, or a __main__ block" % n)
            for a, z in EDITS[n]:
                if s.count(a) != 1:
                    sys.exit("REFUSED %s: an edit's anchor is not there exactly once" % n)
                s = s.replace(a, z)
            with open(os.path.join(bd, n.replace(".py", ".block.py")), "rb") as fh:
                s = s + fh.read().decode("utf-8")
        else:
            s = duty_text(s)
            d = json.loads(s)
            e = [x for x in d.get("extra", []) if x.get("id") == "bhati.physio_register"]
            if len(e) != 1 or e[0]["sql"] != SQL or e[0]["door"] != "/finance/physio/book?day={since}":
                sys.exit("REFUSED aaj_duties.json: the rewritten duty does not read back")
        t = s.encode("utf-8")
        with open(os.path.join(od, n), "wb") as fh:
            fh.write(t)
        print("%s  %s" % (hashlib.md5(t).hexdigest(), n))


if __name__ == "__main__":
    main(*sys.argv[1:4])
