
# ============================================================
# DATA VALIDATION ENGINE
# ============================================================

import numpy as np
import pandas as pd
from datetime import date, datetime

from .Data import COLUMNS, INTRADAY_INTERVALS, IST, TIMEFRAMES
from .Ticker import Ticker


CAS_EFFECTIVE_DATE = date(2026, 8, 3)


def _session_close_for_date(trading_date, regular_close, automatic_cas_close, cas_eligible):
    if (
        automatic_cas_close
        and cas_eligible
        and trading_date >= CAS_EFFECTIVE_DATE
    ):
        return "15:15"
    return regular_close


def _expected_intraday_timestamps(trading_date, interval, market_open, market_close):
    start = pd.Timestamp(f"{trading_date} {market_open}", tz=IST)
    end = pd.Timestamp(f"{trading_date} {market_close}", tz=IST)
    expected = pd.date_range(
        start=start,
        end=end,
        freq=f"{interval}min",
        inclusive="left",
    )
    # Validate only complete candles; do not invent a partial final candle.
    return expected[expected + pd.Timedelta(minutes=interval) <= end]

def validate_data(
    df,
    timeframe=None,
    remove_zero_volume=False,
    market_open="09:15",
    market_close=None,
):
    """
    Validate and clean OHLCV data.

    Parameters
    ----------
    df : pd.DataFrame
        OHLCV DataFrame returned by get_data().

    timeframe : str, optional
        1d, 1m, 5m, 15m, 25m, 60m.
        Automatically inferred from df.attrs if omitted.

    remove_zero_volume : bool
        Whether to remove candles with zero volume.
        Default: False.

    market_open : str
        Regular trading session start.

    market_close : str, optional
        Explicit regular trading session end. If omitted, defaults to 15:30
        and automatically uses 15:15 for CAS-eligible NSE F&O stocks from
        2026-08-03.

    Returns
    -------
    pd.DataFrame
        Corrected DataFrame with original metadata preserved.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if not isinstance(remove_zero_volume, bool):
        raise TypeError("remove_zero_volume must be a boolean.")

    if df.columns.has_duplicates:
        raise ValueError("Input DataFrame must not contain duplicate columns.")

    required = [
        "timestamp",
        "open",
        "high",
        "low",
        "close",
        "volume"
    ]

    missing_columns = [
        col for col in required
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    if df.empty:
        print("[VALIDATION] DataFrame is empty.")
        return df.copy()

    # --------------------------------------------------------
    # INITIALIZATION
    # --------------------------------------------------------

    original = df.copy().reset_index(drop=True)
    attrs = df.attrs.copy()

    initial_count = len(original)

    if timeframe is None:
        timeframe = attrs.get("timeframe")

    if not isinstance(timeframe, str) or timeframe not in TIMEFRAMES:
        raise ValueError(
            "Cannot determine timeframe. "
            "Pass timeframe explicitly or set df.attrs['timeframe']."
        )

    if timeframe != "1d":
        automatic_cas_close = market_close is None
        regular_close = "15:30" if automatic_cas_close else market_close
        if not isinstance(market_open, str) or not isinstance(regular_close, str):
            raise TypeError("market_open and market_close must be HH:MM strings.")
        try:
            open_clock = datetime.strptime(market_open, "%H:%M").time()
            close_clock = datetime.strptime(regular_close, "%H:%M").time()
        except ValueError as exc:
            raise ValueError("market_open and market_close must use HH:MM format.") from exc
        if open_clock >= close_clock:
            raise ValueError("market_open must be earlier than market_close.")

        cas_eligible = attrs.get("cas_eligible")
        if cas_eligible is None:
            cas_eligible = (
                attrs.get("exchange_segment") == "NSE_EQ"
                and attrs.get("instrument") == "EQUITY"
                and Ticker.is_cas_eligible(attrs.get("ticker"))
            )
        elif not isinstance(cas_eligible, bool):
            raise ValueError("df.attrs['cas_eligible'] must be a boolean.")
    else:
        automatic_cas_close = False
        regular_close = market_close or "15:30"
        cas_eligible = False

    report = []

    def log(message):
        report.append(message)

    def remove_rows(mask, reason):
        nonlocal original

        mask_values = np.asarray(mask, dtype=bool)
        if mask_values.ndim != 1 or len(mask_values) != len(original):
            raise ValueError("Row validation mask has an invalid shape.")
        count = int(mask_values.sum())

        if count:
            original = original.iloc[np.flatnonzero(~mask_values)].copy()
            log(f"REMOVED {count} rows: {reason}")

    # --------------------------------------------------------
    # 1. TIMESTAMP VALIDATION
    # --------------------------------------------------------

    original["timestamp"] = pd.to_datetime(
        original["timestamp"],
        errors="coerce"
    )

    invalid_timestamp = original["timestamp"].isna()

    remove_rows(
        invalid_timestamp,
        "Invalid or missing timestamps"
    )

    if original.empty:
        print("\n[VALIDATION REPORT]")
        print("\n".join(report))
        print("All rows were invalid.")
        return pd.DataFrame(columns=COLUMNS)

    # Normalize timestamps to IST.
    if original["timestamp"].dt.tz is None:
        original["timestamp"] = (
            original["timestamp"].dt.tz_localize(IST)
        )
    else:
        original["timestamp"] = (
            original["timestamp"].dt.tz_convert(IST)
        )

    # --------------------------------------------------------
    # 2. NUMERIC VALIDATION
    # --------------------------------------------------------

    numeric_columns = [
        "open",
        "high",
        "low",
        "close",
        "volume"
    ]

    for column in numeric_columns:
        original[column] = pd.to_numeric(
            original[column],
            errors="coerce"
        )

    invalid_values = original[numeric_columns].isna().any(axis=1)

    remove_rows(
        invalid_values,
        "Missing or non-numeric OHLCV values"
    )

    if original.empty:
        print("\n[VALIDATION REPORT]")
        print("\n".join(report))
        return pd.DataFrame(columns=COLUMNS)

    non_finite_values = ~np.isfinite(
        original[numeric_columns].to_numpy(dtype=float)
    ).all(axis=1)

    remove_rows(
        pd.Series(non_finite_values, index=original.index),
        "Non-finite OHLCV values"
    )

    if original.empty:
        print("\n[VALIDATION REPORT]")
        print("\n".join(report))
        return pd.DataFrame(columns=COLUMNS)

    # --------------------------------------------------------
    # 3. DUPLICATE TIMESTAMPS
    # --------------------------------------------------------

    duplicates = original["timestamp"].duplicated(
        keep="last"
    )

    remove_rows(
        duplicates,
        "Duplicate timestamps (kept last occurrence)"
    )

    # --------------------------------------------------------
    # 4. WEEKEND VALIDATION
    # --------------------------------------------------------

    weekend = original["timestamp"].dt.dayofweek >= 5

    remove_rows(
        weekend,
        "Saturday/Sunday candles"
    )

    # --------------------------------------------------------
    # 5. PRICE VALIDATION
    # --------------------------------------------------------

    invalid_prices = (
        (original["open"] <= 0)
        | (original["high"] <= 0)
        | (original["low"] <= 0)
        | (original["close"] <= 0)
    )

    remove_rows(
        invalid_prices,
        "Zero or negative prices"
    )

    if original.empty:
        print("\n[VALIDATION REPORT]")
        print("\n".join(report))
        return pd.DataFrame(columns=COLUMNS)

    # --------------------------------------------------------
    # 6. OHLC STRUCTURAL VALIDATION
    # --------------------------------------------------------

    invalid_ohlc = (
        (original["high"] < original["low"])
        | (original["high"] < original["open"])
        | (original["high"] < original["close"])
        | (original["low"] > original["open"])
        | (original["low"] > original["close"])
    )

    remove_rows(
        invalid_ohlc,
        "Invalid OHLC relationships"
    )

    # --------------------------------------------------------
    # 7. VOLUME VALIDATION
    # --------------------------------------------------------

    negative_volume = original["volume"] < 0

    remove_rows(
        negative_volume,
        "Negative volume"
    )

    zero_volume = original["volume"] == 0

    if zero_volume.any():

        count = int(zero_volume.sum())

        log(
            f"WARNING: {count} zero-volume candles found."
        )

        if remove_zero_volume:
            remove_rows(
                zero_volume,
                "Zero-volume candles"
            )

    # --------------------------------------------------------
    # 8. TRADING SESSION VALIDATION
    # --------------------------------------------------------

    if timeframe != "1d" and not original.empty:

        intraday_interval = int(
            INTRADAY_INTERVALS[timeframe]
        )

        trading_dates = original["timestamp"].dt.date
        close_by_date = {
            trading_date: _session_close_for_date(
                trading_date,
                regular_close,
                automatic_cas_close,
                cas_eligible,
            )
            for trading_date in trading_dates.unique()
        }

        outside_session = pd.Series(
            [
                timestamp.time() < open_clock
                or timestamp.time()
                >= datetime.strptime(close_by_date[timestamp.date()], "%H:%M").time()
                for timestamp in original["timestamp"]
            ],
            index=original.index,
        )

        remove_rows(
            outside_session,
            "Candles outside trading session"
        )

        if not original.empty:

            # Validate alignment with the expected candle grid.
            # This also prevents incorrect candle timestamps.

            valid_timestamps = set()

            trading_dates = original["timestamp"].dt.date.unique()

            for trading_date in trading_dates:
                expected = _expected_intraday_timestamps(
                    trading_date,
                    intraday_interval,
                    market_open,
                    close_by_date[trading_date],
                )

                valid_timestamps.update(expected)

            misaligned = ~original["timestamp"].isin(
                valid_timestamps
            )

            remove_rows(
                misaligned,
                "Intraday timestamps not aligned to expected candle intervals"
            )

    # --------------------------------------------------------
    # 9. MISSING CANDLE DETECTION
    # --------------------------------------------------------

    if timeframe != "1d" and not original.empty:

        interval = int(INTRADAY_INTERVALS[timeframe])

        missing_candles = 0
        missing_by_day = {}

        for trading_date in original["timestamp"].dt.date.unique():

            day_data = original[
                original["timestamp"].dt.date == trading_date
            ]

            close_for_day = _session_close_for_date(
                trading_date,
                regular_close,
                automatic_cas_close,
                cas_eligible,
            )
            expected = _expected_intraday_timestamps(
                trading_date,
                interval,
                market_open,
                close_for_day,
            )

            actual = pd.DatetimeIndex(
                day_data["timestamp"]
            )

            missing = expected.difference(actual)

            if len(missing):

                missing_count = len(missing)

                missing_candles += missing_count

                missing_by_day[str(trading_date)] = missing_count

        if missing_candles:

            log(
                f"WARNING: {missing_candles} missing candles "
                f"detected across {len(missing_by_day)} trading days."
            )

            for trading_date, count in missing_by_day.items():

                log(
                    f"  {trading_date}: {count} missing candles"
                )

            log(
                "Missing candles were NOT filled with artificial data."
            )

    # --------------------------------------------------------
    # 10. SORT CHRONOLOGICALLY
    # --------------------------------------------------------

    if not original.empty:

        was_sorted = original["timestamp"].is_monotonic_increasing

        original = (
            original.sort_values("timestamp")
            .reset_index(drop=True)
        )

        if not was_sorted:
            log("CORRECTED: Sorted timestamps chronologically.")

    # --------------------------------------------------------
    # 11. FINAL OUTPUT
    # --------------------------------------------------------

    original = original[COLUMNS].copy()

    # Preserve metadata.
    attrs["records_before_validation"] = initial_count
    attrs["records_after_validation"] = len(original)
    attrs["records_removed"] = initial_count - len(original)
    attrs["validation_status"] = (
        "clean" if not report else "issues_found"
    )

    original.attrs = attrs

    # --------------------------------------------------------
    # 12. PRINT VALIDATION REPORT
    # --------------------------------------------------------

    print("\n" + "=" * 55)
    print("              DATA VALIDATION REPORT")
    print("=" * 55)

    print(f"Ticker       : {attrs.get('ticker', 'Unknown')}")
    print(f"Timeframe    : {timeframe}")
    print(f"Original rows: {initial_count}")
    print(f"Final rows   : {len(original)}")

    print("-" * 55)

    if report:

        for message in report:
            print(message)

    else:

        print("No errors detected.")
        print("Data is clean.")

    print("-" * 55)

    print(
        f"Rows removed : {initial_count - len(original)}"
    )

    print("=" * 55 + "\n")

    return original
