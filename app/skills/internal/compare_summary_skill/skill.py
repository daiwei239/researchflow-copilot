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
            else:
                title = f"Document {index}"
                summary = str(item).strip()
                method = ""

            normalized.append(
                {
                    "title": title,
                    "summary": summary,
                    "method": method,
                }
            )

    return normalized


class CompareSummarySkill(BaseSkill):
    name = "compare_summary_skill"
    description = (
        "Build an overall comparison summary from multiple documents' single-document "
        "summary and method outputs."
    )
    version = "0.1.0"
    skill_type = "internal"
    supported_tasks = ["compare_analysis"]

    def run(self, **kwargs) -> SkillResult:
        document_results = _normalize_documents(
            kwargs.get("document_results")
            or kwargs.get("document_analysis_results")
            or kwargs.get("documents")
        )
        messages = []

        try:
            if not document_results:
                messages.append(
                    {
                        "role": "system",
                        "content": (
                            "CompareSummarySkill: no document summary/method inputs provided, "
                            "returned empty comparison summary."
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
            lines.append(f"本次对比共覆盖 {len(document_results)} 篇文档。")

            for index, item in enumerate(document_results, start=1):
                summary = item["summary"] or "未提供单篇摘要结果。"
                method = item["method"] or "未提供单篇方法结果。"
                lines.append(
                    f"{index}. {item['title']}：摘要侧重点为“{summary}”；方法层面可概括为“{method}”。"
                )

            lines.append(
                "整体上，这些文档都围绕相近研究主题展开，但在方法路径、问题聚焦与适用边界上存在明显差异，"
                "适合继续结合对比维度分析做进一步归纳。"
            )

            result = "\n".join(lines).strip()
            messages.append(
                {
                    "role": "system",
                    "content": (
                        "CompareSummarySkill: generated overall comparison summary from "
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
                    "content": f"CompareSummarySkill: execution failed: {exc}",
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
