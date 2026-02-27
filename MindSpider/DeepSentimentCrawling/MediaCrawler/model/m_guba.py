from dataclasses import dataclass
from typing import List, Optional

@dataclass
class GubaNote:
    note_id: str
    title: str
    content: str
    publish_time: str
    read_count: str
    comment_count: str
    author_id: str
    author_name: str
    stock_code: str
    url: str
    
    # 额外字段，保持与其他模型一致性
    create_time: int = 0
    last_modify_time: int = 0

@dataclass
class GubaComment:
    comment_id: str
    note_id: str
    content: str
    publish_time: str
    author_id: str
    author_name: str
    like_count: str
    
    create_time: int = 0
