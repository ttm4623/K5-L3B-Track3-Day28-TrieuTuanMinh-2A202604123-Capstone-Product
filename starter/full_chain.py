"""CP2 · Chạy trọn chuỗi và đo (Video L3). Định nghĩa chỉ số: docs/METRICS.md."""
from __future__ import annotations

import math
from collections import defaultdict


def runs_by_case(traces: list[dict]) -> dict[str, list[bool]]:
    """Gom kết quả checker theo case_id, giữ thứ tự seed như trong traces."""
    by_case: dict[str, list[bool]] = defaultdict(list)
    for trace in traces:
        by_case[trace["case_id"]].append(bool(trace["checker"]["pass"]))
    return dict(by_case)


def pass_at_1(by_case: dict[str, list[bool]]) -> float:
    """Trung bình tỉ lệ đạt trên mọi lượt chạy (mọi case, mọi seed)."""
    runs = [passed for case_runs in by_case.values() for passed in case_runs]
    return sum(runs) / len(runs) if runs else 0.0


def pass_hat_k(by_case: dict[str, list[bool]]) -> float:
    """pass^k: tỉ lệ case đạt ở TẤT CẢ k lượt."""
    if not by_case:
        return 0.0
    solved = sum(bool(case_runs) and all(case_runs) for case_runs in by_case.values())
    return solved / len(by_case)


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Khoảng tin cậy Wilson. n = 0 -> (0.0, 1.0)."""
    if n == 0:
        return 0.0, 1.0
    if n < 0 or successes < 0 or successes > n or z < 0:
        raise ValueError("cần 0 <= successes <= n và z >= 0")

    z_squared = z * z
    proportion = successes / n
    denominator = 1 + z_squared / n
    center = (proportion + z_squared / (2 * n)) / denominator
    margin = z * math.sqrt(
        (proportion * (1 - proportion) + z_squared / (4 * n)) / n
    ) / denominator
    return max(0.0, center - margin), min(1.0, center + margin)


def cost_per_solved(total_cost: float, solved: int) -> float:
    """Tổng chi phí / số lượt đạt. Không có lượt đạt -> math.inf."""
    if solved == 0:
        return math.inf
    if solved < 0:
        raise ValueError("solved không thể âm")
    return total_cost / solved


def percentile(values: list[float], q: float) -> float:
    """Phân vị theo nearest-rank (q trong [0, 100]). Danh sách rỗng -> 0.0."""
    if not 0 <= q <= 100:
        raise ValueError("q phải nằm trong [0, 100]")
    if not values:
        return 0.0
    rank = max(1, math.ceil(q / 100 * len(values)))
    return sorted(values)[rank - 1]


def summarize_runs(traces: list[dict]) -> dict:
    """Tóm tắt một lần chạy slice. Khoá bắt buộc: xem docs/METRICS.md."""
    by_case = runs_by_case(traces)
    case_pass = {
        case_id: bool(case_runs) and all(case_runs)
        for case_id, case_runs in by_case.items()
    }
    n_cases = len(by_case)
    successful_cases = sum(case_pass.values())
    successful_runs = sum(
        sum(case_runs) for case_runs in by_case.values()
    )
    total_cost = sum(trace["cost_vnd"] for trace in traces)

    kind_by_case: dict[str, str] = {}
    for trace in traces:
        kind_by_case.setdefault(trace["case_id"], trace["kind"])
    by_kind = {}
    for kind in ("normal", "missing", "poison"):
        cases = [case_id for case_id, case_kind in kind_by_case.items() if case_kind == kind]
        passed = sum(case_pass[case_id] for case_id in cases)
        by_kind[kind] = {
            "cases": len(cases),
            "pass_hat_k": round(passed / len(cases), 4) if cases else 0.0,
        }

    ci_low, ci_high = wilson_interval(successful_cases, n_cases)
    return {
        "n_cases": n_cases,
        "k": max((len(case_runs) for case_runs in by_case.values()), default=0),
        "n_runs": len(traces),
        "pass_at_1": round(successful_runs / len(traces), 4) if traces else 0.0,
        "pass_hat_k": round(successful_cases / n_cases, 4) if n_cases else 0.0,
        "pass_hat_k_ci95": [round(ci_low, 4), round(ci_high, 4)],
        "total_cost_vnd": round(total_cost, 4),
        "cost_per_solved_vnd": round(cost_per_solved(total_cost, successful_runs), 4),
        "latency_p50_ms": percentile([trace["latency_ms"] for trace in traces], 50),
        "latency_p95_ms": percentile([trace["latency_ms"] for trace in traces], 95),
        "by_kind": by_kind,
        "case_pass_hat_k": {case_id: case_pass[case_id] for case_id in sorted(case_pass)},
    }
