from app.skills.internal.innovation_strengths_skill.skill import (
    InnovationStrengthsSkill,
)
from app.workflow.state import ResearchFlowState


def run_strengths_agent(state: ResearchFlowState) -> dict:
    """
    StrengthsAgent:
    Keep the existing workflow entrypoint, but delegate execution to
    InnovationStrengthsSkill.
    """
    skill = InnovationStrengthsSkill()
    skill_result = skill.run(
        user_query=state["user_query"],
        retrieved_context=state["retrieved_context"],
        planning_result=state["planning_result"],
        document_path=state.get("document_path"),
    )

    return {
        "strengths_result": skill_result.get("result", ""),
        "messages": skill_result.get("meta", {}).get("messages", []),
    }
