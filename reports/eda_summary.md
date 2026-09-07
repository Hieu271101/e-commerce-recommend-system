# BÁO CÁO PHÂN TÍCH DỮ LIỆU KHÁM PHÁ (EDA) — Dataset RetailRocket

## 1. Tổng quan `events.csv`
(Đọc dữ liệu mất 1.4s)
- Tổng số event: 2,756,101
- Số visitor duy nhất: 1,407,580
- Số item duy nhất: 235,061
- Số transaction: 22,457 (0.81% tổng event)
- Số visitor có giao dịch: 11,719 (0.83% số visitor)

## 2. Phân bố loại hành vi
| Hành vi | Số lượng | Tỷ lệ |
|---|---|---|
| view | 2,664,312 | 96.67% |
| addtocart | 69,332 | 2.52% |
| transaction | 22,457 | 0.81% |
  (đã lưu 01_event_distribution.png)

## 3. Khoảng thời gian dữ liệu
- Từ **2015-05-03 03:00:04.384000** đến **2015-09-18 02:59:47.788000** (khoảng 137 ngày)
  (đã lưu 02_events_per_day.png)
Số event theo giờ trong ngày:
- Giờ 0: 144,303
- Giờ 1: 140,702
- Giờ 2: 145,879
- Giờ 3: 150,860
- Giờ 4: 147,184
- Giờ 5: 119,572
- Giờ 6: 76,972
- Giờ 7: 43,944
- Giờ 8: 25,309
- Giờ 9: 17,909
- Giờ 10: 16,408
- Giờ 11: 20,330
- Giờ 12: 31,486
- Giờ 13: 51,089
- Giờ 14: 81,823
- Giờ 15: 129,092
- Giờ 16: 161,784
- Giờ 17: 179,651
- Giờ 18: 181,200
- Giờ 19: 183,348
- Giờ 20: 187,919
- Giờ 21: 184,297
- Giờ 22: 175,956
- Giờ 23: 159,084
Số event theo thứ trong tuần (0 = Thứ Hai):
- Thứ 0: 439,813
- Thứ 1: 447,077
- Thứ 2: 431,114
- Thứ 3: 418,761
- Thứ 4: 379,699
- Thứ 5: 305,215
- Thứ 6: 334,422

## 4. Top-20 item có nhiều tương tác nhất
  (đã lưu 03_top20_items.png)
- item 187946: 3,412
- item 461686: 2,978
- item 5411: 2,334
- item 370653: 1,854
- item 219512: 1,800
- item 257040: 1,647
- item 298009: 1,642
- item 96924: 1,633
- item 309778: 1,628
- item 384302: 1,608
- item 320130: 1,507
- item 7943: 1,489
- item 111530: 1,447
- item 441668: 1,433
- item 335975: 1,428
- item 234255: 1,307
- item 190000: 1,231
- item 151444: 1,230
- item 37029: 1,227
- item 369447: 1,214

## 5. Phân bố số event mỗi visitor
- Visitor chỉ có 1 event: 1,001,560 (71.15%)
- min=1 | 25%=1 | median=1 | 75%=2 | 90%=3 | 99%=13 | max=7,757
  (đã lưu 04_visitor_longtail.png)

## 6. Độ thưa thớt (sparsity)
- Ma trận user–item: 1,407,580 × 235,061 = 330,867,162,380 ô
- Sparsity = 99.999167% (độ dày đặc chỉ 0.000833%)
- Trung bình mỗi item có 11.7 tương tác, mỗi visitor có 2.0 tương tác

## 7. Session sơ bộ (ngưỡng ngắt phiên 30 phút)
- Số session: 1,761,675
- Độ dài session: min=1, median=1, mean=1.56, 90%=2, max=417
- Session chỉ có 1 event: 1,378,895 (78.27%)
- Session có transaction: 14,297 (0.81%)
(thời gian tính: 2.1s)
  (đã lưu 05_session_length.png)

## 8. Khảo sát `item_properties_part1/2.csv` (thuộc tính sản phẩm)
- Tổng số dòng trong 2 file: 20,275,902
- Số item thuộc events.csv có property: 185,246 / 235,061 (78.81%)
- Số property khác nhau: 1,098
| Property | Số dòng |
|---|---|
| 888 | 1,475,496 |
| 790 | 1,251,428 |
| available | 1,018,663 |
| categoryid | 399,425 |
| 283 | 269,555 |
| 776 | 265,917 |
| 6 | 254,143 |
| 364 | 214,846 |
| 678 | 205,748 |
| 202 | 200,925 |
| 839 | 192,684 |
| 917 | 186,268 |
| 764 | 185,246 |
| 112 | 185,246 |
| 159 | 185,246 |

## 9. Kết luận sơ bộ
- Dữ liệu 2,756,101 tương tác của 1,407,580 visitor trên 235,061 item trong khoảng 137 ngày.
- View chiếm 96.7% — implicit feedback lệch mạnh về view.
- Sparsity 99.9992% → cần lọc item ít tương tác và cơ chế fallback cho cold-start.
- 78% session chỉ có 1 event → session ngắn, mất ngữ cảnh (đúng thách thức 1.2.3).
