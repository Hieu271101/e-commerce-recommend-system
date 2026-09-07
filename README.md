# e-commerce-recommend-system

Hệ thống gợi ý sản phẩm dựa trên hành vi người dùng trong dữ liệu e-commerce (dataset RetailRocket — Kaggle).

- **Dữ liệu:** view / addtocart / transaction (~2.76M tương tác, 137 ngày)
- **Mô hình:** Popularity, Collaborative Filtering (User/Item-KNN), Session-based (Item-KNN chuỗi, GRU4Rec)
- **Đánh giá:** Recall@K, MRR@K
- **Hệ thống demo:** FastAPI backend + cache + React frontend

Kế hoạch chi tiết: [PLAN.md](PLAN.md) — Đề cương mục tiêu: [target.md](target.md)
