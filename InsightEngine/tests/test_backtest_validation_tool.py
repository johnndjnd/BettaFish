import unittest

from InsightEngine.tools.backtest_validation_tool import (
    _build_checks,
    _coerce_price_df,
    _max_drawdown,
    _t_stat,
)


class BacktestValidationToolTests(unittest.TestCase):
    def test_t_stat_for_simple_positive_series(self):
        v = _t_stat([0.01, 0.02, 0.03, 0.04, 0.05])
        self.assertIsNotNone(v)
        self.assertGreater(v, 0)

    def test_max_drawdown(self):
        mdd = _max_drawdown([0.1, -0.2, 0.05, -0.1])
        self.assertIsNotNone(mdd)
        self.assertGreaterEqual(mdd, 0)

    def test_coerce_price_df_filters_invalid_rows(self):
        df = _coerce_price_df(
            [
                {"date": "2024-01-01", "open": 10, "close": 11, "high": 11, "low": 9},
                {"date": "bad-date", "open": 10, "close": 11, "high": 11, "low": 9},
                {"date": "2024-01-03", "open": None, "close": 11, "high": 11, "low": 9},
            ]
        )
        self.assertEqual(len(df), 1)
        self.assertIn("date", df.columns)

    def test_build_checks_requires_t_stat_when_large_sample(self):
        checks = _build_checks(
            n_closed_events=40,
            min_events=20,
            mean_abnormal_market=0.01,
            min_mean_abnormal=0.0,
            hit_ratio=0.6,
            min_hit_ratio=0.52,
            t_stat_abnormal_market=2.0,
            min_t_stat=1.5,
            max_drawdown=0.2,
            max_allowed_drawdown=0.35,
            require_t_stat=True,
        )
        self.assertIn("t_stat_abnormal_market", checks)
        self.assertTrue(checks["t_stat_abnormal_market"]["passed"])


if __name__ == "__main__":
    unittest.main()
