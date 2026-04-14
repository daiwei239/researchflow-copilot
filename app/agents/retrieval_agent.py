from app.workflow.state import ResearchFlowState
from app.tools.document_parser import parse_pdf_text
from app.tools.retriever import build_retrieved_context


def run_retrieval_agent(state: ResearchFlowState) -> dict:
    """
    RetrievalAgent（增强版）:
    1. 读取 PDF
    2. 用 Chroma + embedding 建立/复用索引
    3. 做语义检索
    4. 返回增量更新 dict
    """
    document_path = state["document_path"]
    user_query = state["user_query"]

    if not document_path:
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

    retrieved_context, meta = build_retrieved_context(
        query=user_query,
        text=full_text,
        document_path=document_path,
    )

    return {
        "retrieved_context": retrieved_context,
        "messages": [
            {
                "role": "system",
                "content": (
                    f"RetrievalAgent: 已完成增强版向量检索，"
                    f"collection={meta['collection_name']}，"
                    f"total_chunks={meta['total_chunks']}，"
                    f"retrieved_context 长度为 {len(retrieved_context)}。"
                ),
            }
        ],
    }