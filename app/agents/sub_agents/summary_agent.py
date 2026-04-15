import json

from openai import OpenAI

from app.config import get_config
from app.workflow.state import ResearchFlowState


def run_summary_agent(state: ResearchFlowState) -> dict:
    """
    SummaryAgent:
    1. 读取 retrieved_context 与 planning_result
    2. 仅生成摘要内容
    3. 返回增量更新 dict
    """
    user_query = state["user_query"]
    retrieved_context = state["retrieved_context"]
    planning_result = state["planning_result"]

    if not retrieved_context.strip():
        return {
            "summary_result": "未检索到可用上下文，暂时无法生成摘要。",
            "messages": [
                {
                    "role": "system",
                    "content": "SummaryAgent: retrieved_context 为空，未执行摘要生成。"
                }
            ],
        }

    # 如果 planning_result 存在，尽量检查当前是否需要执行 summary 子任务
    try:
        if planning_result.strip():
            planning_data = json.loads(planning_result)
            subtasks = planning_data.get("subtasks", [])
            if "summary" not in subtasks:
                return {
                    "summary_result": "",
                    "messages": [
                        {
                            "role": "system",
                            "content": "SummaryAgent: 当前规划中未包含 summary 子任务，已跳过。"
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
你是一个文档摘要子任务 Agent。
你的职责只有一个：基于给定上下文，生成简洁、准确的摘要。

要求：
1. 严格基于给定上下文，不要虚构。
2. 用中文输出。
3. 输出 3~5 句话即可，不要分点，不要加标题。
4. 如果信息不足，请明确写“根据当前检索到的内容，信息不足以完全总结”。
""".strip()

    user_prompt = f"""
用户问题：
{user_query}

文档上下文：
{retrieved_context}

请只输出摘要内容。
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

        summary_result = (response.choices[0].message.content or "").strip()

        return {
            "summary_result": summary_result,
            "messages": [
                {
                    "role": "system",
                    "content": f"SummaryAgent: 已完成摘要生成，summary_result 长度为 {len(summary_result)}。"
                }
            ],
        }

    except Exception as e:
        return {
            "summary_result": f"SummaryAgent 调用模型失败：{str(e)}",
            "messages": [
                {
                    "role": "system",
                    "content": f"SummaryAgent: 调用模型失败，错误信息：{str(e)}"
                }
            ],
        }