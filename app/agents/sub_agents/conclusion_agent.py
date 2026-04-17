from app.skills.internal.conclusion_skill.skill import ConclusionSkill
from app.workflow.state import ResearchFlowState


def run_conclusion_agent(state: ResearchFlowState) -> dict:
    """
    ConclusionAgent:
    Keep the existing workflow entrypoint, but delegate execution to ConclusionSkill.
    """
    skill = ConclusionSkill()
    skill_result = skill.run(
        user_query=state["user_query"],
        retrieved_context=state["retrieved_context"],
        planning_result=state["planning_result"],
        document_path=state.get("document_path"),
    )

    return {
        "conclusion_result": skill_result.get("result", ""),
        "messages": skill_result.get("meta", {}).get("messages", []),
    }
