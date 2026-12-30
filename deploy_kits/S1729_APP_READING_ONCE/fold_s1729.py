#!/usr/bin/env python3
"""fold_s1729.py -- S1729 (c2f): asset_register.py written once where it is a plain layer (exact counted edits on the bundle bytes).
python3 fold_s1729.py <asset_register.py> <out file> [--no-fix] [--mutant-procroom]
Each earlier body takes the name its next layer already calls; that saving line goes. Left as they are: _bg_extract's S618 layer (procroom's
mount wraps ar._bg_extract at import), the guarded layers inside try blocks (S1562, S1564, S1571), ASSET_BILL_SCHEMA and _SSO_SECRET.
The dead first body of _dup_by_triple (replaced by S1091's, never called) goes. F-2011 beside: a placeholder name is never an item."""
import re, sys
s = open(sys.argv[1], encoding="utf-8").read()
def ed(a, b, n=1):
    global s
    c = s.count(a)
    if c != n:
        sys.exit("ANCHOR %r: found %d, expected %d" % (a[:110], c, n))
    s = s.replace(a, b)
def first(defline, newname, alias_line):
    """the first body: its def line takes newname; the line that saved it under newname goes"""
    name = re.match(r"def (\w+)\(", defline).group(1)
    ed("\n" + defline, "\n" + defline.replace("def %s(" % name, "def %s(" % newname, 1).rstrip("\n") + "   # S1729: the first body, under the name the next layer calls\n" if "#" not in defline else
       "\n" + defline.replace("def %s(" % name, "def %s(" % newname, 1))
    ed("\n%s\n" % alias_line, "\n")
def layer(name, args, tag, newname, alias_line):
    m = re.findall(r"\ndef %s\(%s\):( +)# noqa: F811 -- %s:" % (re.escape(name), re.escape(args), re.escape(tag)), s)
    if len(m) != 1:
        sys.exit("layer %s %s: %d" % (name, tag, len(m)))
    ed("\ndef %s(%s):%s# noqa: F811 -- %s:" % (name, args, m[0], tag), "\ndef %s(%s):   # S1729 (was %s, %s):" % (newname, args, name, tag))
    ed("\n%s\n" % alias_line, "\n")
MUT = "--mutant-procroom" in sys.argv
# ---- _s550_claude: S550 -> S750 -> S754 -> S841 -> S973 -> S1106 -> S1109 (bound once, at S1109)
first("def _s550_claude(bid, path):\n", "_s550_claude_before_s750", "_s550_claude_before_s750 = _s550_claude")
layer("_s550_claude", "bid, path", "S750", "_s550_claude_before_s754", "_s550_claude_before_s754 = _s550_claude")
layer("_s550_claude", "bid, path", "S754", "_s550_claude_before_s841", "_s550_claude_before_s841 = _s550_claude")
layer("_s550_claude", "bid, path", "S841", "_s550_claude_before_s973", "_s550_claude_before_s973 = _s550_claude")
layer("_s550_claude", "bid, path", "S973", "_s550_claude_before_s1106", "_s550_claude_before_s1106 = _s550_claude")
layer("_s550_claude", "bid, path", "S1106", "_s550_claude_before_s1109", "_s550_claude_before_s1109 = _s550_claude")
# ---- _bg_extract: first -> S618 (KEPT as _bg_extract: procroom.init wraps ar._bg_extract at import) -> procroom S1406 -> S754 -> ... -> S1109
first("def _bg_extract(bid, path, _reading=None):\n", "_bg_extract_before_s618", "_bg_extract_before_s618 = _bg_extract")
if MUT:   # the naive fold (a mutant that must go red): S618 renamed too, so procroom finds no _bg_extract at its mount
    ed("\ndef _bg_extract(bid, path, _reading=None):                                   # noqa: F811 -- S618:",
       "\ndef _bg_extract_s618_mut(bid, path, _reading=None):                              # noqa: F811 -- S618:")
    ed("\n_bg_extract_before_s754 = _bg_extract\n", "\n_bg_extract_before_s754 = globals().get('_bg_extract', _bg_extract_s618_mut)\n")
