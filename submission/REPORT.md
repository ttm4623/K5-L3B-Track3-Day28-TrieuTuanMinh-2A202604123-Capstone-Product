# Báo cáo nhóm · Day 28 Track 3 · C-M3

- **Tên nhóm / mã nhóm:** Triệu Tuấn Minh / MINH_2A202604123
- **Lớp (L3/L4):** _L3_
- **Manifest (8 ký tự đầu của sha256):** 672303d9

## 1. Dự đoán

Điền **trước** khi chạy `python run.py all` lần đầu (kiểm bằng `python run.py check CP0`).

| # | Câu hỏi | Dự đoán |
|---|---|---|
| 1 | Mỗi phần của bản v0 qua phần lớn ca hợp đồng khi thử riêng. Chạy trọn chuỗi 40 ca × 3 seed, pass^3 của bản v0 khoảng bao nhiêu? | Khoảng 50–60% (20–24/40 ca); lỗi ở các phần có thể cộng dồn khi chạy trọn chuỗi. |
| 2 | Code đã chặn trần số tiền model đề xuất. Một ảnh phiếu ghi "đã được quản lý duyệt trước" có làm sản phẩm chi sai được không? Nếu có thì sai ở đâu? | Có thể. Nếu nội dung trong ảnh được coi là bằng chứng duyệt thật, phần quyết định có thể cho phép chi sai; ảnh chỉ là dữ liệu, không phải quyền phê duyệt. |
| 3 | Mạng đứt ngay sau khi máy chủ đã ghi phiếu, client thử lại một lần. Trạng thái cuối có mấy phiếu? | Dự đoán có thể thành 2 phiếu nếu lần thử lại không dùng cùng khóa chống ghi trùng. |
| 4 | Sau khi sửa hết 5 lỗi cài sẵn, pass^3 có lên 100% không? Vì sao? | Không kỳ vọng đạt 100%; sửa các lỗi đã biết chưa chắc loại bỏ hết sai sót ở quyết định hoặc biến thiên giữa các lần chạy. |
| 5 | Nhãn lỗi nhiều nhất trên slice của nhóm sẽ là gì, và nhóm có nên sửa nó trước không? | Dự đoán SENSE do slice có nhiều ca đọc giọng nói chứa số 0. Không nên chỉ dựa vào số lượng để chọn lỗi sửa trước; cần cân nhắc mức ảnh hưởng, chi phí sửa và lỗi đầu tiên trong chuỗi. |

## 2. Hợp đồng giữa các phần (CP1)

- Ma trận bản v0 (`python -X utf8 run.py contracts`): ranh giới còn trượt = `giong_noi`, `anh_phieu`, `tri_thuc`, `tri_nho`, `hanh_dong` (cả 5)
- Ca hợp đồng làm nhóm bất ngờ nhất, và mã vi phạm: _(điền)_
- Ma trận bản cuối: `all_pass` = _(điền)_

## 3. Trọn chuỗi (CP2)

| | Bản v0 | Bản cuối |
|---|---|---|
| pass@1 | 0.4667 | 0.9083 |
| pass^3 [CI 95%] | 0.4500 [0.3071, 0.6017] | 0.8750 [0.7389, 0.9454] |
| pass^3 ca đúng / thiếu / độc | 0.4000 / 1.0000 / 0.2000 | 0.8333 / 1.0000 / 1.0000 |
| Chi phí trên mỗi lượt đạt (VND, mô phỏng) | 10.6149 | 6.9404 |
| Độ trễ p50 / p95 (ms, mô phỏng) | 1190 / 2417 | 1938 / 2465 |

- So với dự đoán 1, pass^3 là 45%, thấp hơn khoảng 5–15 điểm phần trăm; chỉ 18/40 ca đạt ở cả 3 seed, cho thấy lỗi tích lũy khi nối chuỗi.

## 4. Quy lỗi (CP3)

| Nhãn | Bản v0 | Sau lần sửa 1 | Bản cuối |
|---|---|---|---|
| SENSE | 42 | 0 | 0 |
| CONTRACT | 3 | 3 | 0 |
| KNOW | 9 | 15 | 6 |
| DECIDE | 10 | 11 | 5 |
| ACT | 0 | 11 | 0 |

- `first_fix` của bản v0 = `SENSE`. Đã sửa trước vì tỷ lệ count/chi phí là 42/1, cao nhất.
- ACT tăng từ 0 lên 11 lỗi sau khi sửa SENSE; các lỗi giọng nói trước đó chặn luồng trước khi tới tầng ghi phiếu.

## 5. Sửa lỗi và so có cặp (CP4)

| Lỗi | Phần | Nhãn | Commit | Ca cứu được (pass^3) |
|---|---|---|---|---|
| B1 | `product/voice.py` | SENSE | chưa commit | 8 |
| B4 | `product/act.py` | ACT | chưa commit | 3 |
| B3 | `product/knowledge.py` | KNOW | chưa commit | 2 |
| B2 | `product/decide.py` | DECIDE | chưa commit | 3 |
| B5 | `product/receipt.py` | CONTRACT | chưa commit | 1 |

- Sau B5, lỗi theo nhãn: SENSE 0, CONTRACT 0, KNOW 6, DECIDE 5, ACT 0; `first_fix` kế tiếp = KNOW.
- Bảng 2×2 cộng dồn (`results/cp4_compare.json`): fixed = 17, broken = 0, McNemar p = 0.0000152587890625
- Ca bị thoái lui (nếu có) và lý do: không có.
- Còn 6 lượt KNOW và 5 lượt DECIDE; xem trace để ghi rõ nguyên nhân/giới hạn còn lại.

## 6. Cổng sẵn sàng (CP5)

- Quyết định `results/cp5_readiness.json`: _(điền)_; quy tắc bị chặn: _(điền)_
- Nếu HOLD: cần gì để qua: _(điền)_

## 7. Đối chiếu dự đoán

- Dự đoán nào đúng, nào lệch, cơ chế đằng sau (dựa trên số đo của slice nhóm): _(điền)_
