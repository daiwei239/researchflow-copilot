import json

from openai import OpenAI

from app.config import get_config
from app.workflow.state import ResearchFlowState


def run_strengths_agent(state: ResearchFlowState) -> dict:
    """
    StrengthsAgent:
    1. 读取 retrieved_context 与 planning_result
    2. 仅生成优点内容
    3. 返回增量更新 dict
    """
    user_query = state["user_query"]
    retrieved_context = state["retrieved_context"]
    planning_result = state["planning_result"]

    if not retrieved_context.strip():
        return {
            "strengths_result": "未检索到可用上下文，暂时无法总结优点。",
            "messages": [
                {
                    "role": "system",
                    "content": "StrengthsAgent: retrieved_context 为空，未执行优点总结。"
                }
            ],
        }

    # 如果 planning_result 存在，尽量检查当前是否需要执行 strengths 子任务
    try:
        if planning_result.strip():
            planning_data = json.loads(planning_result)
            subtasks = planning_data.get("subtasks", [])
            if "strengths" not in subtasks:
                return {
                    "strengths_result": "",
                    "messages": [
                        {
                            "role": "system",
                            "content": "StrengthsAgent: 当前规划中未包含 strengths 子任务，已跳过。"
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
你是一个文档优点子任务 Agent。
你的职责只有一个：基于给定上下文，总结文档中的优点、优势或亮点。

要求：
1. 严格基于给定上下文，不要虚构。
2. 用中文输出。
3. 输出 2~4 句话即可，不要分点，不要加标题。
4. 重点总结方法、结果、设计或工程实现上的积极方面。
5. 如果信息不足，请明确写“根据当前检索到的内容，信息不足以完全总结优点”。
""".strip()

    user_prompt = f"""
用户问题：
{user_query}

文档上下文：
{retrieved_context}

请只输出优点内容。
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

        strengths_result = (response.choices[0].message.content or "").strip()

        return {
            "strengths_result": strengths_result,
            "messages": [
                {
                    "role": "system",
                    "content": f"StrengthsAgent: 已完成优点总结，strengths_result 长度为 {len(strengths_result)}。"
                }
            ],
        }

    except Exception as e:
        return {
            "strengths_result": f"StrengthsAgent 调用模型失败：{str(e)}",
            "messages": [
                {
                    "role": "system",
                    "content": f"StrengthsAgent: 调用模型失败，错误信息：{str(e)}"
                }
            ],
        }