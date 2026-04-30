"""
OpenClaw 股票/量化知识库（openclaw-stock-kb）的轻量关键词检索。

物理目录位于 ReportEngine/openclaw-stock-kb；逻辑上供多引擎复用：
- Insight：分析/总结阶段注入（优先）
- Report：章节成稿时注入（补充）
"""
import re
from pathlib import Path
from typing import List, Dict

from loguru import logger

from .stock_kb_vectorstore import vector_retrieve_context

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
KB_DIR = _PROJECT_ROOT / "ReportEngine" / "openclaw-stock-kb"


def load_kb_documents() -> List[Dict]:
    docs = []
    if not KB_DIR.exists():
        return docs

    for md_file in KB_DIR.rglob("*.md"):
        if md_file.name.lower() in ("readme.md", "contributing.md"):
            continue
        try:
            content = md_file.read_text(encoding="utf-8")
            title = md_file.stem
            match = re.search(r"^#\s+(.*)", content, re.MULTILINE)
            if match:
                title = match.group(1).strip()

            text_for_kw = title + " " + md_file.stem
            keywords = set(re.findall(r"[a-zA-Z0-9\u4e00-\u9fa5]+", text_for_kw.lower()))

            docs.append({
                "title": title,
                "content": content,
                "keywords": keywords,
                "text": content.lower(),
            })
        except Exception:
            pass
    return docs


_KB_DOCS = load_kb_documents()


def retrieve_kb_context(query: str, top_k: int = 2) -> str:
    """
    Retrieve KB context for prompt injection.

    Priority:
    1) Vector RAG (FAISS) if index exists
    2) Fallback keyword retrieval
    """
    if not query:
        return ""

    # 1) Vector RAG (safe fallback)
    try:
        vec_ctx = vector_retrieve_context(query=query, top_k=top_k, max_chars=2000)
        if vec_ctx:
            logger.info("KB检索命中向量后端。backend=vector top_k={}", top_k)
            return vec_ctx
        logger.warning("KB向量检索未命中，回退关键词检索。backend=keyword_fallback")
    except Exception:
        logger.exception("KB向量检索异常，回退关键词检索。backend=keyword_fallback")

    query_words = set(re.findall(r"[a-zA-Z0-9\u4e00-\u9fa5]+", query.lower()))
    if not query_words:
        return ""

    scored_docs = []
    for doc in _KB_DOCS:
        score = 0
        for qw in query_words:
            if len(qw) > 1 and any(qw in k for k in doc["keywords"]):
                score += 5
            elif len(qw) > 1 and qw in doc["text"]:
                score += 1

        if score > 0:
            scored_docs.append((score, doc))

    scored_docs.sort(key=lambda x: x[0], reverse=True)
    best_docs = [doc for score, doc in scored_docs[:top_k]]

    if not best_docs:
        logger.info("KB关键词检索无匹配结果。backend=keyword_fallback")
        return ""

    context_lines = ["\n[OpenClaw 专业投资与风控知识库参考]:"]
    for doc in best_docs:
        text = doc["content"]
        snippet = text[:1000] + "\n...(内容已截断)" if len(text) > 1000 else text
        context_lines.append(f"--- 知识条目: {doc['title']} ---")
        context_lines.append(snippet)

    logger.info("KB关键词检索命中 {} 条文档。backend=keyword_fallback", len(best_docs))
    return "\n".join(context_lines)
