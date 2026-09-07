I. MỞ ĐẦU
1. Tính cấp thiết của đề tài
Trong bối cảnh chuyển đổi số mạnh mẽ, thương mại điện tử (e-commerce) đang phát triển nhanh chóng với số lượng sản phẩm và người dùng ngày càng tăng. Điều này dẫn đến tình trạng quá tải thông tin, khiến người dùng gặp khó khăn trong việc tìm kiếm và lựa chọn sản phẩm phù hợp. Do đó, các hệ thống gợi ý (recommender systems) đóng vai trò quan trọng trong việc cá nhân hóa trải nghiệm người dùng, nâng cao mức độ hài lòng và tăng tỷ lệ chuyển đổi trong các nền tảng thương mại điện tử.
Tuy nhiên, trong thực tế, dữ liệu hành vi người dùng thường tồn tại nhiều thách thức như độ thưa thớt cao (data sparsity), sự mất cân bằng giữa các loại hành vi (view, click, purchase), cũng như vấn đề cold-start đối với người dùng hoặc sản phẩm mới. Đặc biệt, nhiều tương tác chỉ diễn ra trong các phiên ngắn (session), gây khó khăn cho các phương pháp gợi ý truyền thống.
Xuất phát từ thực tế đó, việc nghiên cứu và xây dựng hệ thống gợi ý dựa trên dữ liệu hành vi người dùng trong môi trường e-commerce, đồng thời xử lý các vấn đề thực tế của dữ liệu, là cần thiết và có ý nghĩa cả về mặt lý thuyết và ứng dụng.
Vì vậy, học viên lựa chọn đề tài:
“Xây dựng hệ thống gợi ý sản phẩm dựa trên hành vi người dùng trong dữ liệu e-commerce”.

2. Tổng quan về vấn đề nghiên cứu
Hệ thống gợi ý là một lĩnh vực quan trọng trong khai phá dữ liệu và học máy, nhằm đề xuất các đối tượng phù hợp cho người dùng dựa trên dữ liệu lịch sử và hành vi tương tác. Các phương pháp phổ biến trong hệ thống gợi ý bao gồm:
•	Collaborative Filtering (CF): dựa trên sự tương đồng giữa người dùng hoặc sản phẩm 
•	Content-based Filtering: dựa trên đặc trưng nội dung của sản phẩm 
•	Session-based Recommendation: dựa trên chuỗi hành vi trong phiên hiện tại 
Trong bối cảnh e-commerce, dữ liệu thường ở dạng implicit feedback (view, click, add-to-cart, purchase) thay vì explicit rating. Điều này đặt ra nhiều thách thức như:
•	Dữ liệu thưa thớt (sparsity) rất cao 
•	Hành vi không đồng đều (view chiếm đa số) 
•	Session ngắn, thiếu ngữ cảnh 
•	Cold-start cho user/item mới 
Hiện nay, nhiều nghiên cứu đã đề xuất các phương pháp cải tiến để xử lý các vấn đề trên, tuy nhiên việc áp dụng vào dữ liệu thực tế vẫn cần được nghiên cứu và đánh giá thêm.
3. Mục đích nghiên cứu
•	Xây dựng hệ thống gợi ý sản phẩm dựa trên hành vi người dùng trong môi trường e-commerce 
•	Khai thác dữ liệu implicit feedback từ các tương tác như view, click, add-to-cart 
•	Xử lý các vấn đề thực tế như data sparsity và cold-start 
•	Đánh giá hiệu quả của các phương pháp gợi ý thông qua các chỉ số phù hợp 
4. Đối tượng và phạm vi nghiên cứu
•	Đối tượng nghiên cứu: Hệ thống gợi ý sản phẩm (recommender system) 
•	Phạm vi nghiên cứu: 
o	Sử dụng dataset RetailRocket (Kaggle) 
o	Dữ liệu hành vi người dùng: view, add-to-cart, transaction 
o	Không triển khai trên hệ thống production thực tế, tập trung vào mô hình và mô phỏng hệ thống 
5. Phương pháp nghiên cứu
Đề tài được thực hiện thông qua các phương pháp:
•	Nghiên cứu lý thuyết về hệ thống gợi ý và các phương pháp liên quan 
•	Thu thập và phân tích dữ liệu hành vi người dùng từ dataset thực tế 
•	Xây dựng và triển khai các mô hình gợi ý 
•	Đánh giá hiệu quả mô hình thông qua các chỉ số như Recall@K, MRR@K 
•	So sánh các phương pháp và đề xuất hướng cải tiến 

