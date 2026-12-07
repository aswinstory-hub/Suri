\# TASK: Build a Production-Quality Python Chart Class (`Chart.py`)



You are working on a new quantitative research sandbox. Your task is to implement a standalone, reusable, object-oriented charting class in exactly ONE Python file: `Chart.py`.



The charting library has already been selected:



\*\*Repository:\*\* https://github.com/gopalparashar421/lightweight-charts-python



\*\*Package installation:\*\*

```bash

pip install python-lightweight-charts

```



This is a maintained Python fork of TradingView's Lightweight Charts v5.x.



Your implementation must use this exact package, not the original `lightweight-charts-python` repository or another similarly named package.



\---



\# 1. FIRST: INSPECT BEFORE IMPLEMENTING



Before writing any code:



1\. Inspect the existing project structure.

2\. Read the supplied existing classes:

&#x20;  - `Data.py`

&#x20;  - `Ticker.py`

&#x20;  - `Validator.py`

3\. Inspect the actual installed `python-lightweight-charts` package.

4\. If the package is not installed, inspect its official GitHub repository and documentation.

5\. Identify the actual API for:

&#x20;  - Creating and displaying a chart window.

&#x20;  - Loading OHLCV DataFrames.

&#x20;  - Configuring chart options.

&#x20;  - Creating candlestick series.

&#x20;  - Creating histogram series.

&#x20;  - Creating subcharts.

&#x20;  - Managing multiple panes.

&#x20;  - Adding and removing indicators.

&#x20;  - Adding markers.

&#x20;  - Creating horizontal and vertical lines.

&#x20;  - Creating trendlines.

&#x20;  - Enabling drawing tools and the toolbox.

&#x20;  - Updating existing candles.

&#x20;  - Handling chart lifecycle and window closing.

&#x20;  - Handling multiple chart instances.



\*\*Critical rules:\*\*



\- Never invent methods or parameters.

\- Never assume the original library's API is identical to this fork.

\- Verify every method against the installed package or its actual source.

\- Do not implement unsupported functionality using imaginary API calls.

\- If a requested feature is unsupported, explain the limitation and propose a compatible implementation.

\- Do not silently replace the selected package with another library.



Do not begin coding until you understand the available API.



\---



\# 2. EXISTING PROJECT ARCHITECTURE



The existing project contains three established modules.



\## Data.py



Responsible for fetching historical OHLCV data from DhanHQ API v2.



Public interface:



```python

get\_data(

&#x20;   ticker,

&#x20;   start\_date=None,

&#x20;   end\_date=None,

&#x20;   timeframe="1d",

&#x20;   default\_limit=365

)

```



It returns a Pandas DataFrame with:



```python

\[

&#x20;   "timestamp",

&#x20;   "open",

&#x20;   "high",

&#x20;   "low",

&#x20;   "close",

&#x20;   "volume"

]

```



Supported timeframes:



```python

\["1d", "1m", "5m", "15m", "25m", "60m"]

```



Metadata is attached using:



```python

df.attrs

```



\## Ticker.py



Provides ticker metadata using:



```python

Ticker\["RELIANCE"]

Ticker\["TATA\_STEEL"]

```



\## Validator.py



Provides:



```python

validate\_data(df)

```



It validates and cleans the OHLCV DataFrame.



\## Integration rules



The Chart class must:



\- Accept an already prepared DataFrame.

\- Never fetch market data automatically.

\- Never call `get\_data()` internally.

\- Never call `validate\_data()` internally.

\- Never modify the original DataFrame.

\- Never duplicate the functionality of existing modules.

\- Preserve the existing project architecture.



The user is responsible for fetching and validating data before passing it to Chart.



\---



\# 3. MAIN OBJECTIVE



Create a reusable `Chart` class that displays financial charts in independent desktop windows using the selected Python Lightweight Charts package.



The class should provide an abstraction over the underlying charting library.



The user should interact with the Chart class through a clean Python API rather than directly manipulating the underlying library.



The class must support:



1\. Candlestick charts.

2\. Volume histograms.

3\. Crosshair and OHLC information.

4\. Mouse-wheel zooming.

5\. Drag-to-scroll interaction.

6\. Price and time scales.

7\. Multiple chart panes (subcharts).

8\. Horizontal and vertical price/time markers.

9\. Trendlines and drawing tools.

10\. Dark theme.

11\. External indicator visualization.

12\. Future live-data compatibility.



\---



\# 4. CLASS DESIGN



