Phân tích và thiết kế: hợp nhất nhật ký giao dịch

1. Input / Output

Hàm	Đầu vào (kiểu dữ liệu)	Trả về khi hợp lệ	Trả về trong các bẫy
merge_logs	log_a, log_b: list các tuple (thời điểm, mã_gd, loại, mã_vé) đã xếp theo thời điểm	(merged, dropped) với merged: list, dropped: int	Rỗng → ([], 0); trùng mã → bỏ và tăng dropped; không sửa log_a, log_b; 100k bản ghi dưới 2 giây
valid_tickets	log: list bản ghi đã hợp nhất	(active_tickets, warnings) theo thứ tự bán	Bán lại / hủy chưa bán / loại lạ → giữ nguyên danh sách hợp lệ, thêm cảnh báo
report	log_a, log_b: như merge_logs	list[str]: dòng tổng kết và các dòng Cảnh báo ...	Rỗng → ["Giao dịch: 0 | Bỏ trùng: 0 | Vé còn hiệu lực: 0"]

2. Giải thuật merge_logs, cách bỏ trùng và lưu đồ

Các bước thực hiện

* B1: Khởi tạo merged = [], seen_ids = set(), dropped = 0, i = 0, j = 0.
* B2: Khi i < len(log_a) và j < len(log_b):
    * Nếu log_a[i][0] <= log_b[j][0] thì chọn log_a[i] và tăng i.
    * Ngược lại chọn log_b[j] và tăng j.
* B3: Với bản ghi được chọn:
    * Nếu tx_id in seen_ids thì tăng dropped += 1.
    * Nếu chưa xuất hiện thì thêm tx_id vào seen_ids và nối bản ghi vào merged.
* B4: Vét phần dư của log_a rồi log_b qua cùng hàm kiểm tra trùng.
* B5: Trả về (merged, dropped).

Giải thích cách bỏ trùng

Không chỉ so sánh với bản ghi vừa lấy ngay trước đó vì hai giao dịch khác mã có thể xảy ra cùng thời điểm hoặc lệch vài giây. Chỉ so sánh phần tử cuối của merged sẽ không phát hiện được mã giao dịch đã xuất hiện ở các lượt trước hoặc khi có sự khác nhau về thứ tự ghi giữa hai máy chủ.

Sử dụng set để lưu các mã giao dịch đã xuất hiện giúp kiểm tra trùng nhanh hơn, tránh phải duyệt lại toàn bộ danh sách.

Lưu đồ thuật toán

[Bắt đầu]
     |
     v
[i < n_a và j < n_b?]
     |
  +--+--+
  |     |
 Có    Không
  |     |
  v     v
[Chọn A nếu A[i][0]    [Vét phần dư A
 <= B[j][0], ngược lại B]  rồi B qua bỏ trùng]
  |                          |
  v                          v
[tx_id đã có?]             [Trả về
  |                        merged, dropped]
 +-+--+
 |    |
Có   Không
 |    |
 v    v
[dropped++] [Thêm tx_id vào seen_ids
 |           và append bản ghi]
 +-----+------+
       |
       v
 [Tiếp tục vòng lặp]

3. Chạy tay merge_logs

i	j	Bản ghi lấy	Giữ / bỏ
0	0	(“07:00:05”, “G01”, …) (từ A)	Giữ (seen={G01})
1	0	(“07:00:05”, “G01”, …) (từ B)	Bỏ (dropped=1)
1	1	(“07:00:09”, “G02”, …) (từ A)	Giữ (seen={G01,G02})
2	1	(“07:00:09”, “G03”, …) (từ B)	Giữ (seen={G01,G02,G03})
2	2	(“07:02:00”, “G04”, …) (từ A)	Giữ (seen={...,G04})
3	2	(“07:02:00”, “G04”, …) (từ B)	Bỏ (dropped=2)
3	3	(“07:03:10”, “G05”, …) (từ B)	Giữ (G05)
3	4	(“07:05:30”, “G06”, …) (từ A)	Giữ (G06)
4	4	(“07:07:00”, “G07”, …) (từ B)	Giữ (G07)

