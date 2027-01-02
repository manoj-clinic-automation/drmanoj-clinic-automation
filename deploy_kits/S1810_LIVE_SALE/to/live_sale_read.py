#!/usr/bin/env python3
"""live_sale_read.py <band.png> -- S1810: the bill number and the name on the top band of Marg's bill screen.  Run by live_sale.py with the OCR python
(/root/xray_ocr/venv, RapidOCR).  Prints one JSON line {bill_no, who, seen}.  Nothing is kept."""
import json
import re
import sys

NO = re.compile(r"(?<![A-Z0-9])(CN|A)\s?([0O][0-9OQ]{4,5})(?![0-9])")


def words(path):
    import numpy as np                                            # noqa: PLC0415
    from PIL import Image                                         # noqa: PLC0415
    from rapidocr_onnxruntime import RapidOCR                     # noqa: PLC0415
    r, _ = RapidOCR()(np.array(Image.open(path).convert("RGB")))
    return [(int(b[0][0]), int(b[0][1]), str(s)) for b, s, _c in (r or [])]


def fit(kind, digits):
    d = digits.replace("O", "0").replace("Q", "0")
    return kind + d if len(d) == (6 if kind == "A" else 5) else ""


def pick(W):
    """(bill number, name) from the words [(x, y, text)].  The number: the one beside 'Bill', or the only one in the band.  The name: on the Patient line."""
    got = []
    for _x, _y, s in W:
        for m in NO.finditer(s.upper()):
            n = fit(m.group(1), m.group(2))
            if n:
                got.append((bool(re.match(r"\W*[B8][1IL|]{3}", s.upper())), n))
    near = [n for b, n in got if b]
    al = sorted({n for _b, n in got})
    no = near[0] if len(set(near)) == 1 else al[0] if len(al) == 1 else ""
    who = ""
    p = [(x, y) for x, y, s in W if re.match(r"\W*patient", s, re.I)]
    if p:
        px, py = p[0]
        line = [(x, re.sub(r"(?i)^.*name\s*:\W*", "", s) if re.search(r"(?i)name\s*:", s) else s) for x, y, s in W if abs(y - py) <= 9 and px + 200 < x < px + 690]
        who = " ".join(re.sub(r"\d{7,}", "", s).strip() for _x, s in sorted(line))
        who = re.sub(r"\s+", " ", re.sub(r"([A-Za-z])(\d{3,})", r"\1 \2", who)).strip(" .:;,|-")
        who = who if re.search(r"[A-Za-z]{2}", who) else ""
    return no, who[:60]


if __name__ == "__main__":
    w = words(sys.argv[1])
    a, b = pick(w)
    print(json.dumps(dict(bill_no=a, who=b, seen=len(w))))
