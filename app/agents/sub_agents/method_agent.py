from app.agents.sub_agents.runtime import run_subagent, to_workflow_update
from app.agents.sub_agents.specs import METHOD_SUBAGENT_SPEC
from app.skills.internal.method_skill.skill import MethodSkill
from app.workflow.state import ResearchFlowState


def run_method_agent(state: ResearchFlowState) -> dict:
    return to_workflow_update(run_subagent(METHOD_SUBAGENT_SPEC, state))
