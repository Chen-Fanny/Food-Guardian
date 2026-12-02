from unittest.mock import patch

from evaluation.run_evaluation import fixture_inventory, TODAY
from src.agent.gemini_graph import GeminiFoodAgent
import src.agent.gemini_graph as graph


class FixtureInventory:
    def get_items(
        self, status="active",
        category=None,
        storage_location=None
    ):
        return fixture_inventory(TODAY)


original = graph.recommend_for_servings


def fixed_recommend(*args, **kwargs):
    kwargs["today"] = TODAY
    kwargs["limit"] = 3
    return original(*args, **kwargs)


# 使用測試替身，不需呼叫 Gemini API
from unittest.mock import MagicMock

agent = GeminiFoodAgent(
    FixtureInventory(),
    model=MagicMock()
)

recipe_tool = next(
    tool for tool in agent.tools
    if tool.name == "recommend_recipes_for_servings_tool"
)

with patch.object(
    graph, "recommend_for_servings", fixed_recommend
):
    result = recipe_tool.invoke({
        "servings": 2,
        "mode": "ready_now"
    })

print(result)
