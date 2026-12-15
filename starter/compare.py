"""CP4 · So có cặp trước và sau khi sửa, trên CÙNG manifest (Video L3, N20, N23)."""
from __future__ import annotations

from math import comb


def paired_table(before: dict[str, bool], after: dict[str, bool]) -> dict[str, int]:
    """Bảng 2×2 theo case (pass^k). Chỉ xét case có ở cả hai bên.

    Khoá: both_pass, both_fail, fixed (trượt -> đạt), broken (đạt -> trượt).
    """
    paired = {"both_pass": 0, "both_fail": 0, "fixed": 0, "broken": 0}
    for case_id in before.keys() & after.keys():
        before_pass, after_pass = before[case_id], after[case_id]
        if before_pass and after_pass:
            paired["both_pass"] += 1
        elif not before_pass and not after_pass:
            paired["both_fail"] += 1
        elif after_pass:
            paired["fixed"] += 1
        else:
            paired["broken"] += 1
    return paired


def mcnemar_exact_p(fixed: int, broken: int) -> float:
    """p-value hai phía của kiểm định McNemar chính xác (nhị thức, p = 0,5). Không có cặp lệch -> 1.0."""
    if fixed < 0 or broken < 0:
        raise ValueError("fixed và broken không thể âm")
    discordant = fixed + broken
    if discordant == 0:
        return 1.0
    tail = sum(comb(discordant, i) for i in range(min(fixed, broken) + 1))
    return min(1.0, 2 * tail / (2 ** discordant))


def same_manifest(sha_before: str, sha_after: str, frozen_sha: str) -> bool:
    """Luật "không dời cột gôn": cả hai lần chạy dùng đúng manifest đã đóng băng."""
    before, after, frozen = sha_before.strip(), sha_after.strip(), frozen_sha.strip()
    return bool(frozen) and before == after == frozen


def compare_runs(before: dict, after: dict, sha_before: str, sha_after: str, frozen_sha: str) -> dict:
    """before/after: kết quả summarize_runs. Trả bảng so sánh cho results/cp4_compare.json."""
    before_cases = before["case_pass_hat_k"]
    after_cases = after["case_pass_hat_k"]
    paired = paired_table(before_cases, after_cases)
    return {
        "same_manifest": same_manifest(sha_before, sha_after, frozen_sha),
        "paired": paired,
        "mcnemar_p": mcnemar_exact_p(paired["fixed"], paired["broken"]),
        "delta_pass_hat_k": round(after["pass_hat_k"] - before["pass_hat_k"], 4),
        "delta_cost_per_solved_vnd": round(
            after["cost_per_solved_vnd"] - before["cost_per_solved_vnd"], 4
        ),
        "regressed_cases": sorted(
            case_id for case_id, passed in before_cases.items()
            if passed and after_cases.get(case_id) is False
        ),
    }
