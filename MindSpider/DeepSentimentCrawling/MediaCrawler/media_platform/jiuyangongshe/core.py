# -*- coding: utf-8 -*-

import config
from media_platform.dom_base import BaseDomCrawler
from store import jiuyangongshe as jiuyangongshe_store

from .client import JiuYangGongSheClient
from .help import JiuYangGongSheExtractor


class JiuYangGongSheCrawler(BaseDomCrawler):
    platform_name = "jiuyangongshe"
    index_url = "https://www.jiuyangongshe.com"
    search_page_size = config.JYG_SEARCH_PAGE_SIZE
    client_cls = JiuYangGongSheClient
    extractor_cls = JiuYangGongSheExtractor
    store_module = jiuyangongshe_store
    specified_url_config_key = "JYG_SPECIFIED_URL_LIST"
    creator_url_config_key = "JYG_CREATOR_URL_LIST"
