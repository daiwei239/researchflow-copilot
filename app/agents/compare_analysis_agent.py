from app.skills.internal.compare_conclusion_skill.skill import CompareConclusionSkill
from app.skills.internal.compare_dimensions_skill.skill import CompareDimensionsSkill
from app.skills.internal.compare_summary_skill.skill import CompareSummarySkill
from app.skills.internal.method_skill.skill import MethodSkill
from app.skills.internal.retrieval_skill.skill import RetrievalSkill
from app.skills.internal.summary_skill.skill import SummarySkill
from app.workflow.state import ResearchFlowState


def run_compare_analysis_agent(state: ResearchFlowState) -> dict:
    """
    CompareAnalysisAgent:
    1. Iterate over document_paths and reuse existing document-analysis skills
       to get per-document summary and method results.
    2. Aggregate per-document results into a shared compare input payload.
    3. Run compare summary / dimensions / conclusion skills.
    4. Return compare_* fields plus workflow messages.
    """
    user_query = state.get("user_query", "") or ""
    document_paths = state.get("document_paths") or []

    messages = []

    if not document_paths:
        messages.append(
            {
                "role": "system",
                "content": (
                    "CompareAnalysisAgent: document_paths is empty, returned empty "
                    "compare analysis results."
                ),
            }
        )
        return {
            "compare_summary_result": "",
            "compare_dimensions_result": "",
            "compare_conclusion_result": "",
            "messages": messages,
        }

    retrieval_skill = RetrievalSkill()
    summary_skill = SummarySkill()
    method_skill = MethodSkill()
    compare_summary_skill = CompareSummarySkill()
    compare_dimensions_skill = CompareDimensionsSkill()
    compare_conclusion_skill = CompareConclusionSkill()

    document_results: list[dict[str, str]] = []

    for index, document_path in enumerate(document_paths, start=1):
        retrieval_result = retrieval_skill.run(
            user_query=user_query,
            document_path=document_path,
            retrieved_context="",
            followup_mode=False,
        )
        retrieved_context = retrieval_result.get("result", "") or ""

        summary_result = summary_skill.run(
            user_query=user_query,
            document_path=document_path,
            retrieved_context=retrieved_context,
            planning_result="",
        )
        method_result = method_skill.run(
            user_query=user_query,
            document_path=document_path,
            retrieved_context=retrieved_context,
            planning_result="",
        )

        document_results.append(
            {
                "title": f"Document {index}",
                "document_path": document_path,
                "summary_result": str(summary_result.get("result", "") or ""),
                "method_result": str(method_result.get("result", "") or ""),
            }
        )

        messages.extend((retrieval_result.get("meta") or {}).get("messages", []))
        messages.extend((summary_result.get("meta") or {}).get("messages", []))
        messages.extend((method_result.get("meta") or {}).get("messages", []))

    compare_summary_skill_result = compare_summary_skill.run(
        document_results=document_results,
    )
    compare_summary_result = str(compare_summary_skill_result.get("result", "") or "")
    messages.extend((compare_summary_skill_result.get("meta") or {}).get("messages", []))

    compare_dimensions_skill_result = compare_dimensions_skill.run(
        document_results=document_results,
    )
    compare_dimensions_result = str(
        compare_dimensions_skill_result.get("result", "") or ""
    )
    messages.extend((compare_dimensions_skill_result.get("meta") or {}).get("messages", []))

    compare_conclusion_skill_result = compare_conclusion_skill.run(
        user_query=user_query,
        document_results=document_results,
        compare_summary_result=compare_summary_result,
        compare_dimensions_result=compare_dimensions_result,
    )
    compare_conclusion_result = str(
        compare_conclusion_skill_result.get("result", "") or ""
    )
    messages.extend((compare_conclusion_skill_result.get("meta") or {}).get("messages", []))

    messages.append(
        {
            "role": "system",
            "content": (
                "CompareAnalysisAgent: compare_analysis completed, "
                f"documents_count={len(document_results)}."
            ),
        }
    )

    return {
        "compare_summary_result": compare_summary_result,
        "compare_dimensions_result": compare_dimensions_result,
        "compare_conclusion_result": compare_conclusion_result,
        "messages": messages,
    }
