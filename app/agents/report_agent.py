import json
import re
from typing import Any

from app.skills.internal.report_render_skill.skill import ReportRenderSkill
from app.workflow.state import ResearchFlowState


def _safe_load_json(text: str) -> dict:
    """
    Safely parse JSON-like model output, including fenced code blocks.
    """
    text = text.strip()

    code_block_match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, flags=re.DOTALL)
    if code_block_match:
        text = code_block_match.group(1).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        fixed = re.sub(
            r'(?<!\\)\\(?!["\\/bfnrtu])',
            r"\\\\",
            text,
        )
        return json.loads(fixed)


def _normalize_to_list(value: Any) -> list[str]:
    """
    Normalize list / str / None into list[str].
    """
    if value is None:
        return []

    if isinstance(value, list):
        result = []
        for item in value:
            text = str(item).strip()
            if text:
                result.append(text)
        return result

    if isinstance(value, str):
        text = value.strip()
        if not text:
            return []

        if "\n" in text:
            parts = [part.strip("-* \t") for part in text.splitlines()]
            return [part for part in parts if part]

        return [text]

    text = str(value).strip()
    return [text] if text else []


def _render_list_section(value: Any, empty_text: str = "未提供") -> str:
    items = _normalize_to_list(value)
    if not items:
        return empty_text
    return "\n".join(f"- {item}" for item in items)


def run_report_agent(state: ResearchFlowState) -> dict:
    task_type = state["task_type"]
    analysis_result = state["analysis_result"]

    if task_type == "document_analysis":
        summary_result = state["summary_result"].strip()
        method_result = state["method_result"].strip()
        strengths_result = state["strengths_result"].strip()
        limitations_result = state["limitations_result"].strip()
        conclusion_result = state["conclusion_result"].strip()
        review_result = state["review_result"].strip()

        if any(
            [
                summary_result,
                method_result,
                strengths_result,
                limitations_result,
                conclusion_result,
            ]
        ):
            skill = ReportRenderSkill()
            skill_result = skill.run(
                task_type=task_type,
                summary_result=summary_result,
                method_result=method_result,
                strengths_result=strengths_result,
                limitations_result=limitations_result,
                conclusion_result=conclusion_result,
                review_result=review_result,
            )
            final_report = skill_result.get("result", "")

            return {
                "final_report": final_report,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "ReportAgent: rendered final report via ReportRenderSkill "
                            f"from document sub-agent fields, final_report length={len(final_report)}."
                        ),
                    }
                ],
            }

    if task_type == "compare_analysis":
        compare_summary_result = state["compare_summary_result"].strip()
        compare_dimensions_result = state["compare_dimensions_result"].strip()
        compare_conclusion_result = state["compare_conclusion_result"].strip()

        if any(
            [
                compare_summary_result,
                compare_dimensions_result,
                compare_conclusion_result,
            ]
        ):
            skill = ReportRenderSkill()
            skill_result = skill.run(
                task_type=task_type,
                compare_summary_result=compare_summary_result,
                compare_dimensions_result=compare_dimensions_result,
                compare_conclusion_result=compare_conclusion_result,
            )
            final_report = skill_result.get("result", "")

            return {
                "final_report": final_report,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "ReportAgent: rendered final report via ReportRenderSkill "
                            f"from compare-analysis fields, final_report length={len(final_report)}."
                        ),
                    }
                ],
            }

    if not analysis_result.strip():
        return {
            "final_report": "# 分析报告\n\n未提供可渲染的分析结果。",
            "messages": [
                {
                    "role": "system",
                    "content": "ReportAgent: analysis_result is empty, returned fallback report.",
                }
            ],
        }

    try:
        data = _safe_load_json(analysis_result)

        if task_type == "document_analysis":
            skill = ReportRenderSkill()
            skill_result = skill.run(
                task_type=task_type,
                analysis_result=analysis_result,
            )
            final_report = skill_result.get("result", "")

        elif task_type == "jd_analysis":
            final_report = f"""# 岗位 JD 分析报告

## 岗位概述
{data.get("job_overview", "未提供")}

## 核心要求
{data.get("core_requirements", "未提供")}

## 加分项
{data.get("bonus_points", "未提供")}

## 最重要能力
{data.get("most_important_ability", "未提供")}

## 准备建议
{data.get("prep_advice", "未提供")}
""".strip()

        elif task_type == "github_analysis":
            skill = ReportRenderSkill()
            skill_result = skill.run(
                task_type=task_type,
                analysis_result=analysis_result,
            )
            final_report = skill_result.get("result", "")

        elif task_type == "compare_analysis":
            skill = ReportRenderSkill()
            skill_result = skill.run(
                task_type=task_type,
                analysis_result=analysis_result,
            )
            final_report = skill_result.get("result", "")

        else:
            final_report = f"# 分析报告\n\n{analysis_result}"

        return {
            "final_report": final_report,
            "messages": [
                {
                    "role": "system",
                    "content": f"ReportAgent: generated final report, final_report length={len(final_report)}.",
                }
            ],
        }

    except Exception as e:
        return {
            "final_report": f"# 分析报告\n\n{analysis_result}",
            "messages": [
                {
                    "role": "system",
                    "content": f"ReportAgent: failed to parse JSON and used raw fallback: {str(e)}",
                }
            ],
        }
