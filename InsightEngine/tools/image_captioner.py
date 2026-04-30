"""
Image captioning helper for turning image URLs into text evidence.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

from loguru import logger

from InsightEngine.llms import LLMClient


SYSTEM_PROMPT_IMAGE_CAPTION = """你是一位严格的投研证据提取器。
你会收到一张图片（行情截图、公告截图、财报表格或新闻配图）。
请用中文输出5-10条可核验要点：公司/代码/日期/指标/方向/标题/来源等。
若是图表，请描述时间范围、趋势、关键拐点、成交量变化，不要编造精确数值。
如果无法识别或信息不足，明确写“无法识别/信息不足”。
只输出要点列表。"""


def caption_image_url(
    image_url: str,
    api_key: str,
    model_name: str,
    base_url: Optional[str] = None,
    timeout: float = 120.0,
) -> str:
    if not image_url or not str(image_url).strip():
        return ""

    llm = LLMClient(api_key=api_key, model_name=model_name, base_url=base_url)
    messages: list[Dict[str, Any]] = [
        {"role": "system", "content": SYSTEM_PROMPT_IMAGE_CAPTION},
        {
            "role": "user",
            "content": [
                {"type": "text", "text": "请对这张图片做证据要点提取。"},
                {"type": "image_url", "image_url": {"url": str(image_url).strip()}},
            ],
        },
    ]

    try:
        resp = llm.client.chat.completions.create(
            model=llm.model_name,
            messages=messages,
            timeout=timeout,
        )
        if resp.choices and resp.choices[0].message:
            return (resp.choices[0].message.content or "").strip()
    except Exception as e:
        logger.debug(f"image caption skipped due to error: {e}")
    return ""
