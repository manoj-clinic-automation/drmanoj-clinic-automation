# timeout=120
# S1678 UNDO (the parent, S792) -- the lab PC's full copy back to every 15 minutes: config.json.bak_S1678 put back.
import os, shutil, sys
D = os.environ.get("S1678_D", r"C:\ClinicLabAgent")
C, b = os.path.join(D, "config.json"), os.path.join(D, "config.json.bak_S1678")
if not os.path.exists(b):
    print("STOP: config.json.bak_S1678 is not there -- nothing changed"); sys.exit(1)
shutil.copy2(b, C + ".s1678u.tmp"); os.replace(C + ".s1678u.tmp", C)
print("config.json put back from config.json.bak_S1678")