Create one public class:



```python

class Chart:

&#x20;   ...

```



All implementation must exist inside `Chart.py`.



Internal helper classes are permitted if genuinely necessary, but do not create additional files.



Use:



\- Python 3.10+ compatible syntax.

\- Type hints.

\- Clear docstrings.

\- PEP 8 naming conventions.

\- Proper exception handling.

\- Logging instead of excessive print statements.



Keep the implementation modular through private methods.



Suggested internal structure:



```python

class Chart:



&#x20;   def \_\_init\_\_(self, ...):

&#x20;       ...



&#x20;   # Initialization

&#x20;   def \_initialize\_chart(self):

&#x20;       ...



&#x20;   def \_validate\_dataframe(self, df):

&#x20;       ...



&#x20;   def \_prepare\_dataframe(self, df):

&#x20;       ...



&#x20;   # Chart configuration

&#x20;   def \_configure\_chart(self):

&#x20;       ...



&#x20;   # Volume

&#x20;   def \_initialize\_volume(self):

&#x20;       ...



&#x20;   # Indicators

&#x20;   def \_initialize\_indicator\_registry(self):

&#x20;       ...



&#x20;   # Panes

&#x20;   def \_initialize\_panes(self):

&#x20;       ...



&#x20;   # Window management

&#x20;   def \_initialize\_window(self):

&#x20;       ...



&#x20;   # Public API

&#x20;   ...

```



This is a suggested structure, not a requirement to create unnecessary abstractions.



\---



\# 5. CONSTRUCTOR DESIGN



The primary interface must be:



```python

chart = Chart(df)

```



The constructor should accept the following configuration:



```python

chart = Chart(

&#x20;   df,

&#x20;   title=None,

&#x20;   width=1200,

&#x20;   height=800,

&#x20;   theme="dark",

&#x20;   volume=True,

&#x20;   window\_mode="separate",

&#x20;   auto\_scale=True

)

```



Parameters:



| Parameter | Description |

|---|---|

| `df` | Required OHLCV Pandas DataFrame |

| `title` | Optional chart/window title |

| `width` | Initial window width |

| `height` | Initial window height |

| `theme` | Chart theme, default dark |

| `volume` | Whether to display volume |

| `window\_mode` | Separate or shared window |

| `auto\_scale` | Automatically fit chart data |



Validate all constructor parameters.



Use sensible defaults.



Do not make the constructor responsible for fetching or validating market data through external modules.



\---



\# 6. DATAFRAME HANDLING



This is extremely important.



The input DataFrame follows the existing Data.py contract.



Expected structure:



```python

timestamp | open | high | low | close | volume

```



Example:



```python

&#x20;                 timestamp    open    high     low   close  volume

0  2026-11-10 09:15:00+05:30  1450.0  1458.0  1448.0  1455.0  125000

1  2026-11-10 09:20:00+05:30  1455.0  1460.0  1452.0  1459.0   85000

```



Requirements:



\- Accept Pandas DataFrames only.

\- Check that all required columns exist.

\- Reject duplicate column names.

\- Handle empty DataFrames gracefully.

\- Validate timestamp values.

\- Handle timezone-aware timestamps.

\- Handle naive timestamps according to the existing project's IST convention.

\- Preserve chronological ordering.

\- Ensure the chart receives correctly formatted timestamps.

\- Ensure numeric OHLCV values are compatible with the charting package.

\- Do not mutate the original DataFrame.

\- Do not discard additional metadata.

\- Preserve `df.attrs` internally.

\- Do not silently generate missing candles.

\- Do not silently alter prices or volume.



If the package requires a different DataFrame structure, perform the conversion internally.



The user's original DataFrame must remain unchanged.



\---



\# 7. CANDLESTICK CHART



The primary chart must display standard financial candlesticks.



Requirements:



\- Green bullish candles.

\- Red bearish candles.

\- Clearly visible candle bodies and wicks.

\- Appropriate candle spacing.

\- Automatic price scaling.

\- Time axis at the bottom.

\- Price axis on the right.

\- Smooth chart navigation.

\- Dark background.



Use the package's native candlestick functionality.



Do not manually draw candles.



The candlestick series must be the primary series.



\---



\# 8. VOLUME HISTOGRAM



Display volume as a histogram in a separate pane below the main candlestick chart.



Requirements:



\- Green histogram bars for bullish candles.

\- Red histogram bars for bearish candles.

\- Histogram timestamps must align with the candlestick timestamps.

