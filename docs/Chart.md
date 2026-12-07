# Native Chart Class

`Core.Chart.Chart` renders prepared OHLCV candles and externally calculated
indicator series in a native desktop window. The implementation uses PyQtGraph
for plotting and PySide6 for Qt. It does not use TradingView Lightweight
Charts, TradingView Advanced Charts, a browser, JavaScript, Node.js, or React.

The visual design follows the supplied reference: a dark, clean plotting area,
bright rounded candles, the system UI font, a small candle-mark logo, muted
labels, price scales on the right, time scale at the bottom, and subtle grid
lines for reading values across the plot. Hovered open, high, low, and close values have separate labels;
highs use green, lows use red, and the close follows candle direction. A
single shared readout-card background sits behind the timestamp and all four
OHLC fields. A temporary crosshair appears only while the pointer is over a
pane. Price-axis
ticks always show two decimal places. The active pane's horizontal crosshair
also shows its exact price in a dark label that spans the right-axis scale row
and starts at the same inset as the scale's tick labels. It is paired with the
dark timestamp label on the bottom axis. A centered candle mark is used both
inside the window and as the multi-resolution native window/taskbar icon.

## Install and run

The chart dependencies are part of the uv project environment:

```powershell
uv sync
uv run python -m playground.chart_demo
```

The demo uses deterministic synthetic data. It adds an SMA overlay, an RSI
pane, and a volume histogram pane. It does not connect to Dhan or any live data
service.

On Windows, create and show charts under the multiprocessing entry-point guard:

```python
import multiprocessing
import pandas as pd

from Core.Chart import Chart


def main() -> None:
    # `df` is a prepared DataFrame with timestamp, open, high, low, close,
    # and volume columns.
    chart = Chart(df, title="NIFTY 5 Minute", width=1400, height=900)
    chart.show(block=False)
    print("The research script continues while the chart is open.")


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
```

`show(block=False)` waits for a short startup handshake, then returns without
waiting for the window to close. The chart is a non-daemon child process, so
the Python interpreter waits for it at final shutdown until its window closes.
Use `show(block=True)` only when the caller should explicitly wait at that
point.

The `if __name__ == "__main__"` guard is required on Windows because Python
starts a fresh interpreter for each spawned process. The guard prevents that
interpreter from rerunning the research script and creating another chart.
`multiprocessing.freeze_support()` is included for compatibility with frozen
Python applications.

## Public API

```python
chart = Chart(
    df,
    title=None,
    width=1200,
    height=800,
    auto_scale=True,
)

chart.show(block=False)
chart.set_data(new_df)
chart.append_candle(new_candle)
chart.update_candle(updated_candle)

chart.add_indicator(
    "SMA 20",
    sma_series,
    pane="main",
    style="line",
    color="#00FF88",
    width=2,
)
chart.add_indicator("RSI", rsi_series, pane="rsi", color="#FFA500")
chart.add_indicator("Volume", volume_series, pane="volume", style="histogram")
chart.update_indicator("SMA 20", new_sma_series)
chart.remove_indicator("SMA 20")
chart.resize_pane("rsi", 200)
chart.remove_pane("rsi")
chart.set_title("BANKNIFTY")
chart.set_auto_scale(True)
chart.close()
```

| Method | Description |
| --- | --- |
| `Chart(df, title=None, width=1200, height=800, auto_scale=True)` | Validate and retain a private rendering copy of OHLCV data. |
| `show(block=False)` | Start one independent chart process. `block=True` also waits for it to exit. |
| `close()` | Gracefully close this chart's window/process; safe to call more than once. |
| `set_data(df)` | Replace all candle history, retain pane/indicator registrations, and clear their old plotted values. |
| `append_candle(candle)` | Append one complete candle with a timestamp later than the current last candle. |
| `update_candle(candle)` | Replace only the latest candle; its timestamp must equal the current last timestamp. |
| `add_indicator(name, data, pane="main", style="line", color=None, width=2, column=None, pane_height=160)` | Add one externally calculated, timestamp-aligned series. |
| `update_indicator(name, new_data, column=None)` | Replace an indicator's values while retaining its pane and style. |
| `remove_indicator(name)` | Remove a plotted series by its unique name. |
| `resize_pane(name, height)` | Set a named secondary pane's height in pixels. |
| `remove_pane(name)` | Remove a secondary pane and its indicators. The main pane is protected. |
| `set_title(title)` | Update the title in the window and chart header. |
| `set_auto_scale(enabled, pane="main")` | Toggle auto-scaling for one pane; enabling it immediately fits the visible data. |

