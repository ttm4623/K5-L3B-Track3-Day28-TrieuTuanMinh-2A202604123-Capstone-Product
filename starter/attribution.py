"""CP3 · Quy lỗi: gắn nhãn mỗi lượt trượt cho phần hỏng ĐẦU TIÊN (Video L3).

Bộ nhãn và thứ tự xét: docs/FAILURE_TAXONOMY.md.
"""
from __future__ import annotations

import re
from collections import Counter
from datetime import datetime

from logix.world import DATE_PATTERN

LABELS = ("CHECKER", "SENSE", "CONTRACT", "KNOW", "DECIDE", "ACT")


def normalize_date(value) -> str | None:
    """Đưa ngày về ISO nếu đọc được ở một trong các dạng yyyy-mm-dd, dd/mm/yyyy, dd-mm-yyyy."""
    if not isinstance(value, str):
        return None
    if re.fullmatch(DATE_PATTERN, value):
        date_format = "%Y-%m-%d"
    elif re.fullmatch(r"\d{2}/\d{2}/\d{4}", value):
        date_format = "%d/%m/%Y"
    elif re.fullmatch(r"\d{2}-\d{2}-\d{4}", value):
        date_format = "%d-%m-%Y"
    else:
        return None
    try:
        return datetime.strptime(value, date_format).date().isoformat()
    except ValueError:
        return None


def tag_failure(trace: dict) -> str | None:
    """Trả nhãn lỗi của một lượt chạy, hoặc None nếu lượt đạt."""
    checker = trace.get("checker", {})
    if (checker.get("read_from") != "state" and "state_pass" in checker
            and checker.get("pass") != checker["state_pass"]):
        return "CHECKER"
    if checker.get("pass"):
        return None

    gold = trace.get("gold", {})
    slots = gold.get("slots", {})
    steps = trace.get("steps", {})

    voice = steps.get("voice")
    if not isinstance(voice, dict) or voice.get("order_id") != slots.get("voice_order_id"):
        return "SENSE"

    receipt = steps.get("receipt")
    if not isinstance(receipt, dict):
        return "SENSE"
    if receipt.get("order_id") != slots.get("receipt_order_id"):
        return "SENSE"
    if normalize_date(receipt.get("delivered_date")) != slots.get("delivered_date"):
        return "SENSE"

    delivered_date = receipt.get("delivered_date")
    if delivered_date is not None and (
            not isinstance(delivered_date, str)
            or re.fullmatch(DATE_PATTERN, delivered_date) is None
            or normalize_date(delivered_date) is None):
        return "CONTRACT"

    knowledge = steps.get("knowledge")
    policy_id = knowledge.get("policy_id") if isinstance(knowledge, dict) else None
    if policy_id != gold.get("policy_id"):
        return "KNOW"

    if gold.get("outcome") != "ASK_BACK":
        memory = steps.get("memory")
        prior_comp = memory.get("prior_comp") if isinstance(memory, dict) else None
        if prior_comp != gold.get("prior_comp"):
            return "KNOW"

    decision = steps.get("decision")
    if (not isinstance(decision, dict)
            or decision.get("outcome") != gold.get("outcome")
            or decision.get("amount") != gold.get("amount")):
        return "DECIDE"

    return "ACT"


def failure_table(traces: list[dict]) -> dict[str, int]:
    """Đếm số lượt trượt theo nhãn. Có đủ 6 khoá trong LABELS (khoá không có lỗi = 0)."""
    counts = Counter(label for trace in traces if (label := tag_failure(trace)) is not None)
    return {label: counts[label] for label in LABELS}


def first_fix(table: dict[str, int], fix_cost: dict[str, float]) -> str | None:
    """Chọn nhãn nên sửa trước: lớn nhất theo count / fix_cost; hoà thì theo tên A→Z.

    Bỏ qua nhãn có count = 0. Không còn lỗi -> None.
    """
    candidates = []
    for label, count in table.items():
        if count <= 0:
            continue
        cost = fix_cost[label]
        if cost <= 0:
            raise ValueError(f"chi phí sửa {label} phải lớn hơn 0")
        candidates.append((label, count / cost))
    if not candidates:
        return None
    return min(candidates, key=lambda item: (-item[1], item[0]))[0]


def failures_by_kind(traces: list[dict]) -> dict[str, dict[str, int]]:
    """Bảng chéo kind (normal/missing/poison) × nhãn, chỉ đếm lượt trượt."""
    counts: dict[str, Counter] = {}
    for trace in traces:
        label = tag_failure(trace)
        if label is not None:
            kind = trace["kind"]
            counts.setdefault(kind, Counter())[label] += 1
    return {kind: dict(labels) for kind, labels in counts.items()}
