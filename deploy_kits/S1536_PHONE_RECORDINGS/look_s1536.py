"""look_s1536.py <new files> <portal dir> -- READ ONLY: the live server has what phone_rec.py's work needs (the two calls' modules, their keys, the libraries). Prints no key; its store is a scratch file."""
import os, sys, tempfile
sys.path[:0] = [sys.argv[1], sys.argv[2]]
t = tempfile.mkdtemp()
os.environ.update(PHONE_REC_DB=t + "/r.db", PHONE_REC_DIR=t + "/a")
try:
    import phone_rec as Q
    Q.init(); Q._engines()
    mo, wa = Q.mo_counts(Q.now().date().isoformat()), Q.wa_sent(Q.now().date().isoformat())
except SystemExit as ex:
    print("LOOK RED: " + str(ex)[:120]); sys.exit(1)
except Exception as ex:                              # noqa: BLE001
    print("LOOK RED: %s" % type(ex).__name__); sys.exit(1)
if mo is None or wa is None:
    print("LOOK RED: today's MyOperator calls or supplier messages could not be read"); sys.exit(1)
print("   the transcript and the reading are ready; today on this phone: MyOperator %d in, %d out; supplier WhatsApps %d" % (mo["in"], mo["out"], wa))
print("LOOK OK")
