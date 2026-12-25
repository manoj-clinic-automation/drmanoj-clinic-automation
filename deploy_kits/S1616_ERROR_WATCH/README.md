# S1616_ERROR_WATCH — pages that were refused or failed, found from the servers' own logs (the parent, S767, 25-Dec-2026)

His words 12:18 IST, after the staff petrol page had refused every Save for six days unseen (S1613): "review, analyze similar or other
such issues which might be there in the system and come up later on, because this is a very serious flaw built inside the system
which is hidden."

* NEW `/root/finance/error_watch.py`, read-only: reads the web servers' access logs (`/home/*/logs/*access*`, `/var/log/nginx/*access*`,
  `/root/*/access.log*`, rotated and .gz) and keeps, for the clinic's own pages, every **405** (sent to an address that refuses it — the
  petrol fault), **404 on a save**, **413** (upload too big), **400 on a save** and **5xx** (the server failed): by page (numbers and
  dates folded; nothing after '?' is read — it can hold keys), count, first and last time.
* His page **https://followup.dr-manoj.in/finance/packs/errors** (his login alone): the last 30 days in plain words.
* Nightly 06:40 (`# S1616_ERROR_WATCH`): a page failing for the first time → one notification to him (ntfy, as the tax reminders).
* The install runs it once (remembering what is there, telling nothing) and prints the **30-day look-back** — the review he asked for.
* `/root/finance/aaj_kaam.py` 7bf9b5af (S1606) → one appended mount block (as S1575, S1606).

| file | from | to |
|---|---|---|
| /root/finance/error_watch.py | — (new) | see TO_PINS.md5 |
| /root/finance/aaj_kaam.py | 7bf9b5af | see TO_PINS.md5 |
| crontab | — | `# S1616_ERROR_WATCH` 06:40 |

Proof: walk_s1616 12/12 on made-up logs (nginx and gunicorn lines, a rotated .gz, an old line, a made-up key that must never appear);
control (S1606's aaj_kaam.py, no error_watch.py) red; rehearsal of the installer on a made-up root.

Install: `publish S1616`, or after PUBLISH_ALL.bat:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1616_ERROR_WATCH/install_S1616_ERROR_WATCH.sh`
Undo: the same with ` --undo`.
