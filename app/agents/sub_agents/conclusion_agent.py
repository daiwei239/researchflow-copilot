from app.agents.sub_agents.runtime import run_subagent, to_workflow_update
from app.agents.sub_agents.specs import CONCLUSION_SUBAGENT_SPEC
from app.skills.internal.conclusion_skill.skill import ConclusionSkill
from app.workflow.state import ResearchFlowState


def run_conclusion_agent(state: ResearchFlowState) -> dict:
    return to_workflow_update(run_subagent(CONCLUSION_SUBAGENT_SPEC, state))
