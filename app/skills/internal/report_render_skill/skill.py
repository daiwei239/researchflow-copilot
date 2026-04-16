import json
import re
from typing import Any

from app.skills.base import BaseSkill
from app.skills.types import SkillResult


def _safe_load_json(text: str) -> dict:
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


class ReportRenderSkill(BaseSkill):
    name = "report_render_skill"
    description = (
        "Render final markdown reports for document and GitHub analysis workflows "
        "from structured inputs."
    )
    version = "0.1.0"
    skill_type = "internal"
    supported_tasks = ["document_analysis", "github_analysis", "final_report_render"]

    def run(self, **kwargs) -> SkillResult:
        task_type = kwargs.get("task_type", "")
        analysis_result = (kwargs.get("analysis_result") or "").strip()
        messages = []

        try:
            if task_type == "document_analysis":
                summary_result = (kwargs.get("summary_result") or "").strip()
                method_result = (kwargs.get("method_result") or "").strip()
                strengths_result = (kwargs.get("strengths_result") or "").strip()
                limitations_result = (kwargs.get("limitations_result") or "").strip()
                conclusion_result = (kwargs.get("conclusion_result") or "").strip()
                review_result = (kwargs.get("review_result") or "").strip()

                if any(
                    [
                        summary_result,
                        method_result,
                        strengths_result,
                        limitations_result,
                        conclusion_result,
                    ]
                ):
                    final_report = f"""# 论文分析报告

## 论文摘要
{summary_result or "未提供"}

## 核心方法
{method_result or "未提供"}

## 优势与亮点
{strengths_result or "未提供"}

## 局限性
{limitations_result or "未提供"}

## 结论与启发
{conclusion_result or "未提供"}

## 评审意见
{review_result or "未提供"}
""".strip()

                    messages.append(
                        {
                            "role": "system",
                            "content": "ReportRenderSkill: rendered document report from sub-agent fields.",
                        }
                    )
                    return {
                        "success": True,
                        "result": final_report,
                        "meta": {
                            "task_type": task_type,
                            "render_path": "document_sub_agents",
                            "messages": messages,
                        },
                        "error": None,
                    }

            if not analysis_result:
                final_report = "# 分析报告\n\n当前没有可用的分析结果。"
                messages.append(
                    {
                        "role": "system",
                        "content": "ReportRenderSkill: analysis_result is empty, returned fallback markdown report.",
                    }
                )
                return {
                    "success": True,
                    "result": final_report,
                    "meta": {
                        "task_type": task_type,
                        "render_path": "empty_fallback",
                        "messages": messages,
                    },
                    "error": None,
                }

            data = _safe_load_json(analysis_result)

            if task_type == "document_analysis":
                final_report = f"""# 论文分析报告

## 论文摘要
{data.get("summary", "未提供")}

## 核心方法
{data.get("core_method", "未提供")}

## 优势与亮点
{data.get("strengths", "未提供")}

## 局限性
{data.get("limitations", "未提供")}

## 结论与启发
{data.get("conclusion", "未提供")}
""".strip()
                render_path = "document_analysis_json"

            elif task_type == "github_analysis":
                final_report = f"""# GitHub 仓库分析报告

## 项目概览
{data.get("project_summary", "未提供")}

## 技术栈
{data.get("tech_stack", "未提供")}

## Agent / RAG / Workflow / Memory 特性
{data.get("agent_features", "未提供")}

## 学习价值
{data.get("learning_value", "未提供")}

## 简历价值
{data.get("resume_value", "未提供")}

## 项目亮点
{_render_list_section(data.get("highlights"))}

## 面试可聊点
{_render_list_section(data.get("interview_points"))}

## 可改进方向
{_render_list_section(data.get("improvement_directions"))}

## 难度级别
{data.get("difficulty_level", "未提供")}

## 适合人群
{data.get("suitable_for", "未提供")}

## 局限与风险
{data.get("limitations", "未提供")}
""".strip()
                render_path = "github_analysis_json"

            else:
                final_report = f"# 分析报告\n\n{analysis_result}"
                render_path = "default_passthrough"

            messages.append(
                {
                    "role": "system",
                    "content": "ReportRenderSkill: rendered markdown report from structured analysis output.",
                }
            )
            return {
                "success": True,
                "result": final_report,
                "meta": {
                    "task_type": task_type,
                    "render_path": render_path,
                    "messages": messages,
                },
                "error": None,
            }

        except Exception as exc:
            final_report = f"# 分析报告\n\n{analysis_result}"
            messages.append(
                {
                    "role": "system",
                    "content": f"ReportRenderSkill: failed to parse structured analysis, fallback used: {exc}",
                }
            )
            return {
                "success": False,
                "result": final_report,
                "meta": {
                    "task_type": task_type,
                    "render_path": "parse_error_fallback",
                    "messages": messages,
                },
                "error": str(exc),
            }
