from openai import OpenAI

from app.config import get_config
from app.workflow.state import ResearchFlowState

def run_analysis_agent(state:ResearchFlowState)->ResearchFlowState:
    """
    AnalysisAgent:
    1. 从 state 中读取 user_query 和 retrieved_context
    2. 调用模型进行分析
    3. 把分析结果写回 state["analysis_result"]
    """
    user_query = state["user_query"]
    retrieved_context = state["retrieved_context"]

    # 改动：没有检索上下文时，直接返回，避免空跑模型
    if not retrieved_context.strip():
        # state["analysis_result"] = "未检索到可用上下文，暂时无法完成分析。"
        # state["messages"].append({
        #     "role": "system",
        #     "content": "AnalysisAgent: retrieved_context 为空，未执行模型分析。"
        # })
        # return state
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

请用 Markdown 输出，并尽量包含以下结构：
## 摘要
## 核心方法
## 优点
## 局限
## 针对用户问题的结论

如果上下文不足，请明确说明“根据当前检索到的内容，信息不足以完全判断”。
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
        # state["analysis_result"] = analysis_result

        # state["messages"].append({
        #     "role": "system",
        #     "content": f"AnalysisAgent: 已完成模型分析，analysis_result 长度为 {len(analysis_result)}。"
        # })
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
            # state["analysis_result"] = f"AnalysisAgent 调用模型失败：{str(e)}"
            # state["messages"].append({
            #     "role": "system",
            #     "content": f"AnalysisAgent: 调用模型失败，错误信息：{str(e)}"
            # })
        error_text = f"AnalysisAgent 调用模型失败：{str(e)}"
        return {
            "analysis_result": error_text,
            "messages": [
                {
                    "role": "system",
                    "content": f"AnalysisAgent: 调用模型失败，错误信息：{str(e)}"
                }
            ],
        }

    # return state





