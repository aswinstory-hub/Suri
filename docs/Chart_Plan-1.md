# Chart API: design and usage

## Purpose

`Core.Chart.Chart` displays caller-prepared financial data in a desktop chart
window. The UI uses TradingView's official **Lightweight Charts 5.3.0** browser
library and its official vertical-line plugin. It does not use the
`python-lightweight-charts` wrapper, Node.js, npm, React, or a runtime CDN.

The chart code is kept in `Core/Chart/`. Its Python API starts an isolated
child process for each separate chart, where pywebview hosts the bundled local
frontend. This lets the calling research script continue after `show()`.

## Install and run

The project dependency is managed by uv:

```powershell
uv sync
uv run python Core/Chart/demo.py
```

The demo makes synthetic OHLCV data, adds example external series and signals,
and opens a desktop chart. No Node or other frontend runtime is needed. The
prebuilt browser modules and their Apache license/notice files are included in
`Core/Chart/assets/`.

Windows uses Python's `spawn` process start method. Put chart creation and
`show()` calls under the usual entry-point guard:

```python
from Core.Chart import Chart


if __name__ == "__main__":
    chart = Chart(prepared_df, title="RELIANCE", volume=True)
    chart.show()  # Returns after the chart process starts.
    print("The research script continues while the chart is open.")
```

Call `chart.show(block=True)` when the caller should wait for the window to
close. The default is `block=False` so the caller continues.

## Data boundary

The constructor accepts an already prepared Pandas DataFrame containing
`timestamp`, `open`, `high`, `low`, `close`, and `volume`. It never calls the
project's `get_data()` or `validate_data()` functions and never calculates
indicators.

- Naive timestamps are treated as Asia/Kolkata time; aware values are converted
  to Asia/Kolkata. Data is sorted chronologically and serialized to Unix
  seconds for the chart.
- The original frame is not modified. Only required OHLCV columns are shown;
  `df.attrs` are retained by the Python object for chart metadata.
- Empty input with required columns is allowed. Duplicate column names,
  missing required columns, duplicate timestamps, invalid timestamps, and
  non-numeric or non-finite OHLCV values raise descriptive exceptions.
- Missing candles are not generated and input prices or volume are not changed.

## Python API

```python
Chart(
    df,
    title=None,
    width=1200,
    height=800,
    theme="dark",
    volume=True,
    window_mode="separate",
    auto_scale=True,
)
```

The chart supports `dark` and `light` themes, a lower volume pane, native
candles and histogram series, and price/time scales. Crosshair movement updates
the visible timestamp and OHLCV legend. Lightweight Charts handles zoom,
scroll, and pane resizing.

The public methods are:

| Method | Behavior |
| --- | --- |
| `show(block=False)` | Start the desktop chart process; optionally wait with `block=True`. |
| `close()` | Close this chart process, or the current shared window. |
| `set_data(df)` | Replace history and clear indicators, lines, and markers. |
| `add_pane(name, height=150)` | Add a synchronized secondary pane. |
| `remove_pane(name)` | Remove a secondary pane and its indicators. The main pane is protected. |
| `resize_pane(name, height)` | Set a pane's pixel height. |
| `move_pane(name, position)` | Move a secondary pane to a zero-based position. |
| `add_indicator(name, data, pane="main", color=None, width=2)` | Plot one or more externally computed, timestamped columns as lines. |
| `remove_indicator(name)` | Remove a registered indicator group. |
| `update_indicator(name, new_data)` | Replace indicator values, keeping the registered columns and styling. |
| `add_horizontal_line(price, color=None, label=None, style="solid")` | Add a native price line and return its ID. |
| `add_vertical_line(timestamp, color=None, label=None, style="solid")` | Add a TradingView vertical-line plugin primitive and return its ID. |
| `add_marker(timestamp, position, shape, color, text=None)` | Add a marker to a matching candle and return its ID. |
| `remove_marker(marker_id)` | Remove a marker by ID. |
| `update(new_candle)` | Append or replace one caller-supplied completed candle. |
| `update_tick(price, volume=None)` | Raises `NotImplementedError`; tick aggregation is deferred. |

Indicator input can be a DataFrame with a `timestamp` column or a
`DatetimeIndex`, or a Series with a `DatetimeIndex`. Multiple numeric columns
are displayed as multiple line series. Missing indicator values are shown as
gaps; infinite values and duplicate timestamps are rejected. Indicators are
aligned by their timestamps, not by row position.

Example:

```python
chart.add_indicator(
    "EMA",
    ema_df,  # Supplied by the caller; Chart does not calculate it.
    pane="main",
    color="#2196F3",
    width=2,
)
chart.add_pane("RSI", height=150)
chart.add_indicator("RSI", rsi_df, pane="RSI", color="#FFA726")
chart.add_marker(
    timestamp,
    position="below",
    shape="arrow_up",
    color="#26A69A",
    text="BUY",
)
```

Supported marker positions are `above`, `below`, and `inside`; shapes are
`arrow_up`, `arrow_down`, `circle`, and `square`. Marker timestamps must match
a displayed candle. Horizontal and vertical lines return generated IDs; they
are cleared by `set_data()`.

## Window behavior

- `window_mode="separate"` starts one child process and window for that chart.
  Multiple chart objects can be opened independently while the parent script
  continues.
- `window_mode="shared"` reuses one process/window. A new shared `Chart`
  replaces its dataset, indicators, panes, markers, and annotations. The old
  wrapper is invalidated; use `set_data()` to switch the current shared chart
  without constructing another wrapper.
- A chart child is non-daemonic and remains open until its window is closed.
  At interpreter shutdown, Python waits for any chart windows still open.
- `close()` asks the child to close normally, then terminates it only if it
  fails to exit within the shutdown timeout.

## Feature limits and deferred work

Lightweight Charts is a JavaScript charting library rather than TradingView's
full Advanced Charts product. Candles, volume, panes, crosshair, external
indicators, markers, horizontal levels, and vertical time annotations are
implemented with the official APIs/plugin. Interactive trendlines, rays,
rectangles, and a full drawing toolbox are deferred; they need a custom drawing
tool layer. Tick aggregation, broker connections, and live feeds are also
outside this chart module. `update()` only forwards completed candles.

## License and attribution

TradingView's attribution logo is enabled inside the chart, and a TradingView
link is shown in the window header. The bundled library and official plugin
license/notice files are kept beside their JavaScript assets. See the
[Lightweight Charts documentation](https://tradingview.github.io/lightweight-charts/),
[pane API](https://tradingview.github.io/lightweight-charts/docs/panes),
[series markers](https://tradingview.github.io/lightweight-charts/examples/markers-and-lines/series-markers),
[price lines](https://tradingview.github.io/lightweight-charts/tutorials/how_to/price-line),
and [official vertical-line plugin](https://tradingview.github.io/lightweight-charts/plugins/vertical-line).
