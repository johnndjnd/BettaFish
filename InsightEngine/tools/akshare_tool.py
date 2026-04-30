"""
AKShare wrapper for stock/index data.
"""

from __future__ import annotations

import datetime
from typing import Any, Dict, List, Optional

import akshare as ak
import pandas as pd
from loguru import logger


class AKShareTool:
    def _resolve_stock_code(self, symbol: str) -> Optional[str]:
        s = str(symbol or "").strip()
        if not s:
            return None
        if s.isdigit():
            return s
        try:
            df = ak.stock_zh_a_spot_em()
            hit = df[(df["代码"] == s) | (df["名称"] == s)]
            if hit.empty:
                return None
            return str(hit.iloc[0]["代码"])
        except Exception:
            return None

    def get_stock_spot_info(self, symbol: str) -> Dict[str, Any]:
        code = self._resolve_stock_code(symbol)
        if not code:
            return {"error": f"无法解析股票代码: {symbol}"}
        try:
            df = ak.stock_zh_a_spot_em()
            hit = df[df["代码"] == code]
            if hit.empty:
                return {"error": f"未找到股票: {symbol}"}
            row = hit.iloc[0].to_dict()
            now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            payload = {
                "code": row.get("代码"),
                "name": row.get("名称"),
                "price": row.get("最新价"),
                "change_percent": row.get("涨跌幅"),
                "change_amount": row.get("涨跌额"),
                "open": row.get("今开"),
                "close": row.get("昨收"),
                "high": row.get("最高"),
                "low": row.get("最低"),
                "volume": row.get("成交量"),
                "turnover": row.get("成交额"),
                "turnover_rate": row.get("换手率"),
                "market_cap": row.get("总市值"),
                "date": now,
            }
            payload["content"] = (
                f"【股票实时行情】{payload['name']} ({payload['code']})\n"
                f"时间: {now}\n"
                f"最新价: {payload['price']} (涨跌幅: {payload['change_percent']}%, 涨跌额: {payload['change_amount']})\n"
                f"开盘/昨收: {payload['open']} / {payload['close']}  最高/最低: {payload['high']} / {payload['low']}\n"
                f"成交量/额: {payload['volume']} / {payload['turnover']}  换手率: {payload['turnover_rate']}%\n"
                f"总市值: {payload['market_cap']}"
            )
            return payload
        except Exception as e:
            logger.error(f"get_stock_spot_info failed: {e}")
            return {"error": str(e)}

    def get_market_sentiment_index(self) -> str:
        try:
            rows = []
            for name in ("上证指数", "深证成指", "创业板指"):
                df = ak.stock_zh_index_spot_em(symbol=name)
                if df is not None and not df.empty:
                    row = df.iloc[0]
                    rows.append((name, row.get("最新价"), row.get("涨跌幅")))
            if not rows:
                return "市场指数暂无数据。"
            parts = ["### 市场整体概况"]
            chgs = []
            for name, price, chg in rows:
                parts.append(f"- {name}: {price} ({chg}%)")
                try:
                    chgs.append(float(chg))
                except Exception:
                    pass
            mood = "震荡/中性"
            if chgs:
                avg = sum(chgs) / len(chgs)
                if avg > 1.0:
                    mood = "强烈看涨"
                elif avg > 0.3:
                    mood = "温和看涨"
                elif avg < -1.0:
                    mood = "强烈看跌"
                elif avg < -0.3:
                    mood = "温和看跌"
            parts.append(f"\n市场情绪: {mood}")
            return "\n".join(parts)
        except Exception as e:
            return f"无法获取市场指数: {e}"

    def get_market_overview(self, symbol: str) -> str:
        spot = self.get_stock_spot_info(symbol)
        if "error" in spot:
            return str(spot["error"])
        return f"{self.get_market_sentiment_index()}\n\n{spot.get('content', '')}"

    def _convert_hist_df(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        export = df.rename(
            columns={
                "日期": "date",
                "开盘": "open",
                "收盘": "close",
                "最高": "high",
                "最低": "low",
                "成交量": "volume",
                "成交额": "turnover",
                "涨跌幅": "change_percent",
            }
        )
        for c in ("date", "open", "high", "low", "close"):
            if c not in export.columns:
                raise ValueError(f"历史数据缺少字段: {c}")
        return export.to_dict(orient="records")

    def get_stock_daily_history(self, symbol: str, start_date: str, end_date: str) -> Dict[str, Any]:
        code = self._resolve_stock_code(symbol)
        if not code:
            return {"error": f"Could not resolve stock code for {symbol}", "data": []}
        try:
            df = ak.stock_zh_a_hist(
                symbol=code,
                period="daily",
                start_date=str(start_date).replace("-", "")[:8],
                end_date=str(end_date).replace("-", "")[:8],
                adjust="qfq",
            )
            if df is None or df.empty:
                return {"data": [], "content": "No historical data."}
            data = self._convert_hist_df(df)
            return {"data": data, "content": f"Historical Data for {code}, rows={len(data)}"}
        except Exception as e:
            logger.error(f"get_stock_daily_history failed: {e}")
            return {"error": str(e), "data": []}

    def get_index_daily_history(self, symbol: str, start_date: str, end_date: str) -> Dict[str, Any]:
        try:
            df = ak.stock_zh_index_daily_em(symbol=symbol)
            if df is None or df.empty:
                return {"error": f"index history empty: {symbol}", "data": []}
            df = df.copy()
            df["date"] = pd.to_datetime(df["date"])
            start = pd.to_datetime(str(start_date))
            end = pd.to_datetime(str(end_date))
            df = df[(df["date"] >= start) & (df["date"] <= end)]
            if df.empty:
                return {"error": f"index history empty in date range: {symbol}", "data": []}
            out = df.rename(columns={"open": "open", "high": "high", "low": "low", "close": "close", "volume": "volume"})
            return {"data": out[["date", "open", "high", "low", "close", "volume"]].to_dict(orient="records")}
        except Exception as e:
            logger.warning(f"get_index_daily_history failed for {symbol}: {e}")
            return {"error": str(e), "data": []}


akshare_tool = AKShareTool()
