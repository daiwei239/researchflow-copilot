from app.workflow.state import ResearchFlowState
def run_dispatcher_agent(state: ResearchFlowState) -> ResearchFlowState:
    """
    DispatcherAgent:
    1. 根据当前输入判断任务类型
    2. 把结果写入 state["task_type"]
    """
    user_query = state["user_query"].lower()
    document_path = state["document_path"]
    source_text = state["source_text"]
    repo_url = state["repo_url"]

    # 改动：第一阶段优先根据 document_path 判断是否为文档分析
    if document_path:
        task_type = "document_analysis"
    elif source_text and source_text.strip():
        task_type = "jd_analysis"

    elif repo_url and repo_url.strip():
        task_type = "github_analysis"

    # 改动：后面这两个分支先占位，方便以后扩展
    elif "github.com" in user_query or "仓库" in user_query or "repo" in user_query:
        task_type = "github_analysis"

    elif "jd" in user_query or "岗位" in user_query or "实习要求" in user_query:
        task_type = "jd_analysis"

    else:
        task_type = "unknown"


    # state["messages"].append({
    #     "role": "system",
    #     "content": f"DispatcherAgent: 已识别任务类型为 {state['task_type']}。"
    # })

    # return state

    return{
        "task_type":task_type,
        "messages": [
            {
                "role": "system",
                "content": f"DispatcherAgent: 已识别任务类型为 {task_type}。"
            }
        ],
    }

