#!/usr/bin/env python3
"""
Engine API sidecar server for Streamlit apps.

This process exposes callable HTTP endpoints for each engine so the main Flask
app can trigger analysis without relying on Streamlit internal endpoints.
"""

from __future__ import annotations

import argparse
import os
import sys
import threading
import traceback
from datetime import datetime
from typing import Any, Dict

from flask import Flask, jsonify, request
from loguru import logger

# Keep import behavior consistent with Streamlit scripts.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config import settings  # noqa: E402
from InsightEngine import DeepSearchAgent as InsightAgent  # noqa: E402
from InsightEngine import Settings as InsightSettings  # noqa: E402
from MediaEngine import AnspireSearchAgent as MediaAnspireAgent  # noqa: E402
from MediaEngine import DeepSearchAgent as MediaBochaAgent  # noqa: E402
from MediaEngine import Settings as MediaSettings  # noqa: E402
from QueryEngine import DeepSearchAgent as QueryAgent  # noqa: E402
from QueryEngine import Settings as QuerySettings  # noqa: E402
from utils.db_healthcheck import run_startup_db_healthcheck  # noqa: E402


def _run_query_engine(query: str) -> Dict[str, Any]:
    if not settings.QUERY_ENGINE_API_KEY:
        raise RuntimeError("缺少 QUERY_ENGINE_API_KEY")
    if not settings.TAVILY_API_KEY:
        raise RuntimeError("缺少 TAVILY_API_KEY")

    config = QuerySettings(
        QUERY_ENGINE_API_KEY=settings.QUERY_ENGINE_API_KEY,
        QUERY_ENGINE_BASE_URL=settings.QUERY_ENGINE_BASE_URL,
        QUERY_ENGINE_MODEL_NAME=settings.QUERY_ENGINE_MODEL_NAME or "deepseek-chat",
        TAVILY_API_KEY=settings.TAVILY_API_KEY,
        MAX_REFLECTIONS=2,
        SEARCH_CONTENT_MAX_LENGTH=20000,
        OUTPUT_DIR="query_engine_streamlit_reports",
    )
    agent = QueryAgent(config)
    agent._generate_report_structure(query)
    total_paragraphs = len(agent.state.paragraphs)
    for i in range(total_paragraphs):
        agent._initial_search_and_summary(i)
        agent._reflection_loop(i)
        agent.state.paragraphs[i].research.mark_completed()
    final_report = agent._generate_final_report()
    agent._save_report(final_report)
    return {"engine": "query", "paragraphs": total_paragraphs}


def _run_media_engine(query: str) -> Dict[str, Any]:
    if not settings.MEDIA_ENGINE_API_KEY:
        raise RuntimeError("缺少 MEDIA_ENGINE_API_KEY")

    search_tool_type = settings.SEARCH_TOOL_TYPE
    model_name = settings.MEDIA_ENGINE_MODEL_NAME or "gemini-2.5-pro"
    common_kwargs = {
        "MEDIA_ENGINE_API_KEY": settings.MEDIA_ENGINE_API_KEY,
        "MEDIA_ENGINE_BASE_URL": settings.MEDIA_ENGINE_BASE_URL,
        "MEDIA_ENGINE_MODEL_NAME": model_name,
        "MAX_REFLECTIONS": 2,
        "SEARCH_CONTENT_MAX_LENGTH": 20000,
        "OUTPUT_DIR": "media_engine_streamlit_reports",
    }

    if search_tool_type == "BochaAPI":
        if not settings.BOCHA_WEB_SEARCH_API_KEY:
            raise RuntimeError("缺少 BOCHA_WEB_SEARCH_API_KEY")
        config = MediaSettings(
            SEARCH_TOOL_TYPE="BochaAPI",
            BOCHA_WEB_SEARCH_API_KEY=settings.BOCHA_WEB_SEARCH_API_KEY,
            **common_kwargs,
        )
        agent = MediaBochaAgent(config)
    elif search_tool_type == "AnspireAPI":
        if not settings.ANSPIRE_API_KEY:
            raise RuntimeError("缺少 ANSPIRE_API_KEY")
        config = MediaSettings(
            SEARCH_TOOL_TYPE="AnspireAPI",
            ANSPIRE_API_KEY=settings.ANSPIRE_API_KEY,
            **common_kwargs,
        )
        agent = MediaAnspireAgent(config)
    else:
        raise RuntimeError(f"未知 SEARCH_TOOL_TYPE: {search_tool_type}")

    agent._generate_report_structure(query)
    total_paragraphs = len(agent.state.paragraphs)
    for i in range(total_paragraphs):
        agent._initial_search_and_summary(i)
        agent._reflection_loop(i)
        agent.state.paragraphs[i].research.mark_completed()
    final_report = agent._generate_final_report()
    agent._save_report(final_report)
    return {"engine": "media", "paragraphs": total_paragraphs, "search_tool_type": search_tool_type}


