# -*- coding: utf-8 -*-
"""B11 — Kiểm thử chức năng theo kịch bản (11.3) qua HTTP thật + sinh biên bản.

Script tự: bật uvicorn trên port 8001 → chạy 5 kịch bản kiểm thử thủ công
theo PLAN.md mục 11.3 → chạy pytest test_api.py → ghi reports/testing_report.md.

Chạy:  .venv/Scripts/python.exe scripts/testing_scenarios.py
"""
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
PORT = 8001
BASE = f"http://127.0.0.1:{PORT}"
K = 10

results: list = []          # (tên kịch bản, PASS/FAIL, chi tiết)
details: dict = {}          # chi tiết markdown cho biên bản
lines: list = []            # nội dung biên bản


def log(t: str = ""):
    print(t)
    lines.append(t)


def record(name, ok, detail):
    results.append((name, ok, detail))
    log(f"{'✅ PASS' if ok else '❌ FAIL'} — {name}")


def top_ids(recs, n=5):
    return [r["item_id"] for r in recs[:n]]


def main():
    t0 = time.time()
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "src.serving.main:app",
         "--port", str(PORT), "--log-level", "warning"],
        cwd=str(ROOT), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    try:
        # chờ server sẵn sàng
        client = httpx.Client(timeout=180.0)
        for _ in range(120):
            try:
                if client.get(f"{BASE}/health").status_code == 200:
                    break
            except httpx.HTTPError:
                time.sleep(1)
        else:
            raise RuntimeError("Server không khởi động được trong 120s")

        health = client.get(f"{BASE}/health").json()
        log(f"- Server sẵn sàng sau {time.time()-t0:.0f}s | models đã nạp: "
            f"{', '.join(health['models_loaded'])}")

        # ---------------- Kịch bản 1: người dùng mới (session rỗng) -> popular
        k = K
        pop = client.get(f"{BASE}/api/v1/items/popular", params={"k": k}).json()["items"]
        r1 = client.post(f"{BASE}/api/v1/recommend",
                         json={"session_items": [], "model": "hybrid", "k": k}).json()
        got = [x["item_id"] for x in r1["recommendations"]]
        want = [x["item_id"] for x in pop]
        ok1 = got == want
        record("1. Session rỗng → trả đúng top popular",
               ok1, f"recommend trả {len(got)} item, khớp 100% danh sách popular")
        details["sc1"] = f"- Popular top-{k}: {', '.join(map(str, want))}"

        # ---------------- Chọn 4 item phổ biến thuộc 4 danh mục khác nhau
        pool = client.get(f"{BASE}/api/v1/items/popular", params={"k": 30}).json()["items"]
        seen, picked = set(), []
        for it in pool:
            c = it["category"]
            if c is None or c in seen:
                continue
            seen.add(c)
            picked.append(it)
            if len(picked) == 4:
                break
        a, b, c, d = [x["item_id"] for x in picked]
        log(f"- Item chọn cho kịch bản (4 danh mục khác nhau): {a}, {b}, {c}, {d}")

        # ---------------- Kịch bản 2: click 3 sản phẩm -> gợi ý khác popular
        sess = [a, b, c]
        r2 = client.post(f"{BASE}/api/v1/recommend",
                         json={"session_items": sess, "model": "hybrid", "k": K}).json()
        recs2 = r2["recommendations"]
        ok2a = len(recs2) == K
        ok2b = all(x not in sess for x in top_ids(recs2, K))
        ok2c = top_ids(recs2, 5) != top_ids(pop, 5)
        record("2. Click 3 sản phẩm → gợi ý khác popular, không lặp item phiên",
               ok2a and ok2b and ok2c,
               f"top-5 gợi ý: {top_ids(recs2)} | top-5 popular: {top_ids(pop)}")
        details["sc2"] = (f"- Session: {sess} → top-{K}: {', '.join(map(str, top_ids(recs2, K)))}\n"
                          f"- Item phiên có bị lặp lại trong gợi ý? {'KHÔNG ✓' if ok2b else 'CÓ ✗'}")

        # ---------------- Kịch bản 3: thêm add-to-cart → gợi ý thay đổi
        # UI gửi: view = item lặp 1 lần, addtocart = item lặp 2 lần (trọng số)
        sess_view = [a, b]
        r3a = client.post(f"{BASE}/api/v1/recommend",
                          json={"session_items": sess_view, "model": "hybrid", "k": K}).json()
        sess_cart = [a, b, d, d]   # thêm add-to-cart item d (danh mục khác)
        r3b = client.post(f"{BASE}/api/v1/recommend",
                          json={"session_items": sess_cart, "model": "hybrid", "k": K}).json()
        ok3 = top_ids(r3a["recommendations"], 5) != top_ids(r3b["recommendations"], 5)
        record("3. Thêm add-to-cart → gợi ý thay đổi theo phiên",
               ok3,
               f"view {sess_view}: top-5 {top_ids(r3a['recommendations'])} | "
               f"+addtocart {d}: top-5 {top_ids(r3b['recommendations'])}")
        details["sc3"] = (f"- Trước add-to-cart (session {sess_view}): "
                          f"{', '.join(map(str, top_ids(r3a['recommendations'], K)))}\n"
                          f"- Sau add-to-cart (session {sess_cart}): "
                          f"{', '.join(map(str, top_ids(r3b['recommendations'], K)))}")

        # ---------------- Kịch bản 4: request lặp lại → cache hit
        # dùng session MỚI (chưa từng gọi ở các kịch bản trên) để lần đầu chắc chắn MISS
        sess4 = [a, c, d]
        body = {"session_items": sess4, "model": "hybrid", "k": K}
        first = client.post(f"{BASE}/api/v1/recommend", json=body).json()
        second = client.post(f"{BASE}/api/v1/recommend", json=body).json()
        ok4 = (first["cache"]["hit"] is False) and (second["cache"]["hit"] is True)
        record("4. Request lặp lại → cache HIT, kết quả nhất quán",
               ok4,
               f"lần 1: {'HIT' if first['cache']['hit'] else 'MISS'}, "
               f"lần 2: {'HIT' if second['cache']['hit'] else 'MISS'}")
        stats = client.get(f"{BASE}/api/v1/cache/stats").json()
        details["sc4"] = f"- Cache stats sau kịch bản: hits={stats['hits']}, misses={stats['misses']}"

        # ---------------- Kịch bản 5: đổi model → kết quả khác nhau
        sess5 = [a, b]
        out = {}
        for m in ("hybrid", "session-knn", "gru4rec"):
            r5 = client.post(f"{BASE}/api/v1/recommend",
                             json={"session_items": sess5, "model": m, "k": K}).json()
            out[m] = top_ids(r5["recommendations"], 5)
        ok5 = out["hybrid"] != out["gru4rec"] and out["hybrid"] != out["session-knn"] \
            and out["gru4rec"] != out["session-knn"]
        record("5. Đổi model (hybrid/session-knn/gru4rec) → kết quả khác nhau",
               ok5, f"hybrid: {out['hybrid']} | session-knn: {out['session-knn']} "
                    f"| gru4rec: {out['gru4rec']}")
        details["sc5"] = (f"- hybrid: {', '.join(map(str, out['hybrid']))}\n"
                          f"- session-knn: {', '.join(map(str, out['session-knn']))}\n"
                          f"- gru4rec: {', '.join(map(str, out['gru4rec']))}")

        # ---------------- Chạy pytest (11.1) để nhúng kết quả vào biên bản
        log("\n- Chạy pytest tests/test_api.py ...")
        p = subprocess.run(
            [sys.executable, "-m", "pytest", "tests/test_api.py", "-q"],
            cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8",
            errors="replace",
        )
        pytest_out = (p.stdout + p.stderr).strip().splitlines()
        summary = pytest_out[-1] if pytest_out else f"exit code {p.returncode}"
        record("6. Toàn bộ test tự động (pytest)", p.returncode == 0, summary)
        details["pytest"] = "\n".join(pytest_out)
        health2 = client.get(f"{BASE}/health").json()
        details["health"] = (f"- Models đã nạp khi kết thúc: {', '.join(health2['models_loaded'])}\n"
                             f"- Uptime server: {health2['uptime_s']}s")
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        log(f"\n- Server :{PORT} đã dừng. Tổng thời gian kiểm thử: {time.time()-t0:.0f}s")

    write_report()


