"""
Dhan Data Engine
----------------
Fetch historical OHLCV data from DhanHQ API v2.

Public API:
    get_data(ticker, start_date, end_date, timeframe)

Dependencies:
    pandas
    requests
    python-dotenv
"""

import logging

from pathlib import Path
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import requests

from dotenv import dotenv_values


# ============================================================
# CONFIGURATION
# ============================================================

BASE_URL = "https://api.dhan.co/v2"

IST = ZoneInfo("Asia/Kolkata")

COLUMNS = ["timestamp", "open", "high", "low", "close", "volume"]

INTRADAY_INTERVALS = {"1m": "1", "5m": "5", "15m": "15", "25m": "25", "60m": "60"}

TIMEFRAMES = {"1d": "daily", **{key: "intraday" for key in INTRADAY_INTERVALS}}

MAX_INTRADAY_DAYS = 90
REQUEST_TIMEOUT = 30
DEFAULT_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


# ============================================================
# LOGGING
# ============================================================

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger("DhanDataEngine")


# ============================================================
# INTERNAL HELPERS
# ============================================================


def _load_token(env_path=DEFAULT_ENV_PATH):
    """Load Dhan access token from the project root .env file."""

    env_path = Path(env_path).expanduser()

    if not env_path.is_file():
        raise FileNotFoundError(f".env file not found: {env_path.resolve()}")

    token = dotenv_values(env_path).get("DHAN_ACCESS_TOKEN")

    if not token:
        raise ValueError("DHAN_ACCESS_TOKEN not found in specified .env file.")

    return token


def _parse_date(value, name):
    """Convert date input into a Python date."""

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    try:
        return date.fromisoformat(str(value))
    except (ValueError, TypeError):
        raise ValueError(f"{name} must be in YYYY-MM-DD format.")


def _validate_ticker(ticker):
    """Validate and normalize ticker metadata."""

    if not isinstance(ticker, dict):
        raise TypeError("ticker must be a dictionary.")

    required = ["name", "security_id", "exchange_segment", "instrument"]
    missing = [
        key
        for key in required
        if key not in ticker or ticker[key] is None
    ]

    if missing:
        raise ValueError(f"Missing ticker fields: {missing}")

    normalized = ticker.copy()

    for field in ("name", "exchange_segment", "instrument"):
        value = normalized[field]
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"ticker['{field}'] must be a non-empty string.")
        normalized[field] = value.strip()

    security_id = normalized["security_id"]
    if isinstance(security_id, bool) or not isinstance(security_id, (str, int)):
        raise ValueError("ticker['security_id'] must be a positive numeric ID.")

    security_id = str(security_id).strip()
    if not security_id.isascii() or not security_id.isdigit() or int(security_id) <= 0:
        raise ValueError("ticker['security_id'] must be a positive numeric ID.")
    normalized["security_id"] = security_id

    if "expiry_code" in normalized:
        expiry_code = normalized["expiry_code"]
        if (
            isinstance(expiry_code, bool)
            or not isinstance(expiry_code, int)
            or expiry_code not in (0, 1, 2, 3)
        ):
            raise ValueError("ticker['expiry_code'] must be one of 0, 1, 2, or 3.")

    return normalized


