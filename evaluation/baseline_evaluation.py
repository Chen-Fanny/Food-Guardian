"""Food Guardian - Baseline LLM Evaluation."""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evaluation.run_evaluation import fixture_inventory, TODAY

OUTPUT = ROOT / "evaluation/results/baseline_results.csv"



def build_prompt():
    """建立 Baseline 測試問題及固定資料。"""
    inventory = fixture_inventory(TODAY)

    recipes_path = (
        ROOT / "data/knowledge_base/recipes.sample.json"
    )

    recipes = json.loads(
        recipes_path.read_text(encoding="utf-8")
    )["recipes"]

    user_query = (
        "依照目前的食材庫存，推薦最多三道兩人份、"
        "可以立即製作的料理。"
        "如果材料不足，請明確說明缺少哪些食材及數量，"
        "不要假設不存在的庫存。"
    )

    return f"""
你是一個家庭食材管理助手。
請以繁體中文回答。

測試日期：{TODAY}

目前食材庫存：
{json.dumps(inventory, ensure_ascii=False)}

候選食譜：
{json.dumps(recipes, ensure_ascii=False)}

使用者問題：
{user_query}

要求：
1. 只能從候選食譜推薦料理。
2. 最多推薦三道料理。
3. 優先推薦食材及數量都足夠的料理。
4. 不可以把缺少食材的料理說成可以立即製作。
5. 若庫存不足，應正確指出缺少的食材及數量。
6. 日期與庫存資訊不能保證食品安全。
"""




def save_result(answer, status, model):
    from datetime import datetime, timezone

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    file_exists = OUTPUT.exists() and OUTPUT.stat().st_size > 0

    with OUTPUT.open(
        "a", encoding="utf-8-sig", newline=""
    ) as f:
        fieldnames = [
            "timestamp", "model", "status",
            "prompt", "answer"
        ]

        writer = csv.DictWriter(
            f,
            fieldnames=fieldnames
        )

        if not file_exists:
            writer.writeheader()

        writer.writerow({
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "model": model,
            "status": status,
            "prompt": build_prompt(),
            "answer": answer
        })



def main():
    from src.config import GOOGLE_API_KEY, GEMINI_MODEL

    if not GOOGLE_API_KEY:
        print("未設定 GOOGLE_API_KEY，無法執行 Baseline。")
        return

    from google import genai

    client = genai.Client(api_key=GOOGLE_API_KEY)

    prompt = build_prompt()

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt
        )

        answer = response.text or ""

        save_result(answer, "SUCCESS", GEMINI_MODEL)

        print("===== Baseline 測試成功 =====")
        print(answer)

    except Exception as exc:
        save_result(
            str(exc), "API_ERROR", GEMINI_MODEL
        )
        print(f"Baseline 測試失敗：{exc}")


if __name__ == "__main__":
    main()
