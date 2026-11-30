# Day 16 · Dữ liệu cho đề A

Bộ dữ liệu gồm 500 ảnh từ tập `val` của BDD100K Object Detection, với 100 ảnh phát triển (`dev`) và 400 ảnh ứng viên (`pool`). Ảnh gốc là JPEG 1280 × 720. Tên ảnh được giữ nguyên để nối với nhãn và bảng minh chứng.

| Đường dẫn | Nội dung |
| --- | --- |
| `dev/images/` | Ảnh để thử cách cắt, ngưỡng confidence và IoU. |
| `dev/labels.json` | Nhãn người đi bộ của 100 ảnh phát triển. |
| `pool/images/` | Ảnh dùng để chạy mô hình, tính điểm và chọn hai danh sách. |
| `verification_only/pool_labels.json` | Nhãn dùng để xác minh sau khi đã lưu cả danh sách `proposed` và `baseline`. |
| `data_manifest.csv` | Mã ảnh, nguồn, vai trò và SHA-256 của 500 ảnh, dùng đúng cột của mẫu đề A. |
| `BDD100K-LICENSE.rst` | Điều khoản sử dụng dữ liệu và nhãn của BDD100K. |

## Nguồn và cách chia

Ảnh và nhãn lấy từ cùng bản phân phối [BDD100K Object Detection trên Hugging Face](https://huggingface.co/datasets/dronefreak/BDD100K/tree/8815413). Nhãn gốc thuộc bản JSON theo ảnh `bdd100k_labels.zip`. Từ 10.000 mã ảnh trong tập `val`, sắp xếp tên tệp và lấy 340 mẫu bằng `random.Random(243).sample(...)`, dùng 40 mẫu đầu cho `dev` và 300 mẫu tiếp theo cho `pool`. Giữ nguyên vai trò của 340 mẫu này. Từ danh sách đã sắp xếp của 9.660 mã còn lại, lấy thêm 160 mẫu bằng `random.Random(244).sample(...)`, dùng 60 mẫu đầu cho `dev` và 100 mẫu tiếp theo cho `pool`. Cả hai lượt chia dựa trên tên tệp và seed, không lọc theo sự hiện diện hay kích thước người trong ảnh. `group_id` dùng mã video BDD100K theo tên khung hình. Bộ này dành cho bài lab giáo dục phi thương mại theo điều khoản đi kèm.

## Cách đọc nhãn

Mỗi tệp JSON chứa `images`, gồm mã ảnh, tên tệp, kích thước và danh sách `annotations`. Chỉ giữ nhãn `person` của bản nguồn. `bbox_xyxy` là `[x_min, y_min, x_max, y_max]` tính theo pixel trên ảnh gốc, có giới hạn theo biên ảnh. Thuộc tính `occluded` và `truncated` được giữ từ nguồn. `annotations: []` biểu thị ảnh không có box `person` hợp lệ trong nguồn.

Khi thiết lập FiftyOne, nhập ảnh và nhãn từ `dev/` để thử cấu hình. Khi chạy trên kho ứng viên, chỉ nhập `pool/images/`. Sau khi chọn cùng số ảnh bằng hai cách và lưu mã ảnh, mới nạp `verification_only/pool_labels.json` để đối chiếu kết quả.

## Bước 2 · Dự đoán RT-DETR

Mỗi ảnh được chạy qua `PekingU/rtdetr_r18vd` một lần ở chế độ toàn ảnh và bốn lần với các ô cắt 712 × 400 px chồng lấn khoảng 20%. Giữ dự đoán `person` có confidence từ `0.30`. Tọa độ các ô cắt được dịch về ảnh gốc trước khi gộp box trùng bằng NMS với IoU `0.50`. IoU ở đây dùng để gộp dự đoán từ các ô cắt. Ngưỡng xác minh lỗi sẽ được ghi riêng ở bước sau. [Tài liệu RT-DETR](https://huggingface.co/docs/transformers/model_doc/rt_detr)

[`predictions/dev.json`](predictions/dev.json) và [`predictions/pool.json`](predictions/pool.json) lưu `pred_full`, `pred_tiles`, tọa độ bốn ô và cấu hình chạy. Box trong JSON dùng tọa độ `[x_min, y_min, x_max, y_max]` trên ảnh gốc. Mỗi box trong `pred_tiles` có `tile_id` đánh số từ `0` theo thứ tự trong `tiles_xyxy`. Các kết quả ở bước này là dự đoán của mô hình, chưa có điểm xếp hạng hay kết luận ảnh nào chứa lỗi.

Lượt chạy trên CPU đã xử lý đủ 500 ảnh. Số box dự đoán sau khi áp dụng cấu hình trên được ghi dưới đây.

| Tập | Số ảnh | Box `pred_full` | Box `pred_tiles` |
| --- | ---: | ---: | ---: |
| `dev` | 100 | 94 | 186 |
| `pool` | 400 | 566 | 861 |

Từ thư mục gốc của bài, có thể cài các phiên bản dùng trong lượt chạy CPU bằng Python 3.13.

```powershell
python -m pip install torch==2.8.0 torchvision==0.23.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install transformers==5.14.1 Pillow==12.3.0
```

Sau khi cài, chạy dự đoán trên hai tập.

```powershell
python .\A\run_rtdetr.py dev
python .\A\run_rtdetr.py pool
```

Mở FiftyOne bằng môi trường riêng trong thư mục `A`.

```powershell
& .\A\.runtime\fiftyone\Scripts\python.exe .\A\view_predictions.py
```

Trong App, lọc theo tag `dev` hoặc `pool`, rồi bật `pred_full` và `pred_tiles` để đối chiếu. Nhãn `ground_truth` chỉ được nạp cho `dev`. Nhấn `Ctrl+C` trong PowerShell để dừng App. Có thể thêm `--check` để kiểm tra dữ liệu mà không mở trình duyệt.

Trên máy khác, tạo lại môi trường FiftyOne rồi chạy lệnh mở App ở trên.

```powershell
python -m venv .\A\.runtime\fiftyone
& .\A\.runtime\fiftyone\Scripts\python.exe -m pip install fiftyone==1.22.1
```

## Bước 3 · Tính điểm nghi bỏ sót

Một box từ ô cắt là ứng viên nếu cao dưới 40 px trên ảnh gốc, đạt confidence từ 0,30 và có IoU dưới 0,50 với mọi box người từ ảnh toàn cảnh đạt cùng ngưỡng confidence. Điểm `missed_score` của ảnh là confidence cao nhất trong các ứng viên. Ảnh không có ứng viên nhận điểm 0.

[`predictions/missed_scores.csv`](predictions/missed_scores.csv) có một dòng mỗi ảnh, xếp theo điểm giảm dần trong từng tập. Các ảnh bằng điểm được xếp theo mã ảnh. Bảng lưu số box nghi bỏ sót và thông tin box đạt điểm cao nhất. Kết quả có 28/100 ảnh `dev` và 99/400 ảnh `pool` có điểm dương. Đây là các ứng viên chờ xác minh. Bước tính điểm chỉ đọc dự đoán và manifest.

Chạy lại bằng `python .\A\score_missed_people.py` từ thư mục gốc. Trong FiftyOne, lọc theo tập, sắp xếp theo `missed_score` giảm dần và bật `top_suspect` để xem box đạt điểm cao nhất cùng các lớp dự đoán ở bước 2.

## Bước 4 · Đối chứng và xác minh

**Giả thuyết.** Khi ô cắt được đưa về kích thước đầu vào của RT-DETR, người ở xa chiếm nhiều pixel đầu vào hơn. Ảnh có box nhỏ từ ô cắt nhưng thiếu box khớp ở toàn cảnh vì vậy có thể chứa lỗi mục tiêu thường xuyên hơn mẫu ngẫu nhiên. [Checkpoint RT-DETR-R18](https://huggingface.co/PekingU/rtdetr_r18vd)

**Cách chọn.** Từ cùng kho 400 ảnh, lấy 30 ảnh điểm cao nhất cho `proposed`, phá đồng điểm theo mã ảnh tăng dần. Với `baseline`, dùng `random.Random(243).sample(..., 30)` trên danh sách 400 mã ảnh đã sắp xếp, lấy mẫu không hoàn lại. Hai cách được chạy độc lập và có một ảnh chung. Ảnh này được tính trong mẫu số 30 của mỗi cách. [Danh sách đã chốt và mã SHA-256 của đầu vào](evidence/selection_lock.json)

**Cách xác minh.** Sau khi đã chốt hai danh sách, đối chiếu nhãn người đi bộ chuẩn với các box toàn cảnh có confidence từ 0,30. Một người có nhãn chuẩn cao dưới 40 px được tính là bị bỏ sót nếu IoU cao nhất với các box trên ảnh toàn cảnh dưới 0,50. Giữ cả nhãn bị che hoặc cắt nếu box thỏa điều kiện kích thước. Đơn vị đánh giá là ảnh, mỗi ảnh được tính một lần khi có ít nhất một người thỏa định nghĩa. [Kết quả từng ảnh](evidence/selected.csv) · [Chi tiết đối chiếu từng box nhỏ](evidence/verification.csv)

| Phương pháp | Ảnh chứa lỗi mục tiêu | Tỷ lệ |
| --- | ---: | ---: |
| Ngẫu nhiên | 5/30 | 16,67% |
| Xếp hạng bằng ô cắt | 19/30 | 63,33% |

Với cùng 30 lượt kiểm tra, xếp hạng tìm được thêm 14 ảnh có lỗi trong lần chạy này. Chênh lệch tính từ hai phân số gốc là **+46,67 điểm phần trăm**.

### Ba ảnh để kiểm tra

- **Ca tìm đúng** `c936d348-99cf17b9`. Nhãn chuẩn của người ở xa cao 35,27 px. Box toàn cảnh khớp tốt nhất với nhãn chỉ đạt IoU 0,318. Ô cắt báo nghi vấn với confidence 0,712. [Ảnh minh chứng](evidence/01-proposed-verified.png)
- **Ca cảnh báo nhầm theo nhãn chuẩn** `be3159f3-16212270`. Ô cắt cho điểm 0,697 nhưng ảnh có 0 box người dưới 40 px trong nhãn chuẩn. Ảnh phóng to vẫn khá mờ, nên kết luận này dựa vào nhãn BDD100K. [Ảnh minh chứng](evidence/02-proposed-false-alarm.png)
- **Ca lỗi có điểm 0** `bb3bb8c0-c140b72f`. Nhóm ngẫu nhiên tìm được ảnh đêm có người cao 24,99 px. IoU cao nhất của box toàn cảnh với nhãn chỉ đạt 0,239, nhưng quy tắc ô cắt không tạo được tín hiệu cho ảnh này. [Ảnh minh chứng](evidence/03-baseline-score-zero.png)

### Giới hạn và cách kiểm tra lại

Tỷ lệ trên đo số ảnh có lỗi trong 30 lượt kiểm tra của mỗi cách, trên một kho ảnh, một detector, một bộ ngưỡng và một seed ngẫu nhiên. Các ca người rất nhỏ, ảnh mờ hoặc nhãn thiếu có thể ảnh hưởng kết quả. Bảng này không đo recall toàn kho vì chỉ xác minh các ảnh đã chọn.

1. Kiểm tra mã ảnh, nguồn và quyền trong [manifest](data_manifest.csv). Ba ảnh minh chứng có quyền chia sẻ cho mục đích giáo dục theo [giấy phép đi kèm](BDD100K-LICENSE.rst). Thư mục `verification_only/` được Git bỏ qua để giữ riêng nhãn kho.
2. Đối chiếu [danh sách đã chốt](evidence/selection_lock.json) với [bảng điểm](predictions/missed_scores.csv). Mỗi nhóm có 30 mã ảnh trong cùng kho.
3. Mở ba hình và [bảng kiểm chứng](evidence/verification.csv) để đối chiếu số box nhỏ, IoU và kết quả đúng/sai.

Chạy lại từ thư mục gốc của bài. Lệnh `freeze` chỉ đọc manifest và dự đoán. Lệnh `verify` kiểm tra mã SHA-256 của đầu vào trước khi đọc nhãn.

```powershell
python .\A\verify_selection.py freeze
python .\A\verify_selection.py verify
python .\A\render_evidence.py
```
