from app.config import ensure_directories, get_config
from app.tools.document_parser import parse_pdf_text
from app.tools.retriever import build_retrieved_context, retrieve_relevant_chunks
from app.workflow.state import build_initial_state

def main()->None:
    ensure_directories()
    config = get_config()
    state = build_initial_state(
        user_query="帮我总结一下我的心情感受",
        document_path="data/uploads/demo.pdf",
    )
    print("=== 当前配置 ===")
    print(config)

    print("\n=== 初始状态 ===")
    print(state)

    # 改动：测试 document_parser 是否能正常读取 PDF
    if state["document_path"] is not None:
        print("\n=== 开始解析 PDF ===")
        full_text = parse_pdf_text(state["document_path"])

        print("\n=== PDF 前 1000 个字符预览 ===")
        print(full_text[:100])

        print("\n=== PDF 总字符数 ===")
        print(len(full_text))
        selected_chunks,scored_chunks = retrieve_relevant_chunks(
            query=state["user_query"],
            text=full_text,
            top_k=3,
            chunk_size=300,
            overlap=60,
        )

        # 这个上面是这个的子部分，下面这个包含了上面部分
        state["retrieved_context"] = build_retrieved_context(
            query=state["user_query"],
            text=full_text,
            top_k=3,
            chunk_size=300,
            overlap=60,
        )

        print("\n=== Top 3 Chunk 分数 ===")
        for i, (score, chunk) in enumerate(scored_chunks[:3], start=1):
            print(f"\n--- Chunk {i} | score = {score} ---")
            print(chunk[:200])

        print("\n=== 写入 state 的 retrieved_context 预览 ===")
        print(state["retrieved_context"][:800])

        print("\n=== retrieved_context 总字符数 ===")
        print(len(state["retrieved_context"]))


if __name__ == "__main__":
    main()