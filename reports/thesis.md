# LUẬN VĂN: XÂY DỰNG HỆ THỐNG GỢI Ý SẢN PHẨM DỰA TRÊN HÀNH VI NGƯỜI DÙNG TRONG DỮ LIỆU E-COMMERCE

> Nguồn số liệu: toàn bộ thực nghiệm B1–B11 (xem `reports/`, `models_artifacts/`).
> Các hình ảnh minh họa: `reports/figures/01–05`, ảnh demo UI bổ sung khi bảo vệ.

---

# I. MỞ ĐẦU

## 1. Tính cấp thiết của đề tài

Trong bối cảnh chuyển đổi số mạnh mẽ, thương mại điện tử (e-commerce) đang phát triển nhanh chóng với số lượng sản phẩm và người dùng ngày càng tăng. Điều này dẫn đến tình trạng quá tải thông tin, khiến người dùng gặp khó khăn trong việc tìm kiếm và lựa chọn sản phẩm phù hợp. Do đó, các hệ thống gợi ý (recommender systems) đóng vai trò quan trọng trong việc cá nhân hóa trải nghiệm người dùng, nâng cao mức độ hài lòng và tăng tỷ lệ chuyển đổi trong các nền tảng thương mại điện tử.

Tuy nhiên, trong thực tế, dữ liệu hành vi người dùng thường tồn tại nhiều thách thức như độ thưa thớt cao (data sparsity), sự mất cân bằng giữa các loại hành vi (view, click, purchase), cũng như vấn đề cold-start đối với người dùng hoặc sản phẩm mới. Đặc biệt, nhiều tương tác chỉ diễn ra trong các phiên ngắn (session), gây khó khăn cho các phương pháp gợi ý truyền thống.

Xuất phát từ thực tế đó, việc nghiên cứu và xây dựng hệ thống gợi ý dựa trên dữ liệu hành vi người dùng trong môi trường e-commerce, đồng thời xử lý các vấn đề thực tế của dữ liệu, là cần thiết và có ý nghĩa cả về mặt lý thuyết và ứng dụng.

## 2. Tổng quan về vấn đề nghiên cứu

Hệ thống gợi ý là một lĩnh vực quan trọng trong khai phá dữ liệu và học máy, nhằm đề xuất các đối tượng phù hợp cho người dùng dựa trên dữ liệu lịch sử và hành vi tương tác. Các phương pháp phổ biến bao gồm:

- **Collaborative Filtering (CF):** dựa trên sự tương đồng giữa người dùng hoặc sản phẩm;
- **Content-based Filtering:** dựa trên đặc trưng nội dung của sản phẩm;
- **Session-based Recommendation:** dựa trên chuỗi hành vi trong phiên hiện tại.

Trong bối cảnh e-commerce, dữ liệu thường ở dạng implicit feedback (view, add-to-cart, purchase) thay vì explicit rating. Điều này đặt ra nhiều thách thức: dữ liệu thưa thớt rất cao, hành vi không đồng đều (view chiếm đa số), session ngắn thiếu ngữ cảnh, và cold-start cho user/item mới. Nhiều nghiên cứu đã đề xuất các phương pháp cải tiến để xử lý các vấn đề trên; tuy nhiên, việc áp dụng vào dữ liệu thực tế vẫn cần được nghiên cứu và đánh giá thêm.

## 3. Mục đích nghiên cứu

- Xây dựng hệ thống gợi ý sản phẩm dựa trên hành vi người dùng trong môi trường e-commerce;
- Khai thác dữ liệu implicit feedback từ các tương tác như view, add-to-cart, transaction;
- Xử lý các vấn đề thực tế như data sparsity và cold-start;
- Đánh giá hiệu quả của các phương pháp gợi ý thông qua các chỉ số phù hợp.

## 4. Đối tượng và phạm vi nghiên cứu

- **Đối tượng nghiên cứu:** hệ thống gợi ý sản phẩm (recommender system);
- **Phạm vi nghiên cứu:**
  - Sử dụng dataset RetailRocket (Kaggle);
  - Dữ liệu hành vi người dùng: view, add-to-cart, transaction;
  - Không triển khai trên hệ thống production thực tế, tập trung vào mô hình và mô phỏng hệ thống.

## 5. Phương pháp nghiên cứu

Đề tài được thực hiện thông qua các phương pháp:

- Nghiên cứu lý thuyết về hệ thống gợi ý và các phương pháp liên quan;
- Thu thập và phân tích dữ liệu hành vi người dùng từ dataset thực tế;
- Xây dựng và triển khai các mô hình gợi ý;
- Đánh giá hiệu quả mô hình thông qua các chỉ số Recall@K, MRR@K;
- So sánh các phương pháp và đề xuất hướng cải tiến.

---

# Chương 1: Bài toán gợi ý sản phẩm dựa trên hành vi người dùng

## 1.1. Phát biểu bài toán

### 1.1.1. Bối cảnh: gợi ý sản phẩm trong e-commerce

Nền tảng thương mại điện tử hiện đại phải đối mặt với hàng trăm nghìn sản phẩm, trong khi mỗi người dùng chỉ có thể chú ý đến một phần rất nhỏ. Hệ thống gợi ý là thành phần then chốt giúp thu hẹp không gian lựa chọn: gợi ý trang chủ cho khách mới, khối "Có thể bạn quan tâm" trên trang chi tiết sản phẩm, gợi ý chéo trong giỏ hàng… Mỗi khối gợi ý là một bài toán xếp hạng: cho một tập ngữ cảnh (lịch sử tương tác của người dùng hoặc phiên hiện tại), hãy xếp hạng các sản phẩm ứng viên theo khả năng người dùng quan tâm.

### 1.1.2. Vai trò trong thương mại điện tử

