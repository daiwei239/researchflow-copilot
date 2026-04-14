import os
from hashlib import md5
from typing import Any

import chromadb
from openai import OpenAI
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import get_config


def _get_splitter() -> RecursiveCharacterTextSplitter:
    config = get_config()
    return RecursiveCharacterTextSplitter(
        chunk_size=config.rag_chunk_size,
        chunk_overlap=config.rag_chunk_overlap,
        length_function=len,
        is_separator_regex=False,
        separators=[
            "\n\n",
            "\n",
            "。", "！", "？", "；",
            ".", "!", "?", ";",
            "，", ",",
            " ",
            "",
        ],
    )


def split_text_into_chunks(text: str) -> list[str]:
    text = text.strip()
    if not text:
        return []

    splitter = _get_splitter()
    chunks = splitter.split_text(text)
    return [chunk.strip() for chunk in chunks if chunk.strip()]


def _get_embedding_client() -> OpenAI:
    config = get_config()
    return OpenAI(
        api_key=config.api_key,
        base_url=config.base_url,
    )


def _embed_texts(texts: list[str], batch_size: int = 64) -> list[list[float]]:
    if not texts:
        return []

    config = get_config()
    client = _get_embedding_client()

    all_embeddings: list[list[float]] = []

    for i in range(0, len(texts), batch_size):
        batch = texts[i:i + batch_size]

        response = client.embeddings.create(
            model=config.embedding_model,
            input=batch,
        )

        batch_embeddings = [item.embedding for item in response.data]
        all_embeddings.extend(batch_embeddings)

    return all_embeddings

def _embed_query(query: str) -> list[float]:
    return _embed_texts([query])[0]


def _build_collection_name(document_path: str) -> str:
    abs_path = os.path.abspath(document_path)
    stat = os.stat(document_path)
    raw = f"{abs_path}::{stat.st_mtime_ns}::{stat.st_size}"
    return "doc_" + md5(raw.encode("utf-8")).hexdigest()[:24]


def _get_collection(document_path: str):
    config = get_config()
    client = chromadb.PersistentClient(path=config.vector_store_dir)
    collection_name = _build_collection_name(document_path)

    collection = client.get_or_create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )
    return collection


def _index_document_if_needed(document_path: str, text: str) -> dict[str, Any]:
    collection = _get_collection(document_path)

    current_count = collection.count()
    if current_count > 0:
        return {
            "collection": collection,
            "collection_name": collection.name,
            "total_chunks": current_count,
        }

    chunks = split_text_into_chunks(text)
    if not chunks:
        return {
            "collection": collection,
            "collection_name": collection.name,
            "total_chunks": 0,
        }

    embeddings = _embed_texts(chunks)
    ids = [f"{collection.name}_{i}" for i in range(len(chunks))]
    metadatas = [
        {"source": document_path, "chunk_index": i}
        for i in range(len(chunks))
    ]

    # 一个collection的格式是
    #     {
    #     "id": "doc_abcd1234_0",
    #     "document": "你好吗",
    #     "embedding": [0.12, -0.33, 0.91, 0.07, ...],
    #     "metadata": {
    #         "source": "data/uploads/demo.txt",
    #         "chunk_index": 0
    #     }
    # }

    collection.add(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadatas,
    )

    return {
        "collection": collection,
        "collection_name": collection.name,
        "total_chunks": len(chunks),
    }


def retrieve_relevant_chunks(
    query: str,
    text: str,
    document_path: str,
    top_k: int | None = None,
) -> tuple[list[str], dict[str, Any]]:
    config = get_config()
    k = top_k or config.rag_top_k

    index_info = _index_document_if_needed(document_path, text)
    collection = index_info["collection"]
    total_chunks = index_info["total_chunks"]

    if total_chunks == 0:
        return [], {
            "collection_name": index_info["collection_name"],
            "total_chunks": 0,
            "distances": [],
        }

    query_embedding = _embed_query(query)
    result = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(k, total_chunks),
    )

    documents = result.get("documents", [[]])[0]
    distances = result.get("distances", [[]])[0]

    return documents, {
        "collection_name": index_info["collection_name"],
        "total_chunks": total_chunks,
        "distances": distances,
    }


def build_retrieved_context(
    query: str,
    text: str,
    document_path: str,
    top_k: int | None = None,
) -> tuple[str, dict[str, Any]]:
    chunks, meta = retrieve_relevant_chunks(
        query=query,
        text=text,
        document_path=document_path,
        top_k=top_k,
    )
    return "\n\n".join(chunks), meta