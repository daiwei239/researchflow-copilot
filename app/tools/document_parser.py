import re
from pathlib import Path

import fitz  # PyMuPDF
from pypdf import PdfReader


def clean_extracted_text(text: str) -> str:
    lines = text.splitlines()
    cleaned_lines = []
    seen = set()

    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line in seen:
            continue

        seen.add(line)
        cleaned_lines.append(line)

    return "\n".join(cleaned_lines)


def analyze_text_quality(text: str) -> dict:
    """
    对提取出来的文本做一个轻量质量判断。
    目标不是绝对准确，而是尽早发现明显乱码/编码异常。
    """
    stripped = text.strip()
    if not stripped:
        return {
            "is_suspicious": True,
            "reason": "提取结果为空",
            "score": 0.0,
            "stats": {
                "length": 0,
                "token_count": 0,
                "suspicious_token_ratio": 0.0,
                "uppercase_ratio": 0.0,
                "chinese_ratio": 0.0,
            },
        }

    tokens = re.findall(r"\S+", stripped)
    token_count = len(tokens)

    suspicious_pattern = re.compile(r"^[A-Z0-9\\/\-_]{4,}$")
    suspicious_tokens = [tok for tok in tokens if suspicious_pattern.fullmatch(tok)]
    suspicious_token_ratio = len(suspicious_tokens) / token_count if token_count else 0.0

    letters = re.findall(r"[A-Za-z]", stripped)
    uppercase_letters = re.findall(r"[A-Z]", stripped)
    uppercase_ratio = len(uppercase_letters) / len(letters) if letters else 0.0

    chinese_chars = re.findall(r"[\u4e00-\u9fff]", stripped)
    chinese_ratio = len(chinese_chars) / len(stripped) if stripped else 0.0

    is_suspicious = (
        suspicious_token_ratio > 0.20
        or (uppercase_ratio > 0.60 and chinese_ratio < 0.05)
    )

    reasons = []
    if suspicious_token_ratio > 0.20:
        reasons.append(f"可疑大写/符号 token 占比过高 ({suspicious_token_ratio:.2f})")
    if uppercase_ratio > 0.60 and chinese_ratio < 0.05:
        reasons.append(
            f"大写字母占比异常 ({uppercase_ratio:.2f}) 且中文占比很低 ({chinese_ratio:.2f})"
        )

    # 改动：给一个简单质量分，分数越高越好
    score = 1.0
    score -= suspicious_token_ratio * 0.7
    score -= min(uppercase_ratio, 1.0) * 0.2
    score += min(chinese_ratio, 0.2) * 0.1
    score = max(0.0, min(1.0, score))

    reason = "；".join(reasons) if reasons else "文本质量看起来基本正常"

    return {
        "is_suspicious": is_suspicious,
        "reason": reason,
        "score": round(score, 4),
        "stats": {
            "length": len(stripped),
            "token_count": token_count,
            "suspicious_token_ratio": round(suspicious_token_ratio, 4),
            "uppercase_ratio": round(uppercase_ratio, 4),
            "chinese_ratio": round(chinese_ratio, 4),
        },
    }


def _parse_pdf_text_with_pypdf(file_path: str) -> str:
    reader = PdfReader(file_path)
    page_texts = []

    for page in reader.pages:
        text = page.extract_text() or ""
        text = text.strip()
        if text:
            page_texts.append(text)

    return "\n\n".join(page_texts)


def _parse_pdf_text_with_pymupdf(file_path: str) -> str:
    page_texts = []

    with fitz.open(file_path) as doc:
        for page in doc:
            # 改动：sort=True 尽量按自然阅读顺序提取
            text = page.get_text("text", sort=True) or ""
            text = text.strip()
            if text:
                page_texts.append(text)

    return "\n\n".join(page_texts)


def parse_pdf_text(file_path: str) -> str:
    """
    读取 PDF 文件中的文本内容。
    策略：
    1. 先用 pypdf 提取
    2. 做质量检测
    3. 如果质量可疑，再用 PyMuPDF 提取
    4. 选质量更好的结果返回
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")

    if path.suffix.lower() != ".pdf":
        raise ValueError(f"当前只支持 PDF 文件，收到的是: {path.suffix}")

    # 先走 pypdf
    text_pypdf = clean_extracted_text(_parse_pdf_text_with_pypdf(file_path))
    quality_pypdf = analyze_text_quality(text_pypdf)

    # 如果 pypdf 看起来正常，直接返回
    if not quality_pypdf["is_suspicious"]:
        return text_pypdf

    # 改动：pypdf 可疑时，尝试 PyMuPDF
    text_pymupdf = clean_extracted_text(_parse_pdf_text_with_pymupdf(file_path))
    quality_pymupdf = analyze_text_quality(text_pymupdf)

    # 选质量分更高的结果
    if quality_pymupdf["score"] >= quality_pypdf["score"]:
        return text_pymupdf

    return text_pypdf