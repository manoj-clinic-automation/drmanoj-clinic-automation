

# =====================================================================================================================
# S1071_PHYSIO_IN_RECORD (02-Dec-2026, the parent's session 598; S593_PHYSIO_PLAN_FINAL K3, D1220). The physio days reach this
# page through the one reader (patient_events.events, S1071's block there); the banner gains one chip -- "N physio sessions"
# (home visits counted in, named apart) -- beside the X-ray / report / bill / procedure chips. Read-only; nothing written.
_s1071_patient_html = _patient_html


def _patient_html(con, cid):                      # noqa: F811 -- S1071: the same page + the physio chip
    out = _s1071_patient_html(con, cid)
    try:
        if not isinstance(out, str) or 'class="chips"' not in out:
            return out
        import patient_events as _pe                                    # noqa: PLC0415 -- the one reader
        sess = _pe.s1071_sessions(con, cid)
        if not sess:
            return out
        n = len(sess)
        home = sum(1 for s in sess if s.get("kind") == "home")
        chip = '<span class="chip">%d physio session%s%s</span>' % (n, "" if n == 1 else "s",
                                                                    (" (%d at home)" % home) if home else "")
        i = out.index('<div class="chips">')
        j = out.index("</div>", i)
        return out[:j] + chip + out[j:]
    except Exception:                                                   # noqa: BLE001 -- the page as before
        return out
