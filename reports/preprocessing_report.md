# BÁO CÁO TIỀN XỬ LÝ DỮ LIỆU (B2–B4) — RetailRocket

- Ngưỡng ngắt phiên: 30 phút | min length: 2 | min item interactions: 5 | min visitor interactions: 0

## B2. Xây dựng session
- Đọc events.csv: 2,756,101 dòng (1.9s)
- Session thô (sau khi bỏ item trùng liên tiếp): 1,761,675
  - Độ dài: min=1, median=1, mean=1.41, max=415
  - Session >= 2 event: 263,899
  - Session có transaction: 3,740

## B3. Lọc dữ liệu
- Item: 235,061 → 71,632 (giữ 30.5%)
- Tương tác giữ lại: 894,835 / 2,475,306 (36.2%)
- Session sau lọc: 241,266
- Visitor sau lọc: 198,102
  - Độ dài session: median=2, mean=3.71, max=268
  - Session có transaction: 3,081

## B4. Chia train/val/test theo thời gian
- Event cuối cùng trong dữ liệu: 2015-09-18 02:54:05.961000
- test  = từ 2015-09-11 02:54:05.961000 (7 ngày cuối)
- val   = từ 2015-09-04 02:54:05.961000 đến 2015-09-11 02:54:05.961000 (7 ngày)
- train = trước 2015-09-04 02:54:05.961000
- Số session: train=220,213 | val=11,208 | test=9,845
- Số item xuất hiện trong train: 69,925 / 71,632
- Val pairs : 11,208 (regular=10,754 | cold-target=454)
- Test pairs: 9,845 (regular=9,355 | cold-target=490)
- Test pairs của visitor lạ (cold-start user): 8,931 (90.72%)

## Mappings + dữ liệu cho CF
- mappings.pkl: 71,632 item | 198,102 visitor | 69,925 train item
- cf_train.parquet: 659,050 cặp (visitor, item) có trọng số
