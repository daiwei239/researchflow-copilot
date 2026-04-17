from app.skills.base import BaseSkill
from app.skills.internal.document_agent_impls import run_strengths_impl
from app.skills.internal.document_analysis_skill_utils import run_document_agent_skill
from app.skills.types import SkillResult


class InnovationStrengthsSkill(BaseSkill):
    name = "innovation_strengths_skill"
    description = (
        "Reuse the existing document strengths sub-agent prompt and logic to extract "
        "key innovations and strengths from the current user query and retrieved context."
    )
    version = "0.1.0"
    skill_type = "internal"
    supported_tasks = [
        "document_analysis",
        "paper_strengths",
        "paper_innovation_analysis",
        "followup_document_qa",
    ]

    def run(self, **kwargs) -> SkillResult:
        compact_summary = (kwargs.get("compact_summary") or "").strip()
        user_query = kwargs.get("user_query", "")
        if compact_summary:
            user_query = f"{user_query}\n\n[Compact Session Summary]\n{compact_summary}"
        payload = dict(kwargs)
        payload["user_query"] = user_query

        return run_document_agent_skill(
            agent_runner=lambda state: run_strengths_impl(
                user_query=state["user_query"],
                retrieved_context=state["retrieved_context"],
                planning_result=state["planning_result"],
            ),
            result_field="strengths_result",
            skill_name=self.name,
            **payload,
        )
