"""Bài 5 câu 4 (tuỳ chọn) · Đo lại bẫy near-miss bằng embedding thật.

embeddinggemma chạy local qua Ollama (`ollama pull embeddinggemma`). Có thêm GEMINI_API_KEY
thì đo cả gemini-embedding-001, model dùng trong semantic_cache.py:

    python ex05_semantic_cache_trap/real_embedding.py
"""

from __future__ import annotations

import json
import os
import urllib.request

import numpy as np

from trap import embed, entity_guard, evaluate_threshold, load_pairs, score_pairs


def ollama_embed(text: str) -> np.ndarray:
    body = json.dumps({"model": "embeddinggemma", "input": text}).encode()
    req = urllib.request.Request("http://127.0.0.1:11434/api/embed", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return np.array(json.load(resp)["embeddings"][0])


def gemini_embed(text: str) -> np.ndarray:
    body = json.dumps({"content": {"parts": [{"text": text}]}}).encode()
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-embedding-001:embedContent", body,
        {"Content-Type": "application/json", "x-goog-api-key": os.environ["GEMINI_API_KEY"]})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return np.array(json.load(resp)["embedding"]["values"])


if __name__ == "__main__":
    embedders = [("trigram (offline)", embed), ("embeddinggemma", ollama_embed)]
    if os.environ.get("GEMINI_API_KEY"):
        embedders.append(("gemini-embedding-001", gemini_embed))
    for name, fn in embedders:
        scored = score_pairs(load_pairs(), embed_fn=fn)
        print(f"\n== {name}")
        for same, label in ((False, "near-miss"), (True, "paraphrase")):
            sims = [s["similarity"] for s in scored if s["same_answer"] is same]
            print(f"{label:<10}: min {min(sims):.3f} | trung bình {np.mean(sims):.3f} | max {max(sims):.3f}")
        for th in (0.80, 0.85, 0.90, 0.95, 0.98):
            r, g = evaluate_threshold(scored, th), evaluate_threshold(scored, th, guard=entity_guard)
            print(f"ngưỡng {th:.2f}: {r['true_hits']} hit đúng, {r['false_hits']} false hit "
                  f"({r['false_hit_rate']:.0%}) | có guard: {g['true_hits']} đúng, {g['false_hits']} false")