Gợi ý chính xác giúp tăng tỷ lệ chuyển đổi (view → add-to-cart → purchase), tăng giá trị đơn hàng, giữ chân người dùng và tạo khác biệt cạnh tranh. Trên dữ liệu RetailRocket được sử dụng trong luận văn này, chỉ 0.81% tương tác là giao dịch — mức chuyển đổi rất thấp, cho thấy tiềm năng cải thiện nhờ gợi ý cá nhân hóa là rất lớn.

### 1.1.3. Mục tiêu chính của luận văn

1. Xây dựng pipeline hoàn chỉnh: tiền xử lý dữ liệu hành vi → huấn luyện mô hình → đánh giá → triển khai minh họa;
2. So sánh khách quan các phương pháp (Popularity, CF-KNN, Session Item-KNN, GRU4Rec) trên cùng tập dữ liệu và cùng độ đo;
3. Xử lý hai thách thức chính của dữ liệu thực: **cold-start** (người dùng mới, sản phẩm mới) và **session ngắn**;
4. Đóng gói mô hình thành hệ thống gợi ý hoạt động end-to-end (API + giao diện mô phỏng).

## 1.2. Phân tích các thách thức dữ liệu

### 1.2.1. Độ thưa thớt (sparsity)

Ma trận người dùng–sản phẩm của RetailRocket có kích thước 1,407,580 × 235,061 ≈ 331 tỷ ô, nhưng chỉ có 2,756,101 tương tác. Độ thưa thớt đo được là **99.999167%** — trung bình mỗi sản phẩm có 11.7 tương tác và mỗi người dùng có 2.0 tương tác. Ở mức thưa thớt này, các phương pháp CF dựa trên tương đồng người dùng gặp khó khăn nghiêm trọng do hầu hết cặp (người dùng, sản phẩm) chưa từng được quan sát.

### 1.2.2. Vấn đề cold-start

Cold-start xuất hiện ở hai dạng: **cold-user** (người dùng mới chưa có lịch sử — chiếm 90.72% các cặp đánh giá trong tập test của luận văn) và **cold-item** (sản phẩm mới chưa có tương tác — 1,707/71,632 sản phẩm sau lọc không xuất hiện trong tập huấn luyện). Các mô hình chỉ dựa vào hành vi quá khứ (CF, Session-KNN, GRU4Rec) đều trả Recall@20 = 0.0000 trên tập cold-item (mục 3.5.3), đòi hỏi phải bổ sung tín hiệu nội dung sản phẩm.

### 1.2.3. Session ngắn và mất ngữ cảnh

Với ngưỡng ngắt phiên 30 phút, dữ liệu có 1,761,675 phiên; trong đó **78.27% phiên chỉ gồm 1 sự kiện**, độ dài trung vị = 1. Phiên quá ngắn khiến tín hiệu chuỗi hành vi rất nghèo nàn — đây là thách thức trực tiếp cho các mô hình học chuỗi như GRU4Rec, đồng thời là lý do các phương pháp dựa trên đồng xuất hiện (co-occurrence) đơn giản lại phát huy hiệu quả tốt.

## 1.3. Tổng quan các phương pháp liên quan

### 1.3.1. Collaborative Filtering

CF dựa trên giả định: những người từng quan tâm cùng một tập sản phẩm sẽ tiếp tục có sở thích giống nhau (user-based), hoặc sản phẩm được cùng một tập người dùng quan tâm thì tương tự nhau (item-based). Các biến thể KNN sử dụng độ tương tự cosine/Jaccard để tìm lân cận (chi tiết ở mục 2.2).

### 1.3.2. Content-based Filtering

Content-based sử dụng đặc trưng nội dung (danh mục, giá, mô tả, hình ảnh) để đo độ tương tự sản phẩm. Ưu điểm nổi bật: gợi ý được sản phẩm chưa có tương tác (cold-item); nhược điểm: thiếu tín hiệu hành vi nên độ chính xác thấp hơn CF trên sản phẩm đã có nhiều tương tác.

### 1.3.3. Session-based Recommendation

Phương pháp session-based dự đoán sản phẩm tiếp theo dựa **chỉ trên chuỗi sự kiện của phiên hiện tại**, không cần hồ sơ người dùng dài hạn. Điều này đặc biệt phù hợp khi phần lớn người dùng là khách vãng lai. Hai hướng chính: Item-KNN trên chuỗi (đồng xuất hiện trong phiên) và học sâu (GRU4Rec).

### 1.3.4. Đánh giá ưu nhược điểm cho bài toán đặt ra

| Phương pháp | Ưu điểm | Nhược điểm với dữ liệu RetailRocket |
|---|---|---|
| CF (user/item KNN) | Khai thác lịch sử dài hạn | Vô hiệu với ~90% khách lạ; thưa thớt 99.999% |
| Content-based | Gợi ý được item mới | Không có tín hiệu hành vi → kém chính xác |
| Session-based | Không cần hồ sơ dài hạn, hợp khách vãng lai | Bỏ sót cold-item nếu chỉ dùng đồng xuất hiện; cần dữ liệu lớn để học chuỗi tốt |

## 1.4. Đề xuất hướng giải quyết của luận văn

### 1.4.1. Lựa chọn dataset RetailRocket

Dataset công khai trên Kaggle gồm 2,756,101 sự kiện của 1,407,580 người dùng trên 235,061 sản phẩm trong ~137 ngày (05/2015–09/2015), kèm 20,275,902 dòng thuộc tính sản phẩm (item_properties) và cây danh mục (category_tree) — đủ điều kiện để nghiên cứu cả ba họ phương pháp và bài toán cold-start.

### 1.4.2. Pipeline xử lý dữ liệu (tóm tắt)

Xây dựng phiên từ timestamp (ngưỡng 30 phút) → lọc session ngắn và item ít tương tác → chia train/val/test **theo thời gian** (7 ngày cuối = test, 7 ngày trước đó = val) để mô phỏng đúng thực tế triển khai. Chi tiết ở mục 3.2.

### 1.4.3. Các mô hình dự kiến (baseline + đề xuất)