`add_pane()` is intentionally not exposed as a standalone empty-panel method:
an indicator creates its named pane the first time it is added. This keeps the
public API focused on displaying data and avoids panes with no plotted series.
`resize_pane()` and `remove_pane()` operate on panes created this way. Removing
a pane removes all indicators assigned to it. Removing an indicator by itself
does not remove the pane, so later indicators can reuse the same panel and its
height.

`add_indicator()` returns its registered name. A Series must use a
`DatetimeIndex`. A DataFrame must include `timestamp`; when it has more than
one value column, pass `column=` to choose the series. Each call plots one
series, similar to a Pine `plot()` declaration. Supported styles are `line`,
`area`, `histogram`, `columns`, `step`, and `dots`. Pine Script code and
indicator calculations are not run by this class. Colors accept six/eight
digit hexadecimal strings (for example `#00FF88`) or the standard named colors
listed in the API validation (`green`, `red`, `blue`, `orange`, and common
CSS-style basic names).

`pane="main"` draws over the candles. Any other pane name creates that panel
on first use and is reused by later indicators. For example, passing
`pane="volume"` creates a volume panel; volume is not displayed automatically.
Each panel has its own price range but shares the candle time range.

## Data behavior

The required OHLCV columns are `timestamp`, `open`, `high`, `low`, `close`, and
`volume`. The chart:

- accepts only a pandas DataFrame for candles and never calls `Data.get_data()`
  or `Validator.validate_data()`;
- does not fetch market data or compute indicators;
- copies and sorts candles chronologically without modifying the caller's
  DataFrame or its `attrs`;
- treats naive timestamps as Asia/Kolkata and compares aware timestamps as
  absolute instants, displaying time in Asia/Kolkata;
- rejects duplicate columns/timestamps, invalid timestamps, non-finite OHLCV,
  negative volume, and inconsistent high/low values;
- assigns equal horizontal slots to observed candles, so overnight and weekend
  time gaps take no extra chart width, without generating any candles.

`title=None` uses `df.attrs["ticker"]` when available, otherwise `Market Chart`.

### Indicator alignment

Indicators are matched to candles by exact normalized timestamp equality, never
by row number or nearest timestamp. A value stays on its matching candle;
there is no shifting, forward fill, backfill, or interpolation. Missing values
are rendered as gaps, and indicator rows without a matching candle are not
plotted. The caller's original Series index or DataFrame timestamp column stays
unchanged.

NaN indicator values mean missing data and create gaps. Infinite and
non-numeric non-missing indicator values raise `ValueError`. Duplicate
indicator timestamps and duplicate indicator names are rejected.

### Candle updates

`append_candle()` and `update_candle()` take a mapping or pandas Series with
all six required candle fields. Both validate finite numbers and OHLC
consistency. `append_candle()` requires a strictly later timestamp (or adds
the first candle to an empty chart); it never fills time intervals.
`update_candle()` only accepts the timestamp of the latest candle.

Appending at the visible right edge advances the view to keep the latest
candle visible. Appending while the user is inspecting older bars leaves the
time view there. The chart never recalculates indicators; after changing
candles, the caller supplies new indicator values with `update_indicator()`.

`set_data()` replaces candle history and resets the visible time range to the
new dataset. It retains the indicator names, styles, and panes but clears their
old values until they are updated. Manually selected price ranges remain in
place. After a failed command, the parent does not commit the rejected data to
its local state.

