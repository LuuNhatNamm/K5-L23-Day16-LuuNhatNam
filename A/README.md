# Day 16 · Đề A · Tìm thêm ảnh có người nhỏ bị bỏ sót

Tìm thêm ảnh chứa người nhỏ mà mô hình đã bỏ sót. So sánh cách tìm của nhóm với chọn ngẫu nhiên. Đây là bài làm theo nhóm.

## Nộp bài theo 4 bước

1. Sao chép cả thư mục mẫu của đề A. Giữ nguyên tên tệp và tiêu đề cột CSV.
2. Mở `submission.json`. Điền mã nhóm vào `group_id` và cấu hình thử nghiệm vào mục `protocol`. Giữ nguyên `schema` và `track`. Đổi `status` thành `completed` nếu đã hoàn thành, hoặc `partial` nếu nộp phần đã làm. Với bài chạy lỗi, ghi bước lỗi, log và hướng sửa trong báo cáo.
3. Điền `data_manifest.csv` và các bảng trong `evidence/` rồi lưu CSV dạng UTF-8. Hoàn thành phần **Khung báo cáo nộp bài** bên dưới.
4. Chuẩn bị một link repo hoặc notebook mà người chấm có quyền xem. Đặt README, JSON và CSV cùng bài nộp. Nếu dùng notebook, đính kèm hoặc liên kết tới các tệp minh chứng từ notebook. Xem thông báo của Lab Coach về kênh nộp, thời hạn và ai cần gửi link.

## Cách làm và ghi kết quả

- Trong `protocol.target_failure`, định nghĩa người nhỏ và thế nào là một ca bỏ sót. Nếu dùng mô hình phát hiện, ghi phiên bản, ngưỡng tin cậy và ngưỡng IoU (độ chồng giữa hai khung bao) dùng để xác minh.
- Chọn cùng `K` ảnh từ cùng kho ứng viên cho hai cách. Dùng chọn ngẫu nhiên làm đối chứng. Tách tập dùng để phát triển phương pháp khỏi kho ứng viên. Nếu giả lập kho chưa gán nhãn, chỉ mở nhãn sau khi đã chốt danh sách.
- Điền `evidence/selected.csv`. Đặt `method=baseline` cho chọn ngẫu nhiên và `method=proposed` cho cách của nhóm. Đánh `rank` từ 1 đến `K` riêng cho mỗi cách. `verified=true` khi ảnh có lỗi mục tiêu đã xác minh, `false` khi đã kiểm và ảnh không có lỗi đó.
- Báo tỷ lệ ảnh có lỗi mục tiêu cho từng cách và mức chênh theo điểm phần trăm. Nếu đối chứng bằng 0, chỉ báo chênh lệch. Minh họa ít nhất **3 ảnh** đúng hoặc sai bằng tư liệu được phép chia sẻ.

## Các cột dễ nhầm

| Trường | Cách điền |
| --- | --- |
| `group_id` | Trong `submission.json` là mã **nhóm học viên**. Trong `data_manifest.csv` là mã **cảnh, chuyến, phiên thu hoặc người tham gia** dùng để gom mẫu liên quan. Dùng `unknown` khi chưa xác định. |
| `sample_id`, `source_item_id` | `sample_id` là mã nhóm đặt để nối manifest với các bảng minh chứng. `source_item_id` là mã mẫu tại nguồn. |
| `role` | `train` = huấn luyện, `dev` = phát triển, `pool` = kho ứng viên hoặc nguồn đang phân tích, `test` = kiểm tra độc lập, `excluded` = loại khỏi thử nghiệm. Mẫu trong danh sách đã chọn phải thuộc `pool`. Tách các nhóm mẫu liên quan khi chúng thuộc những tập cần độc lập. |
| Quyền sử dụng | Ghi nguồn, URL, giấy phép hoặc điều khoản dùng, mục đích dùng, ngày và người kiểm quyền. `rights_status` dùng `allowed`, `review` hoặc `blocked`. `share_allowed` dùng `yes`, `no` hoặc `review`. Đưa mẫu chưa rõ quyền dùng vào `excluded`. Chỉ chia sẻ tư liệu gốc khi có quyền chia sẻ. |
| `seed`, `reference` | `seed` là số nguyên để có thể lặp lại lựa chọn ngẫu nhiên. Dùng `null` cho cách chạy tất định. `reference` ghi vị trí bằng chứng đã kiểm trong báo cáo hoặc tệp được phép chia sẻ. Các cờ trong CSV dùng `true` hoặc `false`. |

## Ví dụ điền mẫu

Các ID, số liệu và nguồn dưới đây là dữ liệu giả lập. Khi nộp, thay bằng dữ liệu của nhóm.

`submission.json`

```json
{
  "schema": "day16-codex-v1",
  "group_id": "NHOM-DEMO",
  "track": "A",
  "status": "completed",
  "protocol": {
    "pool": "kho-demo-v1",
    "evaluation_unit": "image",
    "baseline": {
      "name": "Lấy mẫu ngẫu nhiên",
      "seed": 16
    },
    "proposed": {
      "name": "Tìm ảnh tương tự",
      "seed": null
    },
    "split_rule": "Tách tập dev khỏi kho ứng viên theo cảnh.",
    "verification_rule": "Đối chiếu nhãn gốc và dự đoán sau khi khóa danh sách. Ngưỡng tin cậy 0,30 và IoU 0,50.",
    "k": 2,
    "target_failure": "Ảnh có ít nhất một người cao dưới 32 px mà detector bỏ sót."
  }
}
```

