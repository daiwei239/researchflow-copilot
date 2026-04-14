from openai import OpenAI

from app.config import get_config
from app.tools.repo_fetcher import fetch_repo_readme
from app.workflow.state import ResearchFlowState


def _clean_json_text(text: str) -> str:
    text = text.strip()

    if text.startswith("```json"):
        text = text[len("```json"):].strip()
    elif text.startswith("```"):
        text = text[len("```"):].strip()

    if text.endswith("```"):
        text = text[:-3].strip()

    return text


def run_github_analysis_agent(state: ResearchFlowState) -> dict:
    """
    GitHubAnalysisAgent:
    1. 抓取仓库 README
    2. 调模型分析仓库
    3. 返回增量更新 dict
    """
    user_query = state["user_query"]
    repo_url = state["repo_url"] or ""

    if not repo_url.strip():
        return {
            "analysis_result": "没有收到可分析的 GitHub 仓库链接。",
            "messages": [
                {
                    "role": "system",
                    "content": "GitHubAnalysisAgent: repo_url 为空，未执行分析。"
                }
            ],
        }

    try:
        repo_readme = fetch_repo_readme(repo_url)
    except Exception as e:
        return {
            "repo_readme": "",
            "analysis_result": f"GitHubAnalysisAgent 获取 README 失败：{str(e)}",
            "messages": [
                {
                    "role": "system",
                    "content": f"GitHubAnalysisAgent: 获取 README 失败，错误信息：{str(e)}"
                }
            ],
        }

    config = get_config()

    client = OpenAI(
        api_key=config.api_key,
        base_url=config.base_url,
    )

    system_prompt = """
你是一个 GitHub 仓库分析助手。
你必须严格基于给定 README 内容进行总结，不要虚构仓库中没有的功能。

你必须输出合法 JSON，不要输出 Markdown，不要输出额外解释。
JSON 字段固定为：
{
  "project_summary": "项目概述",
  "tech_stack": "技术栈",
  "agent_features": "是否包含 Agent / RAG / Workflow / Memory 等能力",
  "learning_value": "适合学习的原因",
  "resume_value": "是否适合写进简历以及理由",
  "limitations": "局限与注意点"
}

如果 README 信息不足，请明确写“根据当前 README 内容，信息不足以完全判断”。
""".strip()

    user_prompt = f"""
用户问题：
{user_query}

仓库链接：
{repo_url}

README 内容：
{repo_readme}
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
            "repo_readme": repo_readme,
            "analysis_result": analysis_result,
            "messages": [
                {
                    "role": "system",
                    "content": f"GitHubAnalysisAgent: 已完成仓库分析，README 长度为 {len(repo_readme)}，analysis_result 长度为 {len(analysis_result)}。"
                }
            ],
        }

    except Exception as e:
        return {
            "repo_readme": repo_readme,
            "analysis_result": f"GitHubAnalysisAgent 调用模型失败：{str(e)}",
            "messages": [
                {
                    "role": "system",
                    "content": f"GitHubAnalysisAgent: 调用模型失败，错误信息：{str(e)}"
                }
            ],
        }