An empty candle DataFrame is permitted, provided it has the six required
columns. It displays an empty chart that can receive its first candle with
`append_candle()`. Invalid input types raise `TypeError`; missing/duplicate
columns, malformed timestamps, duplicate timestamps, non-finite prices,
negative volume, or inconsistent OHLC values raise `ValueError`. Invalid pane
or indicator lookups raise `KeyError`. Calling chart controls after `close()`
raises `ChartProcessError`; calling `close()` repeatedly is safe.

## Appearance and navigation

- Dark near-black background, system default UI font, bright green bullish and
  red bearish candles with rounded bodies and wicks. The header groups the
  chart mark and title on the left, with a compact timestamp and color-coded
  OHLC readout on the right.
- Subtle horizontal and vertical grid lines sit behind the data. The plus-shaped
  crosshair, dark price tag on the right axis, and dark time tag on the bottom
  axis are visible only while hovering over chart data. Both tags use light
  text and a subdued border for contrast against the dark chart.
- The title header shows the dataset's timeframe in a compact badge. When
  `df.attrs["timeframe"]` is missing, the badge reads `unspecified timeframe`;
  `set_data()` refreshes it from the replacement frame's metadata.
- Cursor changes by interaction area: crosshair in the plot, vertical resize
  over the right price scale, horizontal resize over the bottom time axis, and
  a closed hand while dragging the plot.
- Each pane has its own PyQtGraph `PlotItem` and `ViewBox`. The time ranges are
  linked, the price ranges are independent, and only the bottom pane shows the
  time axis.
- A muted dashed vertical divider marks each observed date boundary between
  candles. The chart reserves 50 empty candle slots after the latest bar so
  the user can pan into the right margin. Bottom-axis labels in this area are
  display-only expected session timestamps: intraday labels follow the selected
  interval during weekdays from 09:15 to 15:30 Asia/Kolkata, skipping nights
  and weekends; daily labels use weekdays. These are not market data, and no
  exchange holiday calendar is applied. Hover readouts and candles remain
  limited to real data.
- Left-drag in the plot pans horizontally and vertically. Dragging the bottom
  time axis pans horizontally. The wheel over the plot zooms time horizontally;
  the wheel over a right price scale zooms that pane vertically.
- A small `Latest` button at the bottom-right pans to the newest candle while
  preserving the current horizontal zoom and vertical price range.
- Price labels always retain two decimal places, regardless of zoom level, and
  time ticks show the date at session boundaries. Both axes use muted ticks,
  readable labels, and slightly enlarged spacing.
- Double-click a price scale to fit its visible data. Double-click the plot to
  reset time to the full dataset and re-enable auto-scaling for all panes.
- `auto_scale=True` initially fits data and follows new candles until the user
  manually changes a pane's price range. Manual price navigation disables
  auto-follow for that pane. `set_auto_scale(True, pane=...)` or double-clicking
  the pane's price scale fits it and re-enables auto-follow.

## Process and implementation layout

```text
Core/Chart.py             Public API, DataFrame normalization, local state
Core/_chart_protocol.py   Pickle-safe command/response models and exceptions
Core/_chart_process.py    Spawned child, multiprocessing queues, lifecycle
Core/_chart_window.py     QApplication window, panes, axes, hover and input
Core/_chart_items.py      Batched custom candlestick graphics item
playground/chart_demo.py  Synthetic OHLCV and precomputed plot examples
```

The parent starts each chart with `multiprocessing.get_context("spawn")`.
The child creates and owns its `QApplication`, `GraphicsLayoutWidget`, panes,
axes, graphics items, and all Qt interaction. No Qt object crosses the process
boundary. The parent and child communicate through a command Queue and a
response Queue. Commands have request IDs; the child acknowledges success or
returns a structured error. Parent calls validate first and commit their local
state only after an acknowledgement.

The child drains commands on the Qt main thread using a Qt timer. An unexpected
child exit or missing acknowledgement raises a chart-process exception. On
`close()`, the parent requests graceful window shutdown and joins the child;
after a bounded wait it terminates and then kills a stuck process. Repeated
close calls are harmless. If the user closes the window directly, the wrapper
can start a new window later with `show()` and its current data state.

