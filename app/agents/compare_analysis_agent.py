from concurrent.futures import ThreadPoolExecutor, as_completed

from app.agents.sub_agents.context_assembler import (
    assemble_compare_conclusion_input,
    assemble_compare_dimensions_input,
    assemble_compare_document_input,
    assemble_compare_summary_input,
)
from app.agents.sub_agents.runtime import (
    ParallelSubagentTask,
    build_subagent_trace,
    run_subagent_with_input,
    run_subagents_in_parallel,
)
from app.agents.sub_agents.specs import (
    COMPARE_CONCLUSION_SUBAGENT_SPEC,
    COMPARE_DOCUMENT_METHOD_WORKER_SPEC,
    COMPARE_DOCUMENT_SUMMARY_WORKER_SPEC,
    COMPARE_DIMENSIONS_SUBAGENT_SPEC,
    COMPARE_SUMMARY_SUBAGENT_SPEC,
)
from app.skills.internal.compare_conclusion_skill.skill import CompareConclusionSkill
from app.skills.internal.compare_dimensions_skill.skill import CompareDimensionsSkill
from app.skills.internal.compare_summary_skill.skill import CompareSummarySkill
from app.skills.internal.method_skill.skill import MethodSkill
from app.skills.internal.retrieval_skill.skill import RetrievalSkill
from app.skills.internal.summary_skill.skill import SummarySkill
from app.workflow.state import ResearchFlowState


def _run_compare_document_worker(
    *,
    index: int,
    document_path: str,
    user_query: str,
    compact_summary: str,
    parent_state: ResearchFlowState,
) -> dict:
    retrieval_skill = RetrievalSkill()
    document_input = assemble_compare_document_input(
        user_query=user_query,
        document_path=document_path,
        compact_summary=compact_summary,
    )
    retrieval_result = retrieval_skill.run(
        user_query=document_input["user_query"],
        document_path=document_input["document_path"],
        retrieved_context=document_input["retrieved_context"],
        followup_mode=document_input["followup_mode"],
    )
    retrieved_context = retrieval_result.get("result", "") or ""

    summary_input = {
        "user_query": document_input["user_query"],
        "document_path": document_input["document_path"],
        "retrieved_context": retrieved_context,
        "planning_result": document_input["planning_result"],
        "compact_summary": document_input["compact_summary"],
    }
    method_input = {
        "user_query": document_input["user_query"],
        "document_path": document_input["document_path"],
        "retrieved_context": retrieved_context,
        "planning_result": document_input["planning_result"],
        "compact_summary": document_input["compact_summary"],
    }

    parallel_outputs = run_subagents_in_parallel(
        [
            ParallelSubagentTask(
                task_id=f"summary:{document_path}",
                spec=COMPARE_DOCUMENT_SUMMARY_WORKER_SPEC,
                input_state=summary_input,
            ),
            ParallelSubagentTask(
                task_id=f"method:{document_path}",
                spec=COMPARE_DOCUMENT_METHOD_WORKER_SPEC,
                input_state=method_input,
            ),
        ],
        parent_state=parent_state,
        max_workers=2,
    )
    output_map = {
        item["task_id"].split(":", 1)[0]: item["output"] for item in parallel_outputs
    }
    summary_output = output_map["summary"]
    method_output = output_map["method"]

    messages = list((retrieval_result.get("meta") or {}).get("messages", []))
    messages.extend(summary_output["meta"].get("public_messages", []))
    messages.extend(method_output["meta"].get("public_messages", []))
    messages.append(
        {
            "role": "system",
            "content": (
                "CompareAnalysisAgent: document worker completed in isolated parallel "
                f"mode, document_index={index}, document_path={document_path}."
            ),
        }
    )

    return {
        "index": index,
        "document_result": {
            "title": f"Document {index}",
            "document_path": document_path,
            "summary_result": summary_output["result"],
            "method_result": method_output["result"],
        },
        "messages": messages,
        "subagent_traces": [
            build_subagent_trace(f"summary:{document_path}", summary_output),
            build_subagent_trace(f"method:{document_path}", method_output),
        ],
        "trace": {
            "document_path": document_path,
            "parallel_workers": ["summary", "method"],
        },
    }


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
    compact_summary = state.get("compact_summary", "") or ""

    messages = []
    subagent_traces: list[dict] = []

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

    document_results: list[dict[str, str]] = []
    worker_results: list[dict] = []
    max_workers = min(4, len(document_paths))

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_index = {
            executor.submit(
                _run_compare_document_worker,
                index=index,
                document_path=document_path,
                user_query=user_query,
                compact_summary=compact_summary,
                parent_state=state,
            ): index
            for index, document_path in enumerate(document_paths, start=1)
        }

        for future in as_completed(future_to_index):
            worker_results.append(future.result())

    for worker_result in sorted(worker_results, key=lambda item: item["index"]):
        document_results.append(worker_result["document_result"])
        messages.extend(worker_result["messages"])
        subagent_traces.extend(worker_result.get("subagent_traces", []))

    compare_summary_input = assemble_compare_summary_input(
        document_results=document_results,
    )
    compare_summary_output = run_subagent_with_input(
        COMPARE_SUMMARY_SUBAGENT_SPEC,
        input_state=compare_summary_input,
        parent_state=state,
    )
    compare_summary_result = compare_summary_output["result"]
    messages.extend(compare_summary_output["meta"].get("public_messages", []))
    subagent_traces.append(
        build_subagent_trace("compare_summary", compare_summary_output)
    )

    compare_dimensions_input = assemble_compare_dimensions_input(
        document_results=document_results,
    )
    compare_dimensions_output = run_subagent_with_input(
        COMPARE_DIMENSIONS_SUBAGENT_SPEC,
        input_state=compare_dimensions_input,
        parent_state=state,
    )
    compare_dimensions_result = compare_dimensions_output["result"]
    messages.extend(compare_dimensions_output["meta"].get("public_messages", []))
    subagent_traces.append(
        build_subagent_trace("compare_dimensions", compare_dimensions_output)
    )

    compare_conclusion_input = assemble_compare_conclusion_input(
        user_query=user_query,
        document_results=document_results,
        compare_summary_result=compare_summary_result,
        compare_dimensions_result=compare_dimensions_result,
    )
    compare_conclusion_output = run_subagent_with_input(
        COMPARE_CONCLUSION_SUBAGENT_SPEC,
        input_state=compare_conclusion_input,
        parent_state=state,
    )
    compare_conclusion_result = compare_conclusion_output["result"]
    messages.extend(compare_conclusion_output["meta"].get("public_messages", []))
    subagent_traces.append(
        build_subagent_trace("compare_conclusion", compare_conclusion_output)
    )

    messages.append(
        {
            "role": "system",
            "content": (
                "CompareAnalysisAgent: isolated parallel document workers completed, "
                f"documents_count={len(document_results)}."
            ),
        }
    )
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
        "subagent_traces": subagent_traces,
    }
