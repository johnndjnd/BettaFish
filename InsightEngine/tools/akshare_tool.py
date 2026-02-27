"""
AKShare Tool for BettaFish
Provides financial data capabilities using akshare library.
"""

import akshare as ak
import pandas as pd
from typing import Dict, Any, Optional, List
from loguru import logger
import datetime
import numpy as np

class AKShareTool:
    """
    Wrapper for AKShare to provide stock market data, including spot prices, history, news, and financials.
    """

    def _calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate basic technical indicators: MA, RSI, MACD."""
        try:
            # Simple Moving Average
            df['MA5'] = df['close'].rolling(window=5).mean()
            df['MA20'] = df['close'].rolling(window=20).mean()
            
            # RSI (Relative Strength Index) - 14 days
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            df['RSI_14'] = 100 - (100 / (1 + rs))
            
            # MACD (Moving Average Convergence Divergence)
            exp12 = df['close'].ewm(span=12, adjust=False).mean()
            exp26 = df['close'].ewm(span=26, adjust=False).mean()
            df['MACD_DIF'] = exp12 - exp26
            df['MACD_DEA'] = df['MACD_DIF'].ewm(span=9, adjust=False).mean()
            df['MACD_HIST'] = df['MACD_DIF'] - df['MACD_DEA']
            
            # Fill NaN
            df = df.fillna(0)
            return df
        except Exception as e:
            logger.warning(f"Failed to calculate indicators: {e}")
            return df

    def get_stock_spot_info(self, symbol: str) -> Dict[str, Any]:
        """
        Get real-time (spot) data for a given stock symbol or name.
        Target: A-share stocks.
        """
        try:
            # akshare.stock_zh_a_spot_em() retrieves all spot data for A-shares
            # This might be heavy if called frequently, caching is recommended in production.
            # For now, we fetch and filter.
            logger.info(f"Fetching A-share spot data for: {symbol}")
            df = ak.stock_zh_a_spot_em()
            
            # Filter by code or name
            # Symbol might be "600519" or "贵州茅台"
            result = df[
                (df['代码'] == symbol) | 
                (df['名称'] == symbol)
            ]

            if result.empty:
                return {"error": f"Stock {symbol} not found in A-share spot data."}
            
            # Convert the first row to a dict
            row = result.iloc[0].to_dict()
            
            # Clean up keys for better readability
            data = {
                "code": row.get('代码'),
                "name": row.get('名称'),
                "price": row.get('最新价'),
                "change_percent": row.get('涨跌幅'),
                "change_amount": row.get('涨跌额'),
                "volume": row.get('成交量'),
                "turnover": row.get('成交额'),
                "amplitude": row.get('振幅'),
                "high": row.get('最高'),
                "low": row.get('最低'),
                "open": row.get('今开'),
                "close": row.get('昨收'),
                "pe_ratio": row.get('市盈率-动态'),
                "pb_ratio": row.get('市净率'),
                "market_cap": row.get('总市值'), # Added market cap
                "circulating_market_cap": row.get('流通市值'),
                "turnover_rate": row.get('换手率'),
                "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S") # Timestamp of fetch
            }
            
            # Format as content string for LLM
            data['content'] = (
                f"【股票实时行情】{data['name']} ({data['code']})\n"
                f"时间: {data['date']}\n"
                f"最新价: {data['price']} (涨跌幅: {data['change_percent']}%, 涨跌额: {data['change_amount']})\n"
                f"开盘: {data['open']}, 昨收: {data['close']}\n"
                f"最高: {data['high']}, 最低: {data['low']}\n"
                f"成交量: {data['volume']}, 成交额: {data['turnover']}\n"
                f"振幅: {data['amplitude']}%, 换手率: {data['turnover_rate']}%\n"
                f"PE(动): {data['pe_ratio']}, PB: {data['pb_ratio']}\n"
                f"总市值: {data['market_cap']}"
            )
            
            return data

        except Exception as e:
            logger.error(f"Error fetching stock data via AKShare: {e}")
            return {"error": str(e), "content": f"Error fetching stock data: {e}"}

    def get_stock_news(self, symbol: str) -> List[Dict]:
        """Fetch latest stock news (EastMoney)"""
        try:
            logger.info(f"Fetching news for {symbol}")
            # Ensure symbol is code
            if not symbol.isdigit():
                 spot_info = self.get_stock_spot_info(symbol)
                 if "code" in spot_info: symbol = spot_info["code"]
                 else: return []

            # Use ak.stock_news_em(symbol="300059")
            news_df = ak.stock_news_em(symbol=symbol)
            if news_df.empty: return []
            
            # Keep top 10 news
            news = news_df.head(10).to_dict(orient='records')
            # '发布时间', '新闻标题', '新闻内容', '文章来源', '文章链接'
            formatted_news = []
            for item in news:
                formatted_news.append({
                    "title": item.get('新闻标题'),
                    "content": item.get('新闻内容'),
                    "time": item.get('发布时间'),
                    "url": item.get('文章链接'),
                    "source": item.get('文章来源')
                })
            return formatted_news
        except Exception as e:
            logger.error(f"Error fetching news: {e}")
            return []

    def get_market_sentiment_index(self) -> str:
        """
        Get overall market sentiment index (Fear & Greed equivalent for A-share).
        """
        try:
            # ak.stock_zh_index_spot() returns all indices
            df = ak.stock_zh_index_spot()
            
            summary = "### 市场整体概况 (Market Overview)\n"
            # Filter for key indices
            targets = ["上证指数", "深证成指", "创业板指"]
            
            count = 0
            avg_change = 0
            
            for name in targets:
                row = df[df['名称'] == name]
                if not row.empty:
                    change = row.iloc[0]['涨跌幅']
                    price = row.iloc[0]['最新价']
                    summary += f"- **{name}**: {price} ({change}%)\n"
                    avg_change += float(change)
                    count += 1
            
            mood = "震荡/中性"
            if count > 0:
                avg = avg_change / count
                if avg > 1.0: mood = "强烈看涨 (Bullish)"
                elif avg > 0.3: mood = "温和看涨 (Mildly Bullish)"
                elif avg < -1.0: mood = "强烈看跌 (Bearish)"
                elif avg < -0.3: mood = "温和看跌 (Mildly Bearish)"
            
            summary += f"\n**市场情绪**: {mood}\n"
            return summary
        except Exception as e:
            return f"无法获取市场指数: {e}"

    def get_market_overview(self, symbol: str) -> str:
        """
        Combine spot, news, financials, fund flow, and sector info into one large context string.
        """
        try:
            spot = self.get_stock_spot_info(symbol)
            if "error" in spot: return spot.get("content", "Error")
            
            code = spot.get("code")
            name = spot.get("name")
            
            # 1. Market Context
            market_sentiment = self.get_market_sentiment_index()
            
            # Parallel fetching (conceptually)
            news = self.get_stock_news(code)
            financials = self.get_financial_reports(code)
            fund_flow = self.get_stock_fund_flow(code)
            sector_info = self.get_stock_sector_info(code)
            
            # Format News
            news_str = "### 最近新闻 (News)\n"
            if news:
                for n in news[:3]:
                    news_str += f"- [{n['time']}] {n['title']}\n"
            else:
                news_str += "暂无最近新闻\n"
            
            # Format Fund Flow
            fund_str = "### 资金流向 (Money Flow)\n" + fund_flow
            
            # Format Sector
            sector_str = "### 所属板块 (Sector)\n" + sector_info
            
            # Combine
            full_report = (
                f"{market_sentiment}\n\n"
                f"{spot.get('content', '')}\n\n"
                f"{sector_str}\n\n"
                f"{fund_str}\n\n"
                f"{financials}\n\n"
                f"{news_str}"
            )
            return full_report
        except Exception as e:
            return f"获取市场概况时出错: {str(e)}"

    def get_market_sentiment_index(self) -> str:
        """
        Get overall market sentiment index (Fear & Greed equivalent for A-share).
        Uses broad market indices: Shanghai Composite, Shenzhen Component, and sector performance.
        """
        try:
            # Get main indices
            sh_index = ak.stock_zh_index_spot_em(symbol="上证指数")
            sz_index = ak.stock_zh_index_spot_em(symbol="深证成指")
            cy_index = ak.stock_zh_index_spot_em(symbol="创业板指")
            
            summary = "### 市场整体概况 (Market Overview)\n"
            for name, df in [("上证指数", sh_index), ("深证成指", sz_index), ("创业板指", cy_index)]:
                if not df.empty:
                    row = df.iloc[0]
                    change = row['涨跌幅']
                    price = row['最新价']
                    summary += f"- **{name}**: {price} ({change}%)\n"
            
            # Simple interpretation
            avg_change = 0
            count = 0
            if not sh_index.empty: avg_change += float(sh_index.iloc[0]['涨跌幅']); count += 1
            if not sz_index.empty: avg_change += float(sz_index.iloc[0]['涨跌幅']); count += 1
                
            mood = "震荡/中性"
            if count > 0:
                avg = avg_change / count
                if avg > 1.0: mood = "强烈看涨 (Bullish)"
                elif avg > 0.3: mood = "温和看涨 (Mildly Bullish)"
                elif avg < -1.0: mood = "强烈看跌 (Bearish)"
                elif avg < -0.3: mood = "温和看跌 (Mildly Bearish)"
            
            summary += f"\n**市场情绪**: {mood}\n"
            return summary
        except Exception as e:
            return f"无法获取市场指数: {e}"

    def get_stock_fund_flow(self, symbol: str) -> str:
        """Fetch individual stock fund flow (Main/Retail/Super Large/Large/Medium/Small orders)"""
        try:
            # Ensure symbol is code
            if not symbol.isdigit():
                spot_info = self.get_stock_spot_info(symbol)
                if "code" in spot_info:
                    symbol = spot_info["code"]
                else: 
                    return "无法获取资金流向: 股票代码未找到"
            
            # ak.stock_individual_fund_flow(stock="000001", market="sz")
            # Logic to determine market
            market = "sh" if symbol.startswith("6") else "sz"
            
            # Fetch data (Recent 5 days)
            df = ak.stock_individual_fund_flow(stock=symbol, market=market)
            
            if df.empty: return "暂无资金流向数据"
            
            # Columns are usually: 日期, 收盘价, 涨跌幅, 主力净流入-净额, 主力净流入-净占比...
            # We want '日期', '主力净流入-净额', '主力净流入-净占比'
            target_cols = ['日期', '主力净流入-净额', '主力净流入-净占比']
            avail_cols = [c for c in target_cols if c in df.columns]
            
            recent = df[avail_cols].tail(5).iloc[::-1]
            
            # Convert large numbers
            def format_money(val):
                try:
                    v = float(val)
                    if abs(v) > 100000000: return f"{v/100000000:.2f}亿"
                    if abs(v) > 10000: return f"{v/10000:.2f}万"
                    return f"{v:.2f}"
                except: return str(val)

            if '主力净流入-净额' in recent.columns:
                recent['主力净流入-净额'] = recent['主力净流入-净额'].apply(format_money)
            
            return recent.to_markdown(index=False)
        except Exception as e:
            # logger.warning(f"Error fetching fund flow: {e}")
            return "暂无资金流向数据"

    def get_stock_sector_info(self, symbol: str) -> str:
        """Find which sector the stock belongs to."""
        try:
            # stock_individual_info_em(symbol="000001")
            info_df = ak.stock_individual_info_em(symbol=symbol)
            if info_df.empty: return "未知板块"
            
            # info_df has 'item', 'value' columns
            # finding item == '行业'
            industry_row = info_df[info_df['item'] == '行业板块']
            if industry_row.empty:
                 industry_row = info_df[info_df['item'] == '行业']
            
            if not industry_row.empty:
                industry = industry_row['value'].values[0]
                return f"所属行业: **{industry}**"
            return "未知板块"
        except Exception as e:
            return f"获取板块信息失败"
            
    def get_financial_reports(self, symbol: str) -> str:
        """Fetch basic financial indicators (Revenue, Net Profit)"""
        try:
             # Ensure symbol is code
            if not symbol.isdigit():
                 spot_info = self.get_stock_spot_info(symbol)
                 if "code" in spot_info: symbol = spot_info["code"]
                 else: return "无法获取财务数据: 股票代码未找到"
            
            # ak.stock_financial_abstract(symbol="000001")
            fin_df = ak.stock_financial_abstract(symbol=symbol)
            if fin_df.empty: return "暂无财务摘要数据"
            
            # Take latest 4 periods (1 year)
            latest = fin_df.head(4)
            # Format as markdown table
            return f"### {symbol} 近期财务摘要\n" + latest.to_markdown(index=False)
        except Exception as e:
            logger.error(f"Error fetching financials: {e}")
            return "获取财务数据失败"

    def get_stock_daily_history(self, symbol: str, start_date: str, end_date: str) -> Dict[str, Any]:
        """
        Get daily historical data.
        Returns a dictionary with 'data' list and a 'content' summary string.
        """
        try:
            # Need to ensure symbol is the code. 
            # If input is name, we need to resolve it first (can use spot info).
            if not symbol.isdigit():
                 spot_info = self.get_stock_spot_info(symbol)
                 if "code" in spot_info:
                     symbol = spot_info["code"]
                 else:
                     return {"error": f"Could not resolve stock code for {symbol}", "content": f"Could not resolve stock code for {symbol}"}

            logger.info(f"Fetching history for {symbol} from {start_date} to {end_date}")
            df = ak.stock_zh_a_hist(symbol=symbol, period="daily", start_date=start_date.replace("-", ""), end_date=end_date.replace("-", ""), adjust="qfq")
            
            if df.empty:
                return {"data": [], "content": f"No historical data found for {symbol} between {start_date} and {end_date}."}

            # Clean up logic: Calculate Indicators
            df = self._calculate_indicators(df)
            
            # Format numbers to simpler formats
            pd.options.display.float_format = '{:.2f}'.format
            
            # Convert to list of dicts
            # Rename columns to English for consistency
            df_export = df.rename(columns={
                "日期": "date",
                "开盘": "open",
                "收盘": "close",
                "最高": "high",
                "最低": "low",
                "成交量": "volume",
                "成交额": "turnover",
                "振幅": "amplitude",
                "涨跌幅": "change_percent",
                "涨跌额": "change_amount",
                "换手率": "turnover_rate"
            })
            
            records = df_export.to_dict(orient="records")
            
            # Create a summary string with recent data
            # Provide last 10 days of detailed data including indicators
            recent_df = df_export.tail(15).iloc[::-1] # Reverse to show latest first
            
            col_order = ['date', 'close', 'change_percent', 'volume', 'MA5', 'MA20', 'RSI_14', 'MACD_DIF', 'MACD_DEA']
            # Ensure columns exist
            avail_cols = [c for c in col_order if c in recent_df.columns]
            
            csv_like = recent_df[avail_cols].to_markdown(index=False)
            
            trend_summary = "Technical Analysis Summary:\n"
            last_row = df_export.iloc[-1]
            if last_row['close'] > last_row['MA20']: trend_summary += "- Price is above 20-day MA (Bullish Trend).\n"
            else: trend_summary += "- Price is below 20-day MA (Bearish Trend).\n"
            
            if last_row['RSI_14'] > 70: trend_summary += "- RSI > 70 (Overbought).\n"
            elif last_row['RSI_14'] < 30: trend_summary += "- RSI < 30 (Oversold).\n"
            
            if last_row['MACD_DIF'] > last_row['MACD_DEA']: trend_summary += "- MACD > Signal (Bullish Momentum).\n"
            else: trend_summary += "- MACD < Signal (Bearish Momentum).\n"
            
            return {"data": records, "content": f"Historical Data for {symbol} ({start_date} to {end_date}):\n\n{trend_summary}\n\nRecent Data Table:\n{csv_like}"}

        except Exception as e:
            logger.error(f"Error fetching history: {e}")
            return {"error": str(e), "content": f"Error fetching history: {e}"}

akshare_tool = AKShareTool()
