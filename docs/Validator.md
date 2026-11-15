# Data Validator

`core/Validator.py` validates and cleans OHLCV DataFrames returned by the Data engine.

## Usage

```python
from Core.Data import get_data
from Core.Validator import validate_data

df = get_data(ticker, start_date="2026-01-01", end_date="2026-11-12", timeframe="5m")
clean_df = validate_data(df)
```

## Intraday session schedule

When `market_close` is omitted, the validator expects a regular 09:15–15:30 session. For NSE equity instruments whose ticker is in the project’s F&O ticker list, it uses a 15:15 continuous-session close from August 3, 2026, when the NSE Closing Auction Session took effect. Expected candles are complete interval candles only; the validator does not invent partial or missing candles.

Pass an explicit `market_close` to override automatic session timing for the whole input DataFrame. For data spanning the schedule change, leave it omitted so the validator can apply the date-aware close.

## Validation behavior

- Invalid timestamps, non-numeric or non-finite OHLCV values, invalid prices, OHLC inconsistencies, and negative volume are removed.
- Duplicate timestamps are reduced to the last row, and remaining rows are sorted chronologically.
- Missing expected intraday candles are reported and are not filled with artificial data.
- Saturday and Sunday rows are removed by design, including rows from special weekend trading sessions.

The resulting DataFrame retains its metadata and includes validation counts and status in `df.attrs`.
