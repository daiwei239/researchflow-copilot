from app.skills.base import BaseSkill
from app.skills.types import SkillResult
from app.tools.document_parser import analyze_text_quality, parse_pdf_text
from app.tools.retriever import build_retrieved_context


class RetrievalSkill(BaseSkill):
    name = "retrieval_skill"
    description = (
        "Parse PDF content, analyze extraction quality, and build retrieval context "
        "for downstream analysis workflows."
    )
    version = "0.1.0"
    skill_type = "internal"
    supported_tasks = ["document_analysis", "retrieval", "followup_context_reuse"]

    def run(self, **kwargs) -> SkillResult:
        user_query = kwargs.get("user_query", "")
        document_path = kwargs.get("document_path")
        existing_context = (kwargs.get("retrieved_context") or "").strip()
        followup_mode = bool(kwargs.get("followup_mode", False))

        messages = []

        try:
            if followup_mode and existing_context:
                messages.append(
                    {
                        "role": "system",
                        "content": "RetrievalSkill: follow-up mode detected, reusing existing retrieved_context.",
                    }
                )
                return {
                    "success": True,
                    "result": existing_context,
                    "meta": {
                        "branch": "reuse_existing_context",
                        "messages": messages,
                    },
                    "error": None,
                }

            if not document_path:
                messages.append(
                    {
                        "role": "system",
                        "content": "RetrievalSkill: missing document_path, returning empty retrieved context.",
                    }
                )
                return {
                    "success": True,
                    "result": "",
                    "meta": {
                        "branch": "missing_document_path",
                        "messages": messages,
                    },
                    "error": None,
                }

            full_text = parse_pdf_text(document_path)
            quality_info = analyze_text_quality(full_text)

            retrieved_context, retrieval_meta = build_retrieved_context(
                query=user_query,
                text=full_text,
                document_path=document_path,
            )

            messages.append(
                {
                    "role": "system",
                    "content": (
                        "RetrievalSkill: built retrieved context from parsed document text."
                    ),
                }
            )

            if quality_info["is_suspicious"]:
                messages.append(
                    {
                        "role": "system",
                        "content": (
                            "RetrievalSkill: parsed PDF text looks suspicious, review "
                            "quality_info for details."
                        ),
                    }
                )
            else:
                messages.append(
                    {
                        "role": "system",
                        "content": "RetrievalSkill: parsed PDF text quality looks acceptable.",
                    }
                )

            return {
                "success": True,
                "result": retrieved_context,
                "meta": {
                    "branch": "fresh_retrieval",
                    "quality_info": quality_info,
                    "retrieval_meta": retrieval_meta,
                    "messages": messages,
                },
                "error": None,
            }

        except Exception as exc:
            messages.append(
                {
                    "role": "system",
                    "content": f"RetrievalSkill: execution failed: {exc}",
                }
            )
            return {
                "success": False,
                "result": "",
                "meta": {
                    "branch": "error",
                    "messages": messages,
                },
                "error": str(exc),
            }
