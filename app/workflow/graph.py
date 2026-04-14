from langgraph.graph import StateGraph, START, END

from app.agents.github_analysis_agent import run_github_analysis_agent
from app.agents.jd_analysis_agent import run_jd_analysis_agent
from app.workflow.state import ResearchFlowState
from app.agents.dispatcher import run_dispatcher_agent
from app.agents.retrieval_agent import run_retrieval_agent
from app.agents.analysis_agent import run_analysis_agent
from app.agents.report_agent import run_report_agent

def route_after_dispatcher(state: ResearchFlowState) -> str:
    """
    根据 Dispatcher 识别出的 task_type 决定后续走向。
    当前只有 document_analysis 走主链路，
    其他类型先走 unsupported。
    """
    task_type = state["task_type"]

    if task_type == "document_analysis":
        return "retrieval"
    if task_type =="jd_analysis":
        return "jd_analysis"
   
    if task_type == "github_analysis":
        return "github_analysis"

    return "unsupported"


def run_unsupported_task(state: ResearchFlowState) -> dict:
    """
    当前暂不支持的任务类型走这里。
    注意：这里只返回增量更新，不要原地修改整份 state。
    """
    return {
        "final_report": f"# 分析报告\n\n当前暂不支持任务类型：{state['task_type']}",
        "messages": [
            {
                "role": "system",
                "content": f"Workflow: 当前任务类型 {state['task_type']} 暂不支持，已走兜底分支。"
            }
        ],
    }


def build_graph():
    graph = StateGraph(ResearchFlowState)

    graph.add_node("dispatcher", run_dispatcher_agent)
    graph.add_node("retrieval", run_retrieval_agent)
    graph.add_node("analysis", run_analysis_agent)
    graph.add_node("jd_analysis",run_jd_analysis_agent)
    graph.add_node("report", run_report_agent)
    graph.add_node("unsupported", run_unsupported_task)
    graph.add_node("github_analysis", run_github_analysis_agent)

    graph.add_edge(START, "dispatcher")

    graph.add_conditional_edges(
        "dispatcher",
        route_after_dispatcher,
        {
            "retrieval":"retrieval",
            "jd_analysis":"jd_analysis",
            "github_analysis": "github_analysis",
            "unsupported":"unsupported",
        }
    )
    
    graph.add_edge("retrieval", "analysis")
    graph.add_edge("analysis", "report")
    

   
    graph.add_edge("jd_analysis","report")
    graph.add_edge("github_analysis", "report")

    graph.add_edge("report", END)

    graph.add_edge("unsupported",END)

    return graph.compile()