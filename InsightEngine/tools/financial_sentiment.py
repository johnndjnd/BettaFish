"""
Financial sentiment analyzer for A-share texts.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Optional, List


@dataclass
class FinancialSentimentResult:
    text: str
    sentiment_label: str
    score: float
    analysis_performed: bool = True
    details: Optional[Dict[str, float]] = None


class FinancialSentimentAnalyzer:
    def __init__(self):
        self.bullish_keywords = {
            "涨停": 1.0,
            "拉升": 0.8,
            "大涨": 0.9,
            "利好": 0.7,
            "买入": 0.6,
            "牛市": 0.9,
            "突破": 0.6,
            "创新高": 0.8,
            "加仓": 0.5,
            "业绩超预期": 0.8,
            "增持": 0.5,
            "看多": 0.6,
        }
        self.bearish_keywords = {
            "跌停": 1.0,
            "跳水": 0.8,
            "大跌": 0.9,
            "利空": 0.7,
            "卖出": 0.6,
            "熊市": 0.9,
            "崩盘": 1.0,
            "破位": 0.6,
            "创新低": 0.8,
            "暴雷": 0.9,
            "减持": 0.5,
            "看空": 0.6,
        }
        self.negation_words = ["不", "没", "非", "无", "未", "莫", "勿"]

    def _split_sentence(self, text: str) -> List[str]:
        return re.split(r"[，。！？；,;!?\n]", text)

    def analyze_sentiment(self, text: str) -> FinancialSentimentResult:
        if not text:
            return FinancialSentimentResult(text="", sentiment_label="中性", score=0.0)

        bullish_score = 0.0
        bearish_score = 0.0
        total_score = 0.0

        for sentence in self._split_sentence(text):
            sentence = sentence.strip()
            if not sentence:
                continue
            for word, weight in self.bullish_keywords.items():
                if word in sentence:
                    idx = sentence.find(word)
                    prefix = sentence[max(0, idx - 2):idx]
                    is_negated = any(n in prefix for n in self.negation_words)
                    if is_negated:
                        bearish_score += weight * 0.5
                        total_score -= weight * 0.5
                    else:
                        bullish_score += weight
                        total_score += weight

            for word, weight in self.bearish_keywords.items():
                if word in sentence:
                    idx = sentence.find(word)
                    prefix = sentence[max(0, idx - 2):idx]
                    is_negated = any(n in prefix for n in self.negation_words)
                    if is_negated:
                        bullish_score += weight * 0.5
                        total_score += weight * 0.5
                    else:
                        bearish_score += weight
                        total_score -= weight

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
            details={
                "bullish_score": bullish_score,
                "bearish_score": bearish_score,
            },
        )


financial_sentiment_analyzer = FinancialSentimentAnalyzer()
