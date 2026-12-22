
"""Food Guardian - Baseline vs Agent comparison."""

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evaluation.run_evaluation import (
    TODAY,
    fixture_inventory,
)

COMMON_RECIPE_QUERY = (
    "依照目前的食材庫存，推薦最多三道兩人份、可以立即製作的料理。"
    "如果材料不足，請明確說明缺少哪些食材及數量，"
    "不要假設不存在的庫存。"
)
from evaluation.baseline_evaluation import build_prompt
from src.config import GOOGLE_API_KEY, GEMINI_MODEL

RESULT_FILE = ROOT / "evaluation/results/comparison_runs.jsonl"


class FixtureInventory:
    """固定測試庫存，不讀取正式 SQLite。"""

    def get_items(
        self,
        status="active",
        category=None,
        storage_location=None
    ):
        return fixture_inventory(TODAY)


def run_baseline():
    """一般 LLM：不使用 Tool Calling。"""
    from google import genai

    client = genai.Client(api_key=GOOGLE_API_KEY)

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=build_prompt()
    )

    return response.text or "", []


def run_agent():
    """Food Guardian：透過 Agent 工具查詢。"""
    import src.agent.gemini_graph as graph
    from src.agent.gemini_graph import GeminiFoodAgent

    original = graph.recommend_for_servings

    def fixed_recommend(*args, **kwargs):
        kwargs["today"] = TODAY
        kwargs["limit"] = 3
        return original(*args, **kwargs)

    agent = GeminiFoodAgent(
        FixtureInventory(),
        model_name=GEMINI_MODEL
    )

    with patch.object(
        graph,
        "recommend_for_servings",
        fixed_recommend
    ):
        answer = agent.process_query(COMMON_RECIPE_QUERY)

    return answer, agent.last_trace


def save_result(result):
    RESULT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with RESULT_FILE.open(
        "a",
        encoding="utf-8"
    ) as f:
        f.write(
            json.dumps(
                result,
                ensure_ascii=False,
                default=str
            ) + "\n"
        )


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--mode",
        choices=["baseline", "agent"],
        required=True
    )

    args = parser.parse_args()

    if not GOOGLE_API_KEY:
        print("尚未設定 GOOGLE_API_KEY")
        return

    # 確保 Baseline 包含共同測試問題
    if COMMON_RECIPE_QUERY not in build_prompt():
        raise ValueError("Baseline Prompt 尚未統一")

    print("===== 正式比較實驗 =====")
    print("測試編號：COMPARE-01")
    print("方法：", args.mode)
    print("模型：", GEMINI_MODEL)
    print("測試日期：", TODAY)
    print("共同問題：", COMMON_RECIPE_QUERY)

    result = {
        "case_id": "COMPARE-01",
        "run_timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "test_date": TODAY.isoformat(),
        "mode": args.mode,
        "model": GEMINI_MODEL,
        "user_query": COMMON_RECIPE_QUERY,
        "status": "",
        "seconds": 0,
        "answer": "",
        "tool_trace": [],
        "error": ""
    }

    start = time.perf_counter()

    try:
        if args.mode == "baseline":
            answer, trace = run_baseline()
        else:
            answer, trace = run_agent()

        result["answer"] = answer
        result["tool_trace"] = trace
        result["status"] = (
            "SUCCESS" if answer.strip()
            else "EMPTY_RESPONSE"
        )

    except Exception as exc:
        result["status"] = "API_OR_RUNTIME_ERROR"
        result["error"] = (
            f"{type(exc).__name__}: {str(exc)[:500]}"
        )

    finally:
        result["seconds"] = round(
            time.perf_counter() - start, 3
        )
        save_result(result)

    print("\n執行狀態：", result["status"])
    print("執行時間：", result["seconds"], "秒")

    if result["status"] == "SUCCESS":
        print("\n===== 模型回答 =====")
        print(result["answer"])
        print("\n工具呼叫次數：", len(result["tool_trace"]))
    else:
        print("錯誤：", result["error"])

    print("\n結果已保存至：", RESULT_FILE)


if __name__ == "__main__":
    main()
