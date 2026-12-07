"""Open a native chart using deterministic, synthetic OHLCV and indicators."""

from __future__ import annotations

import multiprocessing
import sys
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from Core.Chart import Chart


def make_fake_data(count: int = 240) -> pd.DataFrame:
    """Create repeatable 5-minute OHLCV candles across IST market sessions."""
    rng = np.random.default_rng(20261206)
    session_size = 75
    sessions_needed = (count + session_size - 1) // session_size
    dates = pd.bdate_range("2026-12-01", periods=sessions_needed)
    timestamps = pd.DatetimeIndex([], tz="Asia/Kolkata")
    for date in dates:
        session = pd.date_range(
            date.strftime("%Y-%m-%d") + " 09:15",
            periods=session_size,
            freq="5min",
            tz="Asia/Kolkata",
        )
        timestamps = timestamps.append(session)
    timestamps = timestamps[:count]
    close = 24_800 + np.cumsum(rng.normal(0.0, 11.0, count))
    open_price = np.r_[close[0] - 4.0, close[:-1]]
    high = np.maximum(open_price, close) + rng.uniform(1.0, 8.0, count)
    low = np.minimum(open_price, close) - rng.uniform(1.0, 8.0, count)
    frame = pd.DataFrame(
        {
            "timestamp": timestamps,
            "open": open_price.round(2),
            "high": high.round(2),
            "low": low.round(2),
            "close": close.round(2),
            "volume": rng.integers(20_000, 180_000, count),
        }
    )
    frame.attrs.update(
        ticker="NIFTY 5 Minute",
        timeframe="5m",
        timezone="Asia/Kolkata",
        source="Synthetic demonstration data",
    )
    return frame


def main() -> None:
    candles = make_fake_data()
    chart = Chart(
        candles,
        title="NIFTY 5 Minute",
        width=1400,
        height=900,
        auto_scale=True,
    )

    times = pd.DatetimeIndex(candles["timestamp"])
    chart.add_indicator(
        "SMA 20",
        pd.Series(
            candles["close"].rolling(20, min_periods=1).mean().to_numpy(),
            index=times,
        ),
        pane="main",
        style="line",
        color="#00FF88",
        width=2,
    )

    rsi_values = 50.0 + 31.0 * np.sin(np.linspace(0.0, 7.0 * np.pi, len(candles)))
    chart.add_indicator(
        "RSI",
        pd.Series(rsi_values, index=times),
        pane="rsi",
        style="line",
        color="#FFA500",
    )
    chart.add_indicator(
        "Volume",
        pd.Series(candles["volume"].to_numpy(), index=times),
        pane="volume",
        style="histogram",
        color="#42A5F5",
    )

    chart.show(block=False)
    print("Chart is running in its own process; the research script continues.")


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
