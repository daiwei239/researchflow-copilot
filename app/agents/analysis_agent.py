from openai import OpenAI

from app.config import get_config
from app.workflow.state import ResearchFlowState


def _clean_json_text(text: str) -> str:
    """
    清理模型可能返回的 ```json ... ``` 包裹，尽量保留纯 JSON 字符串。
    """
    text = text.strip()

    if text.startswith("```json"):
        text = text[len("```json"):].strip()
    elif text.startswith("```"):
        text = text[len("```"):].strip()

    if text.endswith("```"):
        text = text[:-3].strip()

    return text


def run_analysis_agent(state: ResearchFlowState) -> dict:
    """
    AnalysisAgent（LangGraph 推荐风格）:
    1. 从 state 中读取 user_query 和 retrieved_context
    2. 调用模型进行文档分析
    3. 返回对 state 的增量更新
    """
    user_query = state["user_query"]
    retrieved_context = state["retrieved_context"]

    if not retrieved_context.strip():
        return {
            "analysis_result": "未检索到可用上下文，暂时无法完成分析。",
            "messages": [
                {
                    "role": "system",
                    "content": "AnalysisAgent: retrieved_context 为空，未执行模型分析。"
                }
            ],
        }

    config = get_config()

    client = OpenAI(
        api_key=config.api_key,
        base_url=config.base_url,
    )

    system_prompt = """
你是一个技术文档分析助手。
你必须严格基于给定的文档上下文进行分析，不要虚构文档中没有的信息。

你必须输出合法 JSON，不要输出 Markdown，不要输出额外解释。
JSON 字段固定为：
{
  "summary": "摘要",
  "core_method": "核心方法",
  "strengths": "优点",
  "limitations": "局限",
  "conclusion": "针对用户问题的结论"
}

要求：
1. 所有字段都必须返回。
2. 内容必须基于文档上下文。
3. 如果某部分信息不足，请明确写“根据当前检索到的内容，信息不足以完全判断”。
""".strip()

    user_prompt = f"""
用户问题：
{user_query}

文档上下文：
{retrieved_context}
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

        analysis_result = response.choices[0].message.content or ""
        analysis_result = _clean_json_text(analysis_result)

        return {
            "analysis_result": analysis_result,
            "messages": [
                {
                    "role": "system",
                    "content": f"AnalysisAgent: 已完成模型分析，analysis_result 长度为 {len(analysis_result)}。"
                }
            ],
        }

    except Exception as e:
        error_msg = f"AnalysisAgent 调用模型失败：{str(e)}"
        return {
            "analysis_result": error_msg,
            "messages": [
                {
                    "role": "system",
                    "content": f"AnalysisAgent: 调用模型失败，错误信息：{str(e)}"
                }
            ],
        }