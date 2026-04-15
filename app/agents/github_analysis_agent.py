from openai import OpenAI

from app.config import get_config
from app.tools.github_fetcher import fetch_github_repo_info
from app.workflow.state import ResearchFlowState


def _truncate_text(text: str, max_chars: int, suffix: str = "\n\n[内容过长，已截断]") -> str:
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + suffix


def run_github_analysis_agent(state: ResearchFlowState) -> dict:
    """
    GitHubAnalysisAgent（增强版）:
    1. 根据 repo_url 抓取 README / 仓库树 / 依赖文件 / 配置文件
    2. 基于这些上下文做仓库分析
    3. 返回增量更新 dict
    """
    repo_url = state.get("repo_url", "") or ""
    user_query = state.get("user_query", "") or state.get("user_input", "") or ""

    if not repo_url.strip():
        return {
            "repo_url": repo_url,
            "analysis_result": "没有收到可分析的 GitHub 仓库链接。",
            "messages": [
                {
                    "role": "system",
                    "content": "GitHubAnalysisAgent: repo_url 为空，未执行仓库分析。"
                }
            ],
        }

    try:
        repo_info = fetch_github_repo_info(repo_url)

        repo_readme = repo_info.get("repo_readme", "")
        repo_tree = repo_info.get("repo_tree", "")
        repo_dependency_text = repo_info.get("repo_dependency_text", "")
        repo_config_text = repo_info.get("repo_config_text", "")

    except Exception as e:
        return {
            "repo_url": repo_url,
            "analysis_result": f"GitHubAnalysisAgent 获取仓库信息失败：{str(e)}",
            "messages": [
                {
                    "role": "system",
                    "content": f"GitHubAnalysisAgent: 获取仓库信息失败，错误信息：{str(e)}"
                }
            ],
        }

    repo_readme = _truncate_text(repo_readme, 12000, "\n\n[README 内容过长，已截断]")
    repo_tree = _truncate_text(repo_tree, 6000, "\n\n[目录树内容过长，已截断]")
    repo_dependency_text = _truncate_text(repo_dependency_text, 6000, "\n\n[依赖文件内容过长，已截断]")
    repo_config_text = _truncate_text(repo_config_text, 6000, "\n\n[配置文件内容过长，已截断]")

    if not any([
        repo_readme.strip(),
        repo_tree.strip(),
        repo_dependency_text.strip(),
        repo_config_text.strip(),
    ]):
        return {
            "repo_url": repo_url,
            "repo_readme": repo_readme,
            "repo_tree": repo_tree,
            "repo_dependency_text": repo_dependency_text,
            "repo_config_text": repo_config_text,
            "analysis_result": "未能获取到足够的仓库信息，暂时无法完成分析。",
            "messages": [
                {
                    "role": "system",
                    "content": "GitHubAnalysisAgent: 仓库上下文为空，未执行有效分析。"
                }
            ],
        }

    config = get_config()

    client = OpenAI(
        api_key=config.api_key,
        base_url=config.base_url,
    )

    system_prompt = """
你是一个 GitHub 仓库分析 Agent。
你的任务是：基于 README、仓库目录结构、依赖文件和配置文件，对仓库进行结构化分析。

请输出一个 JSON 对象，必须包含以下字段：
{
  "project_summary": "...",
  "tech_stack": "...",
  "agent_features": "...",
  "learning_value": "...",
  "resume_value": "...",
  "limitations": "..."
}

要求：
1. 严格基于给定仓库信息，不要虚构。
2. 用中文输出。
3. 必须输出合法 JSON，不要加 markdown 代码块。
4. 如果信息不足，请明确写“根据当前仓库信息，信息不足以完全判断”。
5. agent_features 要重点判断是否体现了：
   - Agent / Multi-Agent
   - RAG / Retrieval
   - Workflow / Orchestration
   - Memory
   - Tool Use / MCP
   - API / 服务化
6. resume_value 要站在“是否适合写进实习简历项目”的角度判断。
""".strip()

    user_prompt = f"""
用户问题：
{user_query or "请分析该仓库的定位、技术栈、Agent 特性、学习价值和简历价值。"}

仓库链接：
{repo_url}

README：
{repo_readme or "未提供"}

仓库目录结构：
{repo_tree or "未提供"}

依赖文件内容：
{repo_dependency_text or "未提供"}

配置文件内容：
{repo_config_text or "未提供"}

请输出 JSON 分析结果。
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

        analysis_result = (response.choices[0].message.content or "").strip()

        return {
            "repo_url": repo_url,
            "repo_readme": repo_readme,
            "repo_tree": repo_tree,
            "repo_dependency_text": repo_dependency_text,
            "repo_config_text": repo_config_text,
            "analysis_result": analysis_result,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "GitHubAnalysisAgent: 已完成增强版仓库分析，"
                        f"README 长度为 {len(repo_readme)}，"
                        f"repo_tree 长度为 {len(repo_tree)}，"
                        f"dependency_text 长度为 {len(repo_dependency_text)}，"
                        f"config_text 长度为 {len(repo_config_text)}，"
                        f"analysis_result 长度为 {len(analysis_result)}。"
                    )
                }
            ],
        }

    except Exception as e:
        return {
            "repo_url": repo_url,
            "repo_readme": repo_readme,
            "repo_tree": repo_tree,
            "repo_dependency_text": repo_dependency_text,
            "repo_config_text": repo_config_text,
            "analysis_result": f"GitHubAnalysisAgent 调用模型失败：{str(e)}",
            "messages": [
                {
                    "role": "system",
                    "content": f"GitHubAnalysisAgent: 调用模型失败，错误信息：{str(e)}"
                }
            ],
        }