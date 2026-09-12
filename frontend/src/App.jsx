import { useEffect, useMemo, useState } from "react";
import "./App.css";

const MODELS = [
  { name: "hybrid", label: "Hybrid (đề xuất)" },
  { name: "session-knn", label: "Session-KNN" },
  { name: "content-knn", label: "Content-KNN" },
  { name: "gru4rec", label: "GRU4Rec" },
  { name: "popularity", label: "Popularity" },
];

// Trọng số hành vi mô phỏng (giống EVENT_WEIGHTS ở backend):
// item được lặp lại trong session_items theo trọng số tương ứng.
const EVENT_WEIGHT = { view: 1, addtocart: 2, transaction: 3 };
const EVENT_LABEL = { view: "👁 Xem", addtocart: "🛒 Giỏ hàng", transaction: "💳 Mua" };

const fmtPrice = (p) => (p == null ? "—" : p.toLocaleString("vi-VN") + " ₫");

export default function App() {
  const [items, setItems] = useState([]);
  const [session, setSession] = useState([]); // [{item_id, event}]
  const [recs, setRecs] = useState(null);     // response từ /recommend
  const [model, setModel] = useState("hybrid");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetch("/api/v1/items/popular?k=24")
      .then((r) => r.json())
      .then((d) => setItems(d.items))
      .catch((e) => setError("Không kết nối được API: " + e.message));
  }, []);

  const sessionItems = useMemo(
    () => session.flatMap((s) => Array(EVENT_WEIGHT[s.event]).fill(s.item_id)),
    [session]
  );

  useEffect(() => {
    if (session.length === 0) {
      setRecs(null);
      return;
    }
    setLoading(true);
    fetch("/api/v1/recommend", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_items: sessionItems, model, k: 12 }),
    })
      .then((r) => r.json())
      .then((d) => setRecs(d))
      .catch((e) => setError("Lỗi gợi ý: " + e.message))
      .finally(() => setLoading(false));
  }, [sessionItems, model]);

  const addEvent = (item, event) => {
    setSession((s) =>
      s.length >= 30 ? s : [...s, { item_id: item.item_id, event }]
    );
  };

  const removeLast = () => setSession((s) => s.slice(0, -1));
  const clearSession = () => {
    setSession([]);
    setRecs(null);
  };

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <h1>🛍️ RetailRocket</h1>
          <p>Hệ thống gợi ý sản phẩm dựa trên hành vi người dùng — demo minh họa</p>
        </div>
        <div className="controls">
          <label>
            Mô hình:
            <select value={model} onChange={(e) => setModel(e.target.value)}>
              {MODELS.map((m) => (
                <option key={m.name} value={m.name}>
                  {m.label}
                </option>
              ))}
            </select>
          </label>
          {recs && (
            <span className={`cache-chip ${recs.cache?.hit ? "hit" : "miss"}`}>
              {recs.cache?.hit ? "⚡ Cache HIT" : "💾 Cache MISS"} · {recs.latency_ms}ms
            </span>
          )}
        </div>
      </header>

      {error && <div className="error">{error}</div>}

      <main className="layout">
        <section className="left">
          <h2>🔥 Sản phẩm nổi bật</h2>
          <p className="hint">
            Nhấn <b>Xem</b>/<b>Thêm giỏ</b>/<b>Mua</b> để tạo phiên mua sắm — gợi ý
            bên phải sẽ thay đổi theo phiên.
          </p>
          <div className="grid">
            {items.map((it) => (
              <div className="card" key={it.item_id}>
                <div className="card-top">
                  <span className="rank">#{it.popularity_rank ?? "—"}</span>
                  {it.is_new && <span className="badge new">MỚI</span>}
                  {it.available === false && (
                    <span className="badge sold">HẾT HÀNG</span>
                  )}
                </div>
                <div className="emoji">📦</div>
                <div className="name">Item #{it.item_id}</div>
                <div className="meta">
                  DM {it.category ?? "?"}
                  {it.parent_category != null && ` · DM cha ${it.parent_category}`}
                </div>
                <div className="price">{fmtPrice(it.price)}</div>
                <div className="actions">
                  <button onClick={() => addEvent(it, "view")}>👁 Xem</button>
                  <button onClick={() => addEvent(it, "addtocart")}>🛒 Thêm giỏ</button>
                  <button onClick={() => addEvent(it, "transaction")}>💳 Mua</button>
                </div>
              </div>
            ))}
          </div>
        </section>

        <aside className="right">
          <div className="panel">
            <div className="panel-head">
              <h2>🧺 Phiên hiện tại</h2>
              <div>
                <button onClick={removeLast} disabled={!session.length}>
                  ↩ Bỏ cuối
                </button>
                <button onClick={clearSession} disabled={!session.length}>
                  ✖ Xóa phiên
                </button>
              </div>
            </div>
            {session.length === 0 ? (
              <p className="hint">
                Phiên rỗng — hãy nhấn vào sản phẩm bên trái. Khi phiên rỗng, mọi mô
                hình trả về danh sách phổ biến (fallback cold-start).
              </p>
            ) : (
              <ol className="session-list">
                {session.map((s, i) => (
                  <li key={i}>
                    <span className="sitem">#{s.item_id}</span>
                    <span className="sevent">{EVENT_LABEL[s.event]}</span>
                  </li>
                ))}
              </ol>
            )}
          </div>

          <div className="panel">
            <h2>💡 Có thể bạn quan tâm</h2>
            {loading && <p className="hint">Đang tính gợi ý…</p>}
            {!loading && !recs && (
              <p className="hint">Chưa có phiên → chưa có gợi ý cá nhân hóa.</p>
            )}
            {!loading && recs && (
              <>
                <p className="hint">
                  Model: <b>{recs.model}</b> · top {recs.k}
                </p>
                <div className="rec-list">
                  {recs.recommendations.map((it, i) => (
                    <div className="rec" key={it.item_id}>
                      <span className="rec-pos">{i + 1}</span>
                      <div className="rec-body">
                        <div>
                          <b>Item #{it.item_id}</b>
                          {it.is_new && <span className="badge new">MỚI</span>}
                        </div>
                        <div className="meta">
                          DM {it.category ?? "?"} · giá {fmtPrice(it.price)} ·
                          hạng #{it.popularity_rank ?? "—"}
                        </div>
                      </div>
                      <div className="rec-actions">
                        <button onClick={() => addEvent(it, "view")}>👁</button>
                        <button onClick={() => addEvent(it, "addtocart")}>🛒</button>
                      </div>
                    </div>
                  ))}
                </div>
              </>
            )}
          </div>
        </aside>
      </main>

      <footer>
        Dữ liệu RetailRocket (Kaggle) · Mô hình: Hybrid = Session-KNN + Content-KNN
        (α từ validation) · FastAPI + React — phục vụ mục 3.4 luận văn
      </footer>
    </div>
  );
}