\- Volume must have its own price scale.

\- Volume must not distort the main price scale.

\- The volume pane should be smaller than the main chart pane.

\- Allow volume to be disabled through constructor configuration.



Use the underlying package's native histogram and subchart capabilities.



Do not create a separate window for volume.



\---



\# 9. CROSSHAIR AND OHLC INFORMATION



Enable crosshair interaction.



When the user moves the mouse over a candle, the chart should expose the corresponding:



\- Timestamp.

\- Open.

\- High.

\- Low.

\- Close.

\- Volume.



Use the package's native crosshair and data display capabilities wherever possible.



Requirements:



\- Display values clearly.

\- Use appropriate price precision.

\- Format timestamps consistently.

\- Make the crosshair responsive.

\- Ensure crosshair information corresponds to the actual candle under the cursor.



Do not implement a separate polling loop to detect mouse position.



\---



\# 10. CHART INTERACTIONS



Configure the following interactions:



\### Zooming



\- Mouse wheel should zoom the time axis.

\- Zoom should focus around the cursor where supported.

\- Price-axis scaling should remain intuitive.

\- Avoid accidental extreme zooming.



\### Scrolling



\- Left mouse button dragging should scroll historical candles.

\- Scrolling should not accidentally create drawings.

\- Support navigating through the available historical dataset.



\### Scaling



\- Price axis should support scaling.

\- Automatic scaling should be available.

\- Users should be able to inspect historical price ranges.



Prefer native package interactions over custom JavaScript.



\---



\# 11. MULTIPLE CHART PANES



The Chart class must support multiple panes inside the same chart window.



Examples:



\- Main candlestick pane.

\- Volume pane.

\- RSI pane.

\- MACD pane.

\- Custom indicator panes.



Provide a clean interface for managing panes.



Proposed public methods:



```python

chart.add\_pane(

&#x20;   name="RSI",

&#x20;   height=150

)

```



```python

chart.remove\_pane("RSI")

```



```python

chart.resize\_pane(

&#x20;   name="RSI",

&#x20;   height=200

)

```



```python

chart.move\_pane(

&#x20;   name="RSI",

&#x20;   position=1

)

```



Requirements:



\- Maintain a registry of panes.

\- Each pane must have a unique identifier.

\- Prevent duplicate pane names unless replacement is explicitly requested.

\- Validate pane dimensions.

\- Allow panes to be removed.

\- Ensure removal does not accidentally remove the main candlestick chart.

\- Ensure timestamps remain synchronized across panes.

\- Ensure multiple panes can coexist.



Use the selected package's native Subcharts and pane-management API.



Verify the actual signatures before implementing.



\---



\# 12. INDICATOR VISUALIZATION



The Chart class must support indicators calculated externally.



\*\*The Chart class must never calculate indicators.\*\*



Do not implement SMA, EMA, RSI, MACD, VWAP, Supertrend or other indicator calculations inside this class.



Another module will eventually calculate these values.



The Chart class is responsible only for displaying them.



\## Indicator input



Support Pandas DataFrames or Series containing timestamps and calculated values.



Example:



```python

indicator\_df = pd.DataFrame({

&#x20;   "timestamp": timestamps,

&#x20;   "ema\_20": ema\_values,

&#x20;   "ema\_50": ema\_values\_2

})

```



\## Proposed interface



```python

chart.add\_indicator(

&#x20;   name="EMA",

&#x20;   data=indicator\_df,

&#x20;   pane="main",

&#x20;   color="#2196F3",

&#x20;   width=2

)

```



For indicators in separate panes:



```python

chart.add\_indicator(

&#x20;   name="RSI",

&#x20;   data=rsi\_df,

&#x20;   pane="RSI",

&#x20;   color="#FFA726"

)

```



Requirements:



\- Support multiple indicators.

\- Support multiple indicator columns.

\- Support overlay indicators on the main candlestick pane.

\- Support indicators in separate panes.

\- Support configurable colors and line widths.

\- Support removing individual indicators.

\- Support updating indicator data.

\- Maintain an indicator registry.

\- Validate timestamps and numerical values.

\- Align indicator data using timestamps, not blindly by row position.

\- Do not change the original indicator DataFrame.



Provide:



```python

chart.remove\_indicator("EMA")

```



```python

chart.update\_indicator("EMA", new\_data)

```



Indicator names must be managed consistently.



If the underlying package requires different series types for different indicators, expose a clean abstraction over them.



\---



\# 13. MARKERS AND ANNOTATIONS



