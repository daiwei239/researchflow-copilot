from app.agents.sub_agents.context_assembler import (
    assemble_compare_conclusion_input,
    assemble_compare_dimensions_input,
    assemble_compare_summary_input,
    assemble_conclusion_input,
    assemble_limitations_input,
    assemble_method_input,
    assemble_reviewer_input,
    assemble_strengths_input,
    assemble_summary_input,
)
from app.agents.sub_agents.runtime import SubagentSpec
from app.skills.internal.compare_conclusion_skill.skill import CompareConclusionSkill
from app.skills.internal.compare_dimensions_skill.skill import CompareDimensionsSkill
from app.skills.internal.compare_summary_skill.skill import CompareSummarySkill
from app.skills.internal.conclusion_skill.skill import ConclusionSkill
from app.skills.internal.innovation_strengths_skill.skill import (
    InnovationStrengthsSkill,
)
from app.skills.internal.limitations_skill.skill import LimitationsSkill
from app.skills.internal.method_skill.skill import MethodSkill
from app.skills.internal.review_skill.skill import ReviewSkill
from app.skills.internal.summary_skill.skill import SummarySkill


SUMMARY_SUBAGENT_SPEC = SubagentSpec(
    agent_name="summary_subagent",
    result_field="summary_result",
    skill_factory=SummarySkill,
    input_builder=assemble_summary_input,
    max_retries=1,
)

METHOD_SUBAGENT_SPEC = SubagentSpec(
    agent_name="method_subagent",
    result_field="method_result",
    skill_factory=MethodSkill,
    input_builder=assemble_method_input,
    max_retries=1,
)

STRENGTHS_SUBAGENT_SPEC = SubagentSpec(
    agent_name="strengths_subagent",
    result_field="strengths_result",
    skill_factory=InnovationStrengthsSkill,
    input_builder=assemble_strengths_input,
    max_retries=1,
)

LIMITATIONS_SUBAGENT_SPEC = SubagentSpec(
    agent_name="limitations_subagent",
    result_field="limitations_result",
    skill_factory=LimitationsSkill,
    input_builder=assemble_limitations_input,
    max_retries=1,
)

CONCLUSION_SUBAGENT_SPEC = SubagentSpec(
    agent_name="conclusion_subagent",
    result_field="conclusion_result",
    skill_factory=ConclusionSkill,
    input_builder=assemble_conclusion_input,
    max_retries=1,
)

REVIEWER_SUBAGENT_SPEC = SubagentSpec(
    agent_name="reviewer_subagent",
    result_field="review_result",
    skill_factory=ReviewSkill,
    input_builder=assemble_reviewer_input,
    max_retries=1,
)

COMPARE_SUMMARY_SUBAGENT_SPEC = SubagentSpec(
    agent_name="compare_summary_subagent",
    result_field="compare_summary_result",
    skill_factory=CompareSummarySkill,
    max_retries=1,
)

COMPARE_DOCUMENT_SUMMARY_WORKER_SPEC = SubagentSpec(
    agent_name="compare_summary_worker",
    result_field="summary_result",
    skill_factory=SummarySkill,
    max_retries=1,
)

COMPARE_DOCUMENT_METHOD_WORKER_SPEC = SubagentSpec(
    agent_name="compare_method_worker",
    result_field="method_result",
    skill_factory=MethodSkill,
    max_retries=1,
)

COMPARE_DIMENSIONS_SUBAGENT_SPEC = SubagentSpec(
    agent_name="compare_dimensions_subagent",
    result_field="compare_dimensions_result",
    skill_factory=CompareDimensionsSkill,
    max_retries=1,
)

COMPARE_CONCLUSION_SUBAGENT_SPEC = SubagentSpec(
    agent_name="compare_conclusion_subagent",
    result_field="compare_conclusion_result",
    skill_factory=CompareConclusionSkill,
    max_retries=1,
)


__all__ = [
    "COMPARE_CONCLUSION_SUBAGENT_SPEC",
    "COMPARE_DOCUMENT_METHOD_WORKER_SPEC",
    "COMPARE_DOCUMENT_SUMMARY_WORKER_SPEC",
    "COMPARE_DIMENSIONS_SUBAGENT_SPEC",
    "COMPARE_SUMMARY_SUBAGENT_SPEC",
    "CONCLUSION_SUBAGENT_SPEC",
    "LIMITATIONS_SUBAGENT_SPEC",
    "METHOD_SUBAGENT_SPEC",
    "REVIEWER_SUBAGENT_SPEC",
    "STRENGTHS_SUBAGENT_SPEC",
    "SUMMARY_SUBAGENT_SPEC",
    "assemble_compare_conclusion_input",
    "assemble_compare_dimensions_input",
    "assemble_compare_summary_input",
]
