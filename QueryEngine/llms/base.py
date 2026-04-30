"""
Unified OpenAI-compatible LLM client for the Query Engine, with retry support.
"""

import os
import sys
from datetime import datetime
from typing import Any, Dict, Optional, Generator
from urllib.parse import urlsplit, urlunsplit
from loguru import logger

from openai import OpenAI

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_dir))
utils_dir = os.path.join(project_root, "utils")
if utils_dir not in sys.path:
    sys.path.append(utils_dir)

try:
    from retry_helper import with_retry, LLM_RETRY_CONFIG
except ImportError:
    def with_retry(config=None):
        def decorator(func):
            return func
        return decorator

    LLM_RETRY_CONFIG = None


class LLMClient:
    """Minimal wrapper around the OpenAI-compatible chat completion API."""

    def __init__(self, api_key: str, model_name: str, base_url: Optional[str] = None):
        if not api_key:
            raise ValueError("Query Engine LLM API key is required.")
        if not model_name:
            raise ValueError("Query Engine model name is required.")

        self.api_key = api_key
        self.base_url = self._normalize_base_url(base_url)
        self.model_name = model_name
        self.provider = model_name
        timeout_fallback = os.getenv("LLM_REQUEST_TIMEOUT") or os.getenv("QUERY_ENGINE_REQUEST_TIMEOUT") or "1800"
        try:
            self.timeout = float(timeout_fallback)
        except ValueError:
            self.timeout = 1800.0

        client_kwargs: Dict[str, Any] = {
            "api_key": api_key,
            "max_retries": 0,
        }
        if self.base_url:
            client_kwargs["base_url"] = self.base_url
        self.client = OpenAI(**client_kwargs)

    @with_retry(LLM_RETRY_CONFIG)
    def invoke(self, system_prompt: str, user_prompt: str, **kwargs) -> str:
        current_time = datetime.now().strftime("%Y年%m月%d日%H时%M分")
        time_prefix = f"今天的实际时间是{current_time}"
        if user_prompt:
            user_prompt = f"{time_prefix}\n{user_prompt}"
        else:
            user_prompt = time_prefix
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        allowed_keys = {"temperature", "top_p", "presence_penalty", "frequency_penalty", "stream"}
        extra_params = {key: value for key, value in kwargs.items() if key in allowed_keys and value is not None}

        timeout = kwargs.pop("timeout", self.timeout)

        response = self.client.chat.completions.create(
            model=self.model_name,
            messages=messages,
            timeout=timeout,
            **extra_params,
        )
        return self.validate_response(self._extract_content_from_response(response))

    def stream_invoke(self, system_prompt: str, user_prompt: str, **kwargs) -> Generator[str, None, None]:
        """
        流式调用LLM，逐步返回响应内容
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            **kwargs: 额外参数（temperature, top_p等）
            
        Yields:
            响应文本块（str）
        """
        current_time = datetime.now().strftime("%Y年%m月%d日%H时%M分")
        time_prefix = f"今天的实际时间是{current_time}"
        if user_prompt:
            user_prompt = f"{time_prefix}\n{user_prompt}"
        else:
            user_prompt = time_prefix
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        allowed_keys = {"temperature", "top_p", "presence_penalty", "frequency_penalty"}
        extra_params = {key: value for key, value in kwargs.items() if key in allowed_keys and value is not None}
        # 强制使用流式
        extra_params["stream"] = True

        timeout = kwargs.pop("timeout", self.timeout)

        try:
            stream = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                timeout=timeout,
                **extra_params,
            )

            if isinstance(stream, str):
                if self._looks_like_html(stream):
                    raise ValueError("LLM接口返回HTML页面，请检查 BASE_URL 是否缺少 /v1")
                if stream.strip():
                    yield stream
                return
            if isinstance(stream, dict):
                content = self._extract_content_from_response(stream)
                if self._looks_like_html(content):
                    raise ValueError("LLM接口返回HTML页面，请检查 BASE_URL 是否缺少 /v1")
                if content:
                    yield content
                return

            emitted = False
            for chunk in stream:
                content_piece = self._extract_delta_content_from_chunk(chunk)
                if content_piece:
                    emitted = True
                    yield content_piece

            if not emitted:
                fallback = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    timeout=timeout,
                    **{k: v for k, v in extra_params.items() if k != "stream"},
                )
                content = self._extract_content_from_response(fallback)
                if self._looks_like_html(content):
                    raise ValueError("LLM接口返回HTML页面，请检查 BASE_URL 是否缺少 /v1")
                if content:
                    yield content
        except Exception as e:
            logger.error(f"流式请求失败: {str(e)}")
            raise e
    
    @with_retry(LLM_RETRY_CONFIG)
    def stream_invoke_to_string(self, system_prompt: str, user_prompt: str, **kwargs) -> str:
        """
        流式调用LLM并安全地拼接为完整字符串（避免UTF-8多字节字符截断）
        
        Args:
            system_prompt: 系统提示词
            user_prompt: 用户提示词
            **kwargs: 额外参数（temperature, top_p等）
            
        Returns:
            完整的响应字符串
        """
        # 以字节形式收集所有块
        byte_chunks = []
        for chunk in self.stream_invoke(system_prompt, user_prompt, **kwargs):
            byte_chunks.append(chunk.encode('utf-8'))
        
        # 拼接所有字节，然后一次性解码
        if byte_chunks:
            return b''.join(byte_chunks).decode('utf-8', errors='replace')
        return ""

    @staticmethod
    def validate_response(response: Optional[str]) -> str:
        if response is None:
            return ""
        return response.strip()

    @staticmethod
    def _extract_content_from_response(response: Any) -> str:
        """兼容解析 OpenAI SDK 对象 / dict / 纯字符串响应。"""
        if response is None:
            return ""
        if isinstance(response, str):
            return response
        if isinstance(response, dict):
            try:
                choices = response.get("choices") or []
                if choices:
                    msg = choices[0].get("message") or {}
                    content = msg.get("content")
                    if isinstance(content, str):
                        return content
            except Exception:
                return ""
            return ""
        try:
            choices = getattr(response, "choices", None)
            if choices:
                first = choices[0]
                if isinstance(first, dict):
                    content = ((first.get("message") or {}).get("content"))
                else:
                    message = getattr(first, "message", None)
                    content = getattr(message, "content", None) if message is not None else None
                if isinstance(content, str):
                    return content
        except Exception:
            return ""
        return ""

    @staticmethod
    def _extract_delta_content_from_chunk(chunk: Any) -> str:
        """兼容解析流式分片中的 delta.content。"""
        if chunk is None:
            return ""
        if isinstance(chunk, str):
            return chunk
        if isinstance(chunk, dict):
            try:
                choices = chunk.get("choices") or []
                if not choices:
                    return ""
                delta = choices[0].get("delta") or {}
                content = delta.get("content")
                return content if isinstance(content, str) else ""
            except Exception:
                return ""
        try:
            choices = getattr(chunk, "choices", None)
            if not choices:
                return ""
            first = choices[0]
            if isinstance(first, dict):
                delta = first.get("delta") or {}
                content = delta.get("content")
            else:
                delta = getattr(first, "delta", None)
                content = getattr(delta, "content", None) if delta is not None else None
            return content if isinstance(content, str) else ""
        except Exception:
            return ""

    def get_model_info(self) -> Dict[str, Any]:
        return {
            "provider": self.provider,
            "model": self.model_name,
            "api_base": self.base_url or "default",
        }

    @staticmethod
    def _looks_like_html(text: Optional[str]) -> bool:
        if not text or not isinstance(text, str):
            return False
        sample = text.lstrip().lower()
        return sample.startswith("<!doctype html") or sample.startswith("<html")

    @staticmethod
    def _normalize_base_url(base_url: Optional[str]) -> Optional[str]:
        if not base_url:
            return base_url
        raw = str(base_url).strip().rstrip("/")
        try:
            parsed = urlsplit(raw)
            path = parsed.path.rstrip("/")
            if path.endswith("/chat/completions"):
                path = path[: -len("/chat/completions")]
            if not path.endswith("/v1"):
                path = f"{path}/v1" if path else "/v1"
            return urlunsplit((parsed.scheme, parsed.netloc, path, parsed.query, parsed.fragment))
        except Exception:
            return raw
