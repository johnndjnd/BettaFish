import asyncio
from typing import Dict
from database.models import XueqiuNote, XueqiuComment
from database.db_session import get_session
from base.base_crawler import AbstractStore
from tools.async_file_writer import AsyncFileWriter
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

class XueqiuDbStoreImplement(AbstractStore):
    async def store_content(self, content_item: Dict):
        async with get_session() as session:
             stmt = select(XueqiuNote).filter_by(note_id=content_item.get("note_id"))
             result = await session.execute(stmt)
             note = result.scalars().first()
             if not note:
                 note = XueqiuNote(**content_item)
                 session.add(note)
             await session.commit()
             
    async def store_comment(self, comment_item: Dict):
        async with get_session() as session:
            stmt = select(XueqiuComment).filter_by(comment_id=comment_item.get("comment_id"))
            result = await session.execute(stmt)
            comment = result.scalars().first()
            if not comment:
                comment = XueqiuComment(**comment_item)
                session.add(comment)
            await session.commit()

    async def store_creator(self, creator: Dict):
        pass

class XueqiuCsvStoreImplement(AbstractStore):
    async def store_content(self, content_item: Dict):
        await AsyncFileWriter(platform="xueqiu", crawler_type="search").write_to_csv(content_item, "content")

    async def store_comment(self, comment_item: Dict):
        await AsyncFileWriter(platform="xueqiu", crawler_type="search").write_to_csv(comment_item, "comment")
    
    async def store_creator(self, creator: Dict):
        pass

class XueqiuJsonStoreImplement(AbstractStore):
    async def store_content(self, content_item: Dict):
        await AsyncFileWriter(platform="xueqiu", crawler_type="search").write_single_item_to_json(content_item, "content")

    async def store_comment(self, comment_item: Dict):
        await AsyncFileWriter(platform="xueqiu", crawler_type="search").write_single_item_to_json(comment_item, "comment")

    async def store_creator(self, creator: Dict):
        pass