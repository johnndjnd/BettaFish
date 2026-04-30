# -*- coding: utf-8 -*-

import asyncio
from typing import Dict, Type

from base.base_crawler import AbstractStore
from database.mongodb_store_base import MongoDBStoreBase
from database.db_session import get_session
from database.models import TiebaComment, TiebaCreator, TiebaNote
from tools import utils
from tools.async_file_writer import AsyncFileWriter
from var import crawler_type_var
from sqlalchemy import select, text
from sqlalchemy.schema import CreateColumn


class GenericCsvStoreImplement(AbstractStore):
    def __init__(self, platform: str, **kwargs):
        super().__init__(**kwargs)
        self.writer = AsyncFileWriter(platform=platform, crawler_type=crawler_type_var.get())

    async def store_content(self, content_item: Dict):
        await self.writer.write_to_csv(item_type="contents", item=content_item)

    async def store_comment(self, comment_item: Dict):
        await self.writer.write_to_csv(item_type="comments", item=comment_item)

    async def store_creator(self, creator: Dict):
        await self.writer.write_to_csv(item_type="creators", item=creator)


class GenericJsonStoreImplement(AbstractStore):
    def __init__(self, platform: str, **kwargs):
        super().__init__(**kwargs)
        self.writer = AsyncFileWriter(platform=platform, crawler_type=crawler_type_var.get())

    async def store_content(self, content_item: Dict):
        await self.writer.write_single_item_to_json(item_type="contents", item=content_item)

    async def store_comment(self, comment_item: Dict):
        await self.writer.write_single_item_to_json(item_type="comments", item=comment_item)

    async def store_creator(self, creator: Dict):
        await self.writer.write_single_item_to_json(item_type="creators", item=creator)


class GenericExcelStoreImplement(AbstractStore):
    def __init__(self, platform: str, **kwargs):
        super().__init__(**kwargs)
        from store.excel_store_base import ExcelStoreBase

        self.excel_store = ExcelStoreBase.get_instance(
            platform=platform, crawler_type=crawler_type_var.get()
        )

    async def store_content(self, content_item: Dict):
        await self.excel_store.store_content(content_item)

    async def store_comment(self, comment_item: Dict):
        await self.excel_store.store_comment(comment_item)

    async def store_creator(self, creator: Dict):
        await self.excel_store.store_creator(creator)


class GenericMongoStoreImplement(AbstractStore):
    def __init__(self, platform: str, **kwargs):
        super().__init__(**kwargs)
        self.mongo_store = MongoDBStoreBase(collection_prefix=platform)

    async def store_content(self, content_item: Dict):
        note_id = content_item.get("note_id")
        if not note_id:
            return
        content_item["last_modify_ts"] = utils.get_current_timestamp()
        await self.mongo_store.save_or_update("contents", {"note_id": note_id}, content_item)

    async def store_comment(self, comment_item: Dict):
        comment_id = comment_item.get("comment_id")
        if not comment_id:
            return
        comment_item["last_modify_ts"] = utils.get_current_timestamp()
        await self.mongo_store.save_or_update("comments", {"comment_id": comment_id}, comment_item)

    async def store_creator(self, creator: Dict):
        user_id = creator.get("user_id")
        if not user_id:
            return
        creator["last_modify_ts"] = utils.get_current_timestamp()
        await self.mongo_store.save_or_update("creators", {"user_id": user_id}, creator)


class GenericTiebaDbStoreImplement(AbstractStore):
    """Generic DB writer that persists into existing Tieba tables."""
    _schema_ready_tables = set()
    _schema_lock = asyncio.Lock()

    def __init__(
        self,
        platform: str,
        note_model: Type = TiebaNote,
        comment_model: Type = TiebaComment,
        creator_model: Type = TiebaCreator,
        **kwargs
    ):
        super().__init__(**kwargs)
        self.platform = platform
        self.note_model = note_model
        self.comment_model = comment_model
        self.creator_model = creator_model

    async def _ensure_model_schema(self, session, model_cls: Type) -> None:
        table_name = model_cls.__table__.name
        if table_name in self._schema_ready_tables:
            return
        async with self._schema_lock:
            if table_name in self._schema_ready_tables:
                return
            result = await session.execute(text(f"SHOW COLUMNS FROM `{table_name}`"))
            existing_columns = {row[0] for row in result.fetchall()}
            missing_columns = [
                col for col in model_cls.__table__.columns if col.name not in existing_columns
            ]
            if missing_columns:
                for column in missing_columns:
                    column_ddl = str(
                        CreateColumn(column).compile(dialect=session.bind.dialect)
                    ).strip()
                    await session.execute(
                        text(f"ALTER TABLE `{table_name}` ADD COLUMN {column_ddl}")
                    )
            self._schema_ready_tables.add(table_name)

    @staticmethod
    def _filter_fields(model_cls, payload: Dict) -> Dict:
        column_keys = set(model_cls.__table__.columns.keys())
        return {key: value for key, value in payload.items() if key in column_keys}

    async def store_content(self, content_item: Dict):
        note_id = content_item.get("note_id")
        if not note_id:
            return
        write_item = dict(content_item)
        write_item.setdefault("add_ts", utils.get_current_timestamp())
        write_item["last_modify_ts"] = utils.get_current_timestamp()
        write_item = self._filter_fields(self.note_model, write_item)
        async with get_session() as session:
            await self._ensure_model_schema(session, self.note_model)
            stmt = select(self.note_model).where(self.note_model.note_id == note_id)
            res = await session.execute(stmt)
            db_note = res.scalar_one_or_none()
            if db_note:
                for key, value in write_item.items():
                    setattr(db_note, key, value)
            else:
                db_note = self.note_model(**write_item)
                session.add(db_note)
            await session.commit()

    async def store_comment(self, comment_item: Dict):
        comment_id = comment_item.get("comment_id")
        if not comment_id:
            return
        write_item = dict(comment_item)
        write_item.setdefault("add_ts", utils.get_current_timestamp())
        write_item["last_modify_ts"] = utils.get_current_timestamp()
        write_item = self._filter_fields(self.comment_model, write_item)
        async with get_session() as session:
            await self._ensure_model_schema(session, self.comment_model)
            stmt = select(self.comment_model).where(self.comment_model.comment_id == comment_id)
            res = await session.execute(stmt)
            db_comment = res.scalar_one_or_none()
            if db_comment:
                for key, value in write_item.items():
                    setattr(db_comment, key, value)
            else:
                db_comment = self.comment_model(**write_item)
                session.add(db_comment)
            await session.commit()

    async def store_creator(self, creator: Dict):
        user_id = creator.get("user_id")
        if not user_id:
            return
        write_item = dict(creator)
        write_item.setdefault("user_name", write_item.get("nickname", ""))
        write_item.setdefault("add_ts", utils.get_current_timestamp())
        write_item["last_modify_ts"] = utils.get_current_timestamp()
        write_item = self._filter_fields(self.creator_model, write_item)
        async with get_session() as session:
            await self._ensure_model_schema(session, self.creator_model)
            stmt = select(self.creator_model).where(self.creator_model.user_id == user_id)
            res = await session.execute(stmt)
            db_creator = res.scalar_one_or_none()
            if db_creator:
                for key, value in write_item.items():
                    setattr(db_creator, key, value)
            else:
                db_creator = self.creator_model(**write_item)
                session.add(db_creator)
            await session.commit()
