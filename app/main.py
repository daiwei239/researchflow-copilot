from app.config import ensure_directories, get_config
from app.tools.document_parser import parse_pdf_text
from app.workflow.state import build_initial_state

def main()->None:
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

    # 改动：测试 document_parser 是否能正常读取 PDF
    if state["document_path"] is not None:
        print("\n=== 开始解析 PDF ===")
        full_text = parse_pdf_text(state["document_path"])

        print("\n=== PDF 前 1000 个字符预览 ===")
        print(full_text[:1000])

        print("\n=== PDF 总字符数 ===")
        print(len(full_text))


if __name__ == "__main__":
    main()