from app.workflow.state import ResearchFlowState

def run_report_agent(state: ResearchFlowState) -> ResearchFlowState:
    """
    ReportAgent:
    1. 从 state 中读取 analysis_result
    2. 整理成最终报告
    3. 写回 state["final_report"]
    """
    analysis_result = state["analysis_result"]

    # 改动：如果 analysis_result 为空，直接返回一个兜底报告
    if not analysis_result.strip():
        # state["final_report"] = "# 分析报告\n\n当前没有可用的分析结果。"
        # state["messages"].append({
        #     "role": "system",
        #     "content": "ReportAgent: analysis_result 为空，生成了兜底报告。"
        # })
        # return state
        return {
            "final_report": final_report,
            "messages": [
                {
                    "role": "system",
                    "content": "ReportAgent: analysis_result 为空，生成了兜底报告。"
                }
            ],
        }
    
    final_report = f"""# 文档分析报告

    {analysis_result}
    """.strip()
    # state["final_report"] = final_report

    # state["messages"].append({
    #     "role": "system",
    #     "content": f"ReportAgent: 已生成最终报告，final_report 长度为 {len(final_report)}。"
    # })
    return {
        "final_report": final_report,
        "messages": [
            {
                "role": "system",
                "content": f"ReportAgent: 已生成最终报告，final_report 长度为 {len(final_report)}。"
            }
        ],
    }

    # return state
