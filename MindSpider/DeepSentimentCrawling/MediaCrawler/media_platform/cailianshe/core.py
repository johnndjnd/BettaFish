# -*- coding: utf-8 -*-

import config
from media_platform.dom_base import BaseDomCrawler
from store import cailianshe as cailianshe_store

from .client import CailianSheClient
from .help import CailianSheExtractor


class CailianSheCrawler(BaseDomCrawler):
    platform_name = "cailianshe"
    index_url = "https://www.cls.cn"
    search_page_size = config.CLS_SEARCH_PAGE_SIZE
    client_cls = CailianSheClient
    extractor_cls = CailianSheExtractor
    store_module = cailianshe_store
    specified_url_config_key = "CLS_SPECIFIED_URL_LIST"
    creator_url_config_key = "CLS_CREATOR_URL_LIST"