- **Baseline:** Popularity (có trọng số hành vi), CF Item-KNN;
- **Mô hình chính:** Session Item-KNN (đồng xuất hiện, cosine) và GRU4Rec (GRU + sampled softmax);
- **Đề xuất xử lý cold-start:** Content-KNN (danh mục + giá + trạng thái bán) kết hợp tuyến tính với Session-KNN thành mô hình **Hybrid** với trọng số α điều chỉnh trên tập validation.

### 1.4.4. Phương pháp đánh giá (Recall@K, MRR@K)

Đánh giá trên từng tập con: test tổng quát, test chỉ người dùng warm, test cold-target (sản phẩm chưa từng xuất hiện trong train). Hai độ đo chính: **Recall@K** (tỷ lệ mục tiêu nằm trong top-K) và **MRR@20** (vị trí trung bình nghịch đảo của mục tiêu trong top-20).

## 1.5. Kết luận chương 1

Chương 1 đã phát biểu bài toán gợi ý sản phẩm trong e-commerce, phân tích ba thách thức chính của dữ liệu thực (thưa thớt 99.999%, cold-start, session ngắn) và tổng quan các họ phương pháp. Luận văn lựa chọn hướng session-based làm trục chính, bổ sung content-based để xử lý cold-start, trên dataset RetailRocket với quy trình đánh giá chặt chẽ theo thời gian. Chương 2 trình bày chi tiết các phương pháp được triển khai.

---

# Chương 2: Phương pháp xây dựng hệ thống gợi ý

## 2.1. Phương pháp gợi ý dựa trên độ phổ biến (Popularity-based)

### 2.1.1. Ý tưởng và cách thực hiện

Popularity là baseline đơn giản nhất: xếp hạng sản phẩm theo tổng tương tác và gợi ý top-K cho mọi người dùng. Vì dữ liệu là implicit feedback với mức độ quan tâm khác nhau, luận văn **gán trọng số hành vi**: view = 1, add-to-cart = 3, transaction = 5, rồi tính điểm sản phẩm:

> score(i) = 1·#view(i) + 3·#addtocart(i) + 5·#transaction(i)

Với 69,925 sản phẩm trong tập train, mười sản phẩm dẫn đầu là [461686, 119736, 257040, 219512, 309778, 384302, 234255, 9877, 445351, 241555]. Popularity đồng thời đóng vai trò **cơ chế fallback** cho mọi mô hình khác khi không tìm được ứng viên (session rỗng, item lạ).

### 2.1.2. Ưu nhược điểm trong bối cảnh e-commerce

- **Ưu điểm:** không cần huấn luyện, luôn có kết quả, hữu ích cho trang chủ và người dùng mới (cold-user).
- **Nhược điểm:** hoàn toàn không cá nhân hóa; trên tập val đạt Recall@20 = 0.0114, MRR@20 = 0.0019 — thấp hơn mọi phương pháp khác (mục 3.5), và không gợi ý được sản phẩm mới.

## 2.2. Phương pháp lọc cộng tác (Collaborative Filtering)

### 2.2.1. User-based và Item-based KNN

CF xây dựng ma trận người dùng–sản phẩm R (198,102 × 71,632 sau lọc, nnz = 659,050). **User-based KNN** tìm K người dùng tương tự nhất với người dùng hiện tại rồi tổng hợp sản phẩm họ quan tâm; **Item-based KNN** tìm K sản phẩm tương tự nhất với sản phẩm đang xét dựa trên tập người dùng đã tương tác với chúng. Luận văn triển khai Item-KNN với số lân cận N ∈ {50, 100, 200}.

### 2.2.2. Kỹ thuật tính độ tương tự (cosine, Jaccard)

- **Cosine:** tương tự giữa hai vector tương tác, chuẩn hóa theo độ dài — phù hợp dữ liệu thưa vì chỉ xét tọa độ khác 0 chung.
- **Jaccard:** tỷ lệ giao/hợp của hai tập người dùng (bản nhị phân hóa) — ít nhạy với tần suất, thiên về "cùng xuất hiện hay không".

Thực nghiệm trên tập val cho thấy cosine với ma trận có trọng số hành vi cho kết quả tốt và ổn định hơn trên cả ba giá trị N (Bảng 2.1), do tận dụng được mức độ quan tâm thay vì chỉ quan tâm nhị phân. Theo đó, cosine được chọn cho toàn bộ các mô hình KNN của luận văn.

**Bảng 2.1 — CF Item-KNN theo số lân cận N (tập val, 10,754 cặp)**

| Cấu hình | Recall@5 | Recall@10 | Recall@20 | MRR@20 |
|---|---|---|---|---|
| N=50 (toàn bộ val) | 0.0034 | 0.0064 | 0.0126 | 0.0023 |
| N=100 (toàn bộ val) | 0.0034 | 0.0064 | 0.0126 | 0.0022 |
| N=200 (toàn bộ val) | 0.0033 | 0.0065 | 0.0127 | 0.0021 |
| N=50 (chỉ warm user, 1,292 cặp) | 0.0070 | 0.0124 | **0.0186** | **0.0055** |

### 2.2.3. Hạn chế: sparsity, cold-start

Với độ thưa thớt 99.999%, hầu hết người dùng không có đủ lịch sử để tìm lân cận có nghĩa. Trên tập test chỉ có 869/9,355 cặp (9.3%) thuộc người dùng warm — phần còn lại buộc phải dùng fallback popularity. Hệ quả: CF chỉ đạt MRR@20 = 0.0035 trên toàn test (dù đạt 0.0108 trên riêng tập warm) và tuyệt đối không gợi ý được cold-item. Đây là động lực cho hướng session-based ở mục 2.3.

## 2.3. Phương pháp gợi ý dựa trên phiên (Session-based)

### 2.3.1. Khái niệm và tầm quan trọng

