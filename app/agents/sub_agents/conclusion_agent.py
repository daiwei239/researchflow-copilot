import json

from openai import OpenAI

from app.config import get_config
from app.workflow.state import ResearchFlowState


def run_conclusion_agent(state: ResearchFlowState) -> dict:
    """
    ConclusionAgent:
    1. 读取 retrieved_context 与 planning_result
    2. 仅生成针对用户问题的结论
    3. 返回增量更新 dict
    """
    user_query = state["user_query"]
    retrieved_context = state["retrieved_context"]
    planning_result = state["planning_result"]

    if not retrieved_context.strip():
        return {
            "conclusion_result": "未检索到可用上下文，暂时无法生成结论。",
            "messages": [
                {
                    "role": "system",
                    "content": "ConclusionAgent: retrieved_context 为空，未执行结论生成。"
                }
            ],
        }

    # 如果 planning_result 存在，尽量检查当前是否需要执行 conclusion 子任务
    try:
        if planning_result.strip():
            planning_data = json.loads(planning_result)
            subtasks = planning_data.get("subtasks", [])
            if "conclusion" not in subtasks:
                return {
                    "conclusion_result": "",
                    "messages": [
                        {
                            "role": "system",
                            "content": "ConclusionAgent: 当前规划中未包含 conclusion 子任务，已跳过。"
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
你是一个文档结论子任务 Agent。
你的职责只有一个：基于给定上下文，围绕用户问题输出最终结论。

要求：
1. 严格基于给定上下文，不要虚构。
2. 用中文输出。
3. 输出 2~4 句话即可，不要分点，不要加标题。
4. 要直接回应用户问题，不要只复述文档内容。
5. 如果信息不足，请明确写“根据当前检索到的内容，信息不足以完全判断”。
""".strip()

    user_prompt = f"""
用户问题：
{user_query}

文档上下文：
{retrieved_context}

请只输出针对用户问题的结论内容。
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

        conclusion_result = (response.choices[0].message.content or "").strip()

        return {
            "conclusion_result": conclusion_result,
            "messages": [
                {
                    "role": "system",
                    "content": f"ConclusionAgent: 已完成结论生成，conclusion_result 长度为 {len(conclusion_result)}。"
                }
            ],
        }

    except Exception as e:
        return {
            "conclusion_result": f"ConclusionAgent 调用模型失败：{str(e)}",
            "messages": [
                {
                    "role": "system",
                    "content": f"ConclusionAgent: 调用模型失败，错误信息：{str(e)}"
                }
            ],
        }