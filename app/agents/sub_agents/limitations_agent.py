from app.skills.internal.limitations_skill.skill import LimitationsSkill
from app.workflow.state import ResearchFlowState


def run_limitations_agent(state: ResearchFlowState) -> dict:
    """
    LimitationsAgent:
    Keep the existing workflow entrypoint, but delegate execution to
    LimitationsSkill.
    """
    skill = LimitationsSkill()
    skill_result = skill.run(
        user_query=state["user_query"],
        retrieved_context=state["retrieved_context"],
        planning_result=state["planning_result"],
        document_path=state.get("document_path"),
    )

    return {
        "limitations_result": skill_result.get("result", ""),
        "messages": skill_result.get("meta", {}).get("messages", []),
    }