The custom `CandlestickItem` draws only the visible candle interval with batched
QPainter paths; it does not create one Qt widget or graphics item per candle.
It enables Qt's `ItemUsesExtendedStyleOption`, which makes `exposedRect` reflect
the actually exposed portion of the item so offscreen candles are skipped.
PyQtGraph's built-in plot items render line/area/step/dot/histogram indicator
series.

For large histories, the chart opens on the most recent 500 candles, retains
all history for back-panning, and limits horizontal zoom-out to 1,000 candles
on screen. Double-clicking the plot resets to that recent window. These are
fixed renderer defaults rather than data aggregation: candle values and their
spacing are never altered. Candle slot indices are cached, autoscaling is
coalesced to at most one pass per frame during navigation, and numeric OHLCV
buffers travel over the process boundary as NumPy arrays instead of lists of
Python float objects. `show()` now reports readiness after the graphics area
paints its first frame, making startup timing meaningful.

The DIXON research example in `playground/roughnote.py` logs row count and
separate fetch, validation, chart preparation, and first-frame startup times.
Use it to diagnose a real broker dataset; it performs its normal Dhan data
request when run.

An offline smoke check with 12,000 synthetic candles completed startup through
first paint in about 3.1 seconds on the development machine and closed cleanly.
That confirms the process and rendering path works at that size; it does not
meet the 2 second startup target, and it does not predict pan frame rate or the
timing of Dhan fetching and validation.

The parent keeps a typed NumPy OHLCV buffer with geometric capacity growth,
which avoids rebuilding a pandas frame for each appended candle. Each operation
is validated before it is sent. On a running chart, the operation is applied
by the child and acknowledged before the parent updates its mirror. On a
closed window, subsequent edits are kept locally and will appear if `show()`
starts the window again. A command timeout or unexpected child failure is
reported to the caller rather than treated as a successful update.

## Implementation status and boundaries

The implementation is organized into focused modules rather than a single
large chart file:

- `Core/Chart.py` owns the public API, input validation, timezone handling,
  timestamp-to-bar alignment, and the parent's validated data mirror.
- `Core/_chart_protocol.py` defines small pickle-safe command/response
  messages and chart-specific exception types.
- `Core/_chart_process.py` starts the child with the Windows-compatible
  `spawn` context, handles ordered queue requests, acknowledgements, timeouts,
  and shutdown.
- `Core/_chart_window.py` owns the Qt window, panes, axes, hover display,
  navigation, indicator rendering, and all GUI updates.
- `Core/_chart_items.py` batches visible candle wicks and rounded bodies into
  custom painter paths.
- `playground/chart_demo.py` creates reproducible fictional market sessions
  and demonstrates an overlay, an oscillator pane, and a volume histogram.
- `docs/Chart_Plan-2.md` records the behavior and architecture decisions;
  this file documents the implemented user-facing API and its boundaries.

The demo's prices, volume, and indicators are artificial and deterministic.
It does not access the broker, network, or any external market-data service.
The class is not a feed engine: it does not subscribe to ticks, aggregate
candles, calculate indicators, execute Pine Script, save drawings, or provide
TradingView's drawing toolbox. `append_candle()` and `update_candle()` are
explicit rendering operations only. The caller remains responsible for data
and indicator calculations.

The chart API currently supports independent windows per `Chart` object. A
single shared-window manager, persistent drawing tools, keyboard shortcuts,
automatic volume pane, and GUI automation are not implemented. The window
interaction layer uses PyQtGraph's ViewBox and AxisItem event hooks; exact mouse
feel can vary slightly by desktop scaling and platform theme.

## Dependencies and limits

Runtime dependencies are managed in `pyproject.toml` and `uv.lock`: PySide6,
PyQtGraph, NumPy, and pandas. The current Python target is 3.15.

This module is a chart renderer, not a market-data or strategy engine. Broker
connections, tick aggregation, automatic indicator calculation, Pine Script
execution, a TradingView drawing toolbox, and automatic volume display are
outside this implementation.
