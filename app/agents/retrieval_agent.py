from app.workflow.state import ResearchFlowState
from app.tools.document_parser import parse_pdf_text
from app.tools.retriever import build_retrieved_context

def run_retrieval_agent(state: ResearchFlowState) -> ResearchFlowState:
    """
    RetrievalAgent:
    1. 从 state 里读取 document_path
    2. 解析 PDF
    3. 检索与 user_query 相关的上下文
    4. 把结果写回 state
    """
    document_path = state["document_path"]
    user_query = state["user_query"]

    # 改动：如果没有文档路径，直接返回，并记录错误信息
    if not document_path:
        # state["messages"].append({
        #     "role": "system",
        #     "content": "RetrievalAgent: 没有收到 document_path，无法执行文档检索。"
        # })
        # return state
        return {
            "retrieved_context": "",
            "messages": [
                {
                    "role": "system",
                    "content": "RetrievalAgent: 没有收到 document_path，无法执行文档检索。"
                }
            ],
        }

    full_text = parse_pdf_text(document_path)

    retrieved_context = build_retrieved_context(
        query=user_query,
        text=full_text,
        top_k=3,
        chunk_size=300,
        overlap=60,
    )

    # state["retrieved_context"] = retrieved_context

    # # 改动：往消息里记录一次中间过程，后面调试工作流会有用
    # state["messages"].append({
    #     "role": "system",
    #     "content": f"RetrievalAgent: 已完成文档检索，retrieved_context 长度为 {len(retrieved_context)}。"
    # })

    # return state
    return {
        "retrieved_context": retrieved_context,
        "messages": [
            {
                "role": "system",
                "content": f"RetrievalAgent: 已完成文档检索，retrieved_context 长度为 {len(retrieved_context)}。"
            }
        ],
    }