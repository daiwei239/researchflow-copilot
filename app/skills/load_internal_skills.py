from app.skills.internal.github_fetch_skill.skill import GithubFetchSkill
from app.skills.internal.report_render_skill.skill import ReportRenderSkill
from app.skills.internal.retrieval_skill.skill import RetrievalSkill
from app.skills.registry import SkillRegistry


def load_internal_skills(registry: SkillRegistry) -> SkillRegistry:
    registry.register(RetrievalSkill())
    registry.register(GithubFetchSkill())
    registry.register(ReportRenderSkill())
    return registry