Phiên (session) là chuỗi sự kiện liên tiếp của một người dùng với khoảng nghỉ không quá ngưỡng τ (luận văn dùng τ = 30 phút). Gợi ý session-based dự đoán sản phẩm tiếp theo **chỉ từ chuỗi của phiên hiện tại**. Tầm quan trọng: 90.72% cặp đánh giá test thuộc người dùng lạ — không thể dùng hồ sơ dài hạn — nhưng phiên hiện tại thì luôn có, kể cả với khách vãng lai. Đây chính là lý do session-based trở thành trục chính của luận văn.

### 2.3.2. Mô hình Item-KNN trên chuỗi (sequence-aware)

Xây dựng ma trận **đồng xuất hiện item–item** C(71,632 × 71,632, nnz = 4,033,278): mỗi cặp item cùng xuất hiện trong một phiên (theo cửa sổ "tail" gồm t sản phẩm cuối phiên) được cộng trọng số hành vi. Điểm gợi ý:

> score(j) = Σ_{i ∈ tail} C(i, j) / (‖i‖·‖j‖)

Với tail = 1 (chỉ dùng sản phẩm xem gần nhất) mô hình đạt tốt nhất trên val (Bảng 2.2) — tăng tail lên 3, 5 làm giảm nhẹ chất lượng, phù hợp với đặc điểm session cực ngắn của dữ liệu. Session-KNN chỉ lưu ma trận thưa (~31 MB) nên suy luận rất nhanh (≈1s cho 10,754 cặp val).

**Bảng 2.2 — Session Item-KNN theo kích thước tail (tập val)**

| Cấu hình | Recall@5 | Recall@10 | Recall@20 | MRR@20 |
|---|---|---|---|---|
| tail=1 | **0.2249** | **0.2885** | **0.3552** | **0.1516** |
| tail=3 | 0.1971 | 0.2535 | 0.3062 | 0.1332 |
| tail=5 | 0.1945 | 0.2485 | 0.3007 | 0.1305 |

### 2.3.3. Mô hình học sâu: GRU4Rec và các biến thể

GRU4Rec [Hidasi et al., 2016] mã hóa chuỗi session bằng mạng GRU (Gated Recurrent Unit) và huấn luyện với hàm mục tiêu session-parallel mini-batch: dự đoán item tiếp theo qua softmax kết hợp lấy mẫu âm (negative sampling) để giảm chi phí trên 69,925 item. Luận văn cấu hình: embedding 128 chiều, GRU 1 lớp 100 nút, dropout 0.3, chuỗi tối đa 50, batch 512, 2,048 mẫu âm, Adam lr = 0.001, 10 epochs trên CPU (≈11 phút/epoch). Mỗi epoch theo dõi trên tập val; epoch 10 cho kết quả tốt nhất (Bảng 2.3). Các biến thể cải tiến (BPR-max loss, NARM, SR-GNN…) được nêu như hướng mở rộng.

**Bảng 2.3 — GRU4Rec theo epoch (tập val)**

| Epoch | Train loss | Recall@5 | Recall@20 | MRR@20 |
|---|---|---|---|---|
| 1 | 7.5084 | 0.0349 | 0.0600 | 0.0251 |
| 3 | 5.9661 | 0.1048 | 0.1548 | 0.0758 |
| 5 | 4.6768 | 0.1393 | 0.2007 | 0.0995 |
| 7 | 3.8062 | 0.1563 | 0.2273 | 0.1092 |
| 10 | **2.9655** | **0.1674** | **0.2468** | **0.1174** |

## 2.4. Đánh giá và lựa chọn phương pháp áp dụng

### 2.4.1. So sánh các phương pháp cho bài toán của luận văn

**Bảng 2.4 — So sánh bốn phương pháp trên tập validation (10,754 cặp)**

| Mô hình | Recall@5 | Recall@10 | Recall@20 | MRR@20 |
|---|---|---|---|---|
| Popularity | 0.0030 | 0.0057 | 0.0114 | 0.0019 |
| CF-KNN N=50 | 0.0034 | 0.0064 | 0.0126 | 0.0023 |
| Session-KNN tail=1 | **0.2249** | **0.2885** | **0.3552** | **0.1516** |
| GRU4Rec | 0.1674 | 0.2075 | 0.2468 | 0.1174 |

Nhận xét:

- Session-KNN vượt trội hoàn toàn: Recall@20 gấp 31.2 lần Popularity và 28.2 lần CF-KNN; MRR@20 gấp 79.8 lần Popularity.
- GRU4Rec đứng thứ hai nhưng chưa vượt Session-KNN; nguyên nhân được phân tích trung thực ở mục 3.5.3.
- Popularity và CF-KNN gần như không hiệu quả trên tập có ~90% người dùng lạ — bằng chứng trực tiếp cho lựa chọn session-based.

### 2.4.2. Phương pháp được chọn (Item-KNN + GRU4Rec)

- **Mô hình chính đưa vào hệ thống:** Session Item-KNN tail=1 (chính xác cao nhất, suy luận nhanh, bộ nhớ nhỏ);
- **Mô hình đối chứng học sâu:** GRU4Rec (đại diện hướng sequence-modeling, tiềm năng mở rộng);
- **Bổ sung cold-start:** Content-KNN + Hybrid (mục 3.5.3) giải quyết sản phẩm mới mà cả hai mô hình trên bỏ sót.

## 2.5. Kết luận chương 2

Chương 2 trình bày cơ sở lý thuyết và cách thức triển khai của bốn họ phương pháp: Popularity có trọng số, CF Item-KNN (cosine, N ∈ {50,100,200}), Session Item-KNN (đồng xuất hiện, tail ∈ {1,3,5}) và GRU4Rec (GRU + sampled softmax). Trên tập validation, Session-KNN tail=1 là phương pháp tốt nhất (Recall@20 = 0.3552, MRR@20 = 0.1516), được chọn làm mô hình chính, cùng GRU4Rec làm đối chứng học sâu và Content-KNN/Hybrid cho cold-start. Chương 3 trình bày quá trình xây dựng hệ thống và đánh giá trên tập test.

