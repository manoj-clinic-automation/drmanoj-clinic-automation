"""home_foot.py -- S1401_HOME_FRAME (the parent, S722, 16-Dec-2026). The finance app's way to the common home frame, /root/portal/home_frame.py (the
portal owns who has which home; S1397's foot, which was written here, is there now).
  frame()                        the frame, loaded once by its path; None when it is missing or faulty (said once on stderr): no bars, the old tile home.
  foot(lang, preview, old, help) its foot; without the frame, the link to the old tiles alone.
Standard library only; no data."""
import importlib.util
import os
import sys

KIT = "S1401_HOME_FRAME"
PATH = os.environ.get("HOME_FRAME", "/root/portal/home_frame.py")
_got = []


def frame():
    if not _got:
        try:
            spec = importlib.util.spec_from_file_location("home_frame", PATH)
            m = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(m)
            _got.append(m)
        except Exception as ex:                                     # noqa: BLE001 -- the pages as they are, without bars
            print("S1401 home_frame NOT loaded: %r" % (ex,), file=sys.stderr)
            _got.append(None)
    return _got[0]


def foot(lang, preview, old, help_at=""):
    try:
        return frame().foot(lang, preview, old, help_at)
    except Exception:                                               # noqa: BLE001
        return '<div class=foot><a href="' + old + '">' + ("Saare tiles" if lang == "hi" else "All my tiles") + '</a></div>'
