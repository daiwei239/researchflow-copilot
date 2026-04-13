from app.config import ensure_directories
from app.workflow.state import build_initial_state
from app.workflow.graph import build_graph


def main() -> None:
    ensure_directories()

    state = build_initial_state(
        user_query="帮我总结一下作者的心情",
        document_path="data/uploads/demo.pdf",
    )

    app = build_graph()
    print("=== Mermaid 流程图 ===")
    print(app.get_graph().draw_mermaid())
    final_state = app.invoke(state)

    print("=== 最终 task_type ===")
    print(final_state["task_type"])

    print("\n=== final_report ===")
    print(final_state["final_report"])

    print("\n=== messages ===")
    for msg in final_state["messages"]:
        print(msg)


if __name__ == "__main__":
    main()