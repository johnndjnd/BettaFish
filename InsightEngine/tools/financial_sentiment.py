"""
Financial Sentiment Analyzer (Quant Indicators)
Provides specialized sentiment analysis for financial texts (Bullish/Bearish).
"""

import re
from dataclasses import dataclass
from typing import Dict, Optional, List, Tuple

@dataclass
class FinancialSentimentResult:
    text: str
    sentiment_label: str  # "看涨" (Bullish), "看跌" (Bearish), "中性" (Neutral)
    score: float       # -1.0 (Strong Bearish) to 1.0 (Strong Bullish)
    analysis_performed: bool = True
    details: Optional[Dict[str, float]] = None

class FinancialSentimentAnalyzer:
    def __init__(self):
        # 关键词权重词典
        self.bullish_keywords = {
            "涨停": 1.0, "拉升": 0.8, "大涨": 0.9, "利好": 0.7, "买入": 0.6, "满仓": 0.8,
            "牛市": 0.9, "启动": 0.5, "突破": 0.6, "创新高": 0.8, "爆发": 0.7, "看多": 0.6,
            "加仓": 0.5, "主力资金流入": 0.6, "业绩超预期": 0.8, "分红": 0.4, "回购": 0.5,
            "增持": 0.5, "重组": 0.7, "借壳": 0.7, "高送转": 0.6, "妖股": 0.6, "龙头": 0.5,
            "虽然但是": 0.1,  # 弱转折
            "飞": 0.4, "起飞": 0.6, "翻红": 0.3, "反转": 0.6
        }
        
        self.bearish_keywords = {
            "跌停": 1.0, "跳水": 0.8, "大跌": 0.9, "利空": 0.7, "卖出": 0.6, "清仓": 0.8,
            "熊市": 0.9, "崩盘": 1.0, "破位": 0.6, "创新低": 0.8, "暴雷": 0.9, "看空": 0.6,
            "减仓": 0.5, "主力资金流出": 0.6, "业绩不及预期": 0.8, "亏损": 0.6, "退市": 1.0,
            "减持": 0.5, "立案调查": 0.9, "垃圾": 0.7, "割肉": 0.6, "套牢": 0.5, "出货": 0.6,
            "虽然但是": 0.1,
            "凉": 0.5, "完蛋": 0.6, "坑人": 0.4, "跑路": 0.7
        }
        
        # 否定词
        self.negation_words = ["不", "没", "非", "无", "未", "莫", "勿"]
        
        # 程度副词
        self.intensifiers = {
            "非常": 1.5, "极度": 1.5, "超级": 1.5, "太": 1.2, "狠": 1.2, "大": 1.2,
            "稍微": 0.8, "有点": 0.8, "可能": 0.7
        }

    def _split_sentence(self, text: str) -> List[str]:
        # 简单的分句
        return re.split(r'[，。！？；,;!?\n]', text)

    def analyze_sentiment(self, text: str) -> FinancialSentimentResult:
        if not text:
            return FinancialSentimentResult(text="", sentiment_label="中性", score=0.0)
            
        sentences = self._split_sentence(text)
        total_score = 0.0
        details = {"bullish_score": 0.0, "bearish_score": 0.0}
        
        for sentence in sentences:
            sentence_score = 0.0
            # 简单的关键词匹配 + 否定处理 (更复杂的需要NLP分词)
            # 这里为了性能和无需大模型，采用简化的字符包含检查
            
            # 检查看涨词
            for word, weight in self.bullish_keywords.items():
                if word in sentence:
                    # 检查前面是否有否定词 (简单检查前2个字)
                    idx = sentence.find(word)
                    is_negated = False
                    if idx > 0:
                        prefix = sentence[max(0, idx-2):idx]
                        for neg in self.negation_words:
                            if neg in prefix:
                                is_negated = True
                                break
                    
                    if is_negated:
                        sentence_score -= weight * 0.5 # 否定看涨 -> 轻微看跌
                    else:
                        sentence_score += weight

            # 检查看跌词
            for word, weight in self.bearish_keywords.items():
                if word in sentence:
                    idx = sentence.find(word)
                    is_negated = False
                    if idx > 0:
                        prefix = sentence[max(0, idx-2):idx]
                        for neg in self.negation_words:
                            if neg in prefix:
                                is_negated = True
                                break
                    
                    if is_negated:
                        sentence_score += weight * 0.5 # 否定看跌 -> 轻微看涨
                    else:
                        sentence_score -= weight
            
            total_score += sentence_score

        # 归一化分数到 -1 到 1
        # 假设最大分数为5 (一个句子很多关键词)
        score_normalized = max(min(total_score / 5.0, 1.0), -1.0)
        
        label = "中性"
        if score_normalized > 0.2:
            label = "看涨"
        elif score_normalized < -0.2:
            label = "看跌"
            
        return FinancialSentimentResult(
            text=text,
            sentiment_label=label,
            score=score_normalized,
            details=details
        )

financial_sentiment_analyzer = FinancialSentimentAnalyzer()
