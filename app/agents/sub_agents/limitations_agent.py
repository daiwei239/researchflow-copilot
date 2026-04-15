import json

from openai import OpenAI

from app.config import get_config
from app.workflow.state import ResearchFlowState


def run_limitations_agent(state: ResearchFlowState) -> dict:
    """
    LimitationsAgent:
    1. 读取 retrieved_context 与 planning_result
    2. 仅生成局限内容
    3. 返回增量更新 dict
    """
    user_query = state["user_query"]
    retrieved_context = state["retrieved_context"]
    planning_result = state["planning_result"]

    if not retrieved_context.strip():
        return {
            "limitations_result": "未检索到可用上下文，暂时无法总结局限。",
            "messages": [
                {
                    "role": "system",
                    "content": "LimitationsAgent: retrieved_context 为空，未执行局限总结。"
                }
            ],
        }

    # 如果 planning_result 存在，尽量检查当前是否需要执行 limitations 子任务
    try:
        if planning_result.strip():
            planning_data = json.loads(planning_result)
            subtasks = planning_data.get("subtasks", [])
            if "limitations" not in subtasks:
                return {
                    "limitations_result": "",
                    "messages": [
                        {
                            "role": "system",
                            "content": "LimitationsAgent: 当前规划中未包含 limitations 子任务，已跳过。"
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
你是一个文档局限子任务 Agent。
你的职责只有一个：基于给定上下文，总结文档中的局限、不足、风险点或未来需要改进的地方。

要求：
1. 严格基于给定上下文，不要虚构。
2. 用中文输出。
3. 输出 2~4 句话即可，不要分点，不要加标题。
4. 可以从方法限制、实验边界、工程约束、信息不完整等角度总结。
5. 如果信息不足，请明确写“根据当前检索到的内容，信息不足以完全总结局限”。
""".strip()

    user_prompt = f"""
用户问题：
{user_query}

文档上下文：
{retrieved_context}

请只输出局限内容。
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

        limitations_result = (response.choices[0].message.content or "").strip()

        return {
            "limitations_result": limitations_result,
            "messages": [
                {
                    "role": "system",
                    "content": f"LimitationsAgent: 已完成局限总结，limitations_result 长度为 {len(limitations_result)}。"
                }
            ],
        }

    except Exception as e:
        return {
            "limitations_result": f"LimitationsAgent 调用模型失败：{str(e)}",
            "messages": [
                {
                    "role": "system",
                    "content": f"LimitationsAgent: 调用模型失败，错误信息：{str(e)}"
                }
            ],
        }