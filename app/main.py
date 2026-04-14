from pathlib import Path

from app.config import ensure_directories
from app.workflow.state import build_initial_state
from app.workflow.graph import build_graph


def main() -> None:
    ensure_directories()

    # state = build_initial_state(
    #     user_query="帮我总结一下作者的心情",
    #     document_path="data/uploads/demo.pdf",
    # )
    jd_text = """
    岗位名称：AI Agent 开发实习生

    岗位职责：
    1. 参与 AI Agent 应用的设计、开发与迭代；
    2. 参与 RAG、工具调用、多轮对话、任务编排等能力建设；
    3. 参与 Prompt 优化、效果评测和工作流调优；
    4. 协助搭建面向内部业务的智能助手系统。

    岗位要求：
    1. 熟悉 Python，具备良好的代码能力；
    2. 了解大模型应用开发，有 Agent / RAG / Function Calling 项目经验优先；
    3. 了解 FastAPI、向量数据库、Docker 者优先；
    4. 具备良好的学习能力和沟通能力。
    """.strip()

    # state = build_initial_state(
    #     user_query="请帮我提取这个岗位的核心要求，并给我一份接下来两个月的准备重点。",
    #     source_text=jd_text,
    # )
    state = build_initial_state(
    user_query="请帮我分析这个仓库的定位、技术栈、是否包含 agent 能力，以及它是否适合拿来学习和写进简历。",
    repo_url="https://github.com/shareAI-lab/learn-claude-code",
)
    app = build_graph()
    print("=== Mermaid 流程图 ===")
    print(app.get_graph().draw_mermaid())
    final_state = app.invoke(state)
    # 改动：自动保存最终报告到 outputs 目录
    output_dir = Path("outputs")
    output_dir.mkdir(parents=True, exist_ok=True)

    report_path = output_dir / f"{final_state['task_type']}_report.md"
    report_path.write_text(final_state["final_report"], encoding="utf-8")

    print(f"\n=== 报告已保存到 ===\n{report_path}")
    print("=== 最终 task_type ===")
    print(final_state["task_type"])

    print("\n=== final_report ===")
    print(final_state["final_report"])

    print("\n=== messages ===")
    for msg in final_state["messages"]:
        print(msg)


if __name__ == "__main__":
    main()