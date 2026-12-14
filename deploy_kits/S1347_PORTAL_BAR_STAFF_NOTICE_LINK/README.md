# S1347_PORTAL_BAR_STAFF_NOTICE_LINK — the Portal home bar for the staff homes; the reader's notice opens its page (Scan App S700, 15-Dec-2026)

The parent's S706 asks (his word 14-Dec 21:53 and 15-Dec 05:13), relayed by him 05:15:

1. **The bar for the new staff homes.** `/root/assetapp/portal_bar.py` 5a79b4d3 → 7d622677 (3 counted edits): the logins come from the
   scan app's setting `portal_bar.who` (names, comma or space between; an empty setting = nobody; absent = the default of the same nine).
   The data step sets it to: bhawna, shivani, alisha, shavez, sukhveer, ranjit, sandeep, surendra, vikky. Staff arrive from the portal
   without a local row (role reception, by their portal name) — read the same way. Dr Manoj's pages: no bar.
2. **A notice opens its page** (his rule for every project). `/root/assetapp/reader_watch.py` 5ba95fce → f4cca46c (3 counted edits): the
   push carries `data.url` (and `url`) = `/scanapp/admin#claude-reads`, the section the notice is about; the ntfy copy carries a `Click`
   link to `https://followup.dr-manoj.in/scanapp/admin#claude-reads`. The cron (every 5 minutes) takes the new file at its next run.

assetapp restarted. The setting stays on undo (the old file does not read it).

Proof: walk on the real app 10/10 (twice in the installer); control on today's files 6 red as they must; mutants m1–m6 each red; the
earlier walks (S1324, S833, S1325, S1216) the same today and with the new files; live shape on a copy of the live database; rehearsal on
a made-up root 11/11 (dry · red at 4 · red at 5 · install with the setting · again · undo · reinstall · undo refused · wrong FROM · the old
traceback · a new traceback).

One line (VPS):

```
cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1347kit && \cp -rp /root/deploy/repo/deploy_kits/S1347_PORTAL_BAR_STAFF_NOTICE_LINK /tmp/s1347kit && bash /tmp/s1347kit/install_S1347_PORTAL_BAR_STAFF_NOTICE_LINK.sh
```

Undo: `bash /tmp/s1347kit/undo_s1347.sh`.