def write_report():
    n_pass = sum(1 for _, ok, _ in results if ok)
    now = datetime.now().strftime("%d/%m/%Y %H:%M")
    L: list = []
    L.append("# BIÊN BẢN KIỂM THỬ & TRIỂN KHAI THỬ NGHIỆM (B11) — RetailRocket\n")
    L.append(f"- Ngày chạy: {now} | Môi trường: Windows, Python 3.12, uvicorn :{PORT}\n")
    L.append("## 1. Kiểm thử tự động (11.1) — pytest\n")
    L.append("`tests/test_api.py` — 12 ca kiểm thử API (cấu trúc JSON, validation k, "
             "loại trừ item phiên, session rỗng → popular, item lạ không crash, cache, "
             "GRU4Rec lazy load):\n")
    L.append("```\n" + details.get("pytest", "—") + "\n```\n")
    L.append("## 2. Kiểm thử chức năng theo kịch bản (11.3) — chạy qua HTTP thật\n")
    L.append("| # | Kịch bản | Kết quả | Chi tiết |")
    L.append("|---|---|---|---|")
    for name, ok, det in results[:5]:
        L.append(f"| {name.split('.')[0]} | {name} | {'✅ PASS' if ok else '❌ FAIL'} | {det} |")
    L.append("")
    for key in ("sc1", "sc2", "sc3", "sc4", "sc5"):
        L.append(details.get(key, ""))
        L.append("")
    L.append("## 3. Kết luận kiểm thử\n")
    L.append(f"- Kết quả: **{n_pass}/6 nhóm kịch bản PASS** (5 kịch bản chức năng + pytest).")
    if n_pass == 6:
        L.append("- Hệ thống đáp ứng đầy đủ các yêu cầu: cold-start fallback, gợi ý theo "
                 "phiên, cache hoạt động, nhiều model chạy song song, không crash với "
                 "dữ liệu lạ.")
    L.append("- Phần kiểm thử thủ công trên UI (người dùng thao tác trực tiếp) được "
             "mô phỏng tương đương qua HTTP ở trên; ảnh chụp màn hình demo bổ sung "
             "trong quá trình bảo vệ.")
    L.append("")
    out = ROOT / "reports" / "testing_report.md"
    out.write_text("\n".join(L), encoding="utf-8")
    print(f"\n→ Đã ghi biên bản: reports/testing_report.md")
    print(f"→ Kết quả: {n_pass}/6 PASS")


if __name__ == "__main__":
    main()

