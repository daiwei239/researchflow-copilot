from typing import Any

from app.workflow.state import ResearchFlowState


def assemble_compare_document_input(
    *,
    user_query: str,
    document_path: str,
    compact_summary: str = "",
) -> dict[str, Any]:
    return {
        "user_query": user_query,
        "document_path": document_path,
        "compact_summary": compact_summary,
        "retrieved_context": "",
        "followup_mode": False,
        "planning_result": "",
    }


def assemble_compare_summary_input(
    *,
    document_results: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "document_results": document_results,
    }


def assemble_compare_dimensions_input(
    *,
    document_results: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "document_results": document_results,
    }


def assemble_compare_conclusion_input(
    *,
    user_query: str,
    document_results: list[dict[str, Any]],
    compare_summary_result: str,
    compare_dimensions_result: str,
) -> dict[str, Any]:
    return {
        "user_query": user_query,
        "document_results": document_results,
        "compare_summary_result": compare_summary_result,
        "compare_dimensions_result": compare_dimensions_result,
    }


def assemble_summary_input(state: ResearchFlowState) -> dict[str, Any]:
    return {
        "user_query": state["user_query"],
        "retrieved_context": state["retrieved_context"],
        "planning_result": state["planning_result"],
        "document_path": state.get("document_path"),
        "compact_summary": state.get("compact_summary", ""),
    }


def assemble_method_input(state: ResearchFlowState) -> dict[str, Any]:
    return {
        "user_query": state["user_query"],
        "retrieved_context": state["retrieved_context"],
        "planning_result": state["planning_result"],
        "document_path": state.get("document_path"),
        "compact_summary": state.get("compact_summary", ""),
    }


def assemble_strengths_input(state: ResearchFlowState) -> dict[str, Any]:
    return {
        "user_query": state["user_query"],
        "retrieved_context": state["retrieved_context"],
        "planning_result": state["planning_result"],
        "document_path": state.get("document_path"),
        "compact_summary": state.get("compact_summary", ""),
    }


def assemble_limitations_input(state: ResearchFlowState) -> dict[str, Any]:
    return {
        "user_query": state["user_query"],
        "retrieved_context": state["retrieved_context"],
        "planning_result": state["planning_result"],
        "document_path": state.get("document_path"),
        "compact_summary": state.get("compact_summary", ""),
    }


def assemble_conclusion_input(state: ResearchFlowState) -> dict[str, Any]:
    return {
        "user_query": state["user_query"],
        "retrieved_context": state["retrieved_context"],
        "planning_result": state["planning_result"],
        "document_path": state.get("document_path"),
        "summary_result": state.get("summary_result", ""),
        "method_result": state.get("method_result", ""),
        "strengths_result": state.get("strengths_result", ""),
        "limitations_result": state.get("limitations_result", ""),
        "compact_summary": state.get("compact_summary", ""),
    }


def assemble_reviewer_input(state: ResearchFlowState) -> dict[str, Any]:
    return {
        "user_query": state["user_query"],
        "summary_result": state.get("summary_result", ""),
        "method_result": state.get("method_result", ""),
        "strengths_result": state.get("strengths_result", ""),
        "limitations_result": state.get("limitations_result", ""),
        "conclusion_result": state.get("conclusion_result", ""),
        "document_path": state.get("document_path"),
        "compact_summary": state.get("compact_summary", ""),
    }
