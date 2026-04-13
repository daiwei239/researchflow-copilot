from app.config import ensure_directories, get_config
from app.workflow.state import build_initial_state
from app.agents.retrieval_agent import run_retrieval_agent
from app.agents.analysis_agent import run_analysis_agent
from app.agents.report_agent import run_report_agent


def main() -> None:
    ensure_directories()

    config = get_config()
    state = build_initial_state(
        user_query="帮我总结一下这篇文档的核心方法和优缺点",
        document_path="data/uploads/demo.pdf",
    )

    print("=== 当前配置 ===")
    print(config)

    print("\n=== 初始状态 ===")
    print(state)

    state = run_retrieval_agent(state)
    state = run_analysis_agent(state)
    state = run_report_agent(state)

    print("\n=== final_report ===")
    print(state["final_report"])

    print("\n=== messages ===")
    for msg in state["messages"]:
        print(msg)


if __name__ == "__main__":
    main()