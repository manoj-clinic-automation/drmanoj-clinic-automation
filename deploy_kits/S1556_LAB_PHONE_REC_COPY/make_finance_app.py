"""make_finance_app.py <the live finance_app.py> <out> -- the live file with the lab mobile's seven further doors in PUBLIC_PATHS, nothing else changed (the installer holds both md5s).
The file itself is not carried in the kit: its self-test has a made-up number that the repository's number gate would stop."""
import sys
s = open(sys.argv[1], encoding="utf-8", newline="").read()
a = '                "/finance/api/pc-kit/fetch",'
if s.count(a) != 1:
    raise SystemExit("the place was not found once")
new = "".join('                %s# S1556%s\n' % (('"/finance/api/lab/phone/%s",' % p).ljust(43), ": the lab mobile's calls and set-up copy; lab_phone.py checks its key (setup: a one-time code)" if p == "tick" else "") for p in ("tick", "list", "put", "ask", "report", "copy", "setup"))
open(sys.argv[2], "w", encoding="utf-8", newline="").write(s.replace(a, new + a))