Support adding price and time annotations.



Provide methods for:



\### Horizontal price line



```python

chart.add\_horizontal\_line(

&#x20;   price=2500,

&#x20;   color="#FFA726",

&#x20;   label="Resistance",

&#x20;   style="dashed"

)

```



\### Vertical time line



```python

chart.add\_vertical\_line(

&#x20;   timestamp="2026-11-10 11:00:00+05:30",

&#x20;   color="#2196F3",

&#x20;   label="Entry"

)

```



\### Trading markers



Support buy and sell markers.



Example:



```python

chart.add\_marker(

&#x20;   timestamp=timestamp,

&#x20;   position="below",

&#x20;   shape="arrow\_up",

&#x20;   color="green",

&#x20;   text="BUY"

)

```



And:



```python

chart.add\_marker(

&#x20;   timestamp=timestamp,

&#x20;   position="above",

&#x20;   shape="arrow\_down",

&#x20;   color="red",

&#x20;   text="SELL"

)

```



Requirements:



\- Support multiple markers.

\- Support labels.

\- Validate marker positions and timestamps.

\- Allow markers to be removed.

\- Keep marker data independent of the original OHLCV DataFrame.



\---



\# 14. DRAWING TOOLS



Enable the package's native Toolbox and drawing functionality.



Desired drawing capabilities:



\- Trendlines.

\- Horizontal lines.

\- Vertical lines.

\- Rays.

\- Rectangles.



Requirements:



\- Drawing tools should be accessible through the chart interface.

\- Drawings should be interactive where supported.

\- Users should be able to create and edit drawings using the mouse.

\- Drawing interactions must not interfere with normal chart scrolling and zooming.

\- Do not implement a custom drawing engine if the package already provides the required Toolbox.



Inspect the actual fork's drawing API before implementation.



If drawing persistence is supported, keep the design extensible for future saving and loading of drawings.



Do not introduce a database or file persistence system in this version.



\---



\# 15. DARK THEME



Dark theme must be the default.



Use a clean professional trading-terminal appearance.



Suggested visual direction:



\- Dark charcoal background.

\- Subtle grid lines.

\- Green bullish candles.

\- Red bearish candles.

\- Muted axis labels.

\- Clear crosshair.

\- Readable volume bars.

\- High contrast for indicator lines.



Use the package's supported chart configuration.



Do not add unnecessary decorative UI elements.



Keep the chart visually clean and focused on market data.



If the package supports multiple themes, design the configuration so additional themes can be added later.



\---



\# 16. WINDOW MANAGEMENT



The Chart class must support two window modes.



\## Mode A: Separate windows



```python

chart = Chart(

&#x20;   df,

&#x20;   window\_mode="separate"

)

```



Each Chart instance should have its own independent chart window.



Multiple Chart objects should be able to coexist.



\## Mode B: Shared window



```python

chart = Chart(

&#x20;   df,

&#x20;   window\_mode="shared"

)

```



Shared mode should reuse a single chart window.



Creating another Chart instance in shared mode should reuse the existing shared window and replace its displayed chart/data rather than creating another independent window.



The shared window must be able to switch between tickers and datasets.



Requirements:



\- Do not accidentally create duplicate windows.

\- Handle closing the shared window.

\- Handle closing individual chart instances.

\- Avoid stale references.

\- Ensure switching datasets does not leave old indicators or markers attached unintentionally.

\- Make window lifecycle behavior predictable.



Use a class-level window manager or another appropriate architecture contained entirely within `Chart.py`.



\*\*Important:\*\* Verify whether the selected package actually supports this behavior. If it does not, investigate the smallest compatible implementation using its supported APIs. Do not pretend that a separate-window API automatically provides shared-window functionality.



\---



\# 17. FUTURE LIVE-DATA COMPATIBILITY



Live streaming is NOT part of the current implementation.



However, the architecture must accommodate it.



Eventually, another module will supply live market updates.



The future interface should conceptually support:



```python

chart.update(new\_candle)

```



And:



```python

chart.update\_tick(

&#x20;   price=2500,

&#x20;   volume=100

)

```



Do not implement:



\- Dhan WebSocket connections.

\- Broker authentication.

\- Tick subscriptions.

\- Live data fetching.

\- Background market-data threads.

\- Automatic candle aggregation.

\- Trading logic.



For this version:



\- Implement only the historical data loading functionality.

\- Keep the internal series-management design compatible with incremental updates.

