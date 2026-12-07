"""Public process-isolated chart API for caller-prepared OHLCV data."""

from __future__ import annotations

import copy
import logging
import math
import numbers
import re
from collections.abc import Mapping
from datetime import datetime
from typing import Any
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from Core._chart_process import ChartSession
from Core._chart_protocol import (
    ChartCommandError,
    ChartCommandTimeout,
    ChartError,
    ChartProcessError,
    ChartStartupError,
)


logger = logging.getLogger(__name__)

_IST = ZoneInfo("Asia/Kolkata")
_UTC = ZoneInfo("UTC")
_REQUIRED = ("timestamp", "open", "high", "low", "close", "volume")
_PRICE_COLUMNS = ("open", "high", "low", "close")
_PLOT_STYLES = {"line", "area", "histogram", "columns", "step", "dots"}
_DEFAULT_COLOR = "#55B8FF"
_COLOR_PATTERN = re.compile(r"^#[0-9A-Fa-f]{6}(?:[0-9A-Fa-f]{2})?$")
_NAMED_COLORS = {
    "black", "blue", "cyan", "darkblue", "darkgray", "darkgreen",
    "darkgrey", "darkred", "gray", "green", "grey", "lime", "magenta",
    "maroon", "navy", "olive", "orange", "pink", "purple", "red",
    "silver", "teal", "white", "yellow",
}


def _normalize_timestamp(value: Any, label: str) -> pd.Timestamp:
    try:
        stamp = pd.Timestamp(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{label} contains an invalid timestamp: {value!r}.") from exc
    if pd.isna(stamp):
        raise ValueError(f"{label} contains a missing timestamp.")
    if stamp.tzinfo is None:
        stamp = stamp.tz_localize(_IST)
    return stamp.tz_convert(_UTC)


def _normalize_timestamp_series(values: pd.Series, label: str) -> list[pd.Timestamp]:
    if not isinstance(values, pd.Series):
        values = pd.Series(values)
    parsed = pd.to_datetime(values, errors="coerce", format="mixed")
    if isinstance(parsed.dtype, pd.DatetimeTZDtype):
        if parsed.isna().any():
            raise ValueError(f"{label} contains an invalid timestamp.")
        return list(parsed.dt.tz_convert("UTC"))
    if pd.api.types.is_datetime64_dtype(parsed.dtype):
        if parsed.isna().any():
            raise ValueError(f"{label} contains an invalid timestamp.")
        localized = parsed.dt.tz_localize(_IST).dt.tz_convert("UTC")
        return list(localized)
    # Mixed aware/naive timestamp columns are uncommon; normalize them without
    # changing the original Series and retain a vectorized path for usual data.
    return [_normalize_timestamp(value, label) for value in values]


def _display_timestamp(stamp: pd.Timestamp) -> str:
    return stamp.tz_convert(_IST).isoformat()


def _finite_number(value: Any, label: str) -> float:
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, numbers.Real):
        try:
            if isinstance(value, str) and value.strip():
                result = float(value)
            else:
                raise TypeError
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError(f"{label} must be a finite number.") from exc
    else:
        result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{label} must be a finite number.")
    return result


