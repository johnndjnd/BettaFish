"""
工具调用模块
提供外部工具接口，如本地数据库查询等
"""

from .search import (
    MediaCrawlerDB,
    QueryResult,
    DBResponse,
    print_response_summary
)
from .keyword_optimizer import (
    KeywordOptimizer,
    KeywordOptimizationResponse,
    keyword_optimizer
)
from .sentiment_analyzer import (
    WeiboMultilingualSentimentAnalyzer,
    SentimentResult,
    BatchSentimentResult,
    multilingual_sentiment_analyzer,
    analyze_sentiment
)
try:
    from .akshare_tool import AKShareTool, akshare_tool
except Exception:  # pragma: no cover
    AKShareTool = None  # type: ignore
    akshare_tool = None  # type: ignore
from .financial_sentiment import (
    FinancialSentimentAnalyzer,
    FinancialSentimentResult,
    financial_sentiment_analyzer,
)
try:
    from .web_multimodal_search import (
        WebMultimodalSearchResult,
        web_multimodal_search,
    )
except Exception:  # pragma: no cover
    WebMultimodalSearchResult = None  # type: ignore
    web_multimodal_search = None  # type: ignore
try:
    from .image_captioner import caption_image_url
except Exception:  # pragma: no cover
    caption_image_url = None  # type: ignore
from .backtest_validation_tool import (
    BacktestResult,
    validate_event_prediction_with_backtest,
)

__all__ = [
    "MediaCrawlerDB",
    "QueryResult",
    "DBResponse",
    "print_response_summary",
    "KeywordOptimizer",
    "KeywordOptimizationResponse",
    "keyword_optimizer",
    "WeiboMultilingualSentimentAnalyzer",
    "SentimentResult",
    "BatchSentimentResult",
    "multilingual_sentiment_analyzer",
    "analyze_sentiment",
    "AKShareTool",
    "akshare_tool",
    "FinancialSentimentAnalyzer",
    "FinancialSentimentResult",
    "financial_sentiment_analyzer",
    "WebMultimodalSearchResult",
    "web_multimodal_search",
    "caption_image_url",
    "BacktestResult",
    "validate_event_prediction_with_backtest",
]
