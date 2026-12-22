"""Food Guardian - Baseline vs Agent Comparison."""

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "evaluation" / "results"

input_file = RESULTS / "comparison_scores.csv"

if not input_file.exists():
    print("尚未建立 comparison_scores.csv")
    print("請先完成兩種方法的人工評分。")
    raise SystemExit(0)

df = pd.read_csv(input_file)

required = [
    "case_id",
    "model",
    "recipe_feasible",
    "matched_ingredients",
    "total_ingredients"
]

for col in required:
    if col not in df.columns:
        raise ValueError(f"缺少欄位：{col}")

# 僅保留完成評分的資料
df = df.dropna(subset=[
    "recipe_feasible",
    "matched_ingredients",
    "total_ingredients"
]).copy()

# 檢查評分資料是否有效
if not df.empty:
    valid = (
        df["recipe_feasible"].isin([0, 1])
        & (df["total_ingredients"] > 0)
        & (df["matched_ingredients"] >= 0)
        & (df["matched_ingredients"] <= df["total_ingredients"])
    )
    if not valid.all():
        raise ValueError("評分資料包含不合理數值")

if df.empty:
    print("目前沒有可比較的有效評分。")
    raise SystemExit(0)

# 每個模型分別計算
results = []

for model, group in df.groupby("model"):
    feasibility = group["recipe_feasible"].mean() * 100

    matching = (
        group["matched_ingredients"].sum()
        / group["total_ingredients"].sum() * 100
    )

    results.append({
        "model": model,
        "evaluated_recipes": len(group),
        "feasibility_rate": round(feasibility, 2),
        "inventory_matching_rate": round(matching, 2)
    })

summary = pd.DataFrame(results)

print("===== Baseline vs Food Guardian =====")
print(summary.to_string(index=False))

summary.to_csv(
    RESULTS / "model_comparison.csv",
    index=False,
    encoding="utf-8-sig"
)