II. NỘI DUNG ĐỀ TÀI
Đề tài dự kiến gồm 3 chương:
Chương 1: Bài toán gợi ý sản phẩm dựa trên hành vi người dùng
1.1. Phát biểu bài toán
    1.1.1. Bối cảnh: gợi ý sản phẩm trong e-commerce
    1.1.2. Vai trò trong thương mại điện tử
    1.1.3. Mục tiêu chính của luận văn
1.2. Phân tích các thách thức dữ liệu
   1.2.1. Độ thưa thớt (sparsity)
   1.2.2. Vấn đề cold-start
   1.2.3. Session ngắn và mất ngữ cảnh
1.3. Tổng quan các phương pháp liên quan
   1.3.1. Collaborative Filtering
   1.3.2. Content-based Filtering
   1.3.3. Session-based Recommendation
   1.3.4. Đánh giá ưu nhược điểm cho bài toán đặt ra
1.4. Đề xuất hướng giải quyết của luận văn
   1.4.1. Lựa chọn dataset RetailRocket
   1.4.2. Pipeline xử lý dữ liệu (tóm tắt)
   1.4.3. Các mô hình dự kiến (baseline + đề xuất)
   1.4.4. Phương pháp đánh giá (Recall@K, MRR@K)
1.5. Kết luận chương 1
Chương 2: Phương pháp xây dựng hệ thống gợi ý
2.1. Phương pháp gợi ý dựa trên độ phổ biến (Popularity-based)
 2.1.1. Ý tưởng và cách thực hiện
 2.1.2. Ưu nhược điểm trong bối cảnh e-commerce
2.2. Phương pháp lọc cộng tác (Collaborative Filtering)
 2.2.1. User-based và Item-based KNN
 2.2.2. Kỹ thuật tính độ tương tự (cosine, Jaccard)
 2.2.3. Hạn chế: sparsity, cold-start
2.3. Phương pháp gợi ý dựa trên phiên (Session-based)
 2.3.1. Khái niệm và tầm quan trọng
 2.3.2. Mô hình Item-KNN trên chuỗi (sequence-aware)
 2.3.3. Mô hình học sâu: GRU4Rec và các biến thể
2.4. Đánh giá và lựa chọn phương pháp áp dụng
 2.4.1. So sánh các phương pháp cho bài toán của luận văn
 2.4.2. Phương pháp được chọn (Item-KNN + GRU4Rec)
2.5. Kết luận chương 2
Chương 3: Xây dựng hệ thống và đánh giá
3.1. Giới thiệu dữ liệu
 3.1.1. Tổng quan dataset RetailRocket (Kaggle)
 3.1.2. Cấu trúc dữ liệu: các loại hành vi (view, addtocart, transaction)
 3.1.3. Phân tích sơ bộ: sparsity, số session, phân bố độ dài session
3.2. Tiền xử lý dữ liệu
 3.2.1. Xây dựng session từ timestamp và visitorid
 3.2.2. Lọc dữ liệu (xóa session trống, item ít tương tác, ...)
 3.2.3. Chia tập train/validation/test (theo thời gian)
3.3. Thiết kế hệ thống gợi ý
 3.3.1. Kiến trúc tổng thể (backend + model + cache + frontend)
 3.3.2. Pipeline huấn luyện và lưu trữ model
 3.3.3. API gợi ý (FastAPI)
 3.3.4. Cơ chế caching cho kết quả gợi ý và dữ liệu trung gian
3.4. Triển khai và ứng dụng minh họa
 3.4.1. Backend FastAPI và quản lý model
 3.4.2. Xây dựng giao diện React mô phỏng phiên mua sắm (click → gợi ý)
 3.4.3. Triển khai thử nghiệm và kiểm thử
3.5. Đánh giá hiệu quả hệ thống
 3.5.1. Đánh giá độ chính xác: Recall@K
 3.5.2. Đánh giá thứ tự: MRR@K
 3.5.3. Phân tích kết quả và so sánh các phương pháp
3.6. Kết luận chương 3
