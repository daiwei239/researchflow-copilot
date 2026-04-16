import json
import re
from typing import Any

from app.workflow.state import ResearchFlowState

def _safe_load_json(text: str) -> dict:
    """
    更稳健地解析模型输出的 JSON：
    1. 去掉 markdown 代码块 ```json ... ```
    2. 直接 json.loads
    3. 如果因为非法反斜杠失败，则修复后再解析
    """
    text = text.strip()

    # 先去掉 markdown 代码块外壳
    code_block_match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, flags=re.DOTALL)
    if code_block_match:
        text = code_block_match.group(1).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        fixed = re.sub(
            r'(?<!\\)\\(?!["\\/bfnrtu])',
            r'\\\\',
            text,
        )
        return json.loads(fixed)

def _normalize_to_list(value: Any) -> list[str]:
    """
    把 list / str / None 统一转成 list[str]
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

        # 如果模型偷懒返回一个大字符串，尽量按换行切
        if "\n" in text:
            parts = [part.strip("•- \t") for part in text.splitlines()]
            return [p for p in parts if p]

        return [text]

    text = str(value).strip()
    return [text] if text else []


def _render_list_section(value: Any, empty_text: str = "未提供") -> str:
    items = _normalize_to_list(value)
    if not items:
        return empty_text
    return "\n".join(f"- {item}" for item in items)


def run_report_agent(state: ResearchFlowState) -> dict:
    """
    ReportAgent（支持 document 任务分解式 multi-agent + reviewer 汇总）:
    1. document_analysis：优先汇总各子任务结果
    2. jd / github：继续走 analysis_result JSON 解析逻辑
    3. 返回增量更新 dict
    """
    task_type = state["task_type"]
    analysis_result = state["analysis_result"]

    # 先处理 document_analysis：优先使用各字段级 sub-agent 结果
    if task_type == "document_analysis":
        summary_result = state["summary_result"].strip()
        method_result = state["method_result"].strip()
        strengths_result = state["strengths_result"].strip()
        limitations_result = state["limitations_result"].strip()
        conclusion_result = state["conclusion_result"].strip()
        review_result = state["review_result"].strip()

        if any([
            summary_result,
            method_result,
            strengths_result,
            limitations_result,
            conclusion_result,
        ]):
            final_report = f"""# 文档分析报告

## 摘要
{summary_result or "未提供"}

## 核心方法
{method_result or "未提供"}

## 优点
{strengths_result or "未提供"}

## 局限
{limitations_result or "未提供"}

## 针对用户问题的结论
{conclusion_result or "未提供"}

## 复核意见
{review_result or "未提供"}
""".strip()

            return {
                "final_report": final_report,
                "messages": [
                    {
                        "role": "system",
                        "content": f"ReportAgent: 已汇总 document sub-agents 结果并生成最终报告，final_report 长度为 {len(final_report)}。"
                    }
                ],
            }

    # 保留原有逻辑：给 jd / github，以及 document 的旧回退逻辑使用
    if not analysis_result.strip():
        return {
            "final_report": "# 分析报告\n\n当前没有可用的分析结果。",
            "messages": [
                {
                    "role": "system",
                    "content": "ReportAgent: analysis_result 为空，生成了兜底报告。"
                }
            ],
        }

    try:
        data = _safe_load_json(analysis_result)

        if task_type == "document_analysis":
            final_report = f"""# 文档分析报告

## 摘要
{data.get("summary", "未提供")}

## 核心方法
{data.get("core_method", "未提供")}

## 优点
{data.get("strengths", "未提供")}

## 局限
{data.get("limitations", "未提供")}

## 针对用户问题的结论
{data.get("conclusion", "未提供")}
""".strip()

        elif task_type == "jd_analysis":
            final_report = f"""# 岗位 JD 分析报告

## 岗位概述
{data.get("job_overview", "未提供")}

## 核心技术要求
{data.get("core_requirements", "未提供")}

## 加分项
{data.get("bonus_points", "未提供")}

## 这个岗位最看重的能力
{data.get("most_important_ability", "未提供")}

## 针对当前用户的准备建议
{data.get("prep_advice", "未提供")}
""".strip()

        elif task_type == "github_analysis":
            final_report = f"""# GitHub 仓库分析报告

## 项目概述
{data.get("project_summary", "未提供")}

## 技术栈
{data.get("tech_stack", "未提供")}

## Agent / RAG / Workflow / Memory 能力
{data.get("agent_features", "未提供")}

## 适合学习的原因
{data.get("learning_value", "未提供")}

## 是否适合写进简历
{data.get("resume_value", "未提供")}

## 项目亮点
{_render_list_section(data.get("highlights"))}

## 面试可讲点
{_render_list_section(data.get("interview_points"))}

## 二次开发建议
{_render_list_section(data.get("improvement_directions"))}

## 难度等级
{data.get("difficulty_level", "未提供")}

## 更适合的用途
{data.get("suitable_for", "未提供")}

## 局限与注意点
{data.get("limitations", "未提供")}
""".strip()

        else:
            final_report = f"# 分析报告\n\n{analysis_result}"

        return {
            "final_report": final_report,
            "messages": [
                {
                    "role": "system",
                    "content": f"ReportAgent: 已生成最终报告，final_report 长度为 {len(final_report)}。"
                }
            ],
        }

    except Exception as e:
        return {
            "final_report": f"# 分析报告\n\n{analysis_result}",
            "messages": [
                {
                    "role": "system",
                    "content": f"ReportAgent: JSON 解析失败，已退回原始文本输出。错误信息：{str(e)}"
                }
            ],
        }