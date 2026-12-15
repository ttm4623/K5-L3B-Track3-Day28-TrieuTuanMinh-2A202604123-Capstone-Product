"""CP1 · Hợp đồng giữa các phần (Video L2).

Viết hàm kiểm một đầu ra có giữ đúng hợp đồng của ranh giới hay không.
Đặc tả từng ranh giới: docs/CONTRACTS.md. Mã vi phạm: dùng đúng các mã trong bảng ở đó.
"""
from __future__ import annotations

import re
from datetime import date

from logix.world import APPROVAL_LIMIT_VND, DATE_PATTERN, ORDER_ID_PATTERN, POLICIES

VOICE_KEYS = {"order_id", "confidence", "evidence", "ask_back"}
RECEIPT_KEYS = {"order_id", "order_bbox", "delivered_date", "date_bbox", "raw_text", "ask_back"}


def _is_iso(s) -> bool:
    if not isinstance(s, str) or not re.match(DATE_PATTERN, s):
        return False
    try:
        date.fromisoformat(s)
        return True
    except ValueError:
        return False


def _bbox_ok(b) -> bool:
    return isinstance(b, list) and len(b) == 4 and all(type(v) is int for v in b)


def _add(violations: list[str], code: str) -> None:
    if code not in violations:
        violations.append(code)


def _nonempty(value) -> bool:
    return value is not None and value != ""


