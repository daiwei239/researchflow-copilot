from typing import Any

from app.skills.base import BaseSkill
from app.skills.types import SkillResult


def _normalize_documents(value: Any) -> list[dict[str, str]]:
    if not value:
        return []

    normalized: list[dict[str, str]] = []

    if isinstance(value, list):
        for index, item in enumerate(value, start=1):
            if isinstance(item, dict):
                title = str(
                    item.get("title")
                    or item.get("name")
                    or item.get("document_name")
                    or f"Document {index}"
                ).strip()
                summary = str(item.get("summary_result") or item.get("summary") or "").strip()
                method = str(item.get("method_result") or item.get("method") or "").strip()
                strengths = str(item.get("strengths_result") or item.get("strengths") or "").strip()
                limitations = str(
                    item.get("limitations_result") or item.get("limitations") or ""
                ).strip()
                conclusion = str(
                    item.get("conclusion_result") or item.get("conclusion") or ""
                ).strip()
            else:
                title = f"Document {index}"
                summary = str(item).strip()
                method = ""
                strengths = ""
                limitations = ""
                conclusion = ""

            normalized.append(
                {
                    "title": title,
                    "summary": summary,
                    "method": method,
                    "strengths": strengths,
                    "limitations": limitations,
                    "conclusion": conclusion,
                }
            )

    return normalized


class CompareConclusionSkill(BaseSkill):
    name = "compare_conclusion_skill"
    description = (
        "Generate the final comparison conclusion from the user query and multiple "
        "documents' analysis results."
    )
    version = "0.1.0"
    skill_type = "internal"
    supported_tasks = ["compare_analysis"]

    def run(self, **kwargs) -> SkillResult:
        user_query = str(kwargs.get("user_query") or "").strip()
        document_results = _normalize_documents(
            kwargs.get("document_results")
            or kwargs.get("document_analysis_results")
            or kwargs.get("documents")
        )
        compare_summary_result = str(kwargs.get("compare_summary_result") or "").strip()
        compare_dimensions_result = str(kwargs.get("compare_dimensions_result") or "").strip()
        messages = []

        try:
            if not document_results and not compare_summary_result and not compare_dimensions_result:
                messages.append(
                    {
                        "role": "system",
                        "content": (
                            "CompareConclusionSkill: no comparison inputs provided, returned "
                            "empty comparison conclusion."
                        ),
                    }
                )
                return {
                    "success": True,
                    "result": "",
                    "meta": {
                        "documents_count": 0,
                        "messages": messages,
                    },
                    "error": None,
                }

            lines = []
            if user_query:
                lines.append(f"围绕用户问题“{user_query}”，本次多文档对比结论如下。")
            else:
                lines.append("本次多文档对比结论如下。")

            if compare_summary_result:
                lines.append(f"整体摘要层面：{compare_summary_result}")

            if compare_dimensions_result:
                lines.append("维度分析显示，各文档在研究问题、方法路径、优缺点与适用场景上存在可区分差异。")

            if document_results:
                best_candidates = []
                for item in document_results:
                    reason = item["strengths"] or item["conclusion"] or item["summary"] or "信息有限"
                    best_candidates.append(f"{item['title']}（依据：{reason}）")

                lines.append(
                    "如果用户关注快速把握整体方向，可优先阅读这些候选文档："
                    + "；".join(best_candidates)
                    + "。"
                )

            lines.append(
                "建议在最终采用某篇方案前，再结合具体任务约束、数据条件和场景边界，"
                "对最匹配的文档做进一步精读。"
            )

            result = "\n".join(lines).strip()
            messages.append(
                {
                    "role": "system",
                    "content": (
                        "CompareConclusionSkill: generated final comparison conclusion from "
                        f"{len(document_results)} documents."
                    ),
                }
            )

            return {
                "success": True,
                "result": result,
                "meta": {
                    "documents_count": len(document_results),
                    "messages": messages,
                },
                "error": None,
            }

        except Exception as exc:
            messages.append(
                {
                    "role": "system",
                    "content": f"CompareConclusionSkill: execution failed: {exc}",
                }
            )
            return {
                "success": False,
                "result": "",
                "meta": {
                    "documents_count": len(document_results),
                    "messages": messages,
                },
                "error": str(exc),
            }
