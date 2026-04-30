from InsightEngine.utils.text_processing import format_search_results_for_prompt


def test_format_search_results_keeps_metadata():
    results = [
        {
            "title": "[多模态-图片 1]",
            "url": "https://example.com/img",
            "content": "图片标题: 测试\n图片直链: https://example.com/a.png",
            "platform": "Bocha",
            "modality": "image",
            "content_type": "web_multimodal",
            "published_date": "2026-04-01",
            "author": "WebSearch",
        }
    ]

    formatted = format_search_results_for_prompt(results, max_length=5000)
    assert formatted
    s = formatted[0]
    assert "modality=image" in s
    assert "platform=Bocha" in s
    assert "标题:" in s
    assert "来源:" in s
    assert "内容:" in s

