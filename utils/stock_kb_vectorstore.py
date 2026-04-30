"""
RAG vector store for `openclaw-stock-kb`.

Supports two backends:
- **st_faiss**: sentence-transformers embeddings + FAISS (semantic, best quality)
- **tfidf**: offline TF-IDF vector space (no model download required, robust fallback)

Design goals:
- Lazy-load on query.
- Persist index to disk so agents don't rebuild every run.
- Safe fallback behavior (return empty string if vector store missing).
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from loguru import logger


@dataclass
class VectorStoreConfig:
    persist_dir: Path
    model_name: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    chunk_max_chars: int = 1200
    chunk_overlap_chars: int = 120
    top_k: int = 3
    normalize_embeddings: bool = True
    # TF-IDF offline mode (no model download needed)
    tfidf_ngram_range: Tuple[int, int] = (2, 5)
    tfidf_max_features: int = 50000
    # Backend: "st_faiss" or "tfidf"
    backend: str = "tfidf"


def _project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def kb_dir() -> Path:
    return _project_root() / "ReportEngine" / "openclaw-stock-kb"


def default_vector_persist_dir() -> Path:
    return kb_dir() / ".vector_store"


def _iter_local_st_snapshot_dirs(model_name: str) -> List[Path]:
    """
    Enumerate local sentence-transformers snapshot dirs for a model id.
    """
    # model_name like: sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
    model_cache_key = "models--" + model_name.replace("/", "--")

    roots: List[Path] = []
    cache_folder = os.environ.get("BETTAFISH_SENTENCE_TRANSFORMERS_CACHE")
    if cache_folder:
        cf = Path(cache_folder).expanduser()
        roots.extend([cf, cf / "hub"])

    hf_home = os.environ.get("HF_HOME")
    if hf_home:
        roots.append(Path(hf_home).expanduser() / "hub")

    roots.append(Path.home() / ".cache" / "huggingface" / "hub")

    snapshots: List[Path] = []
    for root in roots:
        snapshot_root = root / model_cache_key / "snapshots"
        if not snapshot_root.exists():
            continue
        for d in sorted(snapshot_root.iterdir(), key=lambda p: p.name, reverse=True):
            if not d.is_dir():
                continue
            # Minimal files for sentence-transformers snapshot integrity.
            has_config = (d / "config.json").exists()
            has_modules = (d / "modules.json").exists()
            if has_config and has_modules:
                snapshots.append(d)
    return snapshots


def _load_sentence_transformer_local_only(model_name: str):
    """
    Load SentenceTransformer without contacting HuggingFace Hub.
    Tries BETTAFISH_SENTENCE_TRANSFORMERS_CACHE first, then default HF hub cache.
    Returns None if no complete local snapshot (callers fall back to keyword RAG).
    """
    # Force offline behavior in case lower-level libs still attempt network probing.
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
    os.environ.setdefault("HF_DATASETS_OFFLINE", "1")

    from sentence_transformers import SentenceTransformer

    cache_folder = os.environ.get("BETTAFISH_SENTENCE_TRANSFORMERS_CACHE")
    if cache_folder:
        Path(cache_folder).mkdir(parents=True, exist_ok=True)

    # 1) Prefer explicit local snapshot paths to avoid any hub resolution.
    for local_snapshot_dir in _iter_local_st_snapshot_dirs(model_name):
        try:
            return SentenceTransformer(str(local_snapshot_dir), local_files_only=True)
        except Exception:
            continue

    # 2) Fall back to standard local-files-only loading by model id.
    attempts: List[Dict[str, Any]] = []
    if cache_folder:
        attempts.append({"cache_folder": cache_folder, "local_files_only": True})
    attempts.append({"local_files_only": True})

    last_err: Optional[Exception] = None
    for kwargs in attempts:
        try:
            return SentenceTransformer(model_name, **kwargs)
        except TypeError:
            logger.warning(
                "sentence-transformers 版本过旧，不支持 local_files_only；"
                "为避免无网环境长时间重试 HuggingFace，已跳过 st_faiss 向量检索。"
            )
            return None
        except Exception as e:
            last_err = e
    logger.warning(
        "句向量模型无法从本地缓存加载（缺少完整 snapshot）。已跳过 st_faiss，改用关键词检索。"
        f" model={model_name!r} last_error={last_err!r}"
    )
    return None


def _md_title_from_content(content: str, fallback_stem: str) -> str:
    m = re.search(r"^#\s+(.*)\s*$", content, flags=re.MULTILINE)
    return (m.group(1).strip() if m else fallback_stem).strip()


def load_kb_documents() -> List[Dict[str, Any]]:
    """
    Load markdown docs (excluding readme/contributing) with a "title" and "content".
    """
    base = kb_dir()
    if not base.exists():
        return []

    docs: List[Dict[str, Any]] = []
    for md_file in base.rglob("*.md"):
        if md_file.name.lower() in ("readme.md", "contributing.md"):
            continue
        try:
            content = md_file.read_text(encoding="utf-8")
            title = _md_title_from_content(content, fallback_stem=md_file.stem)
            docs.append(
                {
                    "title": title,
                    "path": str(md_file),
                    "content": content,
                }
            )
        except Exception:
            continue
    return docs


def _split_markdown_by_headings(md: str) -> List[Tuple[str, str]]:
    """
    Return list of (heading, section_text).
    Heading includes the leading '#... ' line content (without trailing newline).
    """
    lines = md.splitlines()
    heading_idx = []
    heading_re = re.compile(r"^#{1,6}\s+.*\S.*$")
    for i, line in enumerate(lines):
        if heading_re.match(line.strip()):
            heading_idx.append(i)

    if not heading_idx:
        return [("",
                 md)]

    sections: List[Tuple[str, str]] = []
    for idx, start in enumerate(heading_idx):
        end = heading_idx[idx + 1] if idx + 1 < len(heading_idx) else len(lines)
        heading_line = lines[start].strip()
        section_text = "\n".join(lines[start:end]).strip()
        sections.append((heading_line, section_text))
    return sections


def _char_chunker(text: str, max_chars: int, overlap_chars: int) -> List[str]:
    """
    Overlap char-based splitter (simple + robust).
    """
    text = (text or "").strip()
    if not text:
        return []
    if len(text) <= max_chars:
        return [text]

    chunks: List[str] = []
    step = max_chars - overlap_chars
    if step <= 0:
        step = max_chars

    start = 0
    while start < len(text):
        end = min(len(text), start + max_chars)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = end - overlap_chars
    return chunks


def chunk_kb_docs(docs: List[Dict[str, Any]], cfg: VectorStoreConfig) -> List[Dict[str, Any]]:
    """
    Convert docs into chunk records.
    chunk_record: {id, title, path, text}
    """
    chunks: List[Dict[str, Any]] = []
    for doc in docs:
        title = doc["title"]
        path = doc["path"]
        content = doc["content"]

        sections = _split_markdown_by_headings(content)
        for _, section_text in sections:
            for piece in _char_chunker(
                section_text, max_chars=cfg.chunk_max_chars, overlap_chars=cfg.chunk_overlap_chars
            ):
                chunks.append(
                    {
                        "title": title,
                        "path": path,
                        "text": piece,
                    }
                )

    # Assign stable ids
    for i, c in enumerate(chunks):
        c["id"] = i
    return chunks


def _ensure_parent_dir(p: Path) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)


def build_vector_index(
    cfg: Optional[VectorStoreConfig] = None,
) -> Dict[str, Any]:
    """
    Build vector index and persist to cfg.persist_dir.
    Returns build stats.
    """
    if cfg is None:
        cfg = VectorStoreConfig(persist_dir=default_vector_persist_dir())
    backend = (cfg.backend or "tfidf").strip().lower()

    docs = load_kb_documents()
    if not docs:
        raise RuntimeError("KB docs not found.")

    chunks = chunk_kb_docs(docs, cfg)
    if not chunks:
        raise RuntimeError("KB chunks empty.")

    persist_dir = cfg.persist_dir
    persist_dir.mkdir(parents=True, exist_ok=True)

    if backend == "st_faiss":
        # Force offline mode: do not attempt any network call.
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
        os.environ.setdefault("HF_DATASETS_OFFLINE", "1")

        from sentence_transformers import SentenceTransformer
        import faiss

        texts = [c["text"] for c in chunks]
        model = SentenceTransformer(cfg.model_name)
        embs = model.encode(
            texts,
            batch_size=32,
            show_progress_bar=True,
            normalize_embeddings=cfg.normalize_embeddings,
        )
        embs = np.asarray(embs).astype("float32")

        dim = embs.shape[1]
        index = faiss.IndexFlatIP(dim)  # cosine if normalized
        index.add(embs)

        index_path = persist_dir / "index.faiss"
        meta_path = persist_dir / "meta.json"
        faiss.write_index(index, str(index_path))

        meta = {
            "backend": "st_faiss",
            "model_name": cfg.model_name,
            "dim": dim,
            "normalize_embeddings": cfg.normalize_embeddings,
            "chunks": [
                {"id": c["id"], "title": c["title"], "path": c["path"], "text": c["text"]}
                for c in chunks
            ],
        }
        meta_path.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")

        return {
            "backend": "st_faiss",
            "n_docs": len(docs),
            "n_chunks": len(chunks),
            "index_dim": dim,
            "index_path": str(index_path),
            "meta_path": str(meta_path),
        }

    # Default: TF-IDF backend
    from joblib import dump
    from sklearn.feature_extraction.text import TfidfVectorizer
    from scipy.sparse import save_npz

    texts = [c["text"] for c in chunks]
    vectorizer = TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=cfg.tfidf_ngram_range,
        max_features=cfg.tfidf_max_features,
        lowercase=True,
    )
    matrix = vectorizer.fit_transform(texts)  # (n_chunks, n_features)

    vectorizer_path = persist_dir / "vectorizer.joblib"
    matrix_path = persist_dir / "matrix.npz"
    meta_path = persist_dir / "meta.json"

    dump(vectorizer, vectorizer_path)
    save_npz(str(matrix_path), matrix)

    meta = {
        "backend": "tfidf",
        "tfidf_ngram_range": list(cfg.tfidf_ngram_range),
        "tfidf_max_features": cfg.tfidf_max_features,
        "chunks": [
            {"id": c["id"], "title": c["title"], "path": c["path"], "text": c["text"]}
            for c in chunks
        ],
    }
    meta_path.write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")

    return {
        "backend": "tfidf",
        "n_docs": len(docs),
        "n_chunks": len(chunks),
        "n_features": matrix.shape[1],
        "vectorizer_path": str(vectorizer_path),
        "matrix_path": str(matrix_path),
        "meta_path": str(meta_path),
    }


_CACHED_STORE: Optional[Dict[str, Any]] = None
_VECTOR_STORE_PROBE_DONE: bool = False
_LAST_PROBE_AT: Optional[float] = None
_LAST_PROBE_REASON: str = "not_started"


def _load_vector_store(cfg: VectorStoreConfig) -> Optional[Dict[str, Any]]:
    """
    Load persisted TF-IDF index + metadata into memory.
    """
    persist_dir = cfg.persist_dir
    meta_path = persist_dir / "meta.json"
    if not meta_path.exists():
        logger.warning("向量检索不可用：缺少向量索引元数据文件 meta.json。persist_dir={}", str(persist_dir))
        return None

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    backend = (meta.get("backend") or "tfidf").strip().lower()
    chunks = meta.get("chunks", [])
    if not chunks:
        logger.warning("向量检索不可用：meta.json 中不存在可用 chunks。persist_dir={}", str(persist_dir))
        return None

    if backend == "st_faiss":
        # 推理阶段禁止联网拉模型；无本地缓存时直接放弃向量检索（关键词回退）
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
        os.environ.setdefault("HF_DATASETS_OFFLINE", "1")

        index_path = persist_dir / "index.faiss"
        if not index_path.exists():
            logger.warning("向量检索不可用：backend=st_faiss 但 index.faiss 缺失。path={}", str(index_path))
            return None
        import faiss

        index = faiss.read_index(str(index_path))
        model_name = meta.get("model_name", cfg.model_name)
        model = _load_sentence_transformer_local_only(model_name)
        if model is None:
            logger.warning(
                "向量检索降级：backend=st_faiss 模型未加载成功，已回退关键词检索。model={} cache_root={}",
                model_name,
                os.environ.get("BETTAFISH_SENTENCE_TRANSFORMERS_CACHE") or "(unset)",
            )
            return None
        return {"cfg": cfg, "backend": "st_faiss", "index": index, "model": model, "chunks": chunks}

    # tfidf
    vectorizer_path = persist_dir / "vectorizer.joblib"
    matrix_path = persist_dir / "matrix.npz"
    if not vectorizer_path.exists() or not matrix_path.exists():
        logger.warning(
            "向量检索不可用：backend=tfidf 但索引文件不完整。vectorizer_exists={} matrix_exists={}",
            vectorizer_path.exists(),
            matrix_path.exists(),
        )
        return None
    from joblib import load
    from scipy.sparse import load_npz

    vectorizer = load(vectorizer_path)
    matrix = load_npz(str(matrix_path))
    return {"cfg": cfg, "backend": "tfidf", "vectorizer": vectorizer, "matrix": matrix, "chunks": chunks}


def _probe_interval_seconds() -> float:
    raw = os.environ.get("BETTAFISH_VECTORSTORE_REPROBE_SECONDS", "").strip()
    if not raw:
        return 0.0
    try:
        return max(float(raw), 0.0)
    except ValueError:
        return 0.0


def _should_probe_again() -> bool:
    global _LAST_PROBE_AT
    if not _VECTOR_STORE_PROBE_DONE:
        return True
    interval = _probe_interval_seconds()
    if interval <= 0:
        return False
    if _LAST_PROBE_AT is None:
        return True
    import time

    return (time.time() - _LAST_PROBE_AT) >= interval


def vector_retrieve_context(
    query: str,
    cfg: Optional[VectorStoreConfig] = None,
    top_k: Optional[int] = None,
    max_chars: int = 2000,
) -> str:
    """
    Retrieve topK chunks by vector similarity (TF-IDF) and return a context string.
    """
    if not query or not query.strip():
        return ""

    if cfg is None:
        cfg = VectorStoreConfig(persist_dir=default_vector_persist_dir())

    global _CACHED_STORE, _VECTOR_STORE_PROBE_DONE, _LAST_PROBE_AT, _LAST_PROBE_REASON
    if _should_probe_again():
        probe_reason = "initial_load" if not _VECTOR_STORE_PROBE_DONE else "scheduled_reprobe"
        logger.info("开始探测向量索引。reason={} persist_dir={}", probe_reason, str(cfg.persist_dir))
        _CACHED_STORE = _load_vector_store(cfg)
        _VECTOR_STORE_PROBE_DONE = True
        import time

        _LAST_PROBE_AT = time.time()
        _LAST_PROBE_REASON = probe_reason
        if _CACHED_STORE is None:
            logger.warning(
                "向量索引探测完成但未加载成功。reason={}（将使用关键词回退）",
                probe_reason,
            )
        else:
            logger.info(
                "向量索引加载成功。backend={} reason={}",
                _CACHED_STORE.get("backend", "unknown"),
                probe_reason,
            )

    if _CACHED_STORE is None:
        return ""

    store = _CACHED_STORE
    chunks = store["chunks"]
    backend = store.get("backend", "tfidf")

    k = int(top_k if top_k is not None else cfg.top_k)
    if backend == "st_faiss":
        index = store["index"]
        model = store["model"]
        q_emb = model.encode(
            [query],
            batch_size=1,
            show_progress_bar=False,
            normalize_embeddings=cfg.normalize_embeddings,
        )
        q_emb = np.asarray(q_emb).astype("float32")
        scores_arr, ids_arr = index.search(q_emb, k)
        ids = ids_arr[0].tolist()
        scores = scores_arr[0].tolist()
    else:
        vectorizer = store["vectorizer"]
        matrix = store["matrix"]
        q_vec = vectorizer.transform([query])  # (1, n_features)
        scores_all = matrix.dot(q_vec.T).toarray().ravel()
        ids = np.argsort(-scores_all)[:k].tolist()
        scores = [float(scores_all[i]) for i in ids]

    # Build context with truncation guard
    ctx_lines: List[str] = ["\n[OpenClaw 向量知识库(RAG)参考]:"]
    total = 0
    for score, cid in zip(scores, ids):
        if cid < 0 or cid >= len(chunks):
            continue
        ch = chunks[cid]
        title = ch.get("title", "")
        text = ch.get("text", "")
        # Truncate per chunk
        per = max(300, max_chars // max(1, k))
        snippet = text[:per] + ("...\n...(截断)" if len(text) > per else "")

        entry = f"\n--- 知识条目: {title} | score={score:.4f} ---\n{snippet}"
        if total + len(entry) > max_chars:
            # add partial and stop
            remaining = max(0, max_chars - total)
            ctx_lines.append(entry[:remaining])
            break
        ctx_lines.append(entry)
        total += len(entry)

    return "\n".join(ctx_lines).strip()