def _run_insight_engine(query: str) -> Dict[str, Any]:
    if not settings.INSIGHT_ENGINE_API_KEY:
        raise RuntimeError("缺少 INSIGHT_ENGINE_API_KEY")

    config = InsightSettings(
        INSIGHT_ENGINE_API_KEY=settings.INSIGHT_ENGINE_API_KEY,
        INSIGHT_ENGINE_BASE_URL=settings.INSIGHT_ENGINE_BASE_URL,
        INSIGHT_ENGINE_MODEL_NAME=settings.INSIGHT_ENGINE_MODEL_NAME or "kimi-k2-0711-preview",
        DB_HOST=settings.DB_HOST,
        DB_USER=settings.DB_USER,
        DB_PASSWORD=settings.DB_PASSWORD,
        DB_NAME=settings.DB_NAME,
        DB_PORT=settings.DB_PORT,
        DB_CHARSET=settings.DB_CHARSET,
        DB_DIALECT=settings.DB_DIALECT,
        MAX_REFLECTIONS=2,
        MAX_CONTENT_LENGTH=500000,
        OUTPUT_DIR="insight_engine_streamlit_reports",
    )
    agent = InsightAgent(config)
    agent._generate_report_structure(query)
    total_paragraphs = len(agent.state.paragraphs)
    for i in range(total_paragraphs):
        agent._initial_search_and_summary(i)
        agent._reflection_loop(i)
        agent.state.paragraphs[i].research.mark_completed()
    final_report = agent._generate_final_report()
    agent._save_report(final_report)
    return {"engine": "insight", "paragraphs": total_paragraphs}


def _build_app(engine: str) -> Flask:
    app = Flask(f"engine_api_{engine}")
    state: Dict[str, Any] = {
        "running": False,
        "query": "",
        "started_at": "",
        "finished_at": "",
        "last_result": None,
        "last_error": "",
    }
    state_lock = threading.Lock()

    engine_runner = {
        "query": _run_query_engine,
        "media": _run_media_engine,
        "insight": _run_insight_engine,
    }[engine]

    def _job(query: str) -> None:
        with state_lock:
            state["running"] = True
            state["query"] = query
            state["started_at"] = datetime.now().isoformat()
            state["finished_at"] = ""
            state["last_error"] = ""
            state["last_result"] = None
        try:
            logger.info(f"[{engine}] analysis started: {query}")
            result = engine_runner(query)
            with state_lock:
                state["last_result"] = result
                state["finished_at"] = datetime.now().isoformat()
            logger.info(f"[{engine}] analysis finished")
        except Exception as exc:
            with state_lock:
                state["last_error"] = f"{exc}\n{traceback.format_exc()}"
                state["finished_at"] = datetime.now().isoformat()
            logger.exception(f"[{engine}] analysis failed: {exc}")
        finally:
            with state_lock:
                state["running"] = False

    @app.route("/api/health", methods=["GET"])
    def health() -> Any:
        return jsonify({"success": True, "engine": engine})

    @app.route("/api/search/status", methods=["GET"])
    def search_status() -> Any:
        with state_lock:
            snapshot = dict(state)
        return jsonify({"success": True, "engine": engine, **snapshot})

    @app.route("/api/search", methods=["POST"])
    def search() -> Any:
        data = request.get_json(silent=True) or {}
        query = str(data.get("query", "")).strip()
        if not query:
            return jsonify({"success": False, "message": "搜索查询不能为空"}), 400

        with state_lock:
            if state["running"]:
                return jsonify({
                    "success": False,
                    "message": "当前引擎正在执行上一任务，请稍后重试",
                    "engine": engine,
                }), 200

        threading.Thread(target=_job, args=(query,), daemon=True).start()
        return jsonify({"success": True, "message": "任务已接受", "engine": engine, "query": query})

    return app


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", required=True, choices=["query", "media", "insight"])
    parser.add_argument("--port", required=True, type=int)
    args = parser.parse_args()

    run_startup_db_healthcheck(source=f"engine_api_server:{args.engine}")
    app = _build_app(args.engine)
    logger.info(f"Starting engine API server: engine={args.engine} port={args.port}")
    app.run(host="127.0.0.1", port=args.port, debug=False, use_reloader=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

