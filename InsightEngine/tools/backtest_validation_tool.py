"""
Event-study validation tool for directional claims.

Default engine is vectorized event-study (not Backtrader).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd


@dataclass
class BacktestResult:
    passed: bool
    valid_for_decision: bool
    decision_reason: str
    n_events: int
    n_closed_events: int
    used_event_dates: List[str]
    event_intensity_by_date: Dict[str, int] = field(default_factory=dict)
    mean_event_return: Optional[float] = None
    median_event_return: Optional[float] = None
    mean_abnormal_market: Optional[float] = None
    mean_abnormal_sector: Optional[float] = None
    hit_ratio: Optional[float] = None
    expectancy: Optional[float] = None
    t_stat_abnormal_market: Optional[float] = None
    max_drawdown: Optional[float] = None
    checks: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    error: Optional[str] = None

    # Compatibility fields (legacy callers may still read these keys).
    sharpe_ratio: Optional[float] = None
    win_rate: Optional[float] = None
    n_trades: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "passed": self.passed,
            "valid_for_decision": self.valid_for_decision,
            "decision_reason": self.decision_reason,
            "n_events": self.n_events,
            "n_closed_events": self.n_closed_events,
            "used_event_dates": self.used_event_dates,
            "event_intensity_by_date": self.event_intensity_by_date,
            "mean_event_return": self.mean_event_return,
            "median_event_return": self.median_event_return,
            "mean_abnormal_market": self.mean_abnormal_market,
            "mean_abnormal_sector": self.mean_abnormal_sector,
            "hit_ratio": self.hit_ratio,
            "expectancy": self.expectancy,
            "t_stat_abnormal_market": self.t_stat_abnormal_market,
            "max_drawdown": self.max_drawdown,
            "checks": self.checks,
            "error": self.error,
            "sharpe_ratio": self.sharpe_ratio,
            "win_rate": self.win_rate,
            "n_trades": self.n_trades,
        }


def _extract_datetime(d: Any) -> Optional[datetime]:
    if d is None:
        return None
    if isinstance(d, datetime):
        return d
    if isinstance(d, date):
        return datetime.combine(d, datetime.min.time())
    if isinstance(d, str):
        s = d.strip()
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
            try:
                return datetime.strptime(s[:len(fmt)], fmt)
            except Exception:
                continue
        m = re.match(r"^\s*(\d{4}-\d{2}-\d{2})", s)
        if m:
            return datetime.strptime(m.group(1), "%Y-%m-%d")
    return None


def _is_after_market_close(dt: datetime, close_hour: int = 15) -> bool:
    return (dt.hour, dt.minute, dt.second) >= (close_hour, 0, 0)


def _coerce_price_df(records: List[Dict[str, Any]]) -> pd.DataFrame:
    if not records:
        return pd.DataFrame()
    df = pd.DataFrame(records)
    if "date" not in df.columns:
        return pd.DataFrame()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    for col in ("open", "close", "high", "low"):
        if col not in df.columns:
            return pd.DataFrame()
        df[col] = pd.to_numeric(df[col], errors="coerce")
    if "volume" in df.columns:
        df["volume"] = pd.to_numeric(df["volume"], errors="coerce")
    df = df.dropna(subset=["date", "open", "close"]).sort_values("date").reset_index(drop=True)
    return df


def _series_return(df: pd.DataFrame, entry_idx: int, exit_idx: int) -> Optional[float]:
    if entry_idx < 0 or exit_idx < 0 or exit_idx >= len(df):
        return None
    entry_open = df.iloc[entry_idx]["open"]
    exit_close = df.iloc[exit_idx]["close"]
    if pd.isna(entry_open) or pd.isna(exit_close) or float(entry_open) <= 0:
        return None
    return float(exit_close) / float(entry_open) - 1.0


def _t_stat(values: List[float]) -> Optional[float]:
    if len(values) < 2:
        return None
    s = pd.Series(values).dropna()
    n = len(s)
    if n < 2:
        return None
    std = float(s.std(ddof=1))
    if std <= 0:
        return None
    return float(s.mean()) / (std / math.sqrt(n))


def _max_drawdown(returns: List[float]) -> Optional[float]:
    if not returns:
        return None
    equity = (1.0 + pd.Series(returns)).cumprod()
    peak = equity.cummax()
    dd = (equity / peak) - 1.0
    return abs(float(dd.min()))


def _build_checks(
    n_closed_events: int,
    min_events: int,
    mean_abnormal_market: Optional[float],
    min_mean_abnormal: float,
    hit_ratio: Optional[float],
    min_hit_ratio: float,
    t_stat_abnormal_market: Optional[float],
    min_t_stat: float,
    max_drawdown: Optional[float],
    max_allowed_drawdown: float,
    require_t_stat: bool,
) -> Dict[str, Dict[str, Any]]:
    checks: Dict[str, Dict[str, Any]] = {}
    checks["min_events"] = {
        "actual": n_closed_events,
        "threshold": min_events,
        "passed": n_closed_events >= min_events,
    }
    checks["mean_abnormal_market"] = {
        "actual": mean_abnormal_market,
        "threshold": min_mean_abnormal,
        "passed": (mean_abnormal_market is not None and mean_abnormal_market >= min_mean_abnormal),
    }
    checks["hit_ratio"] = {
        "actual": hit_ratio,
        "threshold": min_hit_ratio,
        "passed": (hit_ratio is not None and hit_ratio >= min_hit_ratio),
    }
    checks["max_drawdown"] = {
        "actual": max_drawdown,
        "threshold": max_allowed_drawdown,
        "passed": (max_drawdown is not None and max_drawdown <= max_allowed_drawdown),
    }
    if require_t_stat:
        checks["t_stat_abnormal_market"] = {
            "actual": t_stat_abnormal_market,
            "threshold": min_t_stat,
            "passed": (t_stat_abnormal_market is not None and t_stat_abnormal_market >= min_t_stat),
        }
    return checks


def _sector_benchmark_symbol(industry_name: Optional[str]) -> Optional[str]:
    if not industry_name:
        return None
    mapping = {
        "银行": "sh000947",
        "证券": "sh000849",
        "保险": "sh000991",
        "医药": "sh000037",
        "食品饮料": "sh000807",
        "半导体": "sh000995",
        "电子": "sz399812",
        "新能源": "sz399976",
    }
    for k, v in mapping.items():
        if k in industry_name:
            return v
    return None


def validate_event_prediction_with_backtest(
    stock_name_or_code: str,
    event_keyword: str,
    lookback_years: int = 10,
    hold_days: int = 20,
    max_events: int = 120,
    db_limit_per_table: int = 200,
    min_events: int = 20,
    min_mean_abnormal: float = 0.0,
    min_hit_ratio: float = 0.52,
    min_t_stat: float = 1.5,
    max_allowed_drawdown: float = 0.35,
    large_sample_t_stat_threshold: int = 30,
    force_entry_delay_days: int = 1,
) -> BacktestResult:
    """
    Validate directional claim with vectorized event-study.

    Rules:
    - Entry uses T+1 by default to avoid look-ahead.
    - Event intensity keeps same-day event count.
    - Primary benchmark is CSI300 (sh000300), optional sector benchmark.
    """
    try:
        stock_name_or_code = str(stock_name_or_code or "").strip()
        event_keyword = str(event_keyword or "").strip()
        if not stock_name_or_code or not event_keyword:
            return BacktestResult(
                passed=False,
                valid_for_decision=False,
                decision_reason="missing stock_name_or_code or event_keyword",
                n_events=0,
                n_closed_events=0,
                used_event_dates=[],
                error="missing stock_name_or_code or event_keyword",
            )

        from .akshare_tool import akshare_tool
        from .search import MediaCrawlerDB

        end_dt = date.today()
        start_dt = end_dt - timedelta(days=int(lookback_years * 365.25))
        start_date_str = start_dt.strftime("%Y-%m-%d")
        end_date_str = end_dt.strftime("%Y-%m-%d")

        db = MediaCrawlerDB()
        topic = f"{stock_name_or_code} {event_keyword}".strip()
        db_resp = db.search_topic_by_date(
            topic=topic,
            start_date=start_date_str,
            end_date=end_date_str,
            limit_per_table=db_limit_per_table,
        )
        raw_times = [_extract_datetime(getattr(r, "publish_time", None)) for r in (db_resp.results or [])]
        raw_times = [x for x in raw_times if x is not None]
        if not raw_times:
            return BacktestResult(
                passed=False,
                valid_for_decision=False,
                decision_reason="no event dates found in DB",
                n_events=0,
                n_closed_events=0,
                used_event_dates=[],
                error="no event dates found in DB",
            )

        event_intensity: Dict[str, int] = {}
        aligned_event_dates: List[str] = []
        for dt in raw_times:
            # Avoid look-ahead: always at least T+1. If event is after close, still next trading day by calendar shift.
            delay = max(1, int(force_entry_delay_days))
            if _is_after_market_close(dt):
                delay = max(delay, 1)
            signal_day = (dt + timedelta(days=delay)).date().strftime("%Y-%m-%d")
            aligned_event_dates.append(signal_day)
            event_intensity[signal_day] = event_intensity.get(signal_day, 0) + 1

        used_event_dates = sorted(event_intensity.keys())[-max_events:]
        if not used_event_dates:
            return BacktestResult(
                passed=False,
                valid_for_decision=False,
                decision_reason="no aligned events after look-ahead adjustment",
                n_events=0,
                n_closed_events=0,
                used_event_dates=[],
                error="no aligned events",
            )
        used_intensity = {d: event_intensity[d] for d in used_event_dates}

        stock_hist = akshare_tool.get_stock_daily_history(
            symbol=stock_name_or_code,
            start_date=start_date_str.replace("-", ""),
            end_date=end_date_str.replace("-", ""),
        )
        stock_df = _coerce_price_df(stock_hist.get("data") or [])
        if stock_df.empty:
            return BacktestResult(
                passed=False,
                valid_for_decision=False,
                decision_reason="empty stock history",
                n_events=len(used_event_dates),
                n_closed_events=0,
                used_event_dates=used_event_dates,
                event_intensity_by_date=used_intensity,
                error="empty stock history",
            )
        stock_df["date_key"] = stock_df["date"].dt.strftime("%Y-%m-%d")
        idx_by_date = {d: i for i, d in enumerate(stock_df["date_key"].tolist())}

        market_hist = akshare_tool.get_index_daily_history("sh000300", start_date_str, end_date_str)
        market_df = _coerce_price_df(market_hist.get("data") or [])
        market_df["date_key"] = market_df["date"].dt.strftime("%Y-%m-%d") if not market_df.empty else []
        market_idx_by_date = {d: i for i, d in enumerate(market_df["date_key"].tolist())} if not market_df.empty else {}

        sector_df = pd.DataFrame()
        sector_idx_by_date: Dict[str, int] = {}
        try:
            import akshare as ak

            info_df = ak.stock_individual_info_em(symbol=akshare_tool._resolve_stock_code(stock_name_or_code) or stock_name_or_code)
            industry = None
            if info_df is not None and not info_df.empty:
                cand = info_df[info_df["item"].astype(str).str.contains("行业", na=False)]
                if not cand.empty:
                    industry = str(cand.iloc[0]["value"])
            sector_symbol = _sector_benchmark_symbol(industry)
            if sector_symbol:
                sector_hist = akshare_tool.get_index_daily_history(sector_symbol, start_date_str, end_date_str)
                sector_df = _coerce_price_df(sector_hist.get("data") or [])
                if not sector_df.empty:
                    sector_df["date_key"] = sector_df["date"].dt.strftime("%Y-%m-%d")
                    sector_idx_by_date = {d: i for i, d in enumerate(sector_df["date_key"].tolist())}
        except Exception:
            sector_df = pd.DataFrame()
            sector_idx_by_date = {}

        event_returns: List[float] = []
        abnormal_market: List[float] = []
        abnormal_sector: List[float] = []

        for event_day in used_event_dates:
            event_i = idx_by_date.get(event_day)
            if event_i is None:
                continue
            entry_i = event_i + 1
            exit_i = entry_i + int(hold_days) - 1
            if exit_i >= len(stock_df):
                continue

            r_stock = _series_return(stock_df, entry_i, exit_i)
            if r_stock is None:
                continue
            event_returns.append(r_stock)

            m_event_i = market_idx_by_date.get(event_day)
            if m_event_i is not None:
                m_entry_i = m_event_i + 1
                m_exit_i = m_entry_i + int(hold_days) - 1
                r_market = _series_return(market_df, m_entry_i, m_exit_i) if not market_df.empty else None
                if r_market is not None:
                    abnormal_market.append(r_stock - r_market)

            s_event_i = sector_idx_by_date.get(event_day)
            if s_event_i is not None and not sector_df.empty:
                s_entry_i = s_event_i + 1
                s_exit_i = s_entry_i + int(hold_days) - 1
                r_sector = _series_return(sector_df, s_entry_i, s_exit_i)
                if r_sector is not None:
                    abnormal_sector.append(r_stock - r_sector)

        n_closed = len(event_returns)
        if n_closed < min_events:
            checks = _build_checks(
                n_closed_events=n_closed,
                min_events=min_events,
                mean_abnormal_market=None,
                min_mean_abnormal=min_mean_abnormal,
                hit_ratio=None,
                min_hit_ratio=min_hit_ratio,
                t_stat_abnormal_market=None,
                min_t_stat=min_t_stat,
                max_drawdown=None,
                max_allowed_drawdown=max_allowed_drawdown,
                require_t_stat=False,
            )
            return BacktestResult(
                passed=False,
                valid_for_decision=False,
                decision_reason=f"insufficient sample: closed_events={n_closed} < min_events={min_events}",
                n_events=len(used_event_dates),
                n_closed_events=n_closed,
                used_event_dates=used_event_dates,
                event_intensity_by_date=used_intensity,
                checks=checks,
                error="insufficient sample",
                win_rate=None,
                n_trades=n_closed,
            )

        s_event = pd.Series(event_returns)
        mean_event_return = float(s_event.mean()) if not s_event.empty else None
        median_event_return = float(s_event.median()) if not s_event.empty else None
        hit_ratio = float((s_event > 0).mean()) if not s_event.empty else None
        pos = s_event[s_event > 0]
        neg = s_event[s_event <= 0]
        expectancy = float(pos.mean() * len(pos) / n_closed + neg.mean() * len(neg) / n_closed) if n_closed else None

        mean_abnormal_market = float(pd.Series(abnormal_market).mean()) if abnormal_market else None
        mean_abnormal_sector = float(pd.Series(abnormal_sector).mean()) if abnormal_sector else None
        t_stat_market = _t_stat(abnormal_market)
        mdd = _max_drawdown(event_returns)

        require_t_stat = n_closed >= large_sample_t_stat_threshold
        checks = _build_checks(
            n_closed_events=n_closed,
            min_events=min_events,
            mean_abnormal_market=mean_abnormal_market,
            min_mean_abnormal=min_mean_abnormal,
            hit_ratio=hit_ratio,
            min_hit_ratio=min_hit_ratio,
            t_stat_abnormal_market=t_stat_market,
            min_t_stat=min_t_stat,
            max_drawdown=mdd,
            max_allowed_drawdown=max_allowed_drawdown,
            require_t_stat=require_t_stat,
        )
        passed = all(item["passed"] for item in checks.values())
        reason = "all checks passed" if passed else "failed checks: " + ",".join(k for k, v in checks.items() if not v["passed"])

        return BacktestResult(
            passed=passed,
            valid_for_decision=True,
            decision_reason=reason,
            n_events=len(used_event_dates),
            n_closed_events=n_closed,
            used_event_dates=used_event_dates,
            event_intensity_by_date=used_intensity,
            mean_event_return=mean_event_return,
            median_event_return=median_event_return,
            mean_abnormal_market=mean_abnormal_market,
            mean_abnormal_sector=mean_abnormal_sector,
            hit_ratio=hit_ratio,
            expectancy=expectancy,
            t_stat_abnormal_market=t_stat_market,
            max_drawdown=mdd,
            checks=checks,
            win_rate=hit_ratio,
            n_trades=n_closed,
        )
    except Exception as e:
        return BacktestResult(
            passed=False,
            valid_for_decision=False,
            decision_reason=f"backtest tool exception: {e}",
            n_events=0,
            n_closed_events=0,
            used_event_dates=[],
            error=f"backtest tool exception: {e}",
        )
