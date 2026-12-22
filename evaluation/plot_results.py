"""Food Guardian - Evaluation Visualization."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "evaluation" / "results"
CHARTS = RESULTS / "charts"

CHARTS.mkdir(parents=True, exist_ok=True)

# Windows Chinese font
available_fonts = {
    f.name for f in font_manager.fontManager.ttflist
}

for font in ["Microsoft JhengHei", "Microsoft YaHei", "SimHei"]:
    if font in available_fonts:
        plt.rcParams["font.sans-serif"] = [font]
        break

plt.rcParams["axes.unicode_minus"] = False


def save_chart(filename):
    plt.tight_layout()
    plt.savefig(CHARTS / filename, dpi=300, bbox_inches="tight")
    plt.close()


# 圖 1：離線測試結果
with (RESULTS / "summary.json").open(encoding="utf-8") as f:
    summary = json.load(f)

counts = summary["offline"]["counts"]

plt.figure(figsize=(7, 4))
plt.bar(
    ["PASS", "NOT_RUN"],
    [counts.get("PASS", 0), counts.get("NOT_RUN", 0)]
)
plt.title("Offline Evaluation Results")
plt.ylabel("Number of Test Cases")

for i, value in enumerate([
    counts.get("PASS", 0),
    counts.get("NOT_RUN", 0)
]):
    plt.text(i, value + 0.2, str(value), ha="center")

save_chart("01_offline_results.png")


# 圖 2：本地食譜評估
metrics = {
    "Recipe Feasibility": 20.00,
    "Ingredient Type Match": 63.64,
    "Quantity Match": 54.55
}

plt.figure(figsize=(9, 4))
plt.bar(metrics.keys(), metrics.values())
plt.title("Local Recipe Evaluation")
plt.ylabel("Percentage (%)")
plt.ylim(0, 100)
plt.xticks(rotation=10)

for i, value in enumerate(metrics.values()):
    plt.text(i, value + 2, f"{value:.2f}%", ha="center")

save_chart("02_recipe_metrics.png")



# 圖 3：正式比較 API 執行結果
runs_file = RESULTS / "comparison_runs.jsonl"

runs = [
    json.loads(line)
    for line in runs_file.read_text(
        encoding="utf-8"
    ).splitlines()
    if line.strip()
]

labels = []
values = []

for mode in ["baseline", "agent"]:
    records = [
        r for r in runs if r["mode"] == mode
    ]

    if not records:
        continue

    success = sum(
        r["status"] == "SUCCESS"
        for r in records
    )

    failure = len(records) - success

    labels.append(
        f"{mode}\n{success} success / {failure} failed"
    )
    values.append(failure)

plt.figure(figsize=(8, 4))
bars = plt.bar(labels, values)

plt.title("Comparison API Failures")
plt.ylabel("Number of Failed Requests")
plt.ylim(0, max(values) + 1 if values else 1)

for bar, value in zip(bars, values):
    plt.text(
        bar.get_x() + bar.get_width() / 2,
        value + 0.05,
        str(value),
        ha="center"
    )

save_chart("03_api_status.png")


print("===== 圖表已產生 =====")
for file in sorted(CHARTS.glob("*.png")):
    print(file)
