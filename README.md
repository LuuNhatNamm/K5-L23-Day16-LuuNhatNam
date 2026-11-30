# Day 16 · Đề A · Tìm ảnh có người nhỏ bị bỏ sót

Thí nghiệm dùng RT-DETR-R18 và ảnh BDD100K để tìm ca bỏ sót khi chạy trên toàn ảnh. Với cùng 30 lượt kiểm tra, xếp hạng bằng ô cắt tìm được **19/30 ảnh có lỗi**, còn chọn ngẫu nhiên tìm được **5/30 ảnh**. Chênh lệch là **46,67 điểm phần trăm** trong lần chạy này.

- [Quy trình, nguồn dữ liệu và cách chạy lại](16/README.md)
- [Bản tổng quan HTML](16/Tong-quan-De-A.html) để tải về và mở trực tiếp trong trình duyệt.
- [Báo cáo và mẫu nộp đề A](A/README.md)
- [60 lượt kiểm chứng](A/evidence/selected.csv) · [Số đo benchmark](16/evidence/benchmark.json)

Dữ liệu BDD100K trong repo dùng cho mục đích giáo dục theo [điều khoản đi kèm](16/BDD100K-LICENSE.rst). Thư mục nhãn dùng để xác minh kho ứng viên được giữ ở máy. Repo có danh sách ảnh đã chốt, kết quả xác minh và ba ca minh chứng.
