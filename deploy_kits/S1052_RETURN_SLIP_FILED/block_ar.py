

# ---- S1052 (01-Dec-2026, the Sanjeevni chat's session 589, kit S1052_RETURN_SLIP_FILED; PLANNED on board/_numbers v2958) -----------------
#  The pharmacy's own GOODS RETURN SLIP (R-nnnn, printed by Sanjeevni's returns desk, signed by the dealer's man) scanned on the pharmacy
#  lane is read by read_pharmacy() as a stock voucher of type RETURN (claude_reader's S1017 block) -- but S973's heal marks a reading only
#  when it carries a MARG voucher number (L / AD), so the first real slip (R-0001, 01-Dec) stayed kind 'Pharmacy' and every Sanjeevni
#  reader took it for a dealer's bill: "needs one look -- the supplier is not read", a supplier question to reception.
#  This block: _s973_heal (the name every S973 road calls -- after each reading, after each POST, at start) ALSO files as 'Stock voucher'
#  a pharmacy-lane paper still 'Pharmacy' whose reading is doc_kind 'stock_voucher', voucher_type 'RETURN', with an R-number, and no
#  seller on the row. The same compare-and-set, audit and rules as S973 (_s973_mark): a person's re-lane stands; the switch
#  read.stock_voucher = off stops it. Then once at start: the slips already scanned. Sanjeevni's returns desk reads 'Stock voucher' and
#  'Pharmacy' alike (purchase_return.slip_scans), so a pick-up is unchanged.
KIT_S1052 = "S1052_RETURN_SLIP_FILED"
_s973_heal_before_s1052 = _s973_heal
_S1052_SQL = ("SELECT b.id, c.data FROM bills b JOIN claude_reading c ON c.bill_id=b.id WHERE c.ok=1 AND b.lane='pharmacy' AND b.kind='Pharmacy' "
              "AND COALESCE(b.doc_kind,'') IN ('','stock_voucher') AND COALESCE(b.status,'')<>'rejected' AND COALESCE(b.vendor,'')='' "
              "AND c.data LIKE '%RETURN%'")


def _s1052_rno(s):
    """A printed return-slip number -> 'R-0012'; '' when it is not one."""
    import re as _s1052_re
    m = _s1052_re.fullmatch(r"R-?0*(\d{1,6})", _s1052_re.sub(r"[\s/.]", "", str(s or "").upper()))
    return ("R-%04d" % int(m.group(1))) if (m and int(m.group(1)) > 0) else ""


def _s1052_slips(only=None):
    """[bill id] -- the return slips on the pharmacy lane still 'Pharmacy'. None when the database cannot be read."""
    try:
        _d = sqlite3.connect(DB_PATH, timeout=30)
        try:
            q, arg = (" AND b.id=?", (only,)) if only is not None else ("", ())
            out = []
            for _i, _dat in _d.execute(_S1052_SQL + q, arg):
                try:
                    _x = json.loads(_dat or "{}")
                except ValueError:
                    continue
                if (isinstance(_x, dict) and str(_x.get("doc_kind") or "") == "stock_voucher"
                        and str(_x.get("voucher_type") or "").upper() == "RETURN" and _s1052_rno(_x.get("bill_no"))):
                    out.append(_i)
            return out
        finally:
            _d.close()
    except sqlite3.OperationalError as _e:
        return [] if "no such table" in str(_e) else None
    except sqlite3.Error:
        return None


def _s973_heal(only=None, who="server (S973 heal)", tries=1):          # noqa: F811 -- S1052: a return slip is filed as S973 files a voucher
    n = _s973_heal_before_s1052(only=only, who=who, tries=tries)
    if not _s973_on():
        return n
    try:
        ids = _s1052_slips(only)
        if ids:
            w = (who[:-1] + "; S1052 slip)") if (who.startswith("server (S973") and who.endswith(")")) else "server (S973 heal; S1052 slip)"
            m = _s973_mark(ids, w, "S1052: the pharmacy's own goods return slip (R-number) on the pharmacy lane", tries)   # 'server (S973...'
            #   kept as the prefix: _s973_person_said finds these marks, so a person's re-lane after one stands
            if m:
                n = (n or 0) + m
    except Exception:                                                # noqa: BLE001
        pass
    return n


try:
    _s973_heal(who="server (S973 start)")                           # at start: the return slips already scanned (R-0001 of 01-Dec)
except Exception as _ex_s1052:                                       # noqa: BLE001
    print("S1052 start heal failed: %s" % _ex_s1052, file=_sys.stderr)
# ---- S1052 end --------------------------------------------------------------------------------------------------------------------------
