from app.agents.sub_agents.runtime import run_subagent, to_workflow_update
from app.agents.sub_agents.specs import REVIEWER_SUBAGENT_SPEC
from app.skills.internal.review_skill.skill import ReviewSkill
from app.workflow.state import ResearchFlowState


def run_reviewer_agent(state: ResearchFlowState) -> dict:
    return to_workflow_update(run_subagent(REVIEWER_SUBAGENT_SPEC, state))
