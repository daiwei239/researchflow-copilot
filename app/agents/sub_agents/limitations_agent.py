from app.agents.sub_agents.runtime import run_subagent, to_workflow_update
from app.agents.sub_agents.specs import LIMITATIONS_SUBAGENT_SPEC
from app.skills.internal.limitations_skill.skill import LimitationsSkill
from app.workflow.state import ResearchFlowState


def run_limitations_agent(state: ResearchFlowState) -> dict:
    return to_workflow_update(run_subagent(LIMITATIONS_SUBAGENT_SPEC, state))