\- If a public update method is implemented now, it must use the package's actual update API and must not pretend to provide a complete live feed.

\- Clearly document any future functionality that is intentionally deferred.



The Chart class must not become a market-data engine.



\---



\# 18. PUBLIC API SUMMARY



The following is the intended public interface.



Implement the methods supported by the selected package.



```python

class Chart:



&#x20;   def \_\_init\_\_(

&#x20;       self,

&#x20;       df,

&#x20;       title=None,

&#x20;       width=1200,

&#x20;       height=800,

&#x20;       theme="dark",

&#x20;       volume=True,

&#x20;       window\_mode="separate",

&#x20;       auto\_scale=True

&#x20;   ):

&#x20;       ...



&#x20;   def show(self, block=True):

&#x20;       ...



&#x20;   def close(self):

&#x20;       ...



&#x20;   def set\_data(self, df):

&#x20;       ...



&#x20;   def add\_pane(self, name, height=150):

&#x20;       ...



&#x20;   def remove\_pane(self, name):

&#x20;       ...



&#x20;   def resize\_pane(self, name, height):

&#x20;       ...



&#x20;   def move\_pane(self, name, position):

&#x20;       ...



&#x20;   def add\_indicator(

&#x20;       self,

&#x20;       name,

&#x20;       data,

&#x20;       pane="main",

&#x20;       color=None,

&#x20;       width=2

&#x20;   ):

&#x20;       ...



&#x20;   def remove\_indicator(self, name):

&#x20;       ...



&#x20;   def update\_indicator(self, name, new\_data):

&#x20;       ...



&#x20;   def add\_horizontal\_line(

&#x20;       self,

&#x20;       price,

&#x20;       color=None,

&#x20;       label=None,

&#x20;       style="solid"

&#x20;   ):

&#x20;       ...



&#x20;   def add\_vertical\_line(

&#x20;       self,

&#x20;       timestamp,

&#x20;       color=None,

&#x20;       label=None

&#x20;   ):

&#x20;       ...



&#x20;   def add\_marker(

&#x20;       self,

&#x20;       timestamp,

&#x20;       position,

&#x20;       shape,

&#x20;       color,

&#x20;       text=None

&#x20;   ):

&#x20;       ...



&#x20;   def remove\_marker(self, marker\_id):

&#x20;       ...



&#x20;   def update(self, new\_candle):

&#x20;       ...



&#x20;   def update\_tick(self, price, volume=None):

&#x20;       ...

```



This is the desired API, not permission to invent unsupported package functionality.



Where the underlying library has limitations, explain them and make the smallest necessary adjustment while preserving the overall design.



Do not add dozens of unnecessary public methods.



\---



\# 19. ERROR HANDLING



Implement meaningful validation and exceptions.



Examples:



\- Non-DataFrame input: `TypeError`.

\- Missing OHLCV columns: `ValueError`.

\- Duplicate column names: `ValueError`.

\- Invalid timestamps: `ValueError`.

\- Invalid window mode: `ValueError`.

\- Invalid theme: `ValueError`.

\- Invalid pane dimensions: `ValueError`.

\- Duplicate indicator names: clearly defined behavior.

\- Unknown pane: `KeyError` or a documented custom exception.

\- Unknown indicator: `KeyError`.

\- Invalid marker timestamp: `ValueError`.

\- Operations on closed charts: meaningful exception.



Do not suppress errors silently.



Do not use broad exception handling that hides programming errors.



Provide descriptive error messages.



\---



\# 20. PERFORMANCE REQUIREMENTS



The chart will eventually be used for quantitative research.



Therefore:



\- Avoid unnecessary DataFrame copies.

\- Avoid unnecessary row-by-row Python processing.

\- Prefer vectorized Pandas operations.

\- Avoid recalculating the complete dataset when only a new candle arrives.

\- Avoid creating duplicate series.

\- Avoid unnecessary rendering updates.

\- Keep indicator and pane registries efficient.

\- Avoid background polling.

\- Avoid unnecessary threads and processes.



The class should remain usable with reasonably large historical datasets.



Do not sacrifice correctness for premature optimization.



\---



\# 21. FILE AND IMPLEMENTATION RESTRICTIONS



This is a strict requirement.



Create exactly one new file:



`Chart.py`



Do not:



\- Modify `Data.py`.

\- Modify `Ticker.py`.

\- Modify `Validator.py`.

\- Create a separate configuration file.

\- Create HTML files.

\- Create JavaScript files.

\- Create CSS files.

