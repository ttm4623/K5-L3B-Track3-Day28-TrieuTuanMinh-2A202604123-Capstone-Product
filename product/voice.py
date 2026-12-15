"""Giọng nói → lõi: chuẩn hoá mã đơn từ transcript (Ngày 26)."""
from __future__ import annotations

import re

WORD2DIGIT = {"không": "0", "linh": "0", "một": "1", "mốt": "1", "hai": "2", "ba": "3", "bốn": "4",
              "tư": "4", "năm": "5", "lăm": "5", "sáu": "6", "bảy": "7", "bẩy": "7", "tám": "8", "chín": "9"}
FILLERS = {"à", "ừ", "ờ", "thì", "là", "số"}   # từ đệm hay gặp: "à", "thì"...
_WRITTEN = re.compile(r"\b(dh)[\s\-]?(\d{3})\b", re.I)


def parse(transcript: str) -> dict:
    """Trả slot theo hợp đồng giong_noi (docs/CONTRACTS.md)."""
    out = {"order_id": None, "confidence": 0.0, "evidence": "", "ask_back": True}
    # Khách có thể tự sửa mã trong cùng cuộc gọi: gom mọi ứng viên kèm vị trí, lấy mã nói SAU CÙNG.
    cands: list[tuple[int, str, float, str]] = []
    for m in _WRITTEN.finditer(transcript):
        cands.append((m.start(), f"DH-{m.group(2)}", 0.95, m.group(0)))
    low = transcript.lower()
    pos = low.find("đê hát")
    while pos >= 0:
        tokens = re.findall(r"[^\s,.!?]+", low[pos + len("đê hát"):])
        digits: list[str] = []
        used: list[str] = []
        for tok in tokens:
            if tok in FILLERS:                 # bỏ từ đệm
                used.append(tok)
                continue
            if tok in WORD2DIGIT:
                digits.append(WORD2DIGIT[tok])
                used.append(tok)
            else:
                break
            if len(digits) == 3:
                break
        if len(digits) == 3:
            span = transcript[pos:pos + len("đê hát ") + len(" ".join(used))]
            cands.append((pos, "DH-" + "".join(digits), 0.8, span))
        pos = low.find("đê hát", pos + 1)
    if cands:
        _, oid, conf, ev = max(cands, key=lambda c: c[0])
        out.update(order_id=oid, confidence=conf, evidence=ev, ask_back=False)
    return out
