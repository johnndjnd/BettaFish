from dataclasses import dataclass
from typing import List, Optional

@dataclass
class XueqiuNote:
    note_id: str
    title: str
    content: str  # 描述或正文
    publish_time: str
    author_id: str
    author_name: str
    like_count: str
    reply_count: str
    share_count: str
    symbol: str
    url: str
    
    create_time: int = 0
    last_modify_time: int = 0

@dataclass
class XueqiuComment:
    comment_id: str
    note_id: str
    content: str
    publish_time: str
    author_id: str
    author_name: str
    like_count: str
    
    create_time: int = 0
