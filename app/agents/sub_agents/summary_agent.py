from app.agents.sub_agents.runtime import run_subagent, to_workflow_update
from app.agents.sub_agents.specs import SUMMARY_SUBAGENT_SPEC
from app.skills.internal.summary_skill.skill import SummarySkill
from app.workflow.state import ResearchFlowState


def run_summary_agent(state: ResearchFlowState) -> dict:
    return to_workflow_update(run_subagent(SUMMARY_SUBAGENT_SPEC, state))
