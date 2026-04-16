from app.workflow.state import ResearchFlowState
from app.tools.document_parser import analyze_text_quality, parse_pdf_text
from app.tools.retriever import build_retrieved_context


def run_retrieval_agent(state: ResearchFlowState) -> dict:
    document_path = state["document_path"]
    user_query = state["user_query"]

    # ===== 新增：follow-up 模式优先复用历史 retrieved_context =====
    existing_context = (state.get("retrieved_context") or "").strip()
    if state.get("followup_mode") and existing_context:
        return {
            "retrieved_context": existing_context,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "RetrievalAgent: 检测到 follow-up 模式，"
                        "已复用历史 retrieved_context，跳过重新检索。"
                    )
                }
            ],
        }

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
    quality_info = analyze_text_quality(full_text)

    retrieved_context, meta = build_retrieved_context(
        query=user_query,
        text=full_text,
        document_path=document_path,
    )

    messages = [
        {
            "role": "system",
            "content": (
                f"RetrievalAgent: 已完成增强版向量检索+轻量rerank，"
                f"collection={meta['collection_name']}，"
                f"total_chunks={meta['total_chunks']}，"
                f"candidate_k={meta['candidate_k']}，"
                f"retrieved_context 长度为 {len(retrieved_context)}。"
            ),
        }
    ]

    if quality_info["is_suspicious"]:
        messages.append(
            {
                "role": "system",
                "content": (
                    "DocumentParser: 检测到 PDF 提取文本可能存在编码异常或乱码，"
                    f"原因：{quality_info['reason']}。"
                    "当前分析结果可能不稳定，仅供参考。"
                ),
            }
        )
    else:
        messages.append(
            {
                "role": "system",
                "content": (
                    f"DocumentParser: 文本质量检测通过，"
                    f"score={quality_info['score']}，"
                    f"length={quality_info['stats']['length']}。"
                ),
            }
        )

    return {
        "retrieved_context": retrieved_context,
        "messages": messages,
    }