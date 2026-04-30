#!/usr/bin/env python3
"""
OpenClaw runner for BettaFish end-to-end flow.

Goal: given a query, ensure BettaFish is running, start system components,
trigger /api/search, wait for engine markdown outputs, then generate a fresh
final report HTML via report_engine_only.py.

This script prints a single JSON object to stdout for machine consumption.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASE_URL = "http://127.0.0.1:5000"
A_SHARE_SECTOR_UNIVERSE: tuple[str, ...] = (
    "农林牧渔",
    "基础化工",
    "钢铁",
    "有色金属",
    "电子",
    "家用电器",
    "食品饮料",
    "纺织服饰",
    "轻工制造",
    "医药生物",
    "公用事业",
    "交通运输",
    "房地产",
    "商贸零售",
    "社会服务",
    "综合",
    "建筑材料",
    "建筑装饰",
    "电力设备",
    "国防军工",
    "计算机",
    "通信",
    "银行",
    "非银金融",
    "传媒",
    "机械设备",
    "煤炭",
    "石油石化",
    "环保",
    "美容护理",
    "汽车",
)


def _now() -> float:
    return time.time()


def _http_json(method: str, url: str, payload: Optional[dict] = None, timeout_s: float = 10.0) -> Tuple[int, Any]:
    data = None
    headers = {"Accept": "application/json"}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = Request(url, data=data, headers=headers, method=method.upper())
    with urlopen(req, timeout=timeout_s) as resp:
        raw = resp.read()
        try:
            return resp.status, json.loads(raw.decode("utf-8", errors="replace") or "{}")
        except Exception:
            return resp.status, raw.decode("utf-8", errors="replace")


def _wait_http_ok(base_url: str, deadline: float, logs: list[str]) -> bool:
    url = f"{base_url.rstrip('/')}/api/status"
    while _now() < deadline:
        try:
            status, body = _http_json("GET", url, timeout_s=2.5)
            if status == 200 and isinstance(body, dict) and body:
                return True
        except Exception:
            pass
        time.sleep(0.25)
    logs.append(f"timeout_wait_http_ok url={url}")
    return False


def _start_app_py_if_needed(base_url: str, deadline: float, logs: list[str]) -> Optional[subprocess.Popen]:
    if _wait_http_ok(base_url, deadline=min(deadline, _now() + 1.0), logs=logs):
        logs.append("server_already_running")
        return None

    logs.append("starting_app_py")
    env = os.environ.copy()
    # ensure unbuffered logs if piped
    env.setdefault("PYTHONUNBUFFERED", "1")
    proc = subprocess.Popen(
        [sys.executable, "app.py"],
        cwd=str(REPO_ROOT),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )

    if not _wait_http_ok(base_url, deadline=deadline, logs=logs):
        logs.append("app_py_failed_to_listen")
        return proc

    logs.append("app_py_listening")
    return proc


def _start_system(base_url: str, deadline: float, logs: list[str]) -> None:
    url = f"{base_url.rstrip('/')}/api/system/start"
    status_url = f"{base_url.rstrip('/')}/api/system/status"

    try:
        status, body = _http_json("POST", url, payload={}, timeout_s=30.0)
    except HTTPError as exc:
        if exc.code != 400:
            raise
        try:
            raw = exc.read().decode("utf-8", errors="replace")
            body = json.loads(raw or "{}")
        except Exception:
            body = {}
        status = exc.code

    already_started = (
        status == 400
        and isinstance(body, dict)
        and body.get("success") is False
        and body.get("message") in {"系统已启动", "系统正在启动"}
    )

    if not already_started:
        if status != 200 or not (isinstance(body, dict) and body.get("success")):
            raise RuntimeError(f"system_start_failed status={status} body={body}")
        logs.append("system_start_requested")
    else:
        logs.append(f"system_start_skipped:{body.get('message')}")

    # wait until started
    while _now() < deadline:
        st, st_body = _http_json("GET", status_url, timeout_s=5.0)
        if st == 200 and isinstance(st_body, dict) and st_body.get("success"):
            if st_body.get("started") is True:
                logs.append("system_started")
                return
            if st_body.get("starting") is True:
                time.sleep(0.5)
                continue
        time.sleep(0.5)
    raise TimeoutError("timeout_wait_system_started")



def _trigger_search(base_url: str, query: str, deadline: float, logs: list[str]) -> Dict[str, Any]:
    url = f"{base_url.rstrip('/')}/api/search"
    status, body = _http_json("POST", url, payload={"query": query}, timeout_s=30.0)
    if status != 200 or not isinstance(body, dict) or not body.get("success"):
        raise RuntimeError(f"search_failed status={status} body={body}")
    logs.append("search_triggered")
    # /api/search returns immediately after calling streamlit APIs; we still need to wait for md outputs.
    return body


def _latest_md_mtime(directory: Path) -> Optional[float]:
    if not directory.exists():
        return None
    md_files = list(directory.glob("*.md"))
    if not md_files:
        return None
    return max(p.stat().st_mtime for p in md_files)


def _wait_engine_reports_after(trigger_time: float, deadline: float, logs: list[str]) -> None:
    dirs = {
        "insight": REPO_ROOT / "insight_engine_streamlit_reports",
        "media": REPO_ROOT / "media_engine_streamlit_reports",
        "query": REPO_ROOT / "query_engine_streamlit_reports",
    }

    ready = {k: False for k in dirs.keys()}
    while _now() < deadline:
        for name, d in dirs.items():
            mtime = _latest_md_mtime(d)
            if mtime is not None and mtime >= trigger_time - 1.0:
                ready[name] = True
        if all(ready.values()):
            logs.append("engine_reports_ready")
            return
        time.sleep(0.5)
    raise TimeoutError(f"timeout_wait_engine_reports ready={ready}")


def _run_report_engine_only(query: str, skip_pdf: bool, timeout_s: float, logs: list[str]) -> str:
    cmd = [sys.executable, "report_engine_only.py", "--query", query, "--verbose", "--yes"]
    if skip_pdf:
        cmd.append("--skip-pdf")

    before = {p: p.stat().st_mtime for p in (REPO_ROOT / "final_reports").glob("*.html")} if (REPO_ROOT / "final_reports").exists() else {}

    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=timeout_s,
    )
    logs.append(f"report_engine_only_exit_code={proc.returncode}")
    if proc.returncode != 0:
        raise RuntimeError(f"report_engine_only_failed stderr={proc.stderr[-2000:]}")

    # Find newest html (prefer ones created after start)
    final_dir = REPO_ROOT / "final_reports"
    if not final_dir.exists():
        raise RuntimeError("final_reports_dir_missing_after_report")
    htmls = list(final_dir.glob("*.html"))
    if not htmls:
        raise RuntimeError("no_final_report_html_generated")

    # Prefer files with mtime greater than all previous known mtimes.
    newest = max(htmls, key=lambda p: p.stat().st_mtime)
    # sanity: if nothing changed, still return newest but note it
    if before and newest in before and newest.stat().st_mtime == before[newest]:
        logs.append("warning_report_html_not_newer_than_before")
    return str(newest.relative_to(REPO_ROOT))


def _strip_html_tags(raw: str) -> str:
    text = re.sub(r"<[^>]+>", "", raw or "", flags=re.S)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _extract_sector_scores_from_html(html_path: Path) -> list[dict[str, Any]]:
    """
    从最终HTML中提取“板块+评分”表。

    识别策略：
    - 表头包含“板块/行业”以及“评分/分数/看涨/score”任意关键词；
    - 若没有显式表头，则尝试使用首行作为候选表头；
    - 从对应列提取板块名与数值分数。
    """
    if not html_path.exists():
        return []
    try:
        content = html_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return []

    table_blocks = re.findall(r"<table\b[^>]*>.*?</table>", content, flags=re.S | re.I)
    if not table_blocks:
        return []

    for table_html in table_blocks:
        rows = re.findall(r"<tr\b[^>]*>.*?</tr>", table_html, flags=re.S | re.I)
        if not rows:
            continue

        parsed_rows: list[list[str]] = []
        for row in rows:
            cells = re.findall(r"<t[dh]\b[^>]*>.*?</t[dh]>", row, flags=re.S | re.I)
            parsed_rows.append([_strip_html_tags(cell) for cell in cells])
        parsed_rows = [row for row in parsed_rows if row]
        if len(parsed_rows) < 2:
            continue

        headers = parsed_rows[0]
        sector_idx = -1
        score_idx = -1
        for idx, name in enumerate(headers):
            token = (name or "").lower()
            if sector_idx < 0 and (("板块" in name) or ("行业" in name) or ("sector" in token)):
                sector_idx = idx
            if score_idx < 0 and (
                ("评分" in name) or ("分数" in name) or ("看涨" in name) or ("score" in token)
            ):
                score_idx = idx

        # 无显式表头时，尝试将首行视为数据并使用默认列
        data_rows = parsed_rows[1:]
        if sector_idx < 0 or score_idx < 0:
            if len(headers) >= 2:
                sector_idx = 0 if sector_idx < 0 else sector_idx
                score_idx = 1 if score_idx < 0 else score_idx
                data_rows = parsed_rows
            else:
                continue

        scores: list[dict[str, Any]] = []
        for row in data_rows:
            if sector_idx >= len(row) or score_idx >= len(row):
                continue
            sector = (row[sector_idx] or "").strip()
            score_text = (row[score_idx] or "").strip()
            if not sector or not score_text:
                continue
            num_match = re.search(r"-?\d+(?:\.\d+)?", score_text)
            if not num_match:
                continue
            num_str = num_match.group(0)
            score_value: float | int
            if "." in num_str:
                score_value = float(num_str)
            else:
                score_value = int(num_str)
            item: dict[str, Any] = {"sector": sector, "score": score_value}
            if len(row) > score_idx + 1 and row[score_idx + 1]:
                item["extra"] = row[score_idx + 1]
            scores.append(item)

        if scores:
            sector_match_count = 0
            for item in scores:
                sector_name = str(item.get("sector") or "")
                if any(name in sector_name for name in A_SHARE_SECTOR_UNIVERSE):
                    sector_match_count += 1
            # 降低误判：全板块评分表应当是“很多行”或“命中大量标准板块名”
            if len(scores) < 20 and sector_match_count < 10:
                continue
            scores.sort(key=lambda x: x["score"], reverse=True)
            return scores

    return []


def _terminate_proc(proc: subprocess.Popen, logs: list[str]) -> None:
    try:
        if proc.poll() is not None:
            return
        proc.send_signal(signal.SIGINT)
        try:
            proc.wait(timeout=2.0)
            logs.append("app_py_stopped_sigint")
            return
        except subprocess.TimeoutExpired:
            proc.terminate()
            proc.wait(timeout=2.0)
            logs.append("app_py_stopped_terminate")
    except Exception as exc:
        logs.append(f"app_py_stop_failed:{exc}")


def main() -> int:
    parser = argparse.ArgumentParser()
    print(sys.argv)
    parser.add_argument("--query", required=True, help="User query / report topic")
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL, help="BettaFish Flask base URL")
    parser.add_argument("--skip-pdf", action="store_true", help="Skip PDF generation in report_engine_only.py")
    parser.add_argument("--keep-server", action="store_true", help="Do not stop app.py even if started by this script")
    args = parser.parse_args()

    logs: list[str] = []
    started_proc: Optional[subprocess.Popen] = None
    started_by_me = False
    t0 = _now()
    deadline = t0 + float(18000)

    try:
        started_proc = _start_app_py_if_needed(args.base_url, deadline=deadline, logs=logs)
        if started_proc is not None:
            started_by_me = True

        _start_system(args.base_url, deadline=deadline, logs=logs)
        trigger_time = _now()
        search_resp = _trigger_search(args.base_url, args.query, deadline=deadline, logs=logs)
        _wait_engine_reports_after(trigger_time, deadline=deadline, logs=logs)

        remaining = max(30.0, deadline - _now())
        html_rel = _run_report_engine_only(args.query, skip_pdf=bool(args.skip_pdf), timeout_s=remaining, logs=logs)
        sector_scores = _extract_sector_scores_from_html(REPO_ROOT / html_rel)
        if sector_scores:
            logs.append(f"sector_scores_extracted count={len(sector_scores)}")
        else:
            logs.append("sector_scores_not_found")

        out: Dict[str, Any] = {
            "ok": True,
            "query": args.query,
            "html": html_rel,
            "sectorScores": sector_scores,
            "sectorScoreCount": len(sector_scores),
            "baseUrl": args.base_url,
            "elapsedSec": round(_now() - t0, 3),
            "search": search_resp,
            "logs": logs,
        }
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
        return 0
    except (HTTPError, URLError) as exc:
        out = {"ok": False, "error": f"http_error:{exc}", "logs": logs}
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
        return 2
    except subprocess.TimeoutExpired as exc:
        out = {"ok": False, "error": f"timeout:{exc}", "logs": logs}
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
        return 3
    except Exception as exc:
        out = {"ok": False, "error": str(exc), "logs": logs}
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
        return 1
    finally:
        if started_by_me and started_proc is not None and not args.keep_server:
            _terminate_proc(started_proc, logs=logs)


if __name__ == "__main__":
    raise SystemExit(main())

