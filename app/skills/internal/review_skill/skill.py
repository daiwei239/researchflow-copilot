from app.skills.base import BaseSkill
from app.skills.internal.document_agent_impls import run_review_impl
from app.skills.internal.document_analysis_skill_utils import run_document_agent_skill
from app.skills.types import SkillResult


class ReviewSkill(BaseSkill):
    name = "review_skill"
    description = (
        "Reuse the existing document reviewer sub-agent prompt and logic to check "
        "consistency across summary, method, strengths, limitations, and conclusion results."
    )
    version = "0.1.0"
    skill_type = "internal"
    supported_tasks = ["document_analysis", "paper_review", "consistency_review"]

    def run(self, **kwargs) -> SkillResult:
        return run_document_agent_skill(
            agent_runner=lambda state: run_review_impl(
                user_query=state["user_query"],
                summary_result=state["summary_result"],
                method_result=state["method_result"],
                strengths_result=state["strengths_result"],
                limitations_result=state["limitations_result"],
                conclusion_result=state["conclusion_result"],
            ),
            result_field="review_result",
            skill_name=self.name,
            **kwargs,
        )