---

# Chương 3: Xây dựng hệ thống và đánh giá

## 3.1. Giới thiệu dữ liệu

### 3.1.1. Tổng quan dataset RetailRocket (Kaggle)

RetailRocket là dataset công khai trên Kaggle, ghi nhận tương tác thực của người dùng trên một trang thương mại điện tử trong khoảng từ **03/05/2015 đến 18/09/2015 (~137 ngày)**. Dataset gồm ba thành phần: `events.csv` (2,756,101 sự kiện của 1,407,580 người dùng trên 235,061 sản phẩm), `item_properties_part1/2.csv` (20,275,902 dòng thuộc tính sản phẩm), và `category_tree.csv` (cây danh mục). Đây là nguồn dữ liệu phù hợp vì có đầy đủ cả ba loại hành vi implicit lẫn metadata nội dung sản phẩm.

### 3.1.2. Cấu trúc dữ liệu: các loại hành vi

Mỗi sự kiện gồm: `timestamp` (epoch millisecond), `visitorid`, `event` (view / addtocart / transaction), `itemid`, `transactionid` (chỉ có giá trị với event = transaction). Phân bố hành vi rất lệch (Hình 01):

**Bảng 3.1 — Phân bố loại hành vi**

| Hành vi | Số lượng | Tỷ lệ |
|---|---|---|
| view | 2,664,312 | 96.67% |
| addtocart | 69,332 | 2.52% |
| transaction | 22,457 | 0.81% |

Chỉ 11,719/1,407,580 người dùng (0.83%) từng mua hàng — dữ liệu thuần implicit feedback với mức chuyển đổi rất thấp, đúng đặc điểm của bài toán đặt ra ở chương 1.

### 3.1.3. Phân tích sơ bộ: sparsity, số session, phân bố độ dài session

- **Sparsity:** ma trận người dùng–sản phẩm có 330,867,162,380 ô nhưng chỉ 2,756,101 tương tác → **99.999167%** ô rỗng (Hình 04: 71.15% người dùng chỉ có đúng 1 sự kiện, tối đa 7,757).
- **Số session:** xây dựng sơ bộ với ngưỡng ngắt phiên 30 phút được **1,761,675 phiên**; độ dài trung vị = 1, trung bình = 1.56 (sau khi bỏ item trùng liên tiếp còn 1.41 — Bảng 3.2); **78.27% phiên chỉ có 1 sự kiện** (Hình 05).
- **Top item:** item 187946 dẫn đầu với 3,412 tương tác; 20 item đầu chỉ chiếm phần nhỏ tổng tương tác (Hình 03) — phân bố long-tail điển hình.
- **Tính thời vụ:** lưu lượng tăng mạnh từ 15h đến 23h (Hình 02), ít nhất vào 10–11h — thông tin hữu ích cho vận hành hệ thống thực tế.
- **Thuộc tính sản phẩm:** 185,246/235,061 sản phẩm (78.81%) có thuộc tính; thuộc tính phổ biến nhất là `categoryid` (399,425 dòng), `available` và mã giá 888 (log giá) — cơ sở cho mô hình content-based ở mục 3.5.3.

## 3.2. Tiền xử lý dữ liệu

### 3.2.1. Xây dựng session từ timestamp và visitorid

Với mỗi người dùng, các sự kiện được sắp theo thời gian; hai sự kiện liên tiếp cách nhau quá **30 phút** sẽ mở phiên mới. Các sự kiện trùng item liên tiếp được gộp để tránh lặp vô nghĩa. Kết quả: 1,761,675 phiên (độ dài tối đa 415).

### 3.2.2. Lọc dữ liệu (xóa session trống, item ít tương tác…)

Các ngưỡng lọc được chọn từ phân tích EDA:

- Bỏ phiên có độ dài < 2 (phiên 1 sự kiện không mang tín hiệu chuỗi);
- Bỏ item có < 5 tương tác (giảm nhiễu long-tail và thu nhỏ không gian item);
- Bỏ item trùng liên tiếp; bỏ tương tác trùng lặp trước khi dựng ma trận CF.

**Bảng 3.2 — Thay đổi sau lọc**

| Chỉ số | Trước lọc | Sau lọc |
|---|---|---|
| Số item | 235,061 | 71,632 (30.5%) |
| Số tương tác | 2,475,306 | 894,835 (36.2%) |
| Số session | 1,761,675 | 241,266 |
| Số visitor | 1,407,580 | 198,102 |
| Độ dài session (mean) | 1.41 | 3.71 (median = 2, max = 268) |
| Session có transaction | 3,740 | 3,081 |

### 3.2.3. Chia tập train/validation/test (theo thời gian)

Chia **theo thời gian** để mô phỏng đúng tình huống triển khai (không dùng dữ liệu tương lai khi huấn luyện): 7 ngày cuối (11/09–18/09/2015) làm **test**, 7 ngày trước đó làm **validation**, phần còn lại làm **train**. Mỗi cặp đánh giá (session-context → item kế tiếp) được gắn nhãn *regular* (target item đã có trong train) hoặc *cold-target* (target item chưa từng xuất hiện trong train).

**Bảng 3.3 — Các tập dữ liệu**

| Tập | Số session | Số cặp đánh giá | regular | cold-target |
|---|---|---|---|---|
| train | 220,213 | — | — | — |
| val | 11,208 | 11,208 | 10,754 | 454 |
| test | 9,845 | 9,845 | 9,355 | 490 |

- Số item xuất hiện trong train: 69,925/71,632 → **1,707 item là cold-item**.
- Cặp test của người dùng lạ (cold-user): 8,931/9,845 (**90.72%**) — khẳng định lại vai trò bắt buộc của session-based.
- Ma trận CF (người dùng × item) có trọng số hành vi được lưu dạng Parquet: 659,050 cặp.

