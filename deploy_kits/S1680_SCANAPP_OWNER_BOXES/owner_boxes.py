"""owner_boxes.py -- S1680_SCANAPP_OWNER_BOXES (the Scan App, session 794, 26-Dec-2026; the parent's note parent_S788_to_scanapp_popups).

His Claude-app browser cannot answer the browser's own boxes -- confirm() (yes/no), prompt() (type a word), alert() (a notice): a scan-app
button that asks one does nothing and says nothing for him. The parent's S1661 answers them inside his pages for finance, the portal, the
register and the ledger with home_frame.dialogs(); this file gives the scan app's pages the same, for HIS login only (the scan app's owner
role -- the portal's doctor, A-D21), every other login's page exactly as it was.

    /root/portal/home_frame.py is the parent's: loaded READ-ONLY by its path (HOME_FRAME), never changed here.
    The switch is the parent's: `touch /root/finance/_off/S1661` -- his pages as before, everywhere, no restart.
    Mounted from switches.init (one guarded block). Absent, or home_frame not loadable: the app runs exactly as before.
"""
import importlib.util
import os
import sys

from flask import g, request

VERSION = "S1680"
OWNER = "manoj"            # the name home_frame.dialogs() answers for (home_frame.OWNER)
MOUNTED = False
HF = None


def _who():
    """'manoj' for the scan app's owner (the doctor), '' for every other login and for no login."""
    try:
        u = getattr(g, "user", None)
        return OWNER if (u is not None and u["role"] == "owner") else ""
    except Exception:                                                # noqa: BLE001
        return ""


def _after(resp):
    if HF is None:
        return resp
    try:
        return HF.dialogs(resp, request, _who)
    except Exception:                                                # noqa: BLE001 -- the page exactly as it was
        return resp


def init(ar):
    """Load the parent's home_frame by its path and hang one after_request on the app. Once."""
    global HF, MOUNTED
    if MOUNTED:
        return VERSION
    path = os.environ.get("HOME_FRAME", "/root/portal/home_frame.py")
    spec = importlib.util.spec_from_file_location("home_frame_s1680", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not callable(getattr(mod, "dialogs", None)):
        raise RuntimeError("home_frame.py at %s has no dialogs()" % path)
    HF = mod
    ar.app.after_request(_after)
    MOUNTED = True
    return VERSION