\- Create additional Python modules.

\- Add a database.

\- Add a backend server.

\- Create a React frontend.

\- Change the existing project architecture.



All implementation must be contained within `Chart.py`.



Use the selected package's built-in functionality wherever possible.



\---



\# 22. USAGE EXAMPLES



The finished class should support usage similar to the following.



\## Example 1: Basic chart



```python

from Data import get\_data

from Ticker import Ticker

from Validator import validate\_data

from Chart import Chart



df = get\_data(

&#x20;   ticker=Ticker\["RELIANCE"],

&#x20;   timeframe="5m"

)



df = validate\_data(df)



chart = Chart(df)



chart.show()

```



Adapt imports to the existing package structure if necessary.



\## Example 2: Custom chart configuration



```python

chart = Chart(

&#x20;   df,

&#x20;   title="RELIANCE",

&#x20;   width=1400,

&#x20;   height=900,

&#x20;   theme="dark",

&#x20;   volume=True,

&#x20;   window\_mode="separate"

)



chart.show()

```



\## Example 3: Add an external indicator



```python

chart.add\_indicator(

&#x20;   name="EMA",

&#x20;   data=ema\_df,

&#x20;   pane="main",

&#x20;   color="#2196F3",

&#x20;   width=2

)

```



\## Example 4: Add an indicator pane



```python

chart.add\_pane(

&#x20;   name="RSI",

&#x20;   height=150

)



chart.add\_indicator(

&#x20;   name="RSI",

&#x20;   data=rsi\_df,

&#x20;   pane="RSI",

&#x20;   color="#FFA726"

)

```



\## Example 5: Add annotations



```python

chart.add\_horizontal\_line(

&#x20;   price=2500,

&#x20;   color="orange",

&#x20;   label="Resistance"

)



chart.add\_marker(

&#x20;   timestamp=timestamp,

&#x20;   position="below",

&#x20;   shape="arrow\_up",

&#x20;   color="green",

&#x20;   text="BUY"

)

```



\## Example 6: Multiple independent windows



```python

chart1 = Chart(reliance\_df)

chart2 = Chart(infy\_df)



chart1.show(block=False)

chart2.show(block=False)

```



\## Example 7: Shared window



```python

chart1 = Chart(

&#x20;   reliance\_df,

&#x20;   window\_mode="shared"

)



chart2 = Chart(

&#x20;   infy\_df,

&#x20;   window\_mode="shared"

)

```



The shared window should reuse the same window and display the latest selected dataset.



\---



\# 23. TESTING AND VERIFICATION



Before declaring the implementation complete, verify:



1\. Chart initializes with a valid DataFrame.

2\. Candlestick data displays correctly.

3\. Volume histogram displays correctly.

4\. Dark theme is applied.

5\. Crosshair displays the correct OHLC information.

6\. Mouse zoom works.

7\. Drag scrolling works.

8\. Additional panes can be created.

9\. Additional panes can be removed.

10\. Indicators can be displayed on the main pane.

11\. Indicators can be displayed on secondary panes.

12\. Multiple indicators can coexist.

13\. Horizontal lines work.

14\. Vertical lines work.

15\. Markers work.

16\. Drawing tools are available where supported.

17\. Multiple separate windows can coexist.

18\. Shared window mode behaves as documented.

19\. Empty DataFrames are handled properly.

20\. Invalid input raises meaningful exceptions.

21\. The original DataFrame remains unchanged.

22\. Closing windows does not leave stale chart references.



Use small synthetic DataFrames for tests where appropriate.



Do not create permanent test files. Testing scripts should be temporary or executed directly.



If desktop GUI execution is unavailable in the current environment, perform all possible non-GUI checks and explicitly identify the tests that still require manual verification.



\---



\# 24. FINAL DELIVERABLE



Your final deliverable must be:



`Chart.py`



After implementation:



1\. Show the complete public API.

2\. Explain the internal architecture briefly.

3\. List the features successfully implemented.

4\. List features that could not be implemented because of package limitations.

5\. List dependencies.

6\. Provide basic usage instructions.

7\. Report which tests passed and which could not be executed.

8\. Confirm that no existing files were modified.

9\. Confirm that exactly one new source file was created.



Do not claim a feature works unless you have verified it.



\*\*Final instruction: Build a clean, extensible, reliable charting abstraction for a quantitative research sandbox. Prioritize correct functionality, maintainability, and integration with the existing DataFrame architecture over unnecessary complexity.\*\*

