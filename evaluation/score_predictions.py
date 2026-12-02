
"""Food Guardian - Recipe Prediction Evaluation."""

from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parent


def main():
    truth = pd.read_csv(BASE / "ground_truth.csv")
    predictions = pd.read_csv(
        BASE / "results" / "recipe_predictions.csv"
    )

    if predictions.empty:
        print("目前沒有實際模型預測資料。")
        return

    required = ["case_id", "model", "recipe", "predicted"]
    if not all(col in predictions.columns for col in required):
        raise ValueError("預測資料缺少必要欄位")

    # 使用食譜名稱對照目前固定庫存的標準答案
    results = predictions.merge(
        truth[["recipe", "can_make_now"]],
        on="recipe",
        how="left",
        validate="many_to_one"
    )

    results = results.rename(
        columns={"can_make_now": "actual"}
    )

    # 無法判定或找不到標準答案，不直接當成錯誤
    valid = results.dropna(
        subset=["predicted", "actual"]
    ).copy()

    if valid.empty:
        print("目前沒有可評分的資料。")
        return

    valid["predicted"] = pd.to_numeric(
        valid["predicted"], errors="raise"
    ).astype(int)

    valid["actual"] = valid["actual"].astype(int)

    if not valid["predicted"].isin([0, 1]).all():
        raise ValueError("predicted 必須為 0 或 1")

    valid["correct"] = (
        valid["predicted"] == valid["actual"]
    ).astype(int)

    print("===== 各筆預測結果 =====")
    print(
        valid[
            ["case_id", "model", "recipe",
             "predicted", "actual", "correct"]
        ].to_string(index=False)
    )

    summary = (
        valid.groupby("model")
        .agg(
            total=("correct", "size"),
            correct=("correct", "sum"),
            accuracy=("correct", "mean")
        )
        .reset_index()
    )

    summary["accuracy"] *= 100

    print("\n===== 各模型評估結果 =====")
    print(summary.to_string(index=False))

    output = BASE / "results" / "prediction_scores.csv"
    valid.to_csv(
        output, index=False, encoding="utf-8-sig"
    )

    print(f"\n結果已儲存至：{output}")


if __name__ == "__main__":
    main()
