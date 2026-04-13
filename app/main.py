from app.agents.analysis_agent import run_analysis_agent
from app.agents.retrieval_agent import run_retrieval_agent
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

    state = run_retrieval_agent(state)

    print("\n=== RetrievalAgent 执行后 state ===")
    print(f"retrieved_context 前 800 个字符:\n{state['retrieved_context'][:800]}")
    print(f"\nretrieved_context 总字符数: {len(state['retrieved_context'])}")

    state = run_analysis_agent(state)

    print("\n=== AnalysisAgent 执行后 ===")
    print(state["analysis_result"])

    print("\n=== messages ===")
    for msg in state["messages"]:
        print(msg)
    

if __name__ == "__main__":
    main()