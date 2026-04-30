# -*- coding: utf-8 -*-

import config
from media_platform.dom_base import BaseDomCrawler
from store import guba as guba_store

from .client import GuBaClient
from .help import GuBaExtractor


class GubaCrawler(BaseDomCrawler):
    platform_name = "guba"
    index_url = "https://guba.eastmoney.com"
    search_page_size = config.GUBA_SEARCH_PAGE_SIZE
    client_cls = GuBaClient
    extractor_cls = GuBaExtractor
    store_module = guba_store
    specified_url_config_key = "GUBA_SPECIFIED_URL_LIST"
    creator_url_config_key = "GUBA_CREATOR_URL_LIST"
