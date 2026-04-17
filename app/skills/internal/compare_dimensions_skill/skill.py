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
            else:
                title = f"Document {index}"
                summary = str(item).strip()
                method = ""
                strengths = ""
                limitations = ""

            normalized.append(
                {
                    "title": title,
                    "summary": summary,
                    "method": method,
                    "strengths": strengths,
                    "limitations": limitations,
                }
            )

    return normalized


class CompareDimensionsSkill(BaseSkill):
    name = "compare_dimensions_skill"
    description = (
        "Generate dimension-based comparison analysis across multiple documents, "
        "covering research problem, core method, strengths and weaknesses, and "
        "applicable scenarios."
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
                            "CompareDimensionsSkill: no document inputs provided, returned "
                            "empty dimension comparison result."
                        ),
                    }
                )
                return {
                    "success": True,
                    "result": "",
                    "meta": {
                        "documents_count": 0,
                        "dimensions": [
                            "研究问题",
                            "核心方法",
                            "优缺点",
                            "适用场景",
                        ],
                        "messages": messages,
                    },
                    "error": None,
                }

            sections = []

            sections.append("## 研究问题")
            for item in document_results:
                text = item["summary"] or "未提供足够摘要信息。"
                sections.append(f"- {item['title']}：{text}")

            sections.append("")
            sections.append("## 核心方法")
            for item in document_results:
                text = item["method"] or "未提供方法结果。"
                sections.append(f"- {item['title']}：{text}")

            sections.append("")
            sections.append("## 优缺点")
            for item in document_results:
                strengths = item["strengths"] or "未提供优点分析。"
                limitations = item["limitations"] or "未提供局限分析。"
                sections.append(
                    f"- {item['title']}：优点/创新点为“{strengths}”；局限/风险为“{limitations}”。"
                )

            sections.append("")
            sections.append("## 适用场景")
            for item in document_results:
                summary = item["summary"] or "未提供摘要信息。"
                method = item["method"] or "未提供方法信息。"
                sections.append(
                    f"- {item['title']}：从当前摘要与方法信息看，更适合与“{summary} / {method}”相关的问题场景。"
                )

            result = "\n".join(sections).strip()
            messages.append(
                {
                    "role": "system",
                    "content": (
                        "CompareDimensionsSkill: generated dimension-based comparison for "
                        f"{len(document_results)} documents."
                    ),
                }
            )

            return {
                "success": True,
                "result": result,
                "meta": {
                    "documents_count": len(document_results),
                    "dimensions": [
                        "研究问题",
                        "核心方法",
                        "优缺点",
                        "适用场景",
                    ],
                    "messages": messages,
                },
                "error": None,
            }

        except Exception as exc:
            messages.append(
                {
                    "role": "system",
                    "content": f"CompareDimensionsSkill: execution failed: {exc}",
                }
            )
            return {
                "success": False,
                "result": "",
                "meta": {
                    "documents_count": len(document_results),
                    "dimensions": [
                        "研究问题",
                        "核心方法",
                        "优缺点",
                        "适用场景",
                    ],
                    "messages": messages,
                },
                "error": str(exc),
            }
