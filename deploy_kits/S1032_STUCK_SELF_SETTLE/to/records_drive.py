#!/root/wa/venv/bin/python3
# -*- coding: utf-8 -*-
"""records_drive.py -- S335 (session 273, 20-Sep-2026). The patient-record page's one door to Google Drive.

WHY A SEPARATE FILE. The finance web app runs under the system python, which has no Google libraries;
the box's venv (/root/wa/venv) has them and already reads Drive for the Marg collector. records.py runs
this helper with the venv python for each Drive read. Read-only scope; nothing is written to Drive.
  media <file id>     the file's bytes on stdout
  list  <folder id>   JSON list of the plain files in that folder on stdout
  folders <folder id> JSON list of the sub-folders (id, name) of that folder on stdout   (S1032)
  meta  <file id>     JSON of one file: id, name, parents, trashed, mimeType, md5Checksum (404 when not there)   (S1032)
Exit 0 on success; 2 with one line on stderr otherwise. RECORDS_HELPER_STUB=<dir> serves the walk.
No patient data, no secret in this file (F-185).
"""
import glob
import json
import os
import re
import sys
import time

API = "https://www.googleapis.com/drive/v3/files"
SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]
FIELDS = "nextPageToken,files(id,name,mimeType,md5Checksum,size,modifiedTime,createdTime,imageMediaMetadata/time)"


def die(msg):
    sys.stderr.write(msg[:200] + "\n")
    sys.exit(2)


def key_file():
    for d in ("/root/wa", "/root/wa/keys", "/root"):
        for path in sorted(glob.glob(os.path.join(d, "*.json"))):
            try:
                if b"service_account" in open(path, "rb").read():
                    return path
            except OSError:
                continue
    return ""


def headers():
    from google.oauth2 import service_account
    from google.auth.transport.requests import Request
    k = key_file()
    if not k:
        die("no service-account key on this box")
    c = service_account.Credentials.from_service_account_file(k, scopes=SCOPES)
    c.refresh(Request())
    return {"Authorization": "Bearer " + c.token}


def get(url, params, h, timeout=60):
    import requests
    for attempt in range(3):
        r = requests.get(url, params=params, headers=h, timeout=timeout)
        if r.status_code == 200:
            return r
        if r.status_code in (429, 500, 502, 503) and attempt < 2:
            time.sleep(3 * (attempt + 1))
            continue
        die("Drive said %s" % r.status_code)


def main(argv):
    if len(argv) != 3 or argv[1] not in ("media", "list", "folders", "meta") or not re.fullmatch(r"[A-Za-z0-9_\-]{10,200}", argv[2]):
        die("usage: records_drive.py media|list|folders|meta <id>")
    what, fid = argv[1], argv[2]
    stub = os.environ.get("RECORDS_HELPER_STUB", "")
    if stub:
        p = os.path.join(stub, fid if what == "media" else "%s_%s.json" % (what, fid))
        if not os.path.exists(p):
            die("Drive said 404")
        data = open(p, "rb").read()
        sys.stdout.buffer.write(data)
        return 0
    h = headers()
    if what == "media":
        sys.stdout.buffer.write(get(API + "/" + fid, {"alt": "media"}, h, 120).content)
        return 0
    if what == "meta":                                   # S1032: where one file is (read only)
        sys.stdout.write(json.dumps(get(API + "/" + fid, {"fields": "id,name,parents,trashed,mimeType,md5Checksum"}, h).json()))
        return 0
    if what == "folders":                                # S1032: the sub-folders of one folder (read only)
        fo, tok = [], None
        while True:
            prm = {"q": "'%s' in parents and trashed=false and mimeType='application/vnd.google-apps.folder'" % fid,
                   "pageSize": 1000, "fields": "nextPageToken,files(id,name)"}
            if tok:
                prm["pageToken"] = tok
            d = get(API, prm, h).json()
            fo.extend({"id": f.get("id"), "name": f.get("name")} for f in d.get("files", []))
            tok = d.get("nextPageToken")
            if not tok:
                break
        sys.stdout.write(json.dumps(fo))
        return 0
    out, token = [], None
    while True:
        prm = {"q": "'%s' in parents and trashed=false" % fid, "pageSize": 1000, "fields": FIELDS}
        if token:
            prm["pageToken"] = token
        d = get(API, prm, h).json()
        out.extend(f for f in d.get("files", []) if f.get("mimeType") != "application/vnd.google-apps.folder")
        token = d.get("nextPageToken")
        if not token:
            break
    sys.stdout.write(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
