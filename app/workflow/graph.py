from langgraph.graph import END, START, StateGraph

from app.agents.analysis_agent import run_analysis_agent
from app.agents.compare_analysis_agent import run_compare_analysis_agent
from app.agents.dispatcher import run_dispatcher_agent
from app.agents.github_analysis_agent import run_github_analysis_agent
from app.agents.jd_analysis_agent import run_jd_analysis_agent
from app.agents.planner_agent import run_planner_agent
from app.agents.report_agent import run_report_agent
from app.agents.retrieval_agent import run_retrieval_agent
from app.agents.sub_agents.conclusion_agent import run_conclusion_agent
from app.agents.sub_agents.limitations_agent import run_limitations_agent
from app.agents.sub_agents.method_agent import run_method_agent
from app.agents.sub_agents.reviewer_agent import run_reviewer_agent
from app.agents.sub_agents.strengths_agent import run_strengths_agent
from app.agents.sub_agents.summary_agent import run_summary_agent
from app.workflow.state import ResearchFlowState


def route_after_dispatcher(state: ResearchFlowState) -> str:
    task_type = state["task_type"]

    if task_type == "document_analysis":
        return "retrieval"

    if task_type == "jd_analysis":
        return "jd_analysis"

    if task_type == "github_analysis":
        return "github_analysis"

    if task_type == "compare_analysis":
        return "compare_analysis"

    return "unsupported"


def run_unsupported_task(state: ResearchFlowState) -> dict:
    return {
        "final_report": f"# 分析报告\n\n暂不支持任务类型：{state['task_type']}",
        "messages": [
            {
                "role": "system",
                "content": (
                    f"Workflow: unsupported task_type detected: {state['task_type']}."
                ),
            }
        ],
    }


def build_graph():
    graph = StateGraph(ResearchFlowState)

    graph.add_node("dispatcher", run_dispatcher_agent)
    graph.add_node("retrieval", run_retrieval_agent)
    graph.add_node("analysis", run_analysis_agent)
    graph.add_node("jd_analysis", run_jd_analysis_agent)
    graph.add_node("github_analysis", run_github_analysis_agent)
    graph.add_node("compare_analysis", run_compare_analysis_agent)
    graph.add_node("report", run_report_agent)
    graph.add_node("unsupported", run_unsupported_task)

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
            "compare_analysis": "compare_analysis",
            "unsupported": "unsupported",
        },
    )

    graph.add_edge("retrieval", "planner")

    graph.add_edge("planner", "summary")
    graph.add_edge("planner", "method")
    graph.add_edge("planner", "strengths")
    graph.add_edge("planner", "limitations")

    graph.add_edge("summary", "conclusion")
    graph.add_edge("method", "conclusion")
    graph.add_edge("strengths", "conclusion")
    graph.add_edge("limitations", "conclusion")

    graph.add_edge("conclusion", "reviewer")
    graph.add_edge("reviewer", "report")

    graph.add_edge("jd_analysis", "report")
    graph.add_edge("github_analysis", "report")
    graph.add_edge("compare_analysis", "report")

    graph.add_edge("report", END)
    graph.add_edge("unsupported", END)

    return graph.compile()