def _make_session(token):
    """Create an authenticated HTTP session."""

    session = requests.Session()

    session.headers.update(
        {
            "access-token": token,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
    )

    return session


def _request_data(session, endpoint, payload):
    """Send a request to Dhan and validate its response."""

    url = f"{BASE_URL}/{endpoint}"

    response = session.post(url, json=payload, timeout=REQUEST_TIMEOUT)

    if not response.ok:
        raise RuntimeError(
            f"Dhan API error {response.status_code}: {response.text[:1000]}"
        )

    try:
        data = response.json()
    except ValueError:
        raise RuntimeError("Dhan returned an invalid JSON response.")

    if not isinstance(data, dict):
        raise RuntimeError("Unexpected Dhan API response format.")

    if data.get("status") == "failure":
        raise RuntimeError(f"Dhan API failure: {data.get('remarks', data)}")

    if isinstance(data.get("data"), dict):
        data = data["data"]

    if data.get("status") == "failure":
        raise RuntimeError(f"Dhan API failure: {data.get('remarks', data)}")

    return data


def _fetch_daily(session, ticker, start, end):
    """Fetch daily historical candles."""

    payload = {
        "securityId": ticker["security_id"],
        "exchangeSegment": ticker["exchange_segment"],
        "instrument": ticker["instrument"],
        "expiryCode": ticker.get("expiry_code", 0),
        "oi": False,
        "fromDate": start.isoformat(),
        "toDate": (end + timedelta(days=1)).isoformat(),
    }

    return _request_data(session, "charts/historical", payload)


def _fetch_intraday(session, ticker, start, end, interval):
    """Fetch intraday candles in chunks of at most 90 days."""

    responses = []
    chunk_start = start

    while chunk_start <= end:
        chunk_end = min(chunk_start + timedelta(days=MAX_INTRADAY_DAYS - 1), end)

        payload = {
            "securityId": ticker["security_id"],
            "exchangeSegment": ticker["exchange_segment"],
            "instrument": ticker["instrument"],
            "interval": interval,
            "oi": False,
            "fromDate": datetime.combine(chunk_start, datetime.min.time()).strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
            "toDate": datetime.combine(chunk_end, datetime.max.time()).strftime(
                "%Y-%m-%d %H:%M:%S"
            ),
        }

        logger.info("Fetching %s to %s", chunk_start, chunk_end)

        result = _request_data(session, "charts/intraday", payload)

        responses.append(result)

        chunk_start = chunk_end + timedelta(days=1)

    return responses


def _format_data(responses):
    """Convert Dhan's columnar response into an OHLCV DataFrame."""

    if isinstance(responses, dict):
        responses = [responses]
    elif not isinstance(responses, (list, tuple)):
        raise RuntimeError("Unexpected Dhan API response format.")

    frames = []

    for response in responses:
        if response is None:
            continue

        if not isinstance(response, dict):
            raise RuntimeError("Unexpected Dhan API response format.")

        if not response:
            continue

        required = ["timestamp", "open", "high", "low", "close", "volume"]

        missing = [key for key in required if key not in response]

        if missing:
            raise RuntimeError(f"Incomplete Dhan response. Missing: {missing}")

        for key in required:
            if not isinstance(response[key], (list, tuple)):
                raise RuntimeError(
                    f"Dhan returned an invalid '{key}' array."
                )

        lengths = {len(response[key]) for key in required}

        if len(lengths) != 1:
            raise RuntimeError("Dhan returned arrays with mismatched lengths.")

        frame = pd.DataFrame(
            {
                "timestamp": pd.to_datetime(
                    response["timestamp"], unit="s", utc=True, errors="coerce"
                ).tz_convert(IST),
                "open": response["open"],
                "high": response["high"],
                "low": response["low"],
                "close": response["close"],
                "volume": response["volume"],
            }
        )

        frames.append(frame)

    if not frames:
        return pd.DataFrame(columns=COLUMNS)

    df = pd.concat(frames, ignore_index=True)

    df = (
        df.drop_duplicates(subset="timestamp", keep="last")
        .sort_values("timestamp")
        .reset_index(drop=True)
    )

    numeric_columns = ["open", "high", "low", "close", "volume"]

    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    numeric_values = df[numeric_columns].to_numpy(dtype=float)
    valid_rows = (
        df["timestamp"].notna().to_numpy()
        & np.isfinite(numeric_values).all(axis=1)
        & (df[["open", "high", "low", "close"]].to_numpy() > 0).all(axis=1)
        & (df["volume"].to_numpy() >= 0)
        & (df["high"] >= df[["open", "low", "close"]].max(axis=1)).to_numpy()
        & (df["low"] <= df[["open", "high", "close"]].min(axis=1)).to_numpy()
    )

    rejected_rows = int((~valid_rows).sum())
    if rejected_rows:
        logger.warning("Discarded %s invalid OHLCV rows from Dhan response.", rejected_rows)

    df = df.loc[valid_rows].reset_index(drop=True)

    return df[COLUMNS]


# ============================================================
# PUBLIC FUNCTION
# ============================================================


def get_data(
    ticker,
    start_date=None,
    end_date=None,
    timeframe="1d",
    default_limit=365,
):
    """
    Fetch historical OHLCV data from Dhan.

    Parameters
    ----------
    ticker : dict
        Required:
            name
            security_id
            exchange_segment
            instrument

        Optional:
            expiry_code

    start_date : str | date | datetime, optional
        Defaults to default_limit calendar days before end_date.

    end_date : str | date | datetime, optional
        Defaults to today's date in IST.

    timeframe : str
        Supported: 1d, 1m, 5m, 15m, 25m, 60m.

    default_limit : int
        Default lookback period in calendar days.

    Returns
    -------
    pd.DataFrame
        Columns: timestamp, open, high, low, close, volume.

        Metadata is stored in df.attrs.
    """

    # 1. Validate ticker
    ticker = _validate_ticker(ticker)

    # 2. Validate timeframe
    if timeframe not in TIMEFRAMES:
        raise ValueError(
            f"Unsupported timeframe: {timeframe}. Supported: {list(TIMEFRAMES)}"
        )

    if (
        not isinstance(default_limit, int)
        or isinstance(default_limit, bool)
        or default_limit <= 0
    ):
        raise ValueError("default_limit must be a positive integer.")

    # 3. Resolve dates
    today = datetime.now(IST).date()

    if end_date is None:
        end = today
    else:
        end = _parse_date(end_date, "end_date")

    if start_date is None:
        start = end - timedelta(days=default_limit)
    else:
        start = _parse_date(start_date, "start_date")

    if start > end:
        raise ValueError("start_date cannot be after end_date.")

    if end > today:
        raise ValueError("end_date cannot be in the future.")

    # 4. Load authentication
    token = _load_token()

    session = _make_session(token)

    # 5. Fetch data
    logger.info(
        "Fetching %s (%s) | %s | %s to %s",
        ticker["name"],
        ticker["security_id"],
        timeframe,
        start,
        end,
    )

    try:
        if timeframe == "1d":
            responses = _fetch_daily(session, ticker, start, end)

        else:
            responses = _fetch_intraday(
                session, ticker, start, end, INTRADAY_INTERVALS[timeframe]
            )

        # 6. Format DataFrame
        df = _format_data(responses)

    finally:
        session.close()

    # 7. Attach metadata
    df.attrs = {
        "ticker": ticker["name"],
        "security_id": ticker["security_id"],
        "exchange_segment": ticker["exchange_segment"],
        "instrument": ticker["instrument"],
        "timeframe": timeframe,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "records_received": len(df),
        "source": "DhanHQ API v2",
        "timezone": "Asia/Kolkata",
        "fetched_at": datetime.now(IST).isoformat(),
    }

    logger.info("Received %s candles for %s", len(df), ticker["name"])

    return df


# ============================================================
# EXAMPLE USAGE
# ============================================================

# if __name__ == "__main__":

#     RELIANCE = {
#         "name": "RELIANCE",
#         "security_id": "2885",
#         "exchange_segment": "NSE_EQ",
#         "instrument": "EQUITY"
#     }

#     df = get_data(
#         ticker=RELIANCE,
#         start_date="2026-01-01",
#         end_date="2026-11-12",
#         timeframe="5m",
#     )

#     print(df)

#     print("\nMetadata:")
#     print(df.attrs)
