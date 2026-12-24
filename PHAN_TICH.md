# Tài liệu Kỹ thuật: Hợp nhất Log và Kiểm tra Vé

## 1. Input / Output

| Hàm | Đầu vào (kiểu dữ liệu) | Trả về khi hợp lệ | Trả về trong các bẫy |
|---|---|---|---|
| `merge_logs` | `log_a`, `log_b`: `list` các tuple `(thời điểm, mã_gd, loại, mã_vé)` đã xếp theo thời điểm | `(merged, dropped)` với `merged: list`, `dropped: int` | Rỗng $\to$ `([], 0)`; trùng mã $\to$ bỏ & tăng `dropped`; không sửa `log_a`, `log_b`; 100k bản ghi $< 2\text{s}$ |
| `valid_tickets` | `log`: `list` bản ghi đã hợp nhất | `(active_tickets, warnings)` theo thứ tự bán | Bán lại / hủy chưa bán / loại lạ $\to$ giữ nguyên danh sách hợp lệ, thêm cảnh báo |
| `report` | `log_a`, `log_b`: như `merge_logs` | `list[str]`: dòng tổng + các dòng `Cảnh báo ...` | Rỗng $\to$ `["Giao dịch: 0 \| Bỏ trùng: 0 \| Vé còn hiệu lực: 0"]` |

## 2. Giải thuật `merge_logs`, cách bỏ trùng và lưu đồ

- **B1:** Khởi tạo `merged = []`, `seen_ids = set()`, `dropped = 0`, `i = 0`, `j = 0`.
- **B2:** Khi `i < len(log_a)` và `j < len(log_b)`: nếu `log_a[i][0] <= log_b[j][0]` thì xét `log_a[i]` và tăng `i`; ngược lại xét `log_b[j]` và tăng `j`.
- **B3:** Với bản ghi được chọn, nếu `tx_id in seen_ids` thì `dropped += 1`; ngược lại thêm `tx_id` vào `seen_ids` và nối bản ghi vào `merged`.
- **B4:** Vét phần dư của `log_a` rồi `log_b` qua cùng hàm kiểm tra trùng.
- **B5:** Trả về `(merged, dropped)`.

> **Vì sao không chỉ so với bản ghi vừa lấy ngay trước đó?**
> Hai giao dịch khác mã có thể xảy ra cùng thời điểm hoặc lệch vài giây; chỉ so phần tử cuối của `merged` không phát hiện được mã trùng xuất hiện ở các lượt trước (hoặc khi lệch thứ tự ghi giữa hai máy chủ).

```text
[Bắt đầu] -> [i < n_a và j < n_b?]
               |-- Có    --> [Chọn A nếu A[i][0] <= B[j][0] else B] -> [tx_id đã có?] --Có--> dropped++
               |                                                                       |--Không-> add & append
               |-- Không --> [Vét phần dư A rồi B qua bỏ trùng] -> [Trả (merged, dropped)]
```

## 3. Chạy tay `merge_logs`

| i | j | Bản ghi lấy | Giữ / bỏ |
|---|---|---|---|
| 0 | 0 | `("07:00:05", "G01", ...)` (từ A) | Giữ (`seen={G01}`) |
| 1 | 0 | `("07:00:05", "G01", ...)` (từ B) | Bỏ (`dropped=1`) |
| 1 | 1 | `("07:00:09", "G02", ...)` (từ A) | Giữ (`seen={G01, G02}`) |
| 2 | 1 | `("07:00:09", "G03", ...)` (từ B) | Giữ (`seen={G01, G02, G03}`) |
| 2 | 2 | `("07:02:00", "G04", ...)` (từ A) | Giữ (`seen={..., G04}`) |
| 3 | 2 | `("07:02:00", "G04", ...)` (từ B) | Bỏ (`dropped=2`) |
| 3 | 3 | `("07:03:10", "G05", ...)` (từ B) | Giữ (`G05`) |
| 3 | 4 | `("07:05:30", "G06", ...)` (từ A) | Giữ (`G06`) |
| 4 | 4 | `("07:07:00", "G07", ...)` (từ B) | Giữ (`G07`) |

## 4. Bộ dữ liệu thử

| Đầu vào | Kết quả mong đợi | Kết quả chạy thật |
|---|---|---|
| `([], [])` | `["Giao dịch: 0 \| Bỏ trùng: 0 \| Vé còn hiệu lực: 0"]` | Khớp |
| `([], B[:2])` | `merged == B[:2]`, `dropped == 0` | Khớp |
| `A, B` (có trùng G01, G04, cùng giờ G02/G03) | G01..G07, `dropped == 2`, `active == ["V102", "V103"]` | Khớp |
| Bán lại vé đang hiệu lực (V102) | Giữ `active`, thêm cảnh báo đã bán | Khớp |
| Hủy vé chưa bán (V109), loại lạ (đổi) | Giữ `active`, thêm 2 cảnh báo tương ứng | Khớp |
| ~100k bản ghi tổng hợp (`test_100000_ban_ghi`) | Xong $< 2\text{s}$, không sửa `a`, `b` | Khớp |

## 5. Độ phức tạp

- **`merge_logs`:** Thời gian $O(n + m)$, bộ nhớ phụ $O(n + m)$ (cho `merged` và `seen_ids`). So với nối rồi `sorted()` tốn $O((n+m)\log(n+m))$, cách trộn tận dụng sẵn thứ tự nên nhanh hơn và giữ tính ổn định (`<=`) của `A`.
- **`valid_tickets`:** Với `list` + `set`, thời gian xấu nhất $O(k^2)$ nếu hủy nhiều vé (do `list.remove`), bộ nhớ $O(k)$ với $k$ là số bản ghi. Có thể đưa về $O(k)$ thời gian bằng cách lưu `dict` ánh xạ `ticket_id -> index` hoặc đánh dấu đã hủy rồi lọc cuối.