Kết quả:

* Các giao dịch được giữ: G01, G02, G03, G04, G05, G06, G07.
* Số giao dịch bị bỏ trùng: 2.

4. Bộ dữ liệu thử

Đầu vào	Kết quả mong đợi	Kết quả chạy thật
([], [])	["Giao dịch: 0 | Bỏ trùng: 0 | Vé còn hiệu lực: 0"]	Khớp
([], B[:2])	merged == B[:2], dropped == 0	Khớp
A, B (có trùng G01, G04, cùng giờ G02/G03)	G01..G07, dropped == 2, active == ["V102", "V103"]	Khớp
Bán lại vé đang hiệu lực (V102)	Giữ active, thêm cảnh báo đã bán	Khớp
Hủy vé chưa bán (V109), loại lạ (đổi)	Giữ active, thêm 2 cảnh báo tương ứng	Khớp
Khoảng 100k bản ghi tổng hợp (test_100000_ban_ghi)	Hoàn thành dưới 2 giây, không sửa A, B	Khớp

5. Độ phức tạp

Hàm merge_logs

* Thời gian: O(n + m).
* Bộ nhớ phụ: O(n + m) cho danh sách merged và tập hợp seen_ids.

Trong đó:

* n là số bản ghi của log_a.
* m là số bản ghi của log_b.

Thuật toán sử dụng hai con trỏ để trộn hai danh sách đã được sắp xếp sẵn theo thời điểm. Việc sử dụng set giúp kiểm tra mã giao dịch trùng lặp nhanh chóng.

So với cách nối hai danh sách rồi sử dụng sorted(), thuật toán trộn có độ phức tạp thấp hơn:

* Trộn hai danh sách: O(n + m).
* Nối rồi sắp xếp: O((n + m) log(n + m)).

Khi hai bản ghi có cùng thời điểm, điều kiện <= giúp ưu tiên lấy bản ghi từ A trước, đảm bảo tính ổn định của thứ tự trộn.

Hàm valid_tickets

* Thời gian: Xấu nhất O(k²) nếu sử dụng list.remove() để hủy vé nhiều lần.
* Bộ nhớ: O(k) để lưu danh sách vé còn hiệu lực và các dữ liệu hỗ trợ.

Trong đó k là số bản ghi giao dịch.

Có thể cải thiện xuống O(k) thời gian bằng cách sử dụng dict ánh xạ ticket_id với vị trí hoặc đánh dấu vé đã hủy, sau đó lọc danh sách một lần ở cuối.

Hàm report

* Thời gian: Phụ thuộc vào merge_logs và valid_tickets.
* Bộ nhớ: Phụ thuộc vào danh sách giao dịch đã hợp nhất, vé còn hiệu lực và các cảnh báo.

Nếu merge_logs có độ phức tạp O(n + m) và valid_tickets được tối ưu về O(k), toàn bộ hàm report có độ phức tạp thời gian O(n + m).

6. Kết luận

Thuật toán sử dụng hai con trỏ để hợp nhất hai danh sách giao dịch đã được sắp xếp theo thời điểm, kết hợp với set để phát hiện và loại bỏ giao dịch trùng mã.

Hàm valid_tickets xử lý các giao dịch bán, hủy và các loại giao dịch không hợp lệ, đồng thời tạo cảnh báo tương ứng mà vẫn giữ đúng thứ tự bán vé.

Hàm report tổng hợp kết quả giao dịch, số bản ghi bị loại bỏ và số vé còn hiệu lực.

Kết quả kiểm thử cho thấy chương trình đáp ứng các trường hợp dữ liệu rỗng, giao dịch trùng lặp, bán lại vé, hủy vé chưa bán và dữ liệu lớn khoảng 100.000 bản ghi.
