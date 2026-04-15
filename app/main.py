import argparse
from pathlib import Path

from app.config import ensure_directories, get_config
from app.workflow.graph import build_graph
from app.workflow.state import build_initial_state, ResearchFlowState


def get_demo_jd_text() -> str:
    return """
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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="ResearchFlow Copilot：多任务研究与项目分析助理"
    )

    parser.add_argument(
        "--task",
        choices=["document", "jd", "github"],
        required=True,
        help="任务类型：document / jd / github",
    )

    parser.add_argument(
        "--query",
        type=str,
        default="",
        help="用户问题；如果不传，则使用当前任务的默认问题",
    )

    parser.add_argument(
        "--document-path",
        type=str,
        default="",
        help="PDF 路径（document 任务使用）",
    )

    parser.add_argument(
        "--source-text",
        type=str,
        default="",
        help="原始文本（jd 任务使用）",
    )

    parser.add_argument(
        "--repo-url",
        type=str,
        default="",
        help="GitHub 仓库链接（github 任务使用）",
    )

    return parser.parse_args()


def build_state_from_args(args: argparse.Namespace) -> ResearchFlowState:
    """
    根据命令行参数构建初始 state。
    如果某些参数没有传，则使用默认 demo 输入。
    """
    if args.task == "document":
        user_query = args.query or "帮我总结一下这篇文档的核心方法和优缺点"
        document_path = args.document_path or "data/uploads/demo.pdf"

        if not Path(document_path).exists():
            raise FileNotFoundError(
                f"document 任务需要有效的 PDF 文件，当前路径不存在：{document_path}"
            )

        return build_initial_state(
            user_query=user_query,
            document_path=document_path,
        )

    if args.task == "jd":
        user_query = args.query or "请帮我提取这个岗位的核心要求，并给我一份接下来两个月的准备重点。"
        source_text = args.source_text or get_demo_jd_text()

        return build_initial_state(
            user_query=user_query,
            source_text=source_text,
        )

    if args.task == "github":
        user_query = args.query or "请帮我分析这个仓库的定位、技术栈、是否包含 agent 能力，以及它是否适合拿来学习和写进简历。"
        repo_url = args.repo_url or "https://github.com/shareAI-lab/learn-claude-code"

        return build_initial_state(
            user_query=user_query,
            repo_url=repo_url,
        )

    raise ValueError(f"不支持的任务类型：{args.task}")


def save_report(final_state: ResearchFlowState) -> Path:
    output_dir = Path("outputs")
    output_dir.mkdir(parents=True, exist_ok=True)

    report_path = output_dir / f"{final_state['task_type']}_report.md"
    report_path.write_text(final_state["final_report"], encoding="utf-8")
    return report_path


def main() -> None:
    ensure_directories()
    args = parse_args()
    config = get_config()

    state = build_state_from_args(args)

    print("=== 当前配置 ===")
    print(config)

    print("\n=== 初始状态 ===")
    print(state)

    app = build_graph()
    final_state = app.invoke(state)

    print(app.get_graph().draw_mermaid())
    
    report_path = save_report(final_state)

    print("\n=== 最终 task_type ===")
    print(final_state["task_type"])

    print("\n=== final_report ===")
    print(final_state["final_report"])

    print(f"\n=== 报告已保存到 ===\n{report_path}")

    print("\n=== messages ===")
    for msg in final_state["messages"]:
        print(msg)


if __name__ == "__main__":
    main()