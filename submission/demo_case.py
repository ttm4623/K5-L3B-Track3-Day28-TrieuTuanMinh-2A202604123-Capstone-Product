"""Chạy một ca của slice nhóm qua trọn chuỗi, in từng bước (dùng cho demo nhịp 2 và 3).

    python -X utf8 submission/demo_case.py C-006          # bản cuối (product/)
    python -X utf8 submission/demo_case.py C-027 --v0     # bản v0 để đối chiếu
    python -X utf8 submission/demo_case.py C-027 --seed 22
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LAB))

from logix.gen import load_slice  # noqa: E402
from logix.harness import load_parts, run_case  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("case_id")
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--v0", action="store_true", help="chạy bản v0 (baseline.product_v0)")
    a = ap.parse_args()
    pack = load_slice(LAB / "data" / "my_slice")
    cases = {c["case_id"]: c for c in pack["cases"]}
    if a.case_id not in cases:
        print(f"Không có {a.case_id} trong slice", file=sys.stderr)
        return 2
    case = cases[a.case_id]
    parts = load_parts("baseline.product_v0" if a.v0 else "product")
    t = run_case(case, pack["world"], a.seed, parts)
    s = t["steps"]
    dec = s.get("decision") or {}
    print(f"== {a.case_id} · seed {a.seed} · {'v0' if a.v0 else 'bản cuối'} · lỗi mạng: {case.get('fault') or 'không'}")
    print("transcript :", case["voice"]["transcript"])
    print("voice      :", (s.get("voice") or {}).get("order_id"))
    print("ảnh phiếu  :", (s.get("receipt") or {}).get("raw_text"))
    print("điều khoản :", (s.get("knowledge") or {}).get("policy_id"))
    print("đã bồi thg :", (s.get("memory") or {}).get("prior_comp"))
    print("quyết định :", dec.get("outcome"), dec.get("amount"), dec.get("reason") or "")
    print("lệnh ghi   :", len(s.get("tool_requests") or []), "lần")
    print("phiếu cuối :", json.dumps(t["final_state"]["tickets"], ensure_ascii=False))
    print("checker    :", "ĐẠT" if t["checker"]["pass"] else "CHƯA ĐẠT", t["checker"]["reasons"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
