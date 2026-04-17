from app.skills.internal.review_skill.skill import ReviewSkill
from app.workflow.state import ResearchFlowState


def run_reviewer_agent(state: ResearchFlowState) -> dict:
    """
    ReviewerAgent:
    Keep the existing workflow entrypoint, but delegate execution to ReviewSkill.
    """
    skill = ReviewSkill()
    skill_result = skill.run(
        user_query=state["user_query"],
        summary_result=state["summary_result"],
        method_result=state["method_result"],
        strengths_result=state["strengths_result"],
        limitations_result=state["limitations_result"],
        conclusion_result=state["conclusion_result"],
        document_path=state.get("document_path"),
    )

    return {
        "review_result": skill_result.get("result", ""),
        "messages": skill_result.get("meta", {}).get("messages", []),
    }