class _OHLCVBuffer:
    """Geometrically growing column arrays for efficient candle appends."""

    def __init__(self, frame: pd.DataFrame) -> None:
        self.size = len(frame)
        self.capacity = max(16, 1 << max(0, (self.size - 1).bit_length()))
        self.timestamps = np.empty(self.capacity, dtype=np.int64)
        self.values = {
            name: np.empty(self.capacity, dtype=np.float64)
            for name in _REQUIRED[1:]
        }
        if self.size:
            self.timestamps[: self.size] = np.fromiter(
                (stamp.value for stamp in frame["timestamp"]),
                dtype=np.int64,
                count=self.size,
            )
            for name in self.values:
                self.values[name][: self.size] = frame[name].to_numpy(dtype=np.float64)

    def _grow(self) -> None:
        capacity = self.capacity * 2
        self.timestamps = np.resize(self.timestamps, capacity)
        for name, values in self.values.items():
            self.values[name] = np.resize(values, capacity)
        self.capacity = capacity

    def append(self, timestamp: pd.Timestamp, values: Mapping[str, float]) -> None:
        if self.size == self.capacity:
            self._grow()
        self.timestamps[self.size] = timestamp.value
        for name in self.values:
            self.values[name][self.size] = values[name]
        self.size += 1

    def update_latest(self, values: Mapping[str, float]) -> None:
        if not self.size:
            raise ValueError("Cannot update a candle when chart data is empty.")
        for name in self.values:
            self.values[name][self.size - 1] = values[name]

    def replace(self, other: _OHLCVBuffer) -> None:
        self.size = other.size
        self.capacity = other.capacity
        self.timestamps = other.timestamps
        self.values = other.values

    def to_payload(self) -> dict[str, Any]:
        stamps = [
            _display_timestamp(pd.Timestamp(value, unit="ns", tz="UTC"))
            for value in self.timestamps[: self.size]
        ]
        return {
            "timestamps": stamps,
            **{
                # NumPy buffers pickle more efficiently than building a Python
                # float object for every candle across the process boundary.
                name: values[: self.size].copy()
                for name, values in self.values.items()
            },
        }

    def last_timestamp(self) -> pd.Timestamp | None:
        if not self.size:
            return None
        return pd.Timestamp(int(self.timestamps[self.size - 1]), unit="ns", tz="UTC")

    def timestamp_lookup(self) -> dict[int, int]:
        return {
            int(timestamp): index
            for index, timestamp in enumerate(self.timestamps[: self.size])
        }


