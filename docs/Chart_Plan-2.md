# Chart Plan 2 — Native Research Chart

## Purpose and decisions

This document specifies a fresh chart implementation for the Suri research
project. `Chart_Prompt.md` and `Chart_Plan-1.md` are historical references;
their library and implementation instructions do not override this plan.

The chart will use **PyQtGraph + PySide6**, not TradingView Lightweight Charts
or TradingView Advanced Charts. Advanced Charts is distributed through a
private GitHub repository and its free-use terms target public implementations,
so it is not the selected engine for this private research sandbox. PyQtGraph
provides the low-level view and drawing control required for the custom candles
and interactions described here. See the [PyQtGraph mouse interaction
guide](https://pyqtgraph.readthedocs.io/en/latest/user_guide/mouse_interaction.html),
[ViewBox API](https://pyqtgraph.readthedocs.io/en/latest/api_reference/graphicsItems/viewbox.html),
and [official custom candlestick example](https://github.com/pyqtgraph/pyqtgraph/blob/master/pyqtgraph/examples/customGraphicsItem.py).

This plan has been implemented in the modules described below. The sections
that follow remain the intended behavior and acceptance reference; the
implementation status and current limitations are documented in
[`Chart.md`](Chart.md).

## Chart behavior and appearance

- Implement a Python `Chart` façade in `Core/Chart.py`, backed by PyQtGraph
  graphics items and PySide6. Keep Qt and project dependencies managed with
  `uv`; do not require Node.js, React, or a browser runtime.
- Build the window around a `GraphicsLayoutWidget` with a separate `PlotItem`
  and `ViewBox` for the main price pane and for every named indicator pane.
  Link the panes' X ranges, keep each pane's Y range independent, and show one
  shared time axis at the bottom. Synchronize the crosshair's time position
  across panes; keep its horizontal guide local to the pane under the pointer.
- Render candles with one custom `GraphicsObject` backed by candle arrays and a
  cached or visible-range drawing path. Do not create one Qt widget or graphics
  item per candle. Use PyQtGraph series items for line, area, histogram,
  step-line, and dots plots.
- Accept an already prepared OHLCV DataFrame with `timestamp`, `open`, `high`,
  `low`, `close`, and `volume`. Do not fetch data, calculate indicators, or
  mutate caller-owned frames. Treat naive timestamps as Asia/Kolkata time and
  preserve their real timestamp for labels and hover readouts.
- Give each observed candle an equal horizontal slot, so overnight, weekend,
  and missing-interval gaps do not create large empty regions. Do not create
  synthetic candles. Align indicators to candles by timestamp.
- Use a near-black dark theme, system UI font, bright green/red candles with
  softened rounded bodies, muted text, price labels on the right, and time
  labels along the bottom. Use a compact candle-mark logo and a clear header
  that groups the chart title and timeframe with timestamped, color-coded OHLC
  details. Draw subtle horizontal and vertical gridlines behind the chart data;
  the hover crosshair is temporary interaction feedback layered above them.
- On candle hover, show that candle's timestamp and OHLC values in a fixed
  chart-corner readout. Use a plus-shaped crosshair, show its time at the
  bottom axis, and show the horizontal cursor's exact price on the right axis.
  Price scale labels always show two decimal places; the price and time cursor
  tags use dark fills with readable light text.
- Left-drag in the plot area pans both time and price. The wheel over the plot
  zooms time horizontally; the wheel over the right price scale zooms the price
  range vertically. Anchor zoom around the pointer where practical.
- Use distinct pointer shapes for chart interaction areas: crosshair in the
  plot, vertical resize over the price axis, horizontal resize over the time
  axis, and a closed hand while dragging the plot.
- Left-drag on the bottom time axis pans the visible time range horizontally.
- Double-click the right price scale to auto-scale price for the currently
  visible time range. Double-click the plot area to reset both axes to the full
  available dataset.
- `auto_scale=True` initially fits the data and keeps fitting incoming candles
  until the user manually adjusts the price range. After that, appending or
  updating candles must preserve the user's chosen vertical range.
  Double-clicking the price scale re-enables price auto-scaling;
  double-clicking the plot resets the full view and auto-scaling state.
- `set_title(title)` updates both the chart's visible title and its window
  title. `set_auto_scale(enabled, pane="main")` explicitly enables or disables
  automatic price scaling for a pane; enabling it immediately fits that pane's
  visible data, then follows incoming data until the user manually changes its
  price range.
- Synchronize time ranges across panes while maintaining an independent price
  range for each pane. Do not add volume automatically; callers can plot the
  supplied volume column as a histogram.

The navigation behavior is summarized below:

| Interaction | Expected behavior |
| --- | --- |
| Left-drag in plot | Pan horizontally and vertically. |
| Mouse wheel over plot | Zoom time horizontally around the pointer. |
| Mouse wheel over right price scale | Zoom price vertically around the pointer. |
| Double-click right price scale | Auto-scale price to candles in the visible time range. |
| Double-click plot | Reset time and price ranges to the full dataset. |
| Mouse movement | Move the plus-shaped crosshair; update the bottom time label. |
| Mouse movement over a candle | Show that candle's OHLC in the corner readout. |
| Left-drag on time axis | Pan the visible time range horizontally. |
| Pointer over plot, price axis, or time axis | Show the matching crosshair, vertical resize, or horizontal resize cursor. |

The chart must distinguish automatic from user-controlled price ranges. New
candles can affect a range only while automatic scaling is active. Once the
user pans or zooms price, candle updates leave that range unchanged until an
explicit auto-scale/reset gesture.

## Public Python interface

```python
chart = Chart(
    df,
    title="NIFTY 5 Minute",
    width=1400,
    height=900,
    auto_scale=True,
)

chart.show(block=False)
chart.set_data(new_df)
chart.append_candle(candle)
chart.update_candle(candle)

chart.add_indicator(
    "SMA 20",
    sma,
    pane="main",
    style="line",
    color="#00FF00",
    width=2,
)
chart.add_indicator("RSI", rsi, pane="rsi", style="line", color="#FFA500")
chart.add_indicator("Volume", volume, pane="volume", style="histogram")
chart.update_indicator("SMA 20", new_sma)
chart.resize_pane("rsi", 200)
chart.remove_indicator("SMA 20")
chart.set_title("BANKNIFTY")
chart.set_auto_scale(True)
chart.close()
```

The `data` argument to `add_indicator()` may be a timestamp-indexed Series or
a DataFrame containing `timestamp` and one value column. For a DataFrame with
multiple value columns, pass `column=` to select the plotted values. Each call
adds one plot, matching the one-series-at-a-time feel of Pine's `plot()` API.
Any non-`main` pane name, including `"rsi"` or `"volume"`, creates a panel on
first use and is reused by subsequent indicators. `resize_pane()` changes the
panel height; `remove_pane()` removes a named panel and its plots but cannot
remove `main`.

The new control methods are:

| Method | Behavior |
| --- | --- |
| `set_title(title)` | Update the visible chart and window title. |
| `set_auto_scale(enabled, pane="main")` | Toggle auto-scaling for a pane; enabling fits visible values and resumes following updates. |

`set_data(df)` replaces all candle history. It keeps indicator registrations
and pane settings but clears their old plotted values, allowing the caller to
repopulate them with `update_indicator()`.

`append_candle(candle)` adds exactly one complete candle with a timestamp later
than the latest displayed candle. On an empty chart it adds the first candle.
`update_candle(candle)` replaces the latest candle and requires its timestamp
to equal the latest displayed timestamp. Neither method changes older candles
or calculates indicator values. Each accepts a mapping or pandas Series with
`timestamp`, `open`, `high`, `low`, `close`, and `volume`; timestamps follow
the same aware/naive IST handling as the initial DataFrame. Reject malformed,
non-finite, out-of-order, or inconsistent OHLC values with descriptive errors.
Do not fill missing intervals.

Indicators are externally calculated and added one plotted series per call.
`data` may be a timestamp-indexed Series or a DataFrame containing a
`timestamp` column and one value column. If a DataFrame has multiple value
columns, require `column` explicitly. Support `line`, `area`, `histogram` /
`columns`, `step`, and `dots` styles, with title, color, and width settings.
`pane="main"` overlays the price chart; any other pane name creates a
synchronized panel the first time it is used and reuses it thereafter. Provide
pane resize/removal methods; protect the main pane. Plot data and settings are
registered by unique indicator name so updates retain the original style and
pane.

### Indicator timestamp alignment

- Align every indicator value to a candle by exact timestamp equality after
  timezone normalization. Use the matched candle's horizontal slot; never
  align by row position or nearest timestamp.
- Treat naive timestamps as Asia/Kolkata and compare aware timestamps as the
  same absolute instants. Keep the caller's original indicator index or
  `timestamp` column unchanged; any normalized keys or bar-slot mapping are
  private rendering data.
- Do not shift indicator values forward or backward. A value at one candle's
  timestamp is plotted on that candle only.
- If a candle has no indicator value, render a gap. Do not forward-fill,
  backfill, or interpolate missing values.
- Indicator rows whose timestamps do not match a candle are not plotted; do
  not move them to a neighboring candle. Preserve them in the caller's data.

## Process and IPC architecture

- Create one dedicated child process per chart with
  `multiprocessing.get_context("spawn")`, including on Windows. Chart startup
  in callers must be protected by the usual `if __name__ == "__main__":`
  guard.
- In each child, initialize one `QApplication` and one chart window containing
  a `GraphicsLayoutWidget`; each pane owns its own plot and `ViewBox`, with
  linked X ranges, independent Y ranges, and a shared bottom time axis. All
  candle, indicator, axis, scale, and crosshair objects stay inside the child.
- The child process creates and owns the `QApplication`, windows, plots,
  graphics items, and all other Qt objects. Never pass or share Qt objects
  between parent and child. The parent owns only the Python `Chart` façade,
  process handle, command/response queues, and a validated data mirror.
- Use a command `multiprocessing.Queue` and a response/status queue. Commands
  use an envelope containing a request ID, action, and serializable payload.
  Include `set_data`, `append_candle`, `update_candle`, indicator/pane changes,
  `set_title`, `set_auto_scale`, and `close`. Copy/normalize DataFrame and
  candle payloads before enqueueing so later caller mutations cannot change an
  in-flight command.
- Drain commands on the child's Qt main thread using a Qt timer. Execute them
  in queue order and return a matching acknowledgement or structured error for
  each request. Serialize parent-side request/response access with a lock so
  concurrent API calls cannot consume each other's acknowledgements.
- `show(block=False)` starts the process and waits only for a bounded startup
  handshake. It returns when the chart is ready, so subsequent calls such as
  `set_data()`, `append_candle()`, and `update_indicator()` can be sent safely.
  `block=True` also waits for the child window to exit.
- Validate each operation in the parent before enqueueing, apply it in the
  child, and update the parent mirror only after a successful acknowledgement.
  If the child exits unexpectedly or a request times out, clean up stale
  handles and raise a descriptive chart-process exception; never silently
  accept a command that was not applied.
- `close()` is idempotent: send a close command, let the child destroy the
  window and exit its Qt event loop, then join it. After a bounded grace period
  terminate and, if necessary, kill a stuck process. Join the process and close
  both queues in every path.

## Acceptance and tests

### Large-history responsiveness implementation

The first performance pass uses fixed renderer defaults: open on the latest
500 bars, retain older raw bars for leftward panning, and cap horizontal zoom
out at 1,000 visible bars. It does not aggregate or drop data. The candle
graphics item opts into Qt's extended style option so its `exposedRect` can be
used for true offscreen culling. Candle X indices are cached instead of
allocated on every update, and visible-range autoscaling slices candle and
timestamp-aligned indicator arrays rather than allocating a full-history
index vector and boolean mask. Autoscale requests during continuous navigation
are coalesced to a 16 ms timer. Startup readiness is signaled after the plot
widget paints its first frame. OHLCV IPC payloads use copied NumPy arrays to
avoid converting each value into a separate Python object.

`playground/roughnote.py` reports fetched row count and stage timings for the
real DIXON workflow. It requires the user's configured Dhan access and is not
used for offline verification. A synthetic multi-thousand-candle smoke check
should confirm process startup, first paint, and clean shutdown; measure the
real data path separately before comparing it to the targets of a 2 second
first frame and 30 FPS panning.

The implementation smoke check used 12,000 generated candles: the chart
started through first paint in about 3.1 seconds and closed cleanly. The 2
second target is therefore not yet met on the development machine. Pan frame
rate has not been measured, and the live DIXON data path has not been run.

The time axis also displays a fixed 50-slot empty margin after the latest
candle, with display-only expected timestamps generated from the configured
interval within weekdays and the expected 09:15–15:30 Asia/Kolkata session.
Daily data gets weekday date labels. This prediction does not include exchange
holidays and never creates candles or hover data. Muted dashed separators mark
date changes present in the actual candle timestamps.

- Data tests cover required columns, duplicate columns, invalid timestamps,
  timezone conversion, sorting, empty input, finite OHLCV values, OHLC
  consistency, and no mutation of the original DataFrame.
- Candle update tests cover append to empty/non-empty history, strict timestamp
  ordering, replacing only the latest candle, rejecting older timestamps, and
  preserving data after a rejected command.
- Indicator tests cover Series/DataFrame inputs, timestamp alignment, style and
  pane settings, auto-created/reused RSI and volume panels, resize/removal,
  update after `set_data`, duplicate names, and unknown indicators/panes.
  Include exact timestamp matching, timezone-equivalent instants, one-bar misalignment,
  missing-value gaps, no interpolation/shift, and unchanged input timestamps.
- Chart control tests cover `set_title()`, per-pane `set_auto_scale()`, and
  preserving a manually selected range during data updates.
- IPC tests cover startup readiness, ordered delivery of `set_data` followed by
  candle/indicator updates, success/error acknowledgements, timeouts, unexpected
  child exit, repeated `close()`, and absence of orphaned child processes.
- On Windows, manually confirm the dark no-grid view, right price axis, bottom
  time axis, hover OHLC readout, plus crosshair, two-axis drag pan, horizontal
  wheel zoom over the plot, vertical wheel zoom over the price axis, time-axis
  drag, double-click price auto-scale, double-click full-view reset, preservation
  of manually chosen price ranges during candle updates, multiple independent
  windows, and clean close.
