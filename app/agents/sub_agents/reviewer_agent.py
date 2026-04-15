from openai import OpenAI

from app.config import get_config
from app.workflow.state import ResearchFlowState


def run_reviewer_agent(state: ResearchFlowState) -> dict:
    """
    ReviewerAgent:
    1. 读取各 sub-agent 的结果
    2. 做一致性检查与整体复核
    3. 输出 review_result
    """
    user_query = state["user_query"]

    summary_result = state["summary_result"].strip()
    method_result = state["method_result"].strip()
    strengths_result = state["strengths_result"].strip()
    limitations_result = state["limitations_result"].strip()
    conclusion_result = state["conclusion_result"].strip()

    available_parts = [
        summary_result,
        method_result,
        strengths_result,
        limitations_result,
        conclusion_result,
    ]

    if not any(available_parts):
        return {
            "review_result": "没有可复核的子任务结果。",
            "messages": [
                {
                    "role": "system",
                    "content": "ReviewerAgent: 上游子任务结果为空，未执行复核。"
                }
            ],
        }

    config = get_config()

    client = OpenAI(
        api_key=config.api_key,
        base_url=config.base_url,
    )

    system_prompt = """
你是一个文档分析复核子任务 Agent。
你的职责是对已有的摘要、方法、优点、局限、结论进行整体检查，并输出简洁的复核意见。

要求：
1. 严格基于给定内容，不要虚构。
2. 用中文输出。
3. 输出 2~4 句话即可，不要分点，不要加标题。
4. 重点检查：
   - 各字段之间是否基本一致
   - 结论是否回应了用户问题
   - 是否存在明显空泛、冲突或遗漏
5. 如果整体质量正常，可以明确写“整体内容基本一致，结论能够回应用户问题”。
""".strip()

    user_prompt = f"""
用户问题：
{user_query}

摘要：
{summary_result or "未提供"}

核心方法：
{method_result or "未提供"}

优点：
{strengths_result or "未提供"}

局限：
{limitations_result or "未提供"}

结论：
{conclusion_result or "未提供"}

请输出复核意见。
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

        review_result = (response.choices[0].message.content or "").strip()

        return {
            "review_result": review_result,
            "messages": [
                {
                    "role": "system",
                    "content": f"ReviewerAgent: 已完成整体复核，review_result 长度为 {len(review_result)}。"
                }
            ],
        }

    except Exception as e:
        return {
            "review_result": f"ReviewerAgent 调用模型失败：{str(e)}",
            "messages": [
                {
                    "role": "system",
                    "content": f"ReviewerAgent: 调用模型失败，错误信息：{str(e)}"
                }
            ],
        }