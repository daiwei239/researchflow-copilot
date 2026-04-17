from app.skills.internal.compare_conclusion_skill.skill import CompareConclusionSkill
from app.skills.internal.compare_dimensions_skill.skill import CompareDimensionsSkill
from app.skills.internal.compare_summary_skill.skill import CompareSummarySkill
from app.skills.internal.conclusion_skill.skill import ConclusionSkill
from app.skills.internal.github_fetch_skill.skill import GithubFetchSkill
from app.skills.internal.innovation_strengths_skill.skill import (
    InnovationStrengthsSkill,
)
from app.skills.internal.limitations_skill.skill import LimitationsSkill
from app.skills.internal.method_skill.skill import MethodSkill
from app.skills.internal.report_render_skill.skill import ReportRenderSkill
from app.skills.internal.review_skill.skill import ReviewSkill
from app.skills.internal.retrieval_skill.skill import RetrievalSkill
from app.skills.internal.summary_skill.skill import SummarySkill
from app.skills.registry import SkillRegistry


def load_internal_skills(registry: SkillRegistry) -> SkillRegistry:
    registry.register(RetrievalSkill())
    registry.register(SummarySkill())
    registry.register(MethodSkill())
    registry.register(InnovationStrengthsSkill())
    registry.register(LimitationsSkill())
    registry.register(ConclusionSkill())
    registry.register(ReviewSkill())
    registry.register(CompareSummarySkill())
    registry.register(CompareDimensionsSkill())
    registry.register(CompareConclusionSkill())
    registry.register(GithubFetchSkill())
    registry.register(ReportRenderSkill())
    return registry
