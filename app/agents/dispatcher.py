from app.workflow.state import ResearchFlowState


def run_dispatcher_agent(state: ResearchFlowState) -> ResearchFlowState:
    """
    DispatcherAgent:
    1. Detect task type from structured inputs first.
    2. Fall back to lightweight query heuristics when needed.
    """
    user_query = state["user_query"].lower()
    document_path = state["document_path"]
    document_paths = state.get("document_paths")
    source_text = state["source_text"]
    repo_url = state["repo_url"]

    if document_paths:
        task_type = "compare_analysis"
    elif document_path:
        task_type = "document_analysis"
    elif source_text and source_text.strip():
        task_type = "jd_analysis"
    elif repo_url and repo_url.strip():
        task_type = "github_analysis"
    elif "compare" in user_query or "对比" in user_query or "比较" in user_query:
        task_type = "compare_analysis"
    elif "github.com" in user_query or "仓库" in user_query or "repo" in user_query:
        task_type = "github_analysis"
    elif "jd" in user_query or "岗位" in user_query or "任职要求" in user_query:
        task_type = "jd_analysis"
    else:
        task_type = "unknown"

    return {
        "task_type": task_type,
        "messages": [
            {
                "role": "system",
                "content": f"DispatcherAgent: 已识别任务类型为 {task_type}。",
            }
        ],
    }
