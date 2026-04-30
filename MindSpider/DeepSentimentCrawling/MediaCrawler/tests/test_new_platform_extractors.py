# -*- coding: utf-8 -*-

from pathlib import Path

from media_platform.guba.help import GuBaExtractor
from media_platform.jiuyangongshe.help import JiuYangGongSheExtractor


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_guba_search_jsonp_extraction():
    extractor = GuBaExtractor()
    sample_path = PROJECT_ROOT / "media_platform" / "guba" / "搜索关键字.html"
    jsonp_text = sample_path.read_text(encoding="utf-8")
    notes = extractor.extract_search_from_jsonp(jsonp_text, "金螳螂")
    assert notes
    assert notes[0]["note_id"]
    assert notes[0]["note_url"].startswith("http")


def test_guba_detail_extraction():
    extractor = GuBaExtractor()
    sample_path = PROJECT_ROOT / "media_platform" / "guba" / "帖子详情页"
    html = sample_path.read_text(encoding="utf-8")
    detail = extractor.extract_note_detail(
        "https://guba.eastmoney.com/news,002081,1678857552.html", html
    )
    assert detail["note_id"] == "1678857552"
    assert detail["title"]
    assert detail["desc"]


def test_jiuyangongshe_detail_extraction():
    extractor = JiuYangGongSheExtractor()
    sample_path = PROJECT_ROOT / "media_platform" / "jiuyangongshe" / "帖子详情页"
    html = sample_path.read_text(encoding="utf-8")
    detail = extractor.extract_note_detail(
        "https://www.jiuyangongshe.com/a/4eg6buxlyg2", html
    )
    assert detail["note_id"] == "4eg6buxlyg2"
    assert detail["title"]
    assert detail["desc"]