layer("_bg_extract", "bid, path, _reading=None", "S754", "_bg_extract_before_s841", "_bg_extract_before_s841 = _bg_extract")
layer("_bg_extract", "bid, path, _reading=None", "S841", "_bg_extract_before_s973", "_bg_extract_before_s973 = _bg_extract")
layer("_bg_extract", "bid, path, _reading=None", "S973", "_bg_extract_before_s1106", "_bg_extract_before_s1106 = _bg_extract")
layer("_bg_extract", "bid, path, _reading=None", "S1106", "_bg_extract_before_s1109", "_bg_extract_before_s1109 = _bg_extract")
# ---- _dup_by_triple: the dead first body goes; S1091's under the name S1101 calls
m = re.search(r"\ndef _dup_by_triple\(db, bid, approved_only=False\):\n.*?\n    return exact, near\n\n\n(?=def _mark_dup\()", s, re.S)
if not m or s.count("\ndef _dup_by_triple(db, bid, approved_only=False):\n") != 1:
    sys.exit("ANCHOR the first _dup_by_triple")
s = s[:m.start()] + "\n# S1729: the first _dup_by_triple (never called -- S1091's below replaced it before any caller ran) removed\n\n\n" + s[m.end():]
layer("_dup_by_triple", "db, bid, approved_only=False", "S1091", "_s1101_triple_before", "_s1101_triple_before = _dup_by_triple")
# ---- _dup_after_ocr: first -> S1091 -> S1101
first("def _dup_after_ocr(db, bid):\n", "_s1091_dup_after_ocr_before", "_s1091_dup_after_ocr_before = _dup_after_ocr")
layer("_dup_after_ocr", "db, bid", "S1091", "_s1101_dup_after_ocr_before", "_s1101_dup_after_ocr_before = _dup_after_ocr")
# ---- _mark_maybe, _pass_s441: first -> S1101
first("def _mark_maybe(db, bid, cand, how):\n", "_s1101_mark_maybe_before", "_s1101_mark_maybe_before = _mark_maybe")
first("def _pass_s441(db, only=None):\n", "_s1101_pass_before", "_s1101_pass_before = _pass_s441")
# ---- _create_intake_bill: first -> S973
first("def _create_intake_bill(fobj, note, lane=None, prefill=None, challan=False, kind_over=None, summary=False):      # S568",
      "_create_intake_bill_before_s973", "_create_intake_bill_before_s973 = _create_intake_bill")
# ---- _s601_asked: first -> S731 (the guarded S1571 layer left as it is)
first("def _s601_asked(bid):\n", "_s601_asked_before_s731", "_s601_asked_before_s731 = _s601_asked")
# ---- _s973_heal: first -> S1052; the start call at S973's end is the first body's, by its new name
first('def _s973_heal(only=None, who="server (S973 heal)", tries=1):\n', "_s973_heal_before_s1052", "_s973_heal_before_s1052 = _s973_heal")
ed("\n_s973_heal()                                                         # at start:",
   "\n_s973_heal_before_s1052()                                            # S1729: the first body, by its name -- at start:")
# ---- F-2011: a placeholder name ('unreadable', 'illegible', '???') is never an item -- the one intended change
if "--no-fix" not in sys.argv:
    ed('''def s1109_junk_name(name):\n''', '''S1729_PLACEHOLDER = _re1109.compile(r"(?:(?:item|line|text|name|product|description)?(?:unreadable|illegible|notreadable|notlegible|"
                                      r"unclear|unknown|cannotread|cantread|notclear)(?:item|line|text|name|product|description)?|na|nil|none|null|blank)")


def s1729_placeholder_name(name):
    """F-2011 (S1729): a name the reader gives a line it cannot read -- 'unreadable', '[illegible]', 'Unknown item', 'N/A', '???'."""
    s = str(name or "").strip()
    if not s:
        return False
    if not any(c.isalnum() for c in s):
        return True
    return bool(S1729_PLACEHOLDER.fullmatch(_re1109.sub(r"[^a-z]", "", s.lower())))


def s1729_drop_name(name):
    """S1109's guard, widened by F-2011: a number-only name or a placeholder is never an item's name."""
    return s1109_number_name(name) or s1729_placeholder_name(name)


def s1109_junk_name(name):\n''')
    ed("    test = test or s1109_number_name\n", "    test = test or s1729_drop_name                                  # S1729 (F-2011): placeholders too\n")
    ed('                if s1109_number_name(r["item_name"])]\n', '                if s1729_drop_name(r["item_name"])]                      # S1729 (F-2011): placeholders too\n')
# ---- the marker
ed("\nKIT_S1052 = ", '\nFOLDED = "S1729"     # S1729 (c2f): the plain layers bound once; behaviour unchanged but F-2011\nKIT_S1052 = ')
open(sys.argv[2], "w", encoding="utf-8").write(s)
print("wrote", len(s.splitlines()), "lines")
