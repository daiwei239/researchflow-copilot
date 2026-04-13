from pathlib import Path
from pypdf import PdfReader

def parse_pdf_text(file_path:str)->str:
    """
    读取 PDF 文件中的文本内容，并返回一个字符串。
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")

    if path.suffix.lower()!= ".pdf":
        raise ValueError(f"当前只支持 PDF 文件，收到的是: {path.suffix}")

    reader = PdfReader(file_path)
    page_texts = []

    for page in reader.pages:
        # 改动：有些 PDF 页面 extract_text() 可能返回 None，所以用 or ""
        text = page.extract_text() or ""
        text = text.strip()
        # 改动：跳过空白页，避免结果里全是空行
        if text:
            page_texts.append(text)
    full_text = "\n\n".join(page_texts)
    return full_text
