# Day 16 · Đề A · Tìm thêm ảnh có người nhỏ bị bỏ sót

## Vấn đề và nghiên cứu

Bài lab so sánh hai cách chọn ảnh có người đi bộ nhỏ mà RT-DETR-R18 bỏ sót khi chạy toàn cảnh. Giả thuyết là người ở xa chiếm nhiều pixel đầu vào hơn khi ô cắt được phóng lên 640 × 640 px, nên chênh lệch giữa dự đoán trên ô cắt và toàn cảnh có thể giúp ưu tiên ảnh có lỗi. Chỉ tiêu chính là số ảnh có lỗi trong 30 ảnh được chọn từ cùng kho. [Checkpoint và model card RT-DETR-R18](https://huggingface.co/PekingU/rtdetr_r18vd) · [Bài báo RT-DETR](https://arxiv.org/abs/2304.08069)

## Dữ liệu và quyền sử dụng

Dùng 500 ảnh JPEG 1280 × 720 từ tập val của BDD100K Object Detection, bản phân phối ở revision 8815413. Chia 100 ảnh dev và 400 ảnh pool theo mã ảnh với seed 243 và 244. Hai tập có mã video riêng biệt. Chọn ảnh theo mã, không lọc theo việc ảnh có người. Nhãn pool được giữ riêng cho đến khi chốt hai danh sách. Manifest lưu mã ảnh, nguồn, vai trò, thông tin quyền và checksum. Bài dùng dữ liệu cho mục đích giáo dục phi thương mại. Checkpoint RT-DETR-R18 ghi giấy phép Apache-2.0 trên model card. [Manifest](data_manifest.csv) · [Điều khoản BDD100K đi kèm](BDD100K-LICENSE.rst) · [Bản phân phối dữ liệu](https://huggingface.co/datasets/dronefreak/BDD100K/tree/8815413)

## Cài đặt và chạy lại

Lượt chạy dùng PyTorch 2.8.0 CPU, Torchvision 0.23.0, Transformers 5.14.1 và FiftyOne 1.22.1. Mỗi ảnh chạy một lần trên toàn cảnh và bốn lần trên ô cắt 712 × 400 px chồng lấn khoảng 20%. Sau khi đưa box về ảnh gốc, gộp box trùng bằng NMS ở IoU 0,50. Điểm ảnh là confidence cao nhất của box từ ô cắt cao dưới 40 px, confidence từ 0,30 và có IoU dưới 0,50 với mọi box toàn cảnh đạt confidence từ 0,30.

Từ thư mục gốc repo, có thể chạy lại bước tính điểm và chốt danh sách từ kết quả dự đoán đã lưu. Lệnh chốt kiểm tra ID, thứ tự và SHA-256 của đầu vào. Bước xác minh lại từ nhãn cần tệp nhãn pool lưu cục bộ, đường dẫn ghi trong tài liệu kỹ thuật.

```powershell
python .\16\score_missed_people.py
python .\16\verify_selection.py freeze
```

[Tài liệu kỹ thuật và hướng dẫn mở FiftyOne](../16/README.md) · [Mã chạy RT-DETR](../16/run_rtdetr.py) · [Bản tổng quan HTML](../16/Tong-quan-De-A.html)

## Đối chứng và kết quả

Hai cách cùng chọn 30 ảnh từ kho 400 ảnh BDD100K. Cách đề xuất chọn 30 ảnh có điểm nghi bỏ sót cao nhất. Đối chứng lấy 30 ảnh ngẫu nhiên không hoàn lại với seed `243`. Hai danh sách có một ảnh chung và đã được chốt trước khi mở nhãn.

Đơn vị đo là **ảnh**. Một ảnh chứa lỗi mục tiêu nếu nhãn chuẩn có ít nhất một người đi bộ cao dưới 40 px mà không có box toàn cảnh đạt confidence từ 0,30 và khớp ở IoU từ 0,50.

| Cách chọn | Ảnh đã kiểm tra | Ảnh chứa lỗi mục tiêu | Ảnh không chứa lỗi mục tiêu | Tỷ lệ ảnh chứa lỗi |
| --- | ---: | ---: | ---: | ---: |
| Ngẫu nhiên | 30 | 5 | 25 | 5/30 = 16,67% |
| Xếp hạng bằng ô cắt | 30 | 19 | 11 | 19/30 = 63,33% |

Trong lần chạy này, xếp hạng bằng ô cắt tìm được thêm **14 ảnh chứa lỗi** với cùng số lượt kiểm tra. Chênh lệch tính từ hai phân số gốc là **+46,67 điểm phần trăm**.

RT-DETR-R18 đã xử lý đủ 500 ảnh. Bảng dưới là số đo ở bước chạy mô hình và xếp hạng. Số box là đầu ra dự đoán. Ảnh có điểm dương được đưa vào diện nghi ngờ trước khi đối chiếu nhãn.

| Tập | Ảnh đã chạy | Box toàn cảnh | Box ô cắt sau gộp trùng | Ảnh có điểm nghi bỏ sót dương |
| --- | ---: | ---: | ---: | ---: |
| `dev` | 100 | 94 | 186 | 28/100 |
| `pool` | 400 | 566 | 861 | 99/400 |

[Bảng kết quả từng ảnh](evidence/selected.csv) · [Danh sách đã chốt](evidence/selection_lock.json) · [Đối chiếu box và IoU](evidence/verification.csv) · [Ba ảnh minh chứng](#phân-tích-lỗi-và-bước-tiếp-theo)

### Chỉ số benchmark

| Chỉ số | Đối chứng ngẫu nhiên | Xếp hạng bằng ô cắt |
| --- | ---: | ---: |
| Tỷ lệ ảnh đã chọn có lỗi ở ngân sách 30 ảnh | 5/30 = 16,67% | 19/30 = 63,33% |
| Ảnh đã chọn không có lỗi mục tiêu | 25/30 = 83,33% | 11/30 = 36,67% |
| Box người nhỏ trong nhãn chuẩn của các ảnh đã chọn | 26 | 72 |
| Box người nhỏ bị bỏ sót trong các ảnh đã chọn | 24 | 63 |

Với cách xếp hạng, tỷ lệ 19/30 là **Precision@30**, tức số ảnh có lỗi trong 30 ảnh đứng đầu chia cho 30. Kết quả cao gấp **3,80 lần** tỷ lệ của mẫu ngẫu nhiên trong lần chạy này. Hai dòng về box đếm theo từng danh sách. Mục tiêu của benchmark vẫn là số **ảnh** có lỗi trên cùng ngân sách kiểm tra.

### Chi phí chạy mô hình trên CPU

Đo cả hai chế độ trên cùng **12 ảnh `dev`**, lấy theo seed `245`, sau 2 ảnh khởi động mỗi chế độ. Máy dùng Intel Core i5-11400H và PyTorch CPU với 6 luồng tính toán. Thời gian gồm đọc JPEG, tiền xử lý, suy luận và hậu xử lý. Tải mô hình một lần trước khi bấm giờ. P90 là mốc thời gian mà khoảng 90% lượt đo hoàn thành trong hoặc dưới mốc đó.

| Chế độ | Trung bình (ms/ảnh) | Trung vị (ms/ảnh) | P90 (ms/ảnh) | Ảnh/giây |
| --- | ---: | ---: | ---: | ---: |
| Chỉ ảnh toàn cảnh | 394,1 | 401,2 | 413,7 | 2,54 |
| Ảnh toàn cảnh và 4 ô cắt | 2.034,6 | 2.028,4 | 2.153,6 | 0,49 |

Trên mẫu này, thêm bốn ô cắt làm thời gian trung bình tăng **5,16 lần**. Kết quả thời gian phụ thuộc máy và tải hệ thống. Recall toàn kho, F1 và mAP cần một bộ đánh giá khác với nhãn được kiểm tra đầy đủ.

Chạy lại từ thư mục gốc bằng `python .\16\benchmark_day16.py`. [Số đo từng ảnh và cấu hình benchmark](evidence/benchmark.json)

## Phân tích lỗi và bước tiếp theo

| Mã ảnh | Kết quả kiểm chứng | Minh chứng |
| --- | --- | --- |
| `c936d348-99cf17b9` | Tìm đúng ca lỗi. Người cao 35,27 px, box toàn cảnh khớp nhãn tốt nhất ở IoU 0,318. | [Ảnh 1](evidence/01-proposed-verified.png) |
| `be3159f3-16212270` | Cảnh báo nhầm theo nhãn chuẩn. Ô cắt cho điểm 0,697 nhưng nhãn của ảnh có 0 box người cao dưới 40 px. | [Ảnh 2](evidence/02-proposed-false-alarm.png) |
| `bb3bb8c0-c140b72f` | Điểm 0 nhưng có lỗi. Ảnh đêm có người cao 24,99 px và IoU toàn cảnh tốt nhất chỉ 0,239. | [Ảnh 3](evidence/03-baseline-score-zero.png) |

Kết quả dựa trên một kho ảnh, một mô hình và một seed đối chứng. Ảnh mờ, người bị che và nhãn thiếu có thể ảnh hưởng kết quả. Có thể kiểm chứng thêm bằng nhiều seed đối chứng và rà lại các ca mờ hoặc thiếu nhãn. Bài đánh giá tỷ lệ ảnh lỗi trong danh sách đã chọn. Để đo recall toàn kho cần xác minh các ảnh còn lại.

## Demo và đóng góp

Đã kiểm tra rằng FiftyOne nạp đủ 500 ảnh cùng hai lớp dự đoán và điểm nghi bỏ sót. Khi trình bày có thể lọc `role = pool`, xếp `missed_score` giảm dần và bật `pred_full` cùng `top_suspect` để giải thích hai ảnh đứng đầu. Ba ảnh đối chiếu ở trên dùng được khi trình bày ngoại tuyến.

Mã nhóm và phân công của từng thành viên chờ nhóm xác nhận. Các số liệu trong báo cáo là kết quả của lần chạy đã kiểm chứng.
