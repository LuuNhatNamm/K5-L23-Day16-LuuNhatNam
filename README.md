# Day 16 · Đề A · Tìm ảnh có người nhỏ bị bỏ sót

Thí nghiệm dùng RT-DETR-R18 và ảnh BDD100K để tìm ca bỏ sót khi chạy trên toàn ảnh. Với cùng 30 lượt kiểm tra, xếp hạng bằng ô cắt tìm được **19/30 ảnh có lỗi**, còn chọn ngẫu nhiên tìm được **5/30 ảnh**. Chênh lệch là **46,67 điểm phần trăm** trong lần chạy này.

Hồ sơ nộp đặt trong [thư mục A](A/).

- [Báo cáo đề A](A/README.md)
- [Cấu hình bài nộp](A/submission.json) · [Manifest 500 ảnh](A/data_manifest.csv)
- [60 lượt kiểm chứng](A/evidence/selected.csv) · [Số đo benchmark](A/evidence/benchmark.json)

[Tài liệu kỹ thuật và lệnh chạy](A/KY-THUAT.md) · [Bản tổng quan HTML](A/Tong-quan-De-A.html)

Dữ liệu BDD100K trong repo dùng cho mục đích giáo dục theo [điều khoản đi kèm](A/BDD100K-LICENSE.rst). Thư mục nhãn dùng để xác minh kho ứng viên được giữ ở máy. Repo có danh sách ảnh đã chốt, kết quả xác minh và ba ca minh chứng.
