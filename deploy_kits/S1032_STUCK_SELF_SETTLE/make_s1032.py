"""make_s1032.py -- S1032_STUCK_SELF_SETTLE (S584, 01-Dec-2026): each changed file from its exact FROM bytes.
  records.py          = FROM + blocks/records.block.py
  records_drive.py    = FROM with four exact replacements (two read-only commands: folders, meta)
  freshness_legs.json = FROM with two legs added after the last one (text, so every other byte stays)
usage: python make_s1032.py <from_dir (flat)> <blocks_dir> <out_dir>"""
import hashlib, json, os, sys
FROM = {"records.py": "8acfc3fe94de96089a6e08fb533f9bf8", "records_drive.py": "83a7171fb2e2bd8022613383641e4821",
        "freshness_legs.json": "3f58fdaa55aa31fb2dfdf485d4313ba7"}
DRIVE = [
    ('  list  <folder id>   JSON list of the plain files in that folder on stdout\n',
     '  list  <folder id>   JSON list of the plain files in that folder on stdout\n'
     '  folders <folder id> JSON list of the sub-folders (id, name) of that folder on stdout   (S1032)\n'
     '  meta  <file id>     JSON of one file: id, name, parents, trashed, mimeType, md5Checksum (404 when not there)   (S1032)\n'),
    ('argv[1] not in ("media", "list") or', 'argv[1] not in ("media", "list", "folders", "meta") or'),
    ('        die("usage: records_drive.py media|list <id>")', '        die("usage: records_drive.py media|list|folders|meta <id>")'),
    ('        p = os.path.join(stub, fid if what == "media" else "list_%s.json" % fid)',
     '        p = os.path.join(stub, fid if what == "media" else "%s_%s.json" % (what, fid))'),
    ('        sys.stdout.buffer.write(get(API + "/" + fid, {"alt": "media"}, h, 120).content)\n        return 0\n',
     '        sys.stdout.buffer.write(get(API + "/" + fid, {"alt": "media"}, h, 120).content)\n        return 0\n'
     '    if what == "meta":                                   # S1032: where one file is (read only)\n'
     '        sys.stdout.write(json.dumps(get(API + "/" + fid, {"fields": "id,name,parents,trashed,mimeType,md5Checksum"}, h).json()))\n'
     '        return 0\n'
     '    if what == "folders":                                # S1032: the sub-folders of one folder (read only)\n'
     '        fo, tok = [], None\n'
     '        while True:\n'
     '            prm = {"q": "\'%s\' in parents and trashed=false and mimeType=\'application/vnd.google-apps.folder\'" % fid,\n'
     '                   "pageSize": 1000, "fields": "nextPageToken,files(id,name)"}\n'
     '            if tok:\n'
     '                prm["pageToken"] = tok\n'
     '            d = get(API, prm, h).json()\n'
     '            fo.extend({"id": f.get("id"), "name": f.get("name")} for f in d.get("files", []))\n'
     '            tok = d.get("nextPageToken")\n'
     '            if not tok:\n'
     '                break\n'
     '        sys.stdout.write(json.dumps(fo))\n'
     '        return 0\n'),
]
LEG_AFTER = ('two-day rule) · red when no good run for 30 minutes between 07:00 and 22:30 IST, or the newest run failed · silent at night: '
             'a run after 22:00 is watched from the next 07:00"\n  }\n')
LEG = ('  {\n   "name": "x-ray filing run (mailbox)",\n   "group": "Finance pipeline",\n   "kind": "file_mtime",\n'
       '   "target": "/root/finance/xray_mailbox.stamp",\n   "max_age_h": 1.5,\n'
       '   "note": "S1032 (D1196) · the Drive filing run (Apps Script fileLabReports, every 15 minutes, day and night) asks the server '
       'for its X-ray plan; each ask writes xray_mailbox.stamp · red when it has not asked for 90 minutes: no X-ray photo is being '
       'filed, and a stuck filing still in X-ray upload is the owner\'s, never Shavez\'s"\n  },\n'
       '  {\n   "name": "x-ray stuck-filing check",\n   "group": "Finance pipeline",\n   "kind": "state_json",\n'
       '   "target": "/root/finance/xray_settle.state.json",\n   "field": "last_ok_iso",\n   "fail_field": "last_fail_iso",\n'
       '   "max_age_h": 9,\n'
       '   "note": "S1032 (D1196) · xray_settle.py --run every 30 minutes 07:00-22:30 IST looks in Drive for each stuck X-ray filing '
       'before anyone is asked (Shavez only when the photo is nowhere) · red when no good run for 9 hours (the night gap is 8.5) or '
       'the newest run failed: stuck filings then stay with the owner as being checked"\n  }\n')


def main(fd, bd, od):
    os.makedirs(od, exist_ok=True)
    for n, h in FROM.items():
        b = open(os.path.join(fd, n), "rb").read()
        if hashlib.md5(b).hexdigest() != h:
            sys.exit("REFUSED %s: FROM is %s, expected %s" % (n, hashlib.md5(b).hexdigest()[:8], h[:8]))
        s = b.decode("utf-8")
        if "S1032" in s:
            sys.exit("REFUSED %s: S1032 already there" % n)
        if n == "records.py":
            if not s.endswith("\n") or '\nif __name__ == "__main__":' in s:
                sys.exit("REFUSED records.py: no final newline, or a __main__ block")
            s = s + open(os.path.join(bd, "records.block.py"), "rb").read().decode("utf-8")
        elif n == "records_drive.py":
            for a, z in DRIVE:
                if s.count(a) != 1:
                    sys.exit("REFUSED records_drive.py: an anchor is not there exactly once")
                s = s.replace(a, z)
        else:
            end = "\n  }\n ]\n}"
            if s.count(LEG_AFTER.rstrip("\n")) != 1 or s.rstrip("\n").count(end) != 1 or not s.rstrip("\n").endswith(end):
                sys.exit("REFUSED freshness_legs.json: the last leg is not where it was")
            k = s.rindex(end)
            s = s[:k] + "\n  },\n" + LEG.rstrip("\n") + s[k + len("\n  }"):]
            legs = json.loads(s)["legs"]
            if len(legs) != 52 or [l["name"] for l in legs[-2:]] != ["x-ray filing run (mailbox)", "x-ray stuck-filing check"]:
                sys.exit("REFUSED freshness_legs.json: not 52 legs after the add")
        t = s.encode("utf-8")
        open(os.path.join(od, n), "wb").write(t)
        print("%s  %s" % (hashlib.md5(t).hexdigest(), n))


if __name__ == "__main__":
    main(*sys.argv[1:4])