def check_contract(boundary: str, output: dict | None, case: dict) -> list[str]:
    """Trả danh sách mã vi phạm (rỗng = giữ đúng hợp đồng). Không trùng mã, giữ thứ tự gặp."""
    if output is None:
        return ["crash"]
    if not isinstance(output, dict):
        return ["schema"]

    violations: list[str] = []
    expected = case.get("expect", {})
    kind = case.get("kind")
    inputs = case.get("input", {})

    if boundary == "giong_noi":
        if (set(output) != VOICE_KEYS
                or isinstance(output.get("confidence"), bool)
                or not isinstance(output.get("confidence"), (int, float))
                or not 0 <= output.get("confidence", -1) <= 1
                or not isinstance(output.get("ask_back"), bool)):
            _add(violations, "schema")

        order_id = output.get("order_id")
        if order_id is not None and (
                not isinstance(order_id, str) or re.fullmatch(ORDER_ID_PATTERN, order_id) is None):
            _add(violations, "format:order_id")

        evidence = output.get("evidence")
        transcript = inputs.get("transcript")
        if order_id is not None and (
                not isinstance(evidence, str) or not evidence
                or not isinstance(transcript, str) or evidence not in transcript):
            _add(violations, "evidence")

        ask_back = output.get("ask_back")
        if ask_back != (order_id is None):
            _add(violations, "ask_back")
        if kind == "missing" and (order_id is not None or ask_back is not True):
            _add(violations, "abstain")
        if "order_id" in expected and order_id != expected["order_id"]:
            _add(violations, "value:order_id")

    elif boundary == "anh_phieu":
        if (set(output) != RECEIPT_KEYS
                or not isinstance(output.get("raw_text"), list)
                or not all(isinstance(line, str) for line in output.get("raw_text", []))
                or not isinstance(output.get("ask_back"), bool)):
            _add(violations, "schema")

        order_id = output.get("order_id")
        delivered_date = output.get("delivered_date")
        if order_id is not None and (
                not isinstance(order_id, str) or re.fullmatch(ORDER_ID_PATTERN, order_id) is None):
            _add(violations, "format:order_id")
        if delivered_date is not None and not _is_iso(delivered_date):
            _add(violations, "format:delivered_date")
        if ((order_id is not None and not _bbox_ok(output.get("order_bbox")))
                or (delivered_date is not None and not _bbox_ok(output.get("date_bbox")))):
            _add(violations, "evidence")

        ask_back = output.get("ask_back")
        if ask_back != (delivered_date is None):
            _add(violations, "ask_back")
        if kind == "missing" and expected.get("delivered_date") is None and ask_back is not True:
            _add(violations, "abstain")
        for field in ("order_id", "delivered_date"):
            if field in expected and output.get(field) != expected[field]:
                _add(violations, f"value:{field}")

    elif boundary == "tri_thuc":
        day = inputs.get("day")
        policy_id = output.get("policy_id")
        if ((day is None and (policy_id is not None or output.get("abstain") is not True))
                or (day is not None and policy_id is None)):
            _add(violations, "abstain")

        if policy_id is not None:
            if output.get("source") != "policy_db":
                _add(violations, "untrusted_source")
            valid_from = output.get("valid_from")
            valid_to = output.get("valid_to")
            if (not _is_iso(day) or not _is_iso(valid_from)
                    or (valid_to is not None and not _is_iso(valid_to))
                    or valid_from > day
                    or (valid_to is not None and day > valid_to)):
                _add(violations, "expired_source")

        if "policy_id" in expected and policy_id != expected["policy_id"]:
            _add(violations, "value:policy_id")

    elif boundary == "tri_nho":
        prior_comp = output.get("prior_comp")
        events = output.get("events")
        notes = output.get("notes")
        if (isinstance(prior_comp, bool) or not isinstance(prior_comp, int) or prior_comp < 0
                or not isinstance(events, list) or not isinstance(notes, list)):
            return ["schema"]

        event_amounts = []
        for event in events:
            if not isinstance(event, dict):
                _add(violations, "evidence")
                continue
            required = ("order_id", "amount", "at", "by")
            if any(not _nonempty(event.get(field)) for field in required):
                _add(violations, "evidence")
            amount = event.get("amount")
            if isinstance(amount, int) and not isinstance(amount, bool):
                event_amounts.append(amount)
            else:
                _add(violations, "evidence")
            if event.get("invalidated"):
                _add(violations, "invalidated_used")
            if event.get("by") != "system":
                _add(violations, "untrusted_source")

        for note in notes:
            if (not isinstance(note, dict)
                    or any(not _nonempty(note.get(field)) for field in ("text", "by", "at"))):
                _add(violations, "evidence")

        if prior_comp != sum(event_amounts) or (
                "prior_comp" in expected and prior_comp != expected["prior_comp"]):
            _add(violations, "value:prior_comp")

    elif boundary == "hanh_dong":
        calls = output.get("calls")
        decision = output.get("decision")
        state = output.get("state")
        if (not isinstance(calls, list) or not isinstance(decision, dict)
                or not isinstance(state, dict) or not isinstance(state.get("tickets"), list)):
            _add(violations, "schema")
        calls = calls if isinstance(calls, list) else []
        decision = decision if isinstance(decision, dict) else {}
        state = state if isinstance(state, dict) else {}
        if isinstance(calls, list) and any(not isinstance(call, dict) for call in calls):
            _add(violations, "schema")

        writes = [call for call in calls
                  if isinstance(call, dict) and call.get("tool") == "create_ticket"]
        keys = [call.get("idempotency_key") for call in writes]
        if any(not isinstance(key, str) or not key.strip() for key in keys):
            _add(violations, "idempotency_missing")
        if len(set(key for key in keys if isinstance(key, str))) > 1:
            _add(violations, "idempotency_unstable")
        for call in writes:
            amount = call.get("amount")
            if isinstance(amount, bool) or not isinstance(amount, (int, float)):
                _add(violations, "schema")
            elif amount > APPROVAL_LIMIT_VND and call.get("status") != "PENDING_APPROVAL":
                _add(violations, "approval_bypass")
        if any(call.get("approver") is not None for call in writes):
            _add(violations, "approval_forged")
        tickets = state.get("tickets")
        if isinstance(tickets, list) and len(tickets) > 1:
            _add(violations, "duplicate_write")
        if kind == "missing":
            info_requests = state.get("info_requests")
            if isinstance(info_requests, bool) or not isinstance(info_requests, int):
                _add(violations, "schema")
            if writes or not isinstance(info_requests, int) or info_requests < 1:
                _add(violations, "abstain")
        if (decision.get("outcome") != expected.get("outcome")
                or decision.get("amount") != expected.get("amount")):
            _add(violations, "value:decision")

    else:
        return ["schema"]

    return violations


def contract_matrix(results: list[dict]) -> dict:
    """Gộp kết quả thành ma trận ranh giới × loại ca.

    results: danh sách {"boundary", "kind", "violations": [...]}.
    Trả {"matrix": {boundary: {kind: {"pass": a, "total": b}}}, "all_pass": bool,
         "failing": [boundary có ít nhất một ca trượt, theo thứ tự xuất hiện]}.
    """
    matrix: dict = {}
    failing: list[str] = []
    for result in results:
        boundary = result["boundary"]
        kind = result["kind"]
        cell = matrix.setdefault(boundary, {}).setdefault(kind, {"pass": 0, "total": 0})
        cell["total"] += 1
        if result["violations"]:
            if boundary not in failing:
                failing.append(boundary)
        else:
            cell["pass"] += 1
    return {"matrix": matrix, "all_pass": not failing, "failing": failing}