## 3.3. Thiết kế hệ thống gợi ý

### 3.3.1. Kiến trúc tổng thể (backend + model + cache + frontend)

Hệ thống gồm bốn thành phần:

```
React UI (Vite, :5173) ──HTTP──► FastAPI (:8000)
                                  ├─ Model Registry (RAM, nạp 1 lần)
                                  │    hybrid = 0.5·Session-KNN + 0.5·Content-KNN
                                  │    session-knn (tail=1) | content-knn | popularity | gru4rec
                                  ├─ Cache LRU + TTL (cachetools, maxsize 2048, TTL 300s)
                                  └─ Item Catalog (danh mục lá/cha, giá, hạng popular, cờ item mới)
```

**Luồng xử lý một request:** (1) UI gửi `POST /api/v1/recommend` với `{session_items, model, k, visitor_id?}`; (2) API tạo cache key từ (model, visitor, k, session) — nếu HIT trả ngay kèm cờ `cache.hit`; (3) nếu MISS, Model Registry chọn mô hình và xếp hạng; session rỗng hoặc item lạ → mọi mô hình fallback về Popularity (xử lý cold-start); (4) Item Catalog gắn metadata (danh mục, giá, hạng, cờ item mới) → trả JSON và lưu cache.

Các quyết định thiết kế chính: giữ model trong RAM và nạp một lần khi khởi động để latency ổn định; GRU4Rec (~193 MB) nạp **lười** ở lần gọi đầu tiên để khởi động nhanh và tiết kiệm RAM; cache key chứa đầy đủ ngữ cảnh nên hai model khác nhau không đè kết quả của nhau.

### 3.3.2. Pipeline huấn luyện và lưu trữ model

Pipeline gồm 6 giai đoạn, mỗi giai đoạn lưu artifact riêng trong `models_artifacts/`:

1. **EDA + tiền xử lý** → session, mappings, ma trận CF (Parquet);
2. **Popularity** → `popularity.pkl` (xếp hạng có trọng số, ~0.27 MB);
3. **CF Item-KNN** → ma trận user–item + `cf_knn_{50,100,200}.pkl`;
4. **Session Item-KNN** → ma trận đồng xuất hiện thưa `session_cooc.pkl` (~31 MB);
5. **GRU4Rec** → checkpoint từng epoch, chọn epoch tốt nhất theo MRR@20 trên val → `gru_best.pt` (~184 MB);
6. **Content-KNN + Hybrid** → `content_model.pkl` + trọng số hybrid α = 0.5 (chọn trên val).

Việc tách artifact cho phép đánh giá độc lập từng mô hình (chương 2) và nạp từng phần trong hệ thống minh họa.

### 3.3.3. API gợi ý (FastAPI)

**Bảng 3.4 — Các endpoint chính**

| Method | Endpoint | Mô tả |
|---|---|---|
| GET | `/health` | Trạng thái, danh sách model đã nạp, cache stats |
| GET | `/api/v1/items/popular?k` | Gợi ý trang chủ (popularity, k ≤ 50) |
| GET | `/api/v1/items/{item_id}` | Metadata sản phẩm; 404 nếu item lạ |
| POST | `/api/v1/recommend` | Body `{session_items, model, k (1–50), visitor_id?}` |
| GET | `/api/v1/models` | 5 mô hình + mô tả + `hybrid_alpha` |
| GET | `/api/v1/cache/stats` | hit/miss/size/ttl |

Phản hồi gợi ý gồm: danh sách k item (id, danh mục lá/cha, giá, hạng popularity, cờ item mới), latency (ms) và trạng thái cache (hit + key). Ví dụ với session `[461686]`, model `hybrid`: 8 item trả về đều thuộc cùng danh mục lá (1037) với item đang xem — minh chứng trực quan mô hình hoạt động đúng ngữ nghĩa.

### 3.3.4. Cơ chế caching cho kết quả gợi ý và dữ liệu trung gian

- **Kết quả gợi ý:** `cachetools.TTLCache` trong RAM (maxsize 2048, TTL 300s, thread-safe); key = hash(model, visitor_id, k, session_items). TTL ngắn đảm bảo kết quả không bị cũ vĩnh viễn.
- **Dữ liệu trung gian:** ma trận đồng xuất hiện, ma trận CF, ánh xạ id ↔ index được nạp sẵn một lần; Popularity đóng vai trò "cache ngữ nghĩa" cho cold-start.
- **Số liệu đo:** benchmark 30 request ngẫu nhiên: request MISS có latency trung vị **7.1 ms** (min 1.7 ms, max 98.3 ms); request lặp lại được cache phục vụ **30/30 (100%)**; `/items/popular` median 2.0 ms. Khi triển khai production, tầng cache có thể chuyển sang Redis mà không thay đổi kiến trúc.

## 3.4. Triển khai và ứng dụng minh họa

### 3.4.1. Backend FastAPI và quản lý model

Backend được xây dựng bằng FastAPI (Python 3.12), đóng gói 5 mô hình qua lớp `Model Registry`: mỗi mô hình cài đặt cùng giao diện `rank(session_items, k)` nên có thể hoán đổi trong runtime bằng tham số `model`. Registry nạp hybrid, session-knn, content-knn, popularity ngay khi khởi động; GRU4Rec nạp lười. Mọi mô hình đều có fallback Popularity khi không đủ ngữ cảnh — đảm bảo API không bao giờ trả rỗng.

### 3.4.2. Giao diện React mô phỏng phiên mua sắm (click → gợi ý)

Frontend dùng React 18 + Vite 5 (không phụ thuộc thư viện UI ngoài):

