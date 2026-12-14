"""Bài 4 câu 4 (tuỳ chọn) · Đo thứ tự prefix trên llama.cpp thật: hit rate và time-to-first-token.

Cùng 10 đơn hàng như caching.py, mỗi layout chạy trên một llama-server mới (1 slot, cờ mặc định).

    python ex04_prompt_caching/llama_prefix.py <llama-server> <model.gguf>
"""

from __future__ import annotations

import json
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request

PORT = 8793
URL = f"http://127.0.0.1:{PORT}"
ORDERS = ["A1", "B2", "C3", "A1", "B2", "D4", "E5", "F6", "G7", "H8"]
QUESTIONS = ["Đơn này đang ở đâu?", "Tôi muốn đổi địa chỉ giao.", "Khi nào tôi nhận được hàng?",
             "Hàng bị lỗi thì đổi thế nào?", "Tôi muốn hủy đơn này."]
# Phần ổn định: các điều khoản khác nhau, dài cỡ vài nghìn token như system + policy + tools thật.
STABLE = "Bạn là agent CSKH của một shop online. Trả lời ngắn gọn, đúng chính sách.\n" + "\n".join(
    f"Điều {i}. Đơn thuộc nhóm {i} được đổi trả trong {3 + i % 12} ngày, phí vận chuyển {10 + i} nghìn đồng, "
    f"hoàn tiền sau {1 + i % 7} ngày làm việc."
    for i in range(1, 61)
)


def build_prompt(order_id: str, question: str, stable_first: bool) -> str:
    order = f"Mã đơn: {order_id}"
    parts = [STABLE, order, question] if stable_first else [order, STABLE, question]
    return "\n".join(parts) + "\nTrả lời:"


def ask(prompt: str) -> dict:
    """Gọi /completion dạng stream, trả về TTFT đo ở client và số token do server báo."""
    body = json.dumps({"prompt": prompt, "n_predict": 8, "temperature": 0, "ignore_eos": True,
                       "cache_prompt": True, "stream": True}).encode()
    req = urllib.request.Request(URL + "/completion", body, {"Content-Type": "application/json"})
    start, ttft = time.perf_counter(), None
    with urllib.request.urlopen(req, timeout=300) as resp:
        for line in resp:
            if not line.startswith(b"data:"):
                continue
            msg = json.loads(line[5:])
            if ttft is None:
                ttft = time.perf_counter() - start
            if msg.get("stop"):
                t = msg["timings"]
                return {"ttft_ms": ttft * 1000, "computed": t["prompt_n"], "cached": t["cache_n"]}
    raise RuntimeError("llama-server đóng stream trước khi trả timings")


def wait_ready(proc: subprocess.Popen, timeout_s: float = 120) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"llama-server thoát với mã {proc.returncode}")
        try:
            urllib.request.urlopen(URL + "/health", timeout=2).close()
            return
        except (urllib.error.URLError, OSError):
            time.sleep(0.3)
    raise RuntimeError("llama-server chưa sẵn sàng")


def run_layout(server: str, model: str, stable_first: bool) -> list[dict]:
    proc = subprocess.Popen([server, "-m", model, "-c", "8192", "-np", "1", "--host", "127.0.0.1", "--port", str(PORT)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        wait_ready(proc)
        ask("Xin chào " * 200)  # khởi động GPU/graph, không dùng chung prefix với prompt đo
        return [ask(build_prompt(o, QUESTIONS[i % len(QUESTIONS)], stable_first)) for i, o in enumerate(ORDERS)]
    finally:
        proc.terminate()
        proc.wait(timeout=20)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    for stable_first in (True, False):
        rows = run_layout(sys.argv[1], sys.argv[2], stable_first)
        print(f"\n{'prefix ổn định trước' if stable_first else 'order ID lên đầu'}")
        print(f"{'đơn':>4} | {'token từ cache':>14} | {'token phải tính':>15} | {'TTFT (ms)':>9}")
        for order, r in zip(ORDERS, rows):
            print(f"{order:>4} | {r['cached']:>14} | {r['computed']:>15} | {r['ttft_ms']:>9.0f}")
        cached, total = sum(r["cached"] for r in rows), sum(r["cached"] + r["computed"] for r in rows)
        print(f"Token hit rate {cached / total:.1%} | TTFT trung vị {statistics.median(r['ttft_ms'] for r in rows):.0f} ms")
