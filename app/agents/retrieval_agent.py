from app.skills.internal.retrieval_skill.skill import RetrievalSkill
from app.workflow.state import ResearchFlowState


def run_retrieval_agent(state: ResearchFlowState) -> dict:
    skill = RetrievalSkill()
    skill_result = skill.run(
        user_query=state["user_query"],
        document_path=state["document_path"],
        retrieved_context=state.get("retrieved_context"),
        followup_mode=state.get("followup_mode", False),
    )

    meta = skill_result.get("meta") or {}
    messages = meta.get("messages") or []

    return {
        "retrieved_context": skill_result.get("result", ""),
        "messages": messages,
    }
