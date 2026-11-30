# mutants_s1016.py -- kit S1016: every mutant of vm_disk_check.py must turn walk_s1015.py RED.
#   python mutants_s1016.py <vm_disk_check.py> <walk_s1015.py>
import os, subprocess, sys, tempfile
src = open(sys.argv[1]).read(); walk = sys.argv[2]
M = {"m1_threshold":("        if pct < a.threshold:\n            return \"OK\", head + \" -- under %d %%, nothing","        if pct > a.threshold:\n            return \"OK\", head + \" -- under %d %%, nothing"),
 "m2_session0":("and r[2] != 0]","]"),
 "m3_no_start_back":("    for name in names:\n        ok, msg = win.start_service(name)","    for name in []:\n        ok, msg = win.start_service(name)"),
 "m4_no_app_check":("    if app:\n        return \"WAITING\"","    if False:\n        return \"WAITING\""),
 "m5_trust_any_list":("len(rows) >= MIN_PROCS","True"),
 "m6_no_recheck":("    now = win.processes()                                              # looked","    now = []                                              # looked"),
 "m7_any_error_is_lock":('return "held" if we == 32 else "other"','return "held"'),
 "m8_failed_start_forgotten":("left = [n for n in read_restart(a) + failed if n not in done]","left = []"),
 "m9_streak_breaks":('not (st == "UNKNOWN" and "no scratch disk found for" in r[1])','True'),
 "m10_memory_alone":("    if ceil and remembered:","    if False:"),
 "m11_restart_overwrite":("    keep = [] if replace else read_restart(a)","    keep = []"),
 "m12_any_hour":("    if not (NIGHT[0] <= h < NIGHT[1]):","    if False:"),
 "m13_no_reopen":("            if not reopen(a, win, log, ways, folder, me):","            if not True:"),
 "m14_known_size_always":("100.0 * size / KNOWN_CEILING >= a.threshold","True"),
 "m15_decide_on_known_size":('                if pct < a.threshold:\n                    result = ("OK", head + " -- under %d %% once read','                if False:\n                    result = ("OK", head + " -- under %d %% once read'),
 "m16_close_without_way":("    if not ways:\n        return \"WAITING\"","    if False:\n        return \"WAITING\""),
 "m17_dry_run_closes":('    if a.dry_run:\n        log("app        : dry run','    if False:\n        log("app        : dry run'),
 "m18_any_session":("mine = [p for p in procs if p[1] == me and p[2] and","mine = [p for p in procs if p[2] and"),
 "m19_any_folder":("pids = sorted(p[0] for p in mine if app_root(p[2]) == root and","pids = sorted(p[0] for p in mine if True and"),
 "m26_version_folder":("    if parts and _VER_DIR.match(parts[-1]):","    if False:"),
 "m27_saved_session":("    me = win.my_session()\n    return any(","    me = me if me is not None else win.my_session()\n    return any("),
 "m28_count_not_root":("    pool = known or","    pool = roots or"),
 "m30_kill_updater":(' and "claude" in ntpath.basename(p[2]).lower())   # never Update.exe',')   # never Update.exe'),
 "m29_error_escapes":("      except Exception as ex:                                          # noqa -- never lose","      except ZeroDivisionError as ex:                                          # noqa -- never lose"),
 "m20_windowsapps_exe":('if folder and "\\\\windowsapps\\\\" not in folder:','if folder:'),
 "m21_reopen_fail_quiet":('result = ("FAILED", r0[1] + " -- AND THE CLAUDE','result = ("OK", r0[1] + " -- AND THE CLAUDE'),
 "m22_pending_ignored":("    if not reopened_ok:\n        worst =","    if False:\n        worst ="),
 "m23_no_backoff":("                    set_backoff(a, 7)\n","                    pass\n"),
 "m24_no_awake":("    win.keep_awake(True)\n","    pass\n"),
 "m25_any_process_is_app":('p[1] == me and p[2] and "claude" in ntpath.basename(p[2]).lower()','p[1] == me and p[2] and True')}
d = tempfile.mkdtemp(prefix="mut_s1016_"); green = 0
for n, (o, nw) in M.items():
    if src.count(o) != 1:
        print("ANCHOR", n, src.count(o)); green += 1; continue
    p = os.path.join(d, n + ".py"); open(p, "w").write(src.replace(o, nw))
    r = subprocess.run([sys.executable, walk, p], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    red = r.returncode != 0; green += (not red)
    print("%-28s %s" % (n, "RED" if red else "GREEN(!)"))
print("MUTANTS: %d of %d red" % (len(M) - green, len(M)))
sys.exit(1 if green else 0)
