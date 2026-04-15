from langgraph.graph import StateGraph, START, END

from app.workflow.state import ResearchFlowState
from app.agents.dispatcher import run_dispatcher_agent
from app.agents.retrieval_agent import run_retrieval_agent
from app.agents.analysis_agent import run_analysis_agent
from app.agents.jd_analysis_agent import run_jd_analysis_agent
from app.agents.github_analysis_agent import run_github_analysis_agent
from app.agents.report_agent import run_report_agent
from app.agents.planner_agent import run_planner_agent

from app.agents.sub_agents.summary_agent import run_summary_agent
from app.agents.sub_agents.method_agent import run_method_agent
from app.agents.sub_agents.strengths_agent import run_strengths_agent
from app.agents.sub_agents.limitations_agent import run_limitations_agent
from app.agents.sub_agents.conclusion_agent import run_conclusion_agent
from app.agents.sub_agents.reviewer_agent import run_reviewer_agent


def route_after_dispatcher(state: ResearchFlowState) -> str:
    task_type = state["task_type"]

    if task_type == "document_analysis":
        return "retrieval"

    if task_type == "jd_analysis":
        return "jd_analysis"

    if task_type == "github_analysis":
        return "github_analysis"

    return "unsupported"


def run_unsupported_task(state: ResearchFlowState) -> dict:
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

    # 主节点
    graph.add_node("dispatcher", run_dispatcher_agent)
    graph.add_node("retrieval", run_retrieval_agent)
    graph.add_node("analysis", run_analysis_agent)  # 旧 document 单链逻辑，先保留备用
    graph.add_node("jd_analysis", run_jd_analysis_agent)
    graph.add_node("github_analysis", run_github_analysis_agent)
    graph.add_node("report", run_report_agent)
    graph.add_node("unsupported", run_unsupported_task)

    # document_analysis 的任务分解式 multi-agent 节点
    graph.add_node("planner", run_planner_agent)
    graph.add_node("summary", run_summary_agent)
    graph.add_node("method", run_method_agent)
    graph.add_node("strengths", run_strengths_agent)
    graph.add_node("limitations", run_limitations_agent)
    graph.add_node("conclusion", run_conclusion_agent)
    graph.add_node("reviewer", run_reviewer_agent)

    graph.add_edge(START, "dispatcher")

    graph.add_conditional_edges(
        "dispatcher",
        route_after_dispatcher,
        {
            "retrieval": "retrieval",
            "jd_analysis": "jd_analysis",
            "github_analysis": "github_analysis",
            "unsupported": "unsupported",
        }
    )

    # document_analysis：并行 fan-out / fan-in
    graph.add_edge("retrieval", "planner")

    # fan-out：planner 并行分发四个字段级子任务
    graph.add_edge("planner", "summary")
    graph.add_edge("planner", "method")
    graph.add_edge("planner", "strengths")
    graph.add_edge("planner", "limitations")

    # fan-in：四个子任务全部完成后，再进入 conclusion
    graph.add_edge("summary", "conclusion")
    graph.add_edge("method", "conclusion")
    graph.add_edge("strengths", "conclusion")
    graph.add_edge("limitations", "conclusion")

    # conclusion -> reviewer -> report
    graph.add_edge("conclusion", "reviewer")
    graph.add_edge("reviewer", "report")

    # 其他分支保持原样
    graph.add_edge("jd_analysis", "report")
    graph.add_edge("github_analysis", "report")

    graph.add_edge("report", END)
    graph.add_edge("unsupported", END)

    return graph.compile()