`data_manifest.csv` minh họa một dòng. Thêm một dòng cho mỗi mẫu dùng trong các bảng minh chứng.

```csv
sample_id,source_name,source_url,source_version,source_item_id,access_date,license_ref,rights_status,approved_use,rights_checked_on,rights_checked_by,share_allowed,transformations,checksum,role,group_id
img-01,DuLieuDemo,https://example.org/day16-demo,v1,goc-01,2026-11-29,Giay-phep-demo,allowed,lab,2026-11-29,Nguoi-kiem-demo,no,none,,pool,scene-01
```

`evidence/selected.csv`

```csv
method,rank,sample_id,verified,reference
baseline,1,img-02,false,README.md
baseline,2,img-03,false,README.md
proposed,1,img-01,true,README.md
proposed,2,img-02,false,README.md
```

Kết quả ví dụ: đối chứng 0/2, cách của nhóm 1/2, chênh lệch **+50 điểm phần trăm**.

## Khung báo cáo nộp bài

Điền nội dung thật dưới từng mục sau.

### Vấn đề và nghiên cứu

[Nêu phạm vi, giả thuyết, ít nhất một tài liệu kỹ thuật đáng tin cậy đã đọc và lý do chọn phương pháp.]

### Dữ liệu và quyền sử dụng

[Nêu lý do chọn dữ liệu, cách chia tập, số mẫu hoặc số cảnh và những giới hạn. Ghi quyền của dữ liệu, nhãn và mô hình nếu dùng. Nếu tự thu dữ liệu, mô tả cách xin đồng ý, bảo vệ người tham gia và giới hạn quyền xem. Ghi rõ nguồn nếu dùng dữ liệu diễn cảnh hoặc mô phỏng.]

### Cài đặt và chạy lại

[Ghi phiên bản thư viện, lệnh hoặc thứ tự ô notebook, cấu hình và một bước có thể chạy lại khi demo.]

### Đối chứng và kết quả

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

[Bảng kết quả từng ảnh](evidence/selected.csv) · [Danh sách đã chốt](../16/evidence/selection_lock.json) · [Đối chiếu box và IoU](../16/evidence/verification.csv) · [Ảnh minh chứng](../16/Tong-quan-De-A.html#minh-chung)

#### Chỉ số benchmark

| Chỉ số | Đối chứng ngẫu nhiên | Xếp hạng bằng ô cắt |
| --- | ---: | ---: |
| Tỷ lệ ảnh đã chọn có lỗi ở ngân sách 30 ảnh | 5/30 = 16,67% | 19/30 = 63,33% |
| Ảnh đã chọn không có lỗi mục tiêu | 25/30 = 83,33% | 11/30 = 36,67% |
| Box người nhỏ trong nhãn chuẩn của các ảnh đã chọn | 26 | 72 |
| Box người nhỏ bị bỏ sót trong các ảnh đã chọn | 24 | 63 |

Với cách xếp hạng, tỷ lệ 19/30 là **Precision@30**, tức số ảnh có lỗi trong 30 ảnh đứng đầu chia cho 30. Kết quả cao gấp **3,80 lần** tỷ lệ của mẫu ngẫu nhiên trong lần chạy này. Hai dòng về box đếm theo từng danh sách. Mục tiêu của benchmark vẫn là số **ảnh** có lỗi trên cùng ngân sách kiểm tra.

#### Chi phí chạy mô hình trên CPU

Đo cả hai chế độ trên cùng **12 ảnh `dev`**, lấy theo seed `245`, sau 2 ảnh khởi động mỗi chế độ. Máy dùng Intel Core i5-11400H và PyTorch CPU với 6 luồng tính toán. Thời gian gồm đọc JPEG, tiền xử lý, suy luận và hậu xử lý. Tải mô hình một lần trước khi bấm giờ. P90 là mốc thời gian mà khoảng 90% lượt đo hoàn thành trong hoặc dưới mốc đó.

| Chế độ | Trung bình (ms/ảnh) | Trung vị (ms/ảnh) | P90 (ms/ảnh) | Ảnh/giây |
| --- | ---: | ---: | ---: | ---: |
| Chỉ ảnh toàn cảnh | 394,1 | 401,2 | 413,7 | 2,54 |
| Ảnh toàn cảnh và 4 ô cắt | 2.034,6 | 2.028,4 | 2.153,6 | 0,49 |

Trên mẫu này, thêm bốn ô cắt làm thời gian trung bình tăng **5,16 lần**. Kết quả thời gian phụ thuộc máy và tải hệ thống. Recall toàn kho, F1 và mAP cần một bộ đánh giá khác với nhãn được kiểm tra đầy đủ.

Chạy lại từ thư mục gốc bằng `python .\16\benchmark_day16.py`. [Số đo từng ảnh và cấu hình benchmark](../16/evidence/benchmark.json)

### Phân tích lỗi và bước tiếp theo

[Mô tả ít nhất một ca sai hoặc một giới hạn của phương pháp. Nêu cách xử lý hoặc cách kiểm chứng tiếp.]

### Demo và đóng góp

[Ghi mỗi thành viên làm gì, bước đã demo và lời giải thích một ca sai. Nếu có thử thách bổ sung, dẫn tới phần minh chứng.]
