import json

from openai import OpenAI

from app.config import get_config
from app.workflow.state import ResearchFlowState


def run_method_agent(state: ResearchFlowState) -> dict:
    """
    MethodAgent:
    1. 读取 retrieved_context 与 planning_result
    2. 仅生成核心方法内容
    3. 返回增量更新 dict
    """
    user_query = state["user_query"]
    retrieved_context = state["retrieved_context"]
    planning_result = state["planning_result"]

    if not retrieved_context.strip():
        return {
            "method_result": "未检索到可用上下文，暂时无法总结核心方法。",
            "messages": [
                {
                    "role": "system",
                    "content": "MethodAgent: retrieved_context 为空，未执行核心方法总结。"
                }
            ],
        }

    # 如果 planning_result 存在，尽量检查当前是否需要执行 core_method 子任务
    try:
        if planning_result.strip():
            planning_data = json.loads(planning_result)
            subtasks = planning_data.get("subtasks", [])
            if "core_method" not in subtasks:
                return {
                    "method_result": "",
                    "messages": [
                        {
                            "role": "system",
                            "content": "MethodAgent: 当前规划中未包含 core_method 子任务，已跳过。"
                        }
                    ],
                }
    except Exception:
        # planning_result 解析失败时，默认继续执行，不阻塞主流程
        pass

    config = get_config()

    client = OpenAI(
        api_key=config.api_key,
        base_url=config.base_url,
    )

    system_prompt = """
你是一个文档核心方法子任务 Agent。
你的职责只有一个：基于给定上下文，提炼并总结文档的核心方法。

要求：
1. 严格基于给定上下文，不要虚构。
2. 用中文输出。
3. 输出 3~5 句话即可，不要分点，不要加标题。
4. 重点说明“做了什么”“怎么做的”。
5. 如果信息不足，请明确写“根据当前检索到的内容，信息不足以完全总结核心方法”。
""".strip()

    user_prompt = f"""
用户问题：
{user_query}

文档上下文：
{retrieved_context}

请只输出核心方法内容。
""".strip()

    try:
        response = client.chat.completions.create(
            model=config.model_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )

        method_result = (response.choices[0].message.content or "").strip()

        return {
            "method_result": method_result,
            "messages": [
                {
                    "role": "system",
                    "content": f"MethodAgent: 已完成核心方法总结，method_result 长度为 {len(method_result)}。"
                }
            ],
        }

    except Exception as e:
        return {
            "method_result": f"MethodAgent 调用模型失败：{str(e)}",
            "messages": [
                {
                    "role": "system",
                    "content": f"MethodAgent: 调用模型失败，错误信息：{str(e)}"
                }
            ],
        }