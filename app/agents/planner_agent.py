import json

from app.workflow.state import ResearchFlowState


def _infer_priority_fields(user_query: str) -> list[str]:
    """
    根据用户问题，推断当前最关注的字段。
    这里只做轻量规则判断，保证稳定性。
    """
    query = user_query.lower()

    priorities = []

    if any(word in query for word in ["摘要", "总结", "概述", "summary"]):
        priorities.append("summary")

    if any(word in query for word in ["方法", "思路", "做法", "method"]):
        priorities.append("core_method")

    if any(word in query for word in ["优点", "优势", "亮点", "strength"]):
        priorities.append("strengths")

    if any(word in query for word in ["局限", "缺点", "问题", "不足", "limitations"]):
        priorities.append("limitations")

    if any(word in query for word in ["结论", "建议", "评价", "conclusion"]):
        priorities.append("conclusion")

    # 如果用户问题没有明显偏向，就默认全做
    if not priorities:
        priorities = [
            "summary",
            "core_method",
            "strengths",
            "limitations",
            "conclusion",
        ]

    # 去重并保持顺序
    seen = set()
    ordered = []
    for item in priorities:
        if item not in seen:
            seen.add(item)
            ordered.append(item)

    return ordered


def run_planner_agent(state: ResearchFlowState) -> dict:
    """
    PlannerAgent:
    1. 读取 user_query 与 retrieved_context
    2. 生成当前任务的子任务规划
    3. 返回增量更新 dict
    """
    user_query = state["user_query"]
    retrieved_context = state["retrieved_context"]

    if not retrieved_context.strip():
        planning = {
            "subtasks": [],
            "priority_fields": [],
            "note": "retrieved_context 为空，无法执行任务拆解。",
        }
        return {
            "planning_result": json.dumps(planning, ensure_ascii=False, indent=2),
            "messages": [
                {
                    "role": "system",
                    "content": "PlannerAgent: retrieved_context 为空，未生成有效任务拆解。"
                }
            ],
        }

    priority_fields = _infer_priority_fields(user_query)

    # 当前第一版固定拆成这 5 个字段级子任务
    subtasks = [
        "summary",
        "core_method",
        "strengths",
        "limitations",
        "conclusion",
    ]

    planning = {
        "subtasks": subtasks,
        "priority_fields": priority_fields,
        "note": "当前为第一版任务分解式 multi-agent 规划，采用固定字段拆解。",
    }

    return {
        "planning_result": json.dumps(planning, ensure_ascii=False, indent=2),
        "messages": [
            {
                "role": "system",
                "content": (
                    "PlannerAgent: 已完成任务拆解，"
                    f"subtasks={subtasks}，"
                    f"priority_fields={priority_fields}。"
                )
            }
        ],
    }