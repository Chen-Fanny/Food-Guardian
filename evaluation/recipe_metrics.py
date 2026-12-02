
from evaluation.run_evaluation import fixture_inventory, TODAY
from src.services.portion_service import recommend_for_servings

inventory = fixture_inventory()

recipes = recommend_for_servings(
    inventory,
    servings=2,
    mode="ready_now",
    today=TODAY
)

total_recipes = len(recipes)
feasible = sum(r["can_make_now"] for r in recipes)

# 食譜可行率
feasibility_rate = (
    feasible / total_recipes * 100
    if total_recipes else 0
)

print("===== 食譜可行率 =====")
print(f"推薦食譜總數：{total_recipes}")
print(f"可立即製作數量：{feasible}")
print(f"食譜可行率：{feasibility_rate:.2f}%")

print("\n===== 庫存匹配分析 =====")

total_required = 0
matched_types = 0
enough_quantity = 0

for recipe in recipes:
    requirements = recipe["ingredient_requirements"]

    for item in requirements:
        total_required += 1

        status = item["status"]

        # 已有食材種類，但數量可能不足
        if status in ("enough", "insufficient"):
            matched_types += 1

        # 食材數量完全足夠
        if status == "enough":
            enough_quantity += 1

if total_required:
    type_match_rate = matched_types / total_required * 100
    quantity_match_rate = enough_quantity / total_required * 100
else:
    type_match_rate = 0
    quantity_match_rate = 0

print(f"食材需求項目總數：{total_required}")
print(f"種類匹配項目數：{matched_types}")
print(f"數量足夠項目數：{enough_quantity}")
print(f"食材種類匹配率：{type_match_rate:.2f}%")
print(f"食材數量匹配率：{quantity_match_rate:.2f}%")