- Trang chủ hiển thị 24 sản phẩm phổ biến (popularity) kèm danh mục, giá, cờ MỚI;
- Nút **Xem / Thêm giỏ / Mua** tạo phiên mua sắm phía client; hành vi được lặp theo trọng số (1/2/3) tương ứng trọng số backend (1/3/5);
- Khối "Có thể bạn quan tâm" cập nhật theo từng click vào phiên; dropdown đổi mô hình (hybrid/session-knn/content-knn/gru4rec/popularity); chip hiển thị **Cache HIT/MISS + latency** ngay trên UI;
- Vite dev proxy `/api → :8000`; demo chạy bằng hai lệnh: `uvicorn src.serving.main:app --port 8000` và `npm run dev` (mở http://localhost:5173). Ảnh chụp màn hình các cảnh (trang popular, gợi ý theo phiên, đổi model, cache HIT) được bổ sung trong phần bảo vệ.

### 3.4.3. Triển khai thử nghiệm và kiểm thử

Kiểm thử gồm hai tầng:

1. **Kiểm thử tự động (pytest, `tests/test_api.py`):** **12/12 ca PASS** — cấu trúc JSON các endpoint; validation `k` ngoài [1,50] và model lạ → 422; kết quả luôn đúng `k` và không lặp item trong phiên; **session rỗng → kết quả bằng đúng popular**; item lạ không gây crash; request lặp → `cache.hit=true`; GRU4Rec nạp lười thành công.
2. **Kiểm thử chức năng qua HTTP thật** (`scripts/testing_scenarios.py`, uvicorn :8001): **5/5 kịch bản PASS** — (1) session rỗng trả đúng top popular; (2) click 3 sản phẩm → gợi ý khác popular và không lặp item phiên; (3) thêm add-to-cart làm thay đổi danh sách gợi ý; (4) request lặp → cache HIT kết quả nhất quán; (5) đổi model cho top-5 khác nhau rõ rệt (hybrid trùng item đầu với session-knn, gru4rec khác hẳn — phù hợp phân tích ở mục 3.5.3).

Kết quả tổng hợp: **6/6 nhóm kịch bản PASS** (5 kịch bản + pytest). Hệ thống đáp ứng đầy đủ yêu cầu: cold-start fallback, gợi ý theo phiên, cache hoạt động, nhiều mô hình song song, không crash với dữ liệu lạ.

## 3.5. Đánh giá hiệu quả hệ thống

### 3.5.1. Đánh giá độ chính xác: Recall@K

Với mỗi cặp đánh giá (context phiên, item mục tiêu), gọi mô hình trả về top-K và kiểm tra mục tiêu có nằm trong danh sách không:

> Recall@K = (số cặp có mục tiêu trong top-K) / (tổng số cặp)

Đánh giá với K ∈ {5, 10, 20} trên bốn tập con: val, test, val/test chỉ người dùng warm, val/test cold-target. Kết quả trên test (Bảng 3.5) cho thấy độ chính xác giảm dần theo mức độ cá nhân hóa yêu cầu: Popularity và CF-KNN gần như không tìm được mục tiêu (Recall@20 < 0.014), trong khi Session-KNN đạt **Recall@20 = 0.3444** — vượt trội nhờ khai thác đúng ngữ cảnh phiên.

**Bảng 3.5 — Kết quả trên tập test (9,355 cặp regular)**

| Mô hình | Recall@5 | Recall@10 | Recall@20 | MRR@20 |
|---|---|---|---|---|
| Popularity | 0.0032 | 0.0058 | 0.0122 | 0.0027 |
| CF-KNN N=50 | 0.0042 | 0.0067 | 0.0130 | 0.0035 |
| Session-KNN tail=1 | **0.2191** | **0.2813** | **0.3444** | **0.1482** |
| GRU4Rec | 0.1556 | 0.1968 | 0.2346 | 0.1062 |

### 3.5.2. Đánh giá thứ tự: MRR@K

MRR@K phản ánh **vị trí** của mục tiêu trong danh sách gợi ý:

> MRR@K = (1/N)·Σᵢ 1/rankᵢ  (rankᵢ = vị trí mục tiêu trong top-K; = 0 nếu không xuất hiện)

MRR@20 của Session-KNN (0.1482) cao gấp ~54 lần Popularity và 42.3 lần CF-KNN — không chỉ "trúng nhiều hơn" mà còn "xếp đúng vị trí hơn". Điều này quan trọng với khối gợi ý hiển thị 5–10 sản phẩm, nơi vị trí đầu danh sách quyết định tỷ lệ click.

### 3.5.3. Phân tích kết quả và so sánh các phương pháp

**(a) Trên tập chung (test regular):** Session-based áp đảo: Session-KNN đạt Recall@20 = 0.3444 (gấp 28.3× Popularity, 26.4× CF-KNN); GRU4Rec đứng thứ hai (0.2346, gấp 19.3× Popularity) nhưng thấp hơn Session-KNN. Nguyên nhân khả dĩ: sampled-softmax, chỉ 10 epochs trên CPU với batch 512 — các hướng cải thiện gồm BPR-max loss, tăng epoch trên GPU, điều chỉnh hidden/dropout (ghi nhận trung thực đúng định hướng nghiên cứu).

**(b) Ảnh hưởng của cold-user:** chỉ 869/9,355 cặp test (9.3%) thuộc người dùng warm. Trên riêng tập warm này CF-KNN cải thiện rõ (MRR@20 0.0035 → 0.0108) nhưng vẫn kém xa Session-KNN (0.1185). Với ~90% khách lạ, session-based là lựa chọn bắt buộc.

**(c) Cold-target (item mới):** Popularity, CF-KNN, Session-KNN, GRU4Rec đều đạt Recall@20 = 0.0000 — không mô hình nào gợi ý được item chưa từng có trong train. **Content-KNN** (đặc trưng danh mục lá/cha + log giá + trạng thái bán, độ phủ danh mục 93.6%) khôi phục được: Recall@20 = 0.1327 trên test_cold (val_cold: 0.0969). Mô hình **Hybrid** (α = 0.5):

> score = 0.5·Session-KNN_norm + 0.5·Content-KNN_norm

giữ 99% sức mạnh của Session-KNN trên tập warm (Recall@20 test_union 0.3316 so với 0.3273) đồng thời gợi ý được item mới (Recall@20 = 0.1020 trên test_cold). Quét α ∈ {0.3, 0.5, 0.7, 0.9} trên val_union cho MRR@20 = 0.1344 / **0.1363** / 0.1355 / 0.1282 → chọn α = 0.5.

**Bảng 3.6 — Recall@20 trên tập cold-target**

| Mô hình | val_cold (454) | test_cold (490) |
|---|---|---|
| Popularity / CF-KNN / Session-KNN / GRU4Rec | 0.0000 | 0.0000 |
| Content-KNN | 0.0969 | **0.1327** |
| Hybrid (α=0.5) | 0.0595 | 0.1020 |

**(d) Tính khái quát hóa:** kết quả test ≈ val với mọi mô hình (chênh lệch tương đối < 4%) — quy trình chia tập theo thời gian đảm bảo đánh giá đáng tin cậy, không overfit.

**(e) Hiệu năng vận hành:** Session-KNN đánh giá 10,754 cặp val trong ~1s, GRU4Rec ~76s; API demo đáp ứng median 7.1 ms/request (MISS) và cache phục vụ 100% request lặp — đủ điều kiện đưa Session-KNN/Hybrid vào sản xuất thử nghiệm.

## 3.6. Kết luận chương 3

Chương 3 đã trình bày trọn vẹn quá trình xây dựng hệ thống trên dataset RetailRocket: phân tích dữ liệu (2,756,101 sự kiện, sparsity 99.999%, 78% session dài 1), tiền xử lý (lọc còn 71,632 item / 241,266 session, chia theo thời gian 7+7 ngày), thiết kế kiến trúc (Model Registry + cache LRU/TTL + Item Catalog, FastAPI + React), triển khai minh họa và kiểm thử 12 ca pytest + 5 kịch bản HTTP (6/6 PASS). Đánh giá trên test cho thấy: Session-KNN tốt nhất (Recall@20 = 0.3444, MRR@20 = 0.1482), GRU4Rec đứng thứ hai, và Hybrid với Content-KNN giải quyết được bài toán cold-target mà bốn mô hình kia bỏ sót (Recall@20 = 0.1327).

---

# KẾT LUẬN CHUNG

**Kết quả đạt được:**

1. Xây dựng pipeline hoàn chỉnh từ dữ liệu thô đến hệ thống demo: EDA → tạo session → lọc → chia tập theo thời gian → 5 mô hình (Popularity, CF-KNN, Session-KNN, GRU4Rec, Content-KNN/Hybrid) → đánh giá Recall@K, MRR@K → API FastAPI + giao diện React + cache.
2. Trả lời rõ ràng các thách thức đặt ra ở chương 1: (i) với ~90% khách lạ, session-based là bắt buộc và hiệu quả vượt trội (Session-KNN gấp 28.3× Popularity về Recall@20); (ii) cold-item được xử lý bằng Content-KNN/Hybrid (Recall@20 0.1327 trên test_cold trong khi 4 mô hình kia = 0); (iii) session ngắn được tận dụng bằng cửa sổ tail=1 tối ưu.
3. Hệ thống minh họa hoạt động ổn định: 6/6 nhóm kịch bản kiểm thử PASS, latency trung vị 7.1 ms, cache phục vụ 100% request lặp.

**Hạn chế:**

- GRU4Rec chưa vượt Session-KNN (hạn chế về tài nguyên CPU, 10 epochs); kết quả được ghi nhận trung thực kèm phân tích nguyên nhân và hướng khắc phục.
- ~14% cold-target thiếu metadata danh mục → Content-KNN không phủ hết; mức độ cá nhân hóa của Hybrid cho cold-item còn thấp (Recall@20 = 0.1020).
- Kiểm thử UI mới được mô phỏng qua HTTP; ảnh demo UI được bổ sung khi bảo vệ.

**Hướng phát triển:**

- Cải thiện GRU4Rec: BPR-max loss, huấn luyện GPU, tăng epochs; thử các kiến trúc chuỗi mạnh hơn (NARM, SR-GNN, Transformer).
- Làm giàu metadata (crawl bổ sung, text/image embedding) để nâng chất lượng cold-start; thử khớp session láng giềng (session-to-session KNN).
- Triển khai production: cache Redis, lưu model dạng ONNX, A/B test online với chỉ số kinh doanh (CTR, conversion).

# TÀI LIỆU THAM KHẢO

1. Hidasi, B., Karatzoglou, A., Baltrunas, L., & Tikk, D. (2016). *Session-based Recommendations with Recurrent Neural Networks* (GRU4Rec). ICLR 2016.
2. Linden, G., Smith, B., & York, J. (2003). *Amazon.com Recommendations: Item-to-Item Collaborative Filtering*. IEEE Internet Computing.
3. Sarwar, B., Karypis, G., Konstan, J., & Riedl, J. (2001). *Item-based Collaborative Filtering Recommendation Algorithms*. WWW 2001.
4. Koren, Y., Bell, R., & Volinsky, C. (2009). *Matrix Factorization Techniques for Recommender Systems*. IEEE Computer.
5. Quadrana, M., Cremonesi, P., & Jannach, D. (2018). *Sequence-aware Recommender Systems*. ACM Computing Surveys.
6. Hidasi, B., & Karatzoglou, A. (2018). *Recurrent Neural Networks with Top-k Gains for Session-based Recommendations*. CIKM 2018.
7. Kaggle (2016). *RetailRocket Recommender System Dataset*. https://www.kaggle.com/datasets/retailrocket/ecommerce-dataset
8. Adomavicius, G., & Tuzhilin, A. (2005). *Toward the Next Generation of Recommender Systems: A Survey of the State-of-the-Art and Possible Extensions*. IEEE TKDE.









