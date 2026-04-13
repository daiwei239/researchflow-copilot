import re
from typing import List,Tuple

def normalize_text(text:str)->str:
    """
    统一文本格式，便于后面做简单检索匹配。
    """
    return re.sub(r"\s+", " ", text).strip().lower()

def split_text_into_chunks(
    text: str,
    chunk_size: int = 300,
    overlap: int = 60,
) -> List[str]:
    """
    按字符长度把长文本切成多个块。
    overlap 用来保留相邻块之间的重叠区域，避免一句话被硬切断后丢信息。
    """
    text = text.strip()
    if not text:
        return []

    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = min(start + chunk_size, text_length)
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == text_length:
            break

        # 改动：下一块从“上一块末尾往前 overlap 个字符”开始
        start = max(0, end - overlap)

    return chunks


def build_query_ngrams(
    query: str,
    min_n: int = 2,
    max_n: int = 4,
) -> set[str]:
    """
    把 query 转成 2~4 字符的 n-gram。
    这是一个很简化的中文检索办法，先不用分词库，适合当前阶段快速验证流程。
    """
    query = normalize_text(query)

    # 改动：去掉大部分标点，只保留中英文、数字、下划线
    query = re.sub(r"[^\w\u4e00-\u9fff]", "", query)

    ngrams = set()

    for n in range(min_n, max_n + 1):
        if len(query) < n:
            continue

        for i in range(len(query) - n + 1):
            gram = query[i:i + n]
            if gram.strip():
                ngrams.add(gram)

    return ngrams


# 这是一个最简单的字符匹配方式，用来计算重复度
def score_chunk(query: str, chunk: str) -> int:
    """
    用 query 的 n-gram 和 chunk 做一个最简单的相关性打分。
    命中的 n-gram 越多、越长，分数越高。
    """
    query_ngrams = build_query_ngrams(query)
    chunk_norm = normalize_text(chunk)

    score = 0
    for gram in query_ngrams:
        if gram in chunk_norm:
            score += len(gram)

    return score

def retrieve_relevant_chunks(
    query: str,
    text: str,
    top_k: int = 3,
    chunk_size: int = 300,
    overlap: int = 60,
) -> Tuple[List[str], List[Tuple[int, str]]]:
    """
    从全文里检索最相关的 top_k 个 chunk。
    返回：
    1. 选中的 chunk 列表
    2. 所有 chunk 的打分结果（方便调试）
    """
    chunks = split_text_into_chunks(
        text,
        chunk_size=chunk_size,
        overlap=overlap,
    )

    if not chunks:
        return [], []

    scored_chunks = [(score_chunk(query, chunk), chunk) for chunk in chunks]

    # 改动：按分数从高到低排序
    scored_chunks.sort(key=lambda x: x[0], reverse=True)

    selected_chunks = [chunk for score, chunk in scored_chunks[:top_k] if chunk]

    # 改动：如果所有分数都很低（甚至全是 0），那就退回取前 top_k 块
    if not any(score > 0 for score, _ in scored_chunks[:top_k]):
        selected_chunks = chunks[:top_k]

    return selected_chunks, scored_chunks

def build_retrieved_context(
    query: str,
    text: str,
    top_k: int = 3,
    chunk_size: int = 300,
    overlap: int = 60,
) -> str:
    """
    给 AnalysisAgent 用的最终检索上下文。
    """
    selected_chunks, _ = retrieve_relevant_chunks(
        query=query,
        text=text,
        top_k=top_k,
        chunk_size=chunk_size,
        overlap=overlap,
    )

    return "\n\n".join(selected_chunks)