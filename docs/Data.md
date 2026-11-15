# Dhan Data Engine

A Python-based historical market data engine that retrieves OHLCV data from the official DhanHQ API v2 and returns clean, Pandas-compatible DataFrames.

## Features

- Fetch historical data from DhanHQ.
- Supports daily and intraday timeframes.
- Loads authentication credentials from the project root `.env` file.
- Automatically handles intraday date-range chunking.
- Converts timestamps to `Asia/Kolkata`.
- Returns standardized OHLCV DataFrames.
- Attaches ticker and download metadata using `DataFrame.attrs`.
- Includes input validation and API error handling.

## Requirements

- Python 3.10+
- pandas
- requests
- python-dotenv

Install dependencies:

```bash
pip install pandas requests python-dotenv
```

## Project Setup

Create `Suri/.env` in the project root:

```env
DHAN_ACCESS_TOKEN=your_dhan_access_token
```

Ensure `.env` is included in `.gitignore`:

```gitignore
.env
```

## Ticker Configuration

The engine accepts a ticker dictionary containing the instrument information required by Dhan.

Example:

```python
ticker = {
    "name": "RELIANCE",
    "security_id": "2885",
    "exchange_segment": "NSE_EQ",
    "instrument": "EQUITY"
}
```

Required fields:

| Field | Description |
|---|---|
| name | Ticker symbol/name |
| security_id | Dhan security ID |
| exchange_segment | Dhan exchange segment |
| instrument | Instrument type |

Optional fields:

| Field | Description |
|---|---|
| expiry_code | Derivative expiry code |

## API Reference

### `get_data()`

The primary public function of the engine.

```python
get_data(
    ticker,
    start_date=None,
    end_date=None,
    timeframe="1d",
    default_limit=365
)
```

### Parameters

| Parameter | Type | Default | Description |
|---|---|---|---|
| ticker | dict | Required | Instrument metadata |
| start_date | str/date | None | Starting date |
| end_date | str/date | None | Ending date |
| timeframe | str | `"1d"` | Candle timeframe |
| default_limit | int | 365 | Default lookback in calendar days |

If `start_date` is omitted, the engine calculates it using `default_limit` calendar days before the end date.

If `end_date` is omitted, the current date in IST is used.

### Supported Timeframes

| Timeframe | Description |
|---|---|
| `1d` | Daily |
| `1m` | 1-minute |
| `5m` | 5-minute |
| `15m` | 15-minute |
| `25m` | 25-minute |
| `60m` | 60-minute |

## Usage

```python
from dhan_engine import get_data

ticker = {
    "name": "RELIANCE",
    "security_id": "2885",
    "exchange_segment": "NSE_EQ",
    "instrument": "EQUITY"
}

df = get_data(
    ticker=ticker,
    start_date="2026-01-01",
    end_date="2026-11-12",
    timeframe="5m"
)

print(df)
print(df.attrs)
```

## DataFrame Structure

The engine returns a Pandas DataFrame containing exactly six columns:

| Column | Description |
|---|---|
| timestamp | Candle timestamp in IST |
| open | Opening price |
| high | Highest price |
| low | Lowest price |
| close | Closing price |
| volume | Traded volume |

Example:

| timestamp | open | high | low | close | volume |
|---|---:|---:|---:|---:|---:|
| 2026-11-10 09:15 | 1450 | 1458 | 1448 | 1455 | 125000 |
| 2026-11-10 09:20 | 1455 | 1460 | 1452 | 1459 | 85000 |

*Illustrative data.*

## Metadata

Metadata is stored in `df.attrs`, keeping the actual candle columns clean.

Example:

```python
{
    "ticker": "RELIANCE",
    "security_id": "2885",
    "exchange_segment": "NSE_EQ",
    "instrument": "EQUITY",
    "timeframe": "5m",
    "start_date": "2026-01-01",
    "end_date": "2026-11-12",
    "records_received": 1000,
    "source": "DhanHQ API v2",
    "timezone": "Asia/Kolkata",
    "fetched_at": "..."
}
```

## Internal Architecture

The engine uses the following internal functions:

| Function | Responsibility |
|---|---|
| `_load_token()` | Loads the Dhan access token |
| `_parse_date()` | Parses date inputs |
| `_validate_ticker()` | Validates instrument metadata |
| `_make_session()` | Creates authenticated HTTP session |
| `_request_data()` | Sends requests to Dhan |
| `_fetch_daily()` | Fetches daily candles |
| `_fetch_intraday()` | Fetches intraday candles |
| `_format_data()` | Converts API responses into DataFrames |

Only `get_data()` is intended as the public interface.

## Important Notes

- Intraday requests are split into chunks to respect the API's documented date-range restrictions.
- Daily and intraday endpoints use different request formats.
- No artificial candles are generated.
- Duplicate timestamps are removed.
- Data is sorted chronologically.
- Authentication tokens should never be committed to version control.
- API limits and supported intervals should be verified against current Dhan documentation.

## Future Improvements

- Local historical data caching.
- Retry mechanisms and rate-limit handling.
- Batch ticker fetching.
- Incremental data updates.
- DuckDB integration.
- Automatic token refresh.
- Data source abstraction for supporting multiple brokers.

## Official Documentation

[DhanHQ Developer Documentation](https://dhanhq.co/docs/v2/)

