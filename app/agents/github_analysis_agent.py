from openai import OpenAI

from app.config import get_config
from app.skills.internal.github_fetch_skill.skill import GithubFetchSkill
from app.workflow.state import ResearchFlowState


def _truncate_text(text: str, max_chars: int, suffix: str = "\n\n[内容过长，已截断]") -> str:
    if not text:
        return ""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + suffix


def run_github_analysis_agent(state: ResearchFlowState) -> dict:
    """
    GitHubAnalysisAgent（支持复用历史 artifact）
    1. 如果 state 中已有 repo_readme / repo_tree / repo_dependency_text / repo_config_text，
       则直接复用，不重新 fetch
    2. 否则根据 repo_url 抓取仓库信息
    3. 基于这些上下文做仓库分析
    4. 返回增量更新 dict
    """
    repo_url = state.get("repo_url", "") or ""
    user_query = state.get("user_query", "") or state.get("user_input", "") or ""

    # ===== 新增：优先读取 state 中已有的 artifact =====
    repo_readme = state.get("repo_readme", "") or ""
    repo_tree = state.get("repo_tree", "") or ""
    repo_dependency_text = state.get("repo_dependency_text", "") or ""
    repo_config_text = state.get("repo_config_text", "") or ""

    has_existing_artifacts = any([
        repo_readme.strip(),
        repo_tree.strip(),
        repo_dependency_text.strip(),
        repo_config_text.strip(),
    ])

    artifact_source = "history" if has_existing_artifacts else "fetcher"

    # ===== 只有在没有已有 artifact 时，才去抓 GitHub =====
    if not has_existing_artifacts:
        if not repo_url.strip():
            return {
                "repo_url": repo_url,
                "analysis_result": "没有收到可分析的 GitHub 仓库链接，也没有可复用的历史仓库上下文。",
                "messages": [
                    {
                        "role": "system",
                        "content": "GitHubAnalysisAgent: repo_url 为空且无历史 artifact，未执行仓库分析。"
                    }
                ],
            }

        try:
            skill = GithubFetchSkill()
            skill_result = skill.run(repo_url=repo_url)
            repo_info = skill_result.get("result") or {}

            if not skill_result.get("success", False):
                raise RuntimeError(skill_result.get("error") or "GithubFetchSkill failed")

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

    # ===== 新增：如果是基于历史记录的追问，则提示模型更聚焦当前问题 =====
    followup_mode = bool(state.get("history_record_id")) or bool(state.get("followup_mode"))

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
  "limitations": "...",
  "highlights": ["...", "...", "..."],
  "interview_points": ["...", "...", "..."],
  "improvement_directions": ["...", "...", "..."],
  "difficulty_level": "...",
  "suitable_for": "..."
}

字段说明：
- project_summary: 项目定位与核心目标
- tech_stack: 技术栈总结
- agent_features: 是否体现 Agent / Multi-Agent / Workflow / Memory / RAG / Tool Use / API 等能力
- learning_value: 适合从中学到什么
- resume_value: 是否适合写进简历，以及为什么
- limitations: 当前项目的不足、局限、门槛或风险
- highlights: 最值得讲的 3 个亮点
- interview_points: 面试中最值得展开讲的 3 个技术点
- improvement_directions: 如果要二次开发/改造成自己的项目，最值得做的 3 个方向
- difficulty_level: 项目难度（如：初级 / 中级 / 中高级 / 高级）
- suitable_for: 更适合哪类用途（学习项目 / 简历项目 / 研究原型 / 工程原型）

要求：
1. 严格基于给定仓库信息，不要虚构。
2. 用中文输出。
3. 必须输出合法 JSON，不要加 markdown 代码块。
4. 如果信息不足，请明确写“根据当前仓库信息，信息不足以完全判断”。
5. highlights / interview_points / improvement_directions 尽量各给 3 条。
6. 如果当前是基于历史仓库上下文的追问，请优先围绕用户当前问题给出更聚焦的分析，不要重复无关内容。
""".strip()

    user_prompt = f"""
用户问题：
{user_query or "请分析该仓库的定位、技术栈、Agent 特性、学习价值和简历价值。"}

当前模式：
{"基于历史 artifact 的追问分析" if followup_mode else "首次仓库分析"}

仓库链接：
{repo_url or "未提供"}

README：
{repo_readme or "未提供"}

仓库目录结构：
{repo_tree or "未提供"}

依赖文件内容：
{repo_dependency_text or "未提供"}

配置文件内容：
{repo_config_text or "未提供"}

请输出 JSON 分析结果。

特别注意：
1. 如果这是首次分析，请给出完整的项目分析。
2. 如果这是追问，请优先回答用户当前问题，但仍保持 JSON 结构完整。
3. 对“简历价值”“面试可讲点”“二次开发建议”要尽量具体，不要空泛。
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
                        f"artifact_source={artifact_source}，"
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