class Chart:
    """Display prepared OHLCV and externally calculated indicators.

    Each chart window runs in its own spawned Python process. The Qt objects
    stay in that process; this class sends ordered commands over multiprocessing
    queues and waits for acknowledgements before committing local state.
    """

    def __init__(
        self,
        df: pd.DataFrame,
        title: str | None = None,
        width: int = 1200,
        height: int = 800,
        auto_scale: bool = True,
    ) -> None:
        if not isinstance(df, pd.DataFrame):
            raise TypeError("df must be a pandas DataFrame.")
        if isinstance(width, bool) or not isinstance(width, int) or width < 560:
            raise ValueError("width must be an integer of at least 560 pixels.")
        if isinstance(height, bool) or not isinstance(height, int) or height < 360:
            raise ValueError("height must be an integer of at least 360 pixels.")
        if not isinstance(auto_scale, bool):
            raise TypeError("auto_scale must be a boolean.")
        if title is not None and (not isinstance(title, str) or not title.strip()):
            raise ValueError("title must be None or a non-empty string.")

        self.width = width
        self.height = height
        self._auto_scale = auto_scale
        self._frame_attrs = copy.deepcopy(df.attrs)
        prepared = self._prepare_dataframe(df)
        resolved_title = title or str(self._frame_attrs.get("ticker") or "Market Chart")
        self.title = resolved_title.strip()
        self._indicators: dict[str, dict[str, Any]] = {}
        self._panes: dict[str, dict[str, Any]] = {
            "main": {"height": 0, "auto_scale": auto_scale}
        }
        self._buffer = _OHLCVBuffer(prepared)
        self._session: ChartSession | None = None
        self._closed = False

    @staticmethod
    def _prepare_dataframe(df: pd.DataFrame) -> pd.DataFrame:
        if df.columns.duplicated().any():
            duplicates = list(df.columns[df.columns.duplicated()])
            raise ValueError(f"DataFrame contains duplicate columns: {duplicates}.")
        missing = [name for name in _REQUIRED if name not in df.columns]
        if missing:
            raise ValueError(f"DataFrame is missing required columns: {missing}.")
        timestamps = _normalize_timestamp_series(df["timestamp"], "timestamp")
        if len(set(stamp.value for stamp in timestamps)) != len(timestamps):
            raise ValueError("DataFrame contains duplicate candle timestamps.")

        prepared = pd.DataFrame(
            {
                "timestamp": pd.Series(timestamps, dtype="datetime64[ns, UTC]"),
                **{
                    name: pd.to_numeric(df[name], errors="coerce").to_numpy()
                    for name in _REQUIRED[1:]
                },
            }
        )
        numeric = prepared.loc[:, _REQUIRED[1:]].to_numpy(dtype=np.float64)
        if not np.isfinite(numeric).all():
            raise ValueError("OHLCV values must all be finite numbers.")
        if (prepared["volume"].to_numpy(dtype=np.float64) < 0).any():
            raise ValueError("volume cannot be negative.")
        if not prepared.empty:
            highs = prepared["high"].to_numpy(dtype=np.float64)
            lows = prepared["low"].to_numpy(dtype=np.float64)
            opens = prepared["open"].to_numpy(dtype=np.float64)
            closes = prepared["close"].to_numpy(dtype=np.float64)
            if (highs < np.maximum.reduce([opens, lows, closes])).any():
                raise ValueError("Each candle high must be >= open, low, and close.")
            if (lows > np.minimum.reduce([opens, highs, closes])).any():
                raise ValueError("Each candle low must be <= open, high, and close.")

        prepared = prepared.sort_values("timestamp", kind="stable").reset_index(drop=True)
        prepared.attrs = copy.deepcopy(df.attrs)
        return prepared

    @staticmethod
    def _validate_color(color: str | None) -> str:
        if color is None:
            return _DEFAULT_COLOR
        if not isinstance(color, str) or not color.strip():
            raise ValueError("color must be a non-empty color string or None.")
        normalized = color.strip()
        if (
            not _COLOR_PATTERN.fullmatch(normalized)
            and normalized.lower() not in _NAMED_COLORS
        ):
            raise ValueError(f"Invalid plot color: {color!r}.")
        return normalized

    def _ensure_open(self) -> None:
        if self._closed:
            raise ChartProcessError("This Chart instance has been closed.")

    def _request(self, action: str, payload: Any = None) -> Any:
        self._ensure_open()
        if self._session is None:
            return None
        if not self._session.alive:
            if self._session.exitcode == 0:
                self._session.close(timeout=0.0)
                self._session = None
                return None
            raise ChartProcessError(
                f"Chart process exited unexpectedly with code {self._session.exitcode}."
            )
        return self._session.request(action, payload)

    def _make_snapshot(self) -> dict[str, Any]:
        return {
            **self._buffer.to_payload(),
            "title": self.title,
            "timeframe": str(self._frame_attrs.get("timeframe") or "unspecified"),
            "auto_scale": self._auto_scale,
            "panes": [
                {"name": name, **settings}
                for name, settings in self._panes.items()
                if name != "main"
            ],
            "indicators": [self._copy_indicator(spec) for spec in self._indicators.values()],
        }

    @staticmethod
    def _copy_indicator(spec: dict[str, Any]) -> dict[str, Any]:
        return {
            key: (list(value) if isinstance(value, list) else value)
            for key, value in spec.items()
        }

    def show(self, block: bool = False) -> None:
        """Start this chart in its own process and optionally wait for closing."""
        self._ensure_open()
        if not isinstance(block, bool):
            raise TypeError("block must be a boolean.")
        if self._session is None or not self._session.alive:
            if self._session is not None:
                self._session.close(timeout=0.5)
            self._session = ChartSession(
                self._make_snapshot(), self.title, self.width, self.height
            )
        if block:
            self._session.join()

    def close(self) -> None:
        """Close this chart window and child process. Safe to call repeatedly."""
        if self._closed:
            return
        self._closed = True
        if self._session is not None:
            self._session.close()
            self._session = None

    def set_data(self, df: pd.DataFrame) -> None:
        """Replace candles while preserving pane/indicator registrations."""
        self._ensure_open()
        prepared = self._prepare_dataframe(df)
        candidate = _OHLCVBuffer(prepared)
        payload = candidate.to_payload()
        payload["timeframe"] = str(df.attrs.get("timeframe") or "unspecified")
        self._request("set_data", payload)
        self._buffer.replace(candidate)
        self._frame_attrs = copy.deepcopy(df.attrs)
        for spec in self._indicators.values():
            spec["x"] = list(range(self._buffer.size))
            spec["y"] = [float("nan")] * self._buffer.size

    def append_candle(self, candle: Mapping[str, Any] | pd.Series) -> None:
        """Append one new complete candle with a strictly later timestamp."""
        self._ensure_open()
        timestamp, values, display = self._prepare_candle(candle)
        latest = self._buffer.last_timestamp()
        if latest is not None and timestamp <= latest:
            raise ValueError("append_candle timestamp must be later than the latest candle.")
        payload = {"timestamp": display, **values}
        self._request("append_candle", payload)
        self._buffer.append(timestamp, values)
        for spec in self._indicators.values():
            spec["x"].append(float(self._buffer.size - 1))
            spec["y"].append(float("nan"))

    def update_candle(self, candle: Mapping[str, Any] | pd.Series) -> None:
        """Replace only the latest displayed candle."""
        self._ensure_open()
        timestamp, values, display = self._prepare_candle(candle)
        latest = self._buffer.last_timestamp()
        if latest is None:
            raise ValueError("Cannot update a candle when chart data is empty.")
        if timestamp != latest:
            raise ValueError("update_candle timestamp must match the latest candle.")
        payload = {"timestamp": display, **values}
        self._request("update_candle", payload)
        self._buffer.update_latest(values)

    @staticmethod
    def _prepare_candle(
        candle: Mapping[str, Any] | pd.Series,
    ) -> tuple[pd.Timestamp, dict[str, float], str]:
        if isinstance(candle, pd.Series):
            values = candle.to_dict()
        elif isinstance(candle, Mapping):
            values = dict(candle)
        else:
            raise TypeError("candle must be a mapping or pandas Series.")
        missing = [name for name in _REQUIRED if name not in values]
        if missing:
            raise ValueError(f"Candle is missing required fields: {missing}.")
        timestamp = _normalize_timestamp(values["timestamp"], "candle timestamp")
        numbers = {
            name: _finite_number(values[name], name)
            for name in _REQUIRED[1:]
        }
        if numbers["volume"] < 0:
            raise ValueError("volume cannot be negative.")
        if numbers["high"] < max(numbers["open"], numbers["low"], numbers["close"]):
            raise ValueError("candle high must be >= open, low, and close.")
        if numbers["low"] > min(numbers["open"], numbers["high"], numbers["close"]):
            raise ValueError("candle low must be <= open, high, and close.")
        return timestamp, numbers, _display_timestamp(timestamp)

    def add_indicator(
        self,
        name: str,
        data: pd.Series | pd.DataFrame,
        pane: str = "main",
        style: str = "line",
        color: str | None = None,
        width: int = 2,
        *,
        column: str | None = None,
        pane_height: int = 160,
    ) -> str:
        """Add one timestamp-aligned, externally calculated plot series."""
        self._ensure_open()
        if not isinstance(name, str) or not name.strip():
            raise ValueError("indicator name must be a non-empty string.")
        name = name.strip()
        if name in self._indicators:
            raise ValueError(f"Indicator {name!r} already exists.")
        if not isinstance(pane, str) or not pane.strip():
            raise ValueError("pane must be a non-empty string.")
        pane = pane.strip()
        if style not in _PLOT_STYLES:
            raise ValueError(f"style must be one of {tuple(sorted(_PLOT_STYLES))}.")
        if isinstance(width, bool) or not isinstance(width, int) or not 1 <= width <= 8:
            raise ValueError("width must be an integer from 1 to 8.")
        if isinstance(pane_height, bool) or not isinstance(pane_height, int) or pane_height < 80:
            raise ValueError("pane_height must be an integer of at least 80 pixels.")
        color_value = self._validate_color(color)
        indicator = self._prepare_indicator(
            name, data, column, pane, style, color_value, width, pane_height
        )
        new_pane = pane != "main" and pane not in self._panes
        self._request("add_indicator", indicator)
        if new_pane:
            self._panes[pane] = {"height": pane_height, "auto_scale": True}
        self._indicators[name] = indicator
        return name

    def _prepare_indicator(
        self,
        name: str,
        data: pd.Series | pd.DataFrame,
        column: str | None,
        pane: str,
        style: str,
        color: str,
        width: int,
        pane_height: int,
    ) -> dict[str, Any]:
        if isinstance(data, pd.Series):
            if not isinstance(data.index, pd.DatetimeIndex):
                raise TypeError("Indicator Series must use a DatetimeIndex.")
            times = _normalize_timestamp_series(pd.Series(data.index), "indicator timestamps")
            series = data
            selected_column = column
        elif isinstance(data, pd.DataFrame):
            if data.columns.duplicated().any():
                raise ValueError("Indicator DataFrame contains duplicate columns.")
            if "timestamp" not in data.columns:
                raise ValueError("Indicator DataFrame must contain a 'timestamp' column.")
            candidates = [key for key in data.columns if key != "timestamp"]
            if column is None:
                if len(candidates) != 1:
                    raise ValueError(
                        "column is required when indicator data has multiple value columns."
                    )
                selected_column = candidates[0]
            else:
                if column not in candidates:
                    raise KeyError(f"Indicator value column {column!r} does not exist.")
                selected_column = column
            times = _normalize_timestamp_series(data["timestamp"], "indicator timestamps")
            series = data[selected_column]
        else:
            raise TypeError("indicator data must be a pandas Series or DataFrame.")

        if len({stamp.value for stamp in times}) != len(times):
            raise ValueError("Indicator data contains duplicate timestamps.")
        converted = pd.to_numeric(series, errors="coerce")
        invalid = converted.isna() & series.notna()
        if invalid.any():
            raise ValueError("Indicator values must be numeric or missing.")
        numeric = converted.to_numpy(dtype=np.float64, na_value=np.nan)
        if np.isinf(numeric).any():
            raise ValueError("Indicator values cannot be infinite.")
        lookup = self._buffer.timestamp_lookup()
        aligned = [float("nan")] * self._buffer.size
        for stamp, value in zip(times, numeric, strict=True):
            slot = lookup.get(stamp.value)
            if slot is not None and not np.isnan(value):
                aligned[slot] = float(value)
        return {
            "name": name,
            "column": selected_column,
            "pane": pane,
            "style": style,
            "color": color,
            "width": width,
            "pane_height": pane_height,
            "x": [float(index) for index in range(self._buffer.size)],
            "y": aligned,
        }

    def update_indicator(
        self,
        name: str,
        new_data: pd.Series | pd.DataFrame,
        *,
        column: str | None = None,
    ) -> None:
        """Replace values while keeping an indicator's pane and visual style."""
        self._ensure_open()
        if name not in self._indicators:
            raise KeyError(f"Unknown indicator: {name!r}.")
        current = self._indicators[name]
        prepared = self._prepare_indicator(
            name,
            new_data,
            column if column is not None else current["column"],
            current["pane"],
            current["style"],
            current["color"],
            current["width"],
            current["pane_height"],
        )
        self._request("update_indicator", prepared)
        self._indicators[name] = prepared

    def remove_indicator(self, name: str) -> None:
        """Remove a plotted series by its registered name."""
        self._ensure_open()
        if name not in self._indicators:
            raise KeyError(f"Unknown indicator: {name!r}.")
        self._request("remove_indicator", name)
        self._indicators.pop(name)

    def resize_pane(self, name: str, height: int) -> None:
        """Set a named pane's fixed height in pixels."""
        self._ensure_open()
        if name == "main":
            raise ValueError("The main price pane cannot be resized independently.")
        if name not in self._panes:
            raise KeyError(f"Unknown pane: {name!r}.")
        if isinstance(height, bool) or not isinstance(height, int) or height < 80:
            raise ValueError("height must be an integer of at least 80 pixels.")
        self._request("resize_pane", {"name": name, "height": height})
        self._panes[name]["height"] = height

    def remove_pane(self, name: str) -> None:
        """Remove a named pane and its indicators; protect the main pane."""
        self._ensure_open()
        if name == "main":
            raise ValueError("The main candle pane cannot be removed.")
        if name not in self._panes:
            raise KeyError(f"Unknown pane: {name!r}.")
        self._request("remove_pane", name)
        self._panes.pop(name)
        self._indicators = {
            key: spec
            for key, spec in self._indicators.items()
            if spec["pane"] != name
        }

    def set_title(self, title: str) -> None:
        """Update the visible chart and native window title."""
        self._ensure_open()
        if not isinstance(title, str) or not title.strip():
            raise ValueError("title must be a non-empty string.")
        title = title.strip()
        self._request("set_title", title)
        self.title = title

    def set_auto_scale(self, enabled: bool, pane: str = "main") -> None:
        """Enable or disable automatic price scaling for one pane."""
        self._ensure_open()
        if not isinstance(enabled, bool):
            raise TypeError("enabled must be a boolean.")
        if pane not in self._panes:
            raise KeyError(f"Unknown pane: {pane!r}.")
        self._request("set_auto_scale", {"enabled": enabled, "pane": pane})
        self._panes[pane]["auto_scale"] = enabled
        if pane == "main":
            self._auto_scale = enabled


__all__ = [
    "Chart",
    "ChartCommandError",
    "ChartCommandTimeout",
    "ChartError",
    "ChartProcessError",
    "ChartStartupError",
]
