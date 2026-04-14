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


def run_jd_analysis_agent(state: ResearchFlowState) -> ResearchFlowState:
    """
    JDAnalysisAgent:
    1. 从 state 中读取 source_text 和 user_query
    2. 调模型分析岗位 JD
    3. 把结果写回 state["analysis_result"]
    """
    user_query = state["user_query"]
    source_text = state["source_text"] or ""
    if not source_text.strip():
        return {
            "analysis_result":"没有收到可分析的岗位 JD 文本。",
            "message":{
            "role": "system",
            "content": "JDAnalysisAgent: source_text 为空，未执行模型分析。"
            }
        }
    config = get_config()

    client = OpenAI(
        api_key=config.api_key,
        base_url=config.base_url,
    )
    # 改动：统一要求模型输出固定 JSON，方便 ReportAgent 稳定生成报告
    system_prompt = """
    你是一个岗位 JD 分析助手。
    你需要严格基于给定的岗位描述进行总结，不要虚构原文没有的要求。

    你必须输出合法 JSON，不要输出 Markdown，不要输出额外解释。
    JSON 字段固定为：
    {
    "job_overview": "岗位概述",
    "core_requirements": "核心技术要求",
    "bonus_points": "加分项",
    "most_important_ability": "这个岗位最看重的能力",
    "prep_advice": "针对当前用户的准备建议"
    }

    要求：
    1. 所有字段都必须返回。
    2. 内容必须基于岗位 JD 原文。
    3. “针对当前用户的准备建议”要尽量具体、可执行。
    4. 如果某部分信息不足，请明确写“根据当前岗位描述，信息不足以完全判断”。
    """.strip()
    user_prompt = f"""
    用户问题：
    {user_query}

    岗位 JD 原文：
    {source_text}
    """.strip()
    try:
        response = client.chat.completions.create(
            model=config.model_name,
            messages=[
                {"role":"system",
                 "content":system_prompt
                 },
                 {
                     "role":"user",
                     "content":user_prompt
                 }
            ],
            temperature=0.2,
        )
        analysis_result = response.choices[0].message.content or ""
        analysis_result = _clean_json_text(analysis_result)
        return{
            "analysis_result":analysis_result,
            "messages":[
                 {
                    "role": "system",
                    "content": f"JDAnalysisAgent: 已完成岗位分析，analysis_result 长度为 {len(analysis_result)}。"
                }
            ],
        }

    except Exception as e:
        error_msg = f"JDAnalysisAgent 调用模型失败：{str(e)}"
        return {
            "analysis_result": error_msg,
            "messages": [
                {
                    "role": "system",
                    "content": f"JDAnalysisAgent: 调用模型失败，错误信息：{str(e)}"
                }
            ],
        }    

