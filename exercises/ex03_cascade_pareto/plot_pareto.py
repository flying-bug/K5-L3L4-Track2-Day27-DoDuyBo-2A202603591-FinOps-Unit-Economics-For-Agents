"""Bài 3 (tuỳ chọn) · Vẽ pareto.csv thành pareto.png. Chạy cascade.py trước; cần `pip install matplotlib`.

    python ex03_cascade_pareto/plot_pareto.py
"""

import csv

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from cascade import generate_eval_dataset, large_only

INK, MUTED, GRID, BLUE, ORANGE = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230"

with open("pareto.csv", encoding="utf-8") as f:
    rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(f)]
base = large_only(generate_eval_dataset())


def xy(r):
    return r["cost_per_resolved"] * 1000, r["resolution_rate"] * 100


fig, ax = plt.subplots(figsize=(9, 5.4), dpi=160)
ax.plot(*zip(*map(xy, rows)), color=BLUE, lw=2, marker="o", ms=9, mec="white", mew=2, label="Cascade Haiku → Sonnet")
ax.plot(*xy(base), color=ORANGE, marker="D", ms=10, mec="white", mew=2, ls="none", label="Gọi thẳng Sonnet")
ax.axhline(90, color=MUTED, lw=1.5, ls=(0, (6, 4)), zorder=1)
ax.text(9.35, 90.3, "Eval gate 90%", color=MUTED, ha="right", va="bottom")

labels = {0.3: "0.0–0.3 (chỉ Haiku)", 0.6: "0.6 · rẻ nhất\nqua gate", 0.7: "0.7", 0.8: "0.8", 0.9: "0.9", 1.0: "1.0"}
for r in rows:
    if r["threshold"] in labels:
        # Nhãn 0.6 nằm bên trái phía trên để không đè lên đường gate.
        offset, ha = ((-9, 8), "right") if r["threshold"] == 0.6 else ((9, -14), "left")
        ax.annotate(labels[r["threshold"]], xy(r), xytext=offset, textcoords="offset points", ha=ha, color=INK)

ax.set(xlim=(0, 9.5), ylim=(80, 100), yticks=range(80, 101, 5), xlabel="Cost per resolved ticket (USD / 1.000 ticket)", ylabel="Resolution rate (%)")
ax.set_title("Cascade ngưỡng 0.6 rẻ hơn gọi thẳng Sonnet 76% nhưng chỉ vừa qua gate", loc="left", color=INK, weight="bold")
ax.grid(color=GRID, lw=1)
ax.set_axisbelow(True)
ax.spines[:].set_visible(False)
ax.tick_params(colors=MUTED, length=0)
ax.xaxis.label.set_color(MUTED)
ax.yaxis.label.set_color(MUTED)
ax.legend(loc="lower right", frameon=False, labelcolor=INK)
fig.tight_layout()
fig.savefig("pareto.png")
