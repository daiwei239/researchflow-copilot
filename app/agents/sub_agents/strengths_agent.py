from app.agents.sub_agents.runtime import run_subagent, to_workflow_update
from app.agents.sub_agents.specs import STRENGTHS_SUBAGENT_SPEC
from app.skills.internal.innovation_strengths_skill.skill import (
    InnovationStrengthsSkill,
)
from app.workflow.state import ResearchFlowState


def run_strengths_agent(state: ResearchFlowState) -> dict:
    return to_workflow_update(run_subagent(STRENGTHS_SUBAGENT_SPEC, state))
