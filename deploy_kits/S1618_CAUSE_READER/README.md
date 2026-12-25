# S1618_CAUSE_READER — why a page was refused or failed (the parent, S773, 25-Dec-2026; the clinic doctor plan's D2, D1659)

The S1616 watch says WHICH pages were refused or failed. This says WHY, on the same page and in the same notification:

* **The cause of a failure (5xx).** `/root/finance/error_watch.py` also reads the journals of clinic-finance, clinic-portal, assetapp and
  staff-register (the last 30 days). Each Python traceback is kept by its page, with the error's kind and the last line of the clinic's own
  code it passed through (file, line, function). No request body, nothing after '?', and of the error's words only what looks like code.
* **Designed or crash (a 400, a save's 404).** `/root/portal/home_frame.py` — already run on every answer of the finance app, the portal and the
  staff register — now writes one line per refused or failed answer to `/root/finance/logs/refused.log`. An answer that carried the app's own
  words is **designed** (the words are shown); the framework's bare error page, or no line at all, is a **crash**. Before the log began, or on
  the asset register (which keeps no refusal log), it is **not known**. The answers themselves are never changed. Switch: `/root/finance/_off/S1618`.
* His page **https://followup.dr-manoj.in/finance/packs/errors**: a *Why* column; the services' errors with no page, folded.

| file | from | to |
|---|---|---|
| /root/finance/error_watch.py | cb277f5b (S1616) | see TO_PINS.md5 |
| /root/portal/home_frame.py | 39e77e21 | see TO_PINS.md5 |
| crontab | — | unchanged (S1616's 06:40 line) |

No NK Pathology, Sanjeevni or Scan App file is touched: the one shared after-request of the three apps carries the refusal line, so the lab's
`_bad()` helpers need no change.

Proof: walk_s1618 all green (26 or 27 checks, by the pythons present) on made-up logs and a made-up journal built from REAL Python tracebacks (a chained one, one in UTC, another worker's
line in the middle, a patient's name and number in an error's words that must never appear); control (the live files) red for its named
reasons B01 and H01; walk_s1616 still 12/12 on the new file; the installer rehearsed on a made-up root (16 cases, a real traceback among them).

Install: `publish S1618`, or after PUBLISH_ALL.bat:
`cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1618_CAUSE_READER/install_S1618_CAUSE_READER.sh`
Undo: the same with ` --undo`.
