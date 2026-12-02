import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent

# 使用先前成功的三筆測試紀錄
file_path = BASE / "results" / (
    "live_results_20261118T082111628204Z.csv"
)

df = pd.read_csv(file_path)

successful = df[df["execution_status"] == "PASS"]

print("===== Gemini 工具呼叫評估 =====")
print(f"總測試數：{len(df)}")
print(f"工具選擇通過數：{len(successful)}")
print(f"工具選擇通過率：{len(successful) / len(df) * 100:.2f}%")

print("\n===== 各案例執行時間 =====")
print(successful[["id", "seconds"]].to_string(index=False))

print("\n===== 平均執行時間 =====")
print(f"{successful['seconds'].mean():.2f} 秒")
