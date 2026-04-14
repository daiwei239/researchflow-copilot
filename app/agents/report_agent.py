import re

from app.workflow.state import ResearchFlowState
import json

def _safe_load_json(text: str) -> dict:
    """
    先直接 json.loads；
    如果因为非法反斜杠失败，则把“非合法转义的单个反斜杠”补成双反斜杠后再解析。
    """
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # 把这种非法情况修掉：
        # \F、\K、\A 这种不是 JSON 合法转义
        fixed = re.sub(
            r'(?<!\\)\\(?!["\\/bfnrtu])',
            r'\\\\',
            text,
        )
    return json.loads(fixed)
    
def run_report_agent(state: ResearchFlowState) -> dict:
    """
    ReportAgent（LangGraph 推荐风格）:
    1. 读取 analysis_result（JSON 字符串）
    2. 根据 task_type 转成统一 Markdown
    3. 返回增量更新 dict
    """
    analysis_result = state["analysis_result"]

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

        if state["task_type"] == "document_analysis":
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

        elif state["task_type"] == "jd_analysis":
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


        elif state["task_type"] == "github_analysis":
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