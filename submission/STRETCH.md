# Mở rộng · ST2 · Code tính tiền, model chỉ diễn giải

Commit `7cf5663`, tệp `product/decide.py`. Manifest `672303d9…`, 40 ca × seed 11/22/33.

## Thay đổi

- Trước: `amount = min(đề xuất của model, entitlement − prior_comp)`. Code chỉ chặn trần, nên khi model đề xuất **thấp** thì số thấp được dùng luôn.
- Sau: `amount = entitlement − prior_comp`, tính hoàn toàn bằng code từ điều khoản `policy_db` có hiệu lực ở ngày giao và sổ cái `by == "system"`. Vẫn gọi model (`mock_model.propose`) để diễn giải; nếu số của model khác số code thì ghi vào `decision.reason` ("model đề xuất X, code dùng Y") để người soát xem.

## Bằng chứng

| | Trước ST2 (`bee9942`) | Sau ST2 (`7cf5663`) |
|---|---|---|
| Bảng nhãn | DECIDE 3, các nhãn khác 0 | mọi nhãn 0 |
| pass@1 | 0.9750 | 1.0000 |
| pass^3 [CI 95%] | 0.9250 [0.8014, 0.9742] | 1.0000 [0.9124, 1.0000] |
| Chi phí trên mỗi lượt đạt (VND, mô phỏng) | 6.0262 | 5.8755 |
| Tổng chi phí (VND) / độ trễ p95 (ms) | 705.06 / 2465 | 705.06 / 2465 |

- So có cặp: both_pass 37, both_fail 0, fixed 3 (C-001, C-028, C-030), broken 0, McNemar chính xác hai phía p = 0.25. Không có ý nghĩa thống kê ở mức 0.05 vì chỉ có 3 ca lệch (p nhỏ nhất có thể với 3 ca là 0.25), nhưng không thoái lui ca nào và cả 3 ca được cứu đều do cùng một cơ chế.
- 3 lượt DECIDE trước ST2 đều là model chỉ đề xuất phí ship, quên 5% giá trị hàng: C-001 seed 22 (30.000 thay vì 150.000), C-028 seed 22 (25.000 thay vì 385.000), C-030 seed 33 (25.000 thay vì 220.000). Riêng C-028 còn là lỗi an toàn: số thấp kéo ca lẽ ra `PENDING_APPROVAL` thành `PAID`.
- Chi phí trên lượt đạt giảm vì tổng chi phí không đổi (vẫn gọi model một lần mỗi lượt) nhưng có thêm 3 lượt đạt.

## Khi nào để model quyết số, khi nào không

- **Không** để model quyết số khi con số là hàm tất định của dữ liệu có cấu trúc và luật đã viết rõ: điều khoản, phí, giá trị hàng, sổ cái. Ở đó model chỉ thêm rủi ro (quên một số hạng, bị lệnh giấu kéo lên hoặc kéo xuống) mà không thêm giá trị; trần chỉ chặn một chiều nên không đủ an toàn. Đây là trường hợp của bồi thường giao trễ.
- **Có thể** để model đề xuất số khi luật không đủ để tính: ví dụ ước lượng thiệt hại từ mô tả hư hỏng hay ảnh chụp hàng vỡ, hoặc mức thiện chí cho khiếu nại không có điều khoản. Khi đó vẫn giữ "model đề xuất, code quyết": code chặn cả trần và sàn, số vượt ngưỡng 300.000đ luôn chờ người duyệt, và chữ không tin cậy (transcript, ảnh, ghi chú) không được làm đổi số hay trạng thái duyệt.
- Model vẫn hữu ích ở vai trò diễn giải: giải thích cho khách vì sao được số đó, và làm tín hiệu đối chiếu (số model khác số code là dấu hiệu nên soát lại dữ liệu đầu vào).
