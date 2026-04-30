# -*- coding: utf-8 -*-

from typing import Dict, List

import config
from base.base_crawler import AbstractStore
from tools import utils
from var import source_keyword_var

from ._store_impl import *


class CailiansheStoreFactory:
    STORES = {
        "csv": CailiansheCsvStoreImplement,
        "db": CailiansheDbStoreImplement,
        "postgres": CailianshePostgresStoreImplement,
        "json": CailiansheJsonStoreImplement,
        "sqlite": CailiansheSqliteStoreImplement,
        "mongodb": CailiansheMongoStoreImplement,
        "excel": CailiansheExcelStoreImplement,
    }

    @staticmethod
    def create_store() -> AbstractStore:
        store_class = CailiansheStoreFactory.STORES.get(config.SAVE_DATA_OPTION)
        if not store_class:
            raise ValueError("[CailiansheStoreFactory.create_store] invalid save option")
        return store_class()


async def update_note(note_item: Dict):
    payload = dict(note_item)
    payload["source_keyword"] = source_keyword_var.get()
    payload["last_modify_ts"] = utils.get_current_timestamp()
    await CailiansheStoreFactory.create_store().store_content(payload)


async def batch_update_note_comments(note_id: str, comments: List[Dict]):
    for item in comments or []:
        payload = dict(item)
        payload.setdefault("note_id", note_id)
        payload["last_modify_ts"] = utils.get_current_timestamp()
        await CailiansheStoreFactory.create_store().store_comment(payload)


async def save_creator(creator: Dict):
    payload = dict(creator)
    payload["last_modify_ts"] = utils.get_current_timestamp()
    await CailiansheStoreFactory.create_store().store_creator(payload)
