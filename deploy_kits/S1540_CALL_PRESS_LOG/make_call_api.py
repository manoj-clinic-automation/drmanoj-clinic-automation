#!/usr/bin/env python3
"""make_call_api.py OLD NEW -- S1540: call_api.py's two added blocks, laid on the server's own copy (it holds a number, so it is not in the repository). The installer pins both ends."""
import sys
A = 'def _log(*parts):'
B = '            or "OBD request not accepted."\n'
P1 = '''_PRESS = [None]


def _press(ref, ten, agent, ok, why=""):
    """S1540: every call asked of MyOperator, with its number, in the call list's own store (portal/call_press.py). Never stops a call."""
    try:
        if _PRESS[0] is None:
            import importlib.util
            sp = importlib.util.spec_from_file_location("call_press", os.environ.get("CALL_PRESS", "/root/portal/call_press.py"))
            _PRESS[0] = importlib.util.module_from_spec(sp)
            sp.loader.exec_module(_PRESS[0])
        _PRESS[0].put(ref, ten, agent=agent, ok=ok, why=why)
    except Exception as ex:                       # noqa: BLE001
        print("[call_api] press not written:", type(ex).__name__, file=sys.stderr, flush=True)


'''
P2 = '''    _press(reference_id, ten, agent_name, accepted, "" if accepted else str(out.get("reason") or ""))
'''
s = open(sys.argv[1], encoding="utf-8", newline="").read()
if s.count(A) != 1 or s.count(B) != 1:
    sys.exit("the places are not there")
open(sys.argv[2], "w", encoding="utf-8", newline="").write(s.replace(A, P1 + A).replace(B, B + P2))
