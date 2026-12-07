"""Qt window and pane layout for the process-isolated Chart API."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import Any

import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt import QtCore, QtGui, QtWidgets

from Core._chart_items import CandlestickItem


_BG = "#0C0F12"
_PLOT_BG = "#101418"
_PANEL_BG = "#13181E"
_TEXT = "#C6CDD6"
_MUTED = "#7D8996"
_BORDER = "#252C34"
_AXIS_TEXT = "#9BA7B4"
_AXIS_TICK = "#56616D"
_CROSSHAIR = "#8A96A3"
_BULL = "#31D17C"
_BEAR = "#FF554A"
_DEFAULT_PLOT = "#55B8FF"
_STYLES = {"line", "area", "histogram", "columns", "step", "dots"}
INITIAL_VISIBLE_BARS = 500
MAX_VISIBLE_BARS = 1000
RIGHT_PADDING_BARS = 50
_SESSION_OPEN = time(9, 15)
_SESSION_CLOSE = time(15, 30)
_TIMEFRAME_MINUTES = {"1m": 1, "5m": 5, "15m": 15, "25m": 25, "60m": 60}


def _next_weekday(day: date) -> date:
    day += timedelta(days=1)
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return day


def _future_session_timestamps(
    timestamps: list[str], timeframe: str, count: int
) -> list[str]:
    """Build display-only weekday timestamps within expected NSE sessions."""
    if not timestamps or count <= 0:
        return []
    last = datetime.fromisoformat(timestamps[-1])
    if timeframe == "1d":
        future: list[str] = []
        current = last
        while len(future) < count:
            day = _next_weekday(current.date())
            current = datetime.combine(day, current.timetz())
            future.append(current.isoformat())
        return future

    minutes = _TIMEFRAME_MINUTES.get(timeframe)
    if minutes is None and len(timestamps) > 1:
        previous = datetime.fromisoformat(timestamps[-2])
        delta_seconds = (last - previous).total_seconds()
        minutes = max(1, int(round(delta_seconds / 60)))
    if minutes is None:
        return []

    step = timedelta(minutes=minutes)
    current = last
    future = []
    while len(future) < count:
        candidate = current + step
        if candidate.weekday() >= 5 or candidate.time() >= _SESSION_CLOSE:
            candidate = datetime.combine(
                _next_weekday(current.date()), _SESSION_OPEN, tzinfo=current.tzinfo
            )
        elif candidate.time() < _SESSION_OPEN:
            candidate = datetime.combine(
                candidate.date(), _SESSION_OPEN, tzinfo=candidate.tzinfo
            )
        current = candidate
        future.append(current.isoformat())
    return future


class _ChartGraphicsLayoutWidget(pg.GraphicsLayoutWidget):
    """Graphics layout that signals after its first actual paint."""

    first_paint = QtCore.Signal()

    def __init__(self) -> None:
        super().__init__()
        self._painted_once = False

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802
        super().paintEvent(event)
        if not self._painted_once:
            self._painted_once = True
            self.first_paint.emit()


def _draw_chart_mark(painter: QtGui.QPainter, rect: QtCore.QRectF) -> None:
    """Paint a centered candle mark into an arbitrary square rectangle."""
    painter.save()
    painter.translate(rect.topLeft())
    painter.scale(rect.width() / 40.0, rect.height() / 40.0)
    painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
    painter.setPen(pg.mkPen("#274936", width=1))
    painter.setBrush(pg.mkBrush("#15241D"))
    painter.drawRoundedRect(QtCore.QRectF(1, 1, 38, 38), 11, 11)

    candles = (
        (9.0, 18.0, 4.0, 9.0, 13.0, 31.0, _BULL),
        (18.0, 11.0, 4.0, 17.0, 7.0, 33.0, _BEAR),
        (27.0, 16.0, 4.0, 10.0, 12.0, 32.0, _BULL),
    )
    for x, top, width, height, wick_top, wick_bottom, color in candles:
        center_x = x + width / 2
        painter.setPen(QtGui.QPen(QtGui.QColor(color), 1.6))
        painter.drawLine(
            QtCore.QPointF(center_x, wick_top),
            QtCore.QPointF(center_x, wick_bottom),
        )
        painter.setPen(QtCore.Qt.PenStyle.NoPen)
        painter.setBrush(QtGui.QColor(color))
        painter.drawRoundedRect(QtCore.QRectF(x, top, width, height), 1.5, 1.5)
    painter.restore()


def _make_chart_icon() -> QtGui.QIcon:
    """Build crisp native window/taskbar icons at common Windows sizes."""
    icon = QtGui.QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256):
        pixmap = QtGui.QPixmap(size, size)
        pixmap.fill(QtCore.Qt.GlobalColor.transparent)
        painter = QtGui.QPainter(pixmap)
        _draw_chart_mark(painter, QtCore.QRectF(0, 0, size, size))
        painter.end()
        icon.addPixmap(pixmap)
    return icon


class ChartLogo(QtWidgets.QWidget):
    """Small native mark made from the chart's own candle motif."""

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(40, 40)
        self.setToolTip("Suri Research Chart")

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802
        del event
        painter = QtGui.QPainter(self)
        _draw_chart_mark(painter, QtCore.QRectF(self.rect()))
        painter.end()


class TimeAxis(pg.AxisItem):
    """Format integer bar slots with the original Asia/Kolkata timestamps."""

    def __init__(self, timestamps: list[str], timeframe: str) -> None:
        super().__init__(orientation="bottom")
        self.timestamps = timestamps
        self.timeframe = timeframe
        self.future_timestamps: list[str] = []
        self.timezone = "Asia/Kolkata"
        self.setCursor(QtCore.Qt.CursorShape.SizeHorCursor)

    def tickStrings(self, values: list[float], scale: float, spacing: float) -> list[str]:  # noqa: N802
        del scale, spacing
        labels: list[str] = []
        previous_date = None
        for value in values:
            index = int(round(value))
            if index < 0:
                labels.append("")
                continue
            if index < len(self.timestamps):
                stamp_text = self.timestamps[index]
            elif index - len(self.timestamps) < len(self.future_timestamps):
                stamp_text = self.future_timestamps[index - len(self.timestamps)]
            else:
                labels.append("")
                continue
            stamp = datetime.fromisoformat(stamp_text)
            if self.timeframe == "1d":
                labels.append(stamp.strftime("%d %b"))
            elif previous_date is None or stamp.date() != previous_date:
                labels.append(stamp.strftime("%d %b\n%H:%M"))
            else:
                labels.append(stamp.strftime("%H:%M"))
            previous_date = stamp.date()
        return labels


class PriceAxis(pg.AxisItem):
    """Price axis with readable ticks and double-click auto-scale."""

    def __init__(self, orientation: str, auto_scale_callback: Any) -> None:
        super().__init__(orientation=orientation)
        self.auto_scale_callback = auto_scale_callback
        self.setCursor(QtCore.Qt.CursorShape.SizeVerCursor)
        self.setWidth(84)

    def tickStrings(self, values: list[float], scale: float, spacing: float) -> list[str]:  # noqa: N802
        del scale, spacing
        return [f"{value:,.2f}" for value in values]

    def mouseDoubleClickEvent(self, event: Any) -> None:  # noqa: N802
        self.auto_scale_callback()
        event.accept()


class ChartViewBox(pg.ViewBox):
    """Two-dimensional pan view with horizontal plot-area wheel zoom."""

    def __init__(
        self,
        pane_name: str,
        manual_price_callback: Any,
        reset_callback: Any,
    ) -> None:
        super().__init__(enableMenu=False, defaultPadding=0.0)
        self.pane_name = pane_name
        self.manual_price_callback = manual_price_callback
        self.reset_callback = reset_callback
        self.setMouseMode(pg.ViewBox.PanMode)
        self.setMouseEnabled(x=True, y=True)
        self.setCursor(QtCore.Qt.CursorShape.CrossCursor)

    def wheelEvent(self, event: Any, axis: int | None = None) -> None:  # noqa: N802
        # Wheel over the plot is always time zoom. AxisItem redirects wheel
        # events over the right price scale to axis=1 for vertical price zoom.
        target_axis = 0 if axis is None else axis
        if target_axis == 1:
            self.manual_price_callback(self.pane_name)
        super().wheelEvent(event, axis=target_axis)

    def mouseDragEvent(self, event: Any, axis: int | None = None) -> None:  # noqa: N802
        if event.isStart():
            self.setCursor(QtCore.Qt.CursorShape.ClosedHandCursor)
        elif event.isFinish():
            self.setCursor(QtCore.Qt.CursorShape.CrossCursor)
        if event.isStart() and event.button() != QtCore.Qt.MouseButton.RightButton:
            if axis in (None, 1):
                self.manual_price_callback(self.pane_name)
        elif event.isStart() and axis in (None, 1):
            self.manual_price_callback(self.pane_name)
        super().mouseDragEvent(event, axis=axis)

    def mouseDoubleClickEvent(self, event: Any) -> None:  # noqa: N802
        self.reset_callback()
        event.accept()


@dataclass
class _Pane:
    name: str
    height: int
    auto_scale: bool
    plot: pg.PlotItem
    view: ChartViewBox
    price_axis: PriceAxis
    candles: CandlestickItem | None = None
    plots: dict[str, dict[str, Any]] = field(default_factory=dict)
    vertical_crosshair: pg.InfiniteLine | None = None
    horizontal_crosshair: pg.InfiniteLine | None = None


class ChartWindow(QtWidgets.QMainWindow):
    """A single chart window; every Qt object is created in its child process."""

    def __init__(self, snapshot: dict[str, Any], width: int, height: int) -> None:
        super().__init__()
        self._snapshot = snapshot
        self._timestamps: list[str] = list(snapshot["timestamps"])
        self._timeframe = str(snapshot.get("timeframe") or "unspecified")
        self._candle_count = len(self._timestamps)
        self._ohlcv = self._read_candles(snapshot)
        self._x_indices = np.arange(self._ohlcv["open"].size, dtype=np.float64)
        self._panes: dict[str, _Pane] = {}
        self._session_separators: list[pg.InfiniteLine] = []
        self._pane_order: list[str] = []
        self._closing_from_command = False
        self._fitting = False
        self._time_tag: pg.TextItem | None = None
        self._time_tag_pane: str | None = None
        self._hover_index = 0.0
        self._header_font = QtGui.QFontDatabase.systemFont(
            QtGui.QFontDatabase.SystemFont.GeneralFont
        )
        self._header_font.setPointSize(10)
        self._title_font = QtGui.QFont(self._header_font)
        self._title_font.setPointSize(13)
        self._title_font.setWeight(QtGui.QFont.Weight.DemiBold)
        self._readout_font = QtGui.QFont(self._header_font)
        self._readout_font.setPointSize(9)

        self._window_icon = _make_chart_icon()
        self.setWindowIcon(self._window_icon)
        app = QtWidgets.QApplication.instance()
        if app is not None:
            app.setWindowIcon(self._window_icon)

        self.setWindowTitle(str(snapshot["title"]))
        self.resize(width, height)
        self.setMinimumSize(560, 360)
        self.setStyleSheet(
            f"""
            QMainWindow, QWidget {{
                background-color: {_BG};
                color: {_TEXT};
                font-family: "{self._header_font.family()}";
            }}
            QLabel#chartTitle {{
                color: #F1F4F7;
            }}
            QLabel#chartSubtitle {{
                color: {_MUTED};
                font-size: 8pt;
                background-color: #1A2229;
                border: 1px solid {_BORDER};
                border-radius: 5px;
                padding: 2px 7px;
            }}
            QLabel#ohlcTime, QLabel.readoutKey, QLabel.readoutValue {{
                background-color: transparent;
            }}
            QFrame#readoutFrame {{
                background-color: {_PANEL_BG};
                border: 1px solid {_BORDER};
                border-radius: 9px;
            }}
            QLabel.readoutKey {{
                color: {_MUTED};
                font-size: 8pt;
            }}
            QLabel.readoutValue {{
                font-size: 9pt;
                font-weight: 600;
            }}
            QPushButton#latestButton {{
                color: {_TEXT};
                background-color: {_PANEL_BG};
                border: 1px solid {_BORDER};
                border-radius: 5px;
                padding: 3px 10px;
            }}
            QPushButton#latestButton:hover {{
                background-color: #202831;
                border-color: #40505E;
            }}
            """
        )

        root = QtWidgets.QWidget(self)
        layout = QtWidgets.QVBoxLayout(root)
        layout.setContentsMargins(12, 8, 10, 4)
        layout.setSpacing(8)
        header = QtWidgets.QHBoxLayout()
        header.setContentsMargins(2, 2, 2, 5)
        header.setSpacing(11)
        header.addWidget(ChartLogo())

        title_box = QtWidgets.QVBoxLayout()
        title_box.setContentsMargins(0, 0, 0, 0)
        title_box.setSpacing(1)
        self.title_label = QtWidgets.QLabel(str(snapshot["title"]))
        self.title_label.setObjectName("chartTitle")
        self.title_label.setFont(self._title_font)
        self.subtitle_label = QtWidgets.QLabel(
            f"{snapshot.get('timeframe') or 'unspecified'} timeframe"
        )
        self.subtitle_label.setObjectName("chartSubtitle")
        self.subtitle_label.setFont(self._header_font)
        title_box.addWidget(self.title_label)
        title_box.addWidget(self.subtitle_label)
        header.addLayout(title_box)
        header.addStretch(1)

        self.readout_frame = QtWidgets.QFrame()
        self.readout_frame.setObjectName("readoutFrame")
        readout_layout = QtWidgets.QHBoxLayout(self.readout_frame)
        readout_layout.setContentsMargins(11, 5, 11, 5)
        readout_layout.setSpacing(12)
        self._ohlc_time = QtWidgets.QLabel("Hover a candle")
        self._ohlc_time.setObjectName("ohlcTime")
        self._ohlc_time.setFont(self._readout_font)
        self._ohlc_time.setStyleSheet(f"color: {_MUTED};")
        readout_layout.addWidget(self._ohlc_time)
        self._ohlc_values: dict[str, QtWidgets.QLabel] = {}
        for key, color in (
            ("O", "#D5DCE3"),
            ("H", _BULL),
            ("L", _BEAR),
            ("C", _TEXT),
        ):
            cell = QtWidgets.QVBoxLayout()
            cell.setContentsMargins(0, 0, 0, 0)
            cell.setSpacing(0)
            key_label = QtWidgets.QLabel(key)
            key_label.setProperty("class", "readoutKey")
            key_label.setFont(self._readout_font)
            value_label = QtWidgets.QLabel("—")
            value_label.setProperty("class", "readoutValue")
            value_label.setFont(self._readout_font)
            value_label.setStyleSheet(f"color: {color};")
            self._ohlc_values[key] = value_label
            cell.addWidget(key_label, alignment=QtCore.Qt.AlignmentFlag.AlignHCenter)
            cell.addWidget(value_label, alignment=QtCore.Qt.AlignmentFlag.AlignHCenter)
            readout_layout.addLayout(cell)
        header.addWidget(self.readout_frame)
        layout.addLayout(header)

        self.graphics = _ChartGraphicsLayoutWidget()
        self.graphics.setBackground(_BG)
        self.graphics.setMinimumSize(540, 320)
        self.graphics.ci.layout.setVerticalSpacing(3)
        layout.addWidget(self.graphics, 1)
        chart_footer = QtWidgets.QHBoxLayout()
        chart_footer.setContentsMargins(0, 0, 4, 2)
        chart_footer.addStretch(1)
        self.latest_button = QtWidgets.QPushButton("Latest")
        self.latest_button.setObjectName("latestButton")
        self.latest_button.setCursor(QtCore.Qt.CursorShape.PointingHandCursor)
        self.latest_button.setToolTip("Move the time view to the latest candle")
        self.latest_button.setFixedHeight(27)
        self.latest_button.clicked.connect(self._go_to_latest)
        chart_footer.addWidget(self.latest_button)
        layout.addLayout(chart_footer)
        self._price_tag_background = QtWidgets.QGraphicsRectItem()
        self._price_tag_background.setPen(QtGui.QPen(QtGui.QColor("#40505E"), 1))
        self._price_tag_background.setBrush(QtGui.QColor("#1A2229"))
        self._price_tag_background.setZValue(999)
        self.graphics.scene().addItem(self._price_tag_background)
        self._price_tag = pg.TextItem(
            text="",
            color="#E4EAF0",
            anchor=(0.0, 0.5),
        )
        self._price_tag.setZValue(1000)
        self.graphics.scene().addItem(self._price_tag)
        self._price_tag_background.hide()
        self._price_tag.hide()
        self._active_price_tag: tuple[_Pane, float] | None = None
        self.setCentralWidget(root)
        self._autoscale_pending: set[str] = set()
        self._autoscale_timer = QtCore.QTimer(self)
        self._autoscale_timer.setSingleShot(True)
        self._autoscale_timer.setInterval(16)
        self._autoscale_timer.timeout.connect(self._flush_autoscale)

        self._add_pane("main", 0, is_main=True)
        self._panes["main"].candles = CandlestickItem(_BULL, _BEAR)
        self._panes["main"].plot.addItem(self._panes["main"].candles)
        self._set_candle_arrays(self._ohlcv)
        self._create_crosshair_items()

        for pane in snapshot.get("panes", []):
            if pane["name"] != "main":
                self._add_pane(pane["name"], int(pane["height"]), is_main=False)
                self._panes[pane["name"]].auto_scale = bool(pane["auto_scale"])
        for indicator in snapshot.get("indicators", []):
            self._add_indicator(indicator)

        self._refresh_axis_visibility()
        self._refresh_axis_timestamps()
        self._refresh_session_separators()
        self._set_initial_ranges(bool(snapshot["auto_scale"]))
        self.graphics.scene().sigMouseMoved.connect(self._mouse_moved)
        self.graphics.viewport().setCursor(QtCore.Qt.CursorShape.CrossCursor)

    @staticmethod
    def _read_candles(snapshot: dict[str, Any]) -> dict[str, np.ndarray]:
        count = len(snapshot["timestamps"])
        capacity = max(16, 1 << max(0, (count - 1).bit_length()))
        columns: dict[str, np.ndarray] = {}
        for name in ("open", "high", "low", "close", "volume"):
            values = np.empty(capacity, dtype=np.float64)
            source = np.asarray(snapshot[name], dtype=np.float64)
            values[:count] = source
            columns[name] = values
        return columns

    def _add_pane(self, name: str, height: int, *, is_main: bool) -> _Pane:
        if name in self._panes:
            return self._panes[name]
        if not is_main and (not name.strip() or name == "main"):
            raise ValueError("A secondary pane must have a unique non-empty name.")
        price_axis = PriceAxis(
            "right", lambda pane_name=name: self._auto_scale_pane(pane_name)
        )
        view = ChartViewBox(
            name,
            self._manual_price_changed,
            self._reset_full_view,
        )
        bottom_axis = TimeAxis(self._timestamps, self._timeframe)
        plot = pg.PlotItem(
            viewBox=view,
            axisItems={"right": price_axis, "bottom": bottom_axis},
        )
        plot.setMenuEnabled(False)
        plot.showGrid(x=True, y=True, alpha=0.13)
        plot.hideAxis("left")
        plot.showAxis("right")
        plot.hideAxis("top")
        plot.setLabel("right", "")
        plot.setLabel("bottom", "")
        plot.setContentsMargins(2, 2, 2, 1)
        plot.setMinimumHeight(180 if is_main else height)
        view.setBackgroundColor(_PLOT_BG)
        view.setLimits(minXRange=1.0, maxXRange=MAX_VISIBLE_BARS, minYRange=1e-9)
        view.setDefaultPadding(0.0)
        view.sigRangeChanged.connect(lambda *_args, key=name: self._range_changed(key))
        row = len(self._pane_order)
        self.graphics.addItem(plot, row=row, col=0)
        self.graphics.ci.layout.setRowStretchFactor(row, 1 if is_main else 0)
        if not is_main:
            self.graphics.ci.layout.setRowFixedHeight(row, height)
        pane = _Pane(
            name=name,
            height=height,
            auto_scale=True,
            plot=plot,
            view=view,
            price_axis=price_axis,
        )
        self._panes[name] = pane
        self._pane_order.append(name)
        if not is_main and "main" in self._panes:
            view.setXLink(self._panes["main"].view)
        self._add_pane_crosshairs(pane)
        self._refresh_axis_timestamps()
        return pane

    def _create_crosshair_items(self) -> None:
        for pane in self._panes.values():
            self._add_pane_crosshairs(pane)

    def _add_pane_crosshairs(self, pane: _Pane) -> None:
        if pane.vertical_crosshair is not None:
            return
        pen = pg.mkPen(_CROSSHAIR, width=1, style=QtCore.Qt.PenStyle.DotLine)
        pane.vertical_crosshair = pg.InfiniteLine(
            angle=90, movable=False, pen=pen
        )
        pane.horizontal_crosshair = pg.InfiniteLine(
            angle=0, movable=False, pen=pen
        )
        pane.vertical_crosshair.hide()
        pane.horizontal_crosshair.hide()
        pane.plot.addItem(pane.vertical_crosshair, ignoreBounds=True)
        pane.plot.addItem(pane.horizontal_crosshair, ignoreBounds=True)

    def _refresh_axis_visibility(self) -> None:
        bottom_name = self._pane_order[-1]
        for name, pane in self._panes.items():
            if name == bottom_name:
                pane.plot.showAxis("bottom")
            else:
                pane.plot.hideAxis("bottom")
            pane.price_axis.setPen(pg.mkPen(_BORDER))
            pane.price_axis.setTextPen(pg.mkPen(_AXIS_TEXT))
            pane.price_axis.setTickPen(pg.mkPen(_AXIS_TICK))
            pane.price_axis.setStyle(
                tickTextOffset=9,
                autoExpandTextSpace=True,
                tickLength=4,
                showValues=True,
            )
            pane.price_axis.setTickFont(self._header_font)
            pane.price_axis.setWidth(84)
            axis = pane.plot.getAxis("bottom")
            axis.setPen(pg.mkPen(_BORDER))
            axis.setTextPen(pg.mkPen(_AXIS_TEXT))
            axis.setTickPen(pg.mkPen(_AXIS_TICK))
            axis.setStyle(
                tickTextOffset=8,
                autoExpandTextSpace=True,
                tickLength=4,
                showValues=True,
            )
            axis.setTickFont(self._header_font)
            axis.setHeight(36)
        if self._time_tag is not None and self._pane_order:
            if self._time_tag_pane != bottom_name:
                if self._time_tag_pane in self._panes:
                    self._panes[self._time_tag_pane].plot.removeItem(self._time_tag)
                self._panes[bottom_name].plot.addItem(self._time_tag, ignoreBounds=True)
                self._time_tag_pane = bottom_name
            self._position_time_tag()

    def _set_candle_arrays(self, values: dict[str, np.ndarray]) -> None:
        main = self._panes.get("main")
        if main is None or main.candles is None:
            return
        indices = self._x_indices[: self._candle_count]
        main.candles.set_data(
            indices,
            values["open"][: self._candle_count],
            values["high"][: self._candle_count],
            values["low"][: self._candle_count],
            values["close"][: self._candle_count],
        )

    def _refresh_axis_timestamps(self) -> None:
        for pane in self._panes.values():
            axis = pane.plot.getAxis("bottom")
            if isinstance(axis, TimeAxis):
                axis.timestamps = self._timestamps
                axis.timeframe = self._timeframe
                axis.future_timestamps = _future_session_timestamps(
                    self._timestamps, self._timeframe, RIGHT_PADDING_BARS
                )

    def _refresh_session_separators(self) -> None:
        """Show one dashed divider at each observed trading-date boundary."""
        pane = self._panes.get("main")
        if pane is None:
            return
        for line in self._session_separators:
            pane.plot.removeItem(line)
        self._session_separators.clear()
        if self._candle_count < 2:
            return

        previous_day = datetime.fromisoformat(self._timestamps[0]).date()
        for index in range(1, self._candle_count):
            current_day = datetime.fromisoformat(self._timestamps[index]).date()
            if current_day != previous_day:
                self._add_session_separator(index)
            previous_day = current_day

    def _add_session_separator(self, next_day_index: int) -> None:
        pane = self._panes.get("main")
        if pane is None:
            return
        line = pg.InfiniteLine(
            pos=float(next_day_index) - 0.5,
            angle=90,
            movable=False,
            pen=pg.mkPen(
                _MUTED,
                width=1,
                style=QtCore.Qt.PenStyle.DashLine,
                cosmetic=True,
            ),
        )
        line.setZValue(1)
        pane.plot.addItem(line, ignoreBounds=True)
        self._session_separators.append(line)

    def _serialize_indicator(self, spec: dict[str, Any]) -> dict[str, Any]:
        return dict(spec)

    def _add_indicator(self, spec: dict[str, Any]) -> None:
        name = spec["name"]
        pane_name = spec["pane"]
        if name in self._all_indicator_names():
            raise ValueError(f"Indicator {name!r} already exists.")
        pane = self._panes.get(pane_name)
        if pane is None:
            pane = self._add_pane(pane_name, int(spec.get("pane_height", 160)), is_main=False)
        if spec["style"] not in _STYLES:
            raise ValueError(f"Unsupported plot style: {spec['style']!r}.")
        plot_item = self._make_plot_item(spec)
        pane.plot.addItem(plot_item, ignoreBounds=True)
        pane.plots[name] = {**self._serialize_indicator(spec), "item": plot_item}
        self._refresh_axis_visibility()
        if pane.auto_scale:
            self._auto_scale_pane(pane.name)

    def _all_indicator_names(self) -> set[str]:
        return {
            name
            for pane in self._panes.values()
            for name in pane.plots
        }

    def _make_plot_item(self, spec: dict[str, Any]) -> Any:
        x = np.asarray(spec["x"], dtype=np.float64)
        y = np.asarray(spec["y"], dtype=np.float64)
        finite = np.isfinite(y)
        color = QtGui.QColor(spec["color"] or _DEFAULT_PLOT)
        pen = pg.mkPen(color, width=int(spec["width"]))
        style = spec["style"]
        if style in {"histogram", "columns"}:
            if not finite.any():
                return pg.PlotDataItem(x=[], y=[])
            item = pg.BarGraphItem(
                x=x[finite],
                height=y[finite],
                width=0.72,
                brush=pg.mkBrush(color),
                pen=pg.mkPen(None),
            )
            item.setZValue(5)
            return item
        if style == "dots":
            return pg.PlotDataItem(
                x=x,
                y=y,
                pen=None,
                symbol="o",
                symbolSize=5,
                symbolBrush=pg.mkBrush(color),
                symbolPen=None,
                connect="finite",
            )
        options: dict[str, Any] = {"stepMode": "center"} if style == "step" else {}
        if style == "area" and finite.any():
            options.update(
                fillLevel=float(np.nanmin(y)),
                fillBrush=pg.mkBrush(color.red(), color.green(), color.blue(), 55),
            )
        return pg.PlotDataItem(x=x, y=y, pen=pen, connect="finite", **options)

    def _replace_indicator(self, spec: dict[str, Any]) -> None:
        for pane in self._panes.values():
            current = pane.plots.get(spec["name"])
            if current is None:
                continue
            old_item = current["item"]
            pane.plot.removeItem(old_item)
            new_item = self._make_plot_item(spec)
            pane.plot.addItem(new_item, ignoreBounds=True)
            pane.plots[spec["name"]] = {**self._serialize_indicator(spec), "item": new_item}
            if pane.auto_scale:
                self._auto_scale_pane(pane.name)
            return
        raise KeyError(f"Unknown indicator: {spec['name']!r}.")

    def _remove_indicator(self, name: str) -> None:
        for pane in self._panes.values():
            current = pane.plots.pop(name, None)
            if current is not None:
                pane.plot.removeItem(current["item"])
                if pane.auto_scale:
                    self._auto_scale_pane(pane.name)
                return
        raise KeyError(f"Unknown indicator: {name!r}.")

    def _remove_pane(self, name: str) -> None:
        if name == "main":
            raise ValueError("The main candle pane cannot be removed.")
        pane = self._panes.pop(name, None)
        if pane is None:
            raise KeyError(f"Unknown pane: {name!r}.")
        if self._time_tag_pane == name:
            self._time_tag = None
            self._time_tag_pane = None
        self._pane_order.remove(name)
        self.graphics.removeItem(pane.plot)
        for row, remaining in enumerate(self._pane_order):
            item = self._panes[remaining].plot
            self.graphics.removeItem(item)
            self.graphics.addItem(item, row=row, col=0)
            self.graphics.ci.layout.setRowStretchFactor(row, 1 if remaining == "main" else 0)
            if remaining != "main":
                self.graphics.ci.layout.setRowFixedHeight(row, self._panes[remaining].height)
        self._refresh_axis_visibility()

    def _manual_price_changed(self, name: str) -> None:
        pane = self._panes.get(name)
        if pane is not None:
            pane.auto_scale = False

    def _range_changed(self, name: str) -> None:
        if self._fitting:
            return
        pane = self._panes.get(name)
        if pane is not None and pane.auto_scale:
            self._autoscale_pending.add(name)
            if not self._autoscale_timer.isActive():
                self._autoscale_timer.start()
        self._position_time_tag()
        self._position_price_tag()

    def _flush_autoscale(self) -> None:
        pending, self._autoscale_pending = self._autoscale_pending, set()
        for name in pending:
            pane = self._panes.get(name)
            if pane is not None and pane.auto_scale:
                self._auto_scale_pane(name)

    def _values_in_range(self, pane: _Pane, left: float, right: float) -> np.ndarray:
        selected: list[np.ndarray] = []
        first = max(0, int(np.ceil(left)))
        last = min(self._candle_count, int(np.floor(right)) + 1)
        if pane.name == "main" and self._candle_count:
            if last > first:
                selected.extend(
                    [
                        self._ohlcv["low"][first:last],
                        self._ohlcv["high"][first:last],
                    ]
                )
        for spec in pane.plots.values():
            y_values = np.asarray(spec["y"], dtype=np.float64)
            if last > first:
                values = y_values[first:last]
            else:
                # Non-candle aligned indices are uncommon; retain exact range
                # behavior without allocating a mask for the usual case.
                x_values = np.asarray(spec["x"], dtype=np.float64)
                mask = (x_values >= left) & (x_values <= right)
                values = y_values[mask]
            finite = values[np.isfinite(values)]
            if finite.size:
                selected.append(finite)
        return np.concatenate(selected) if selected else np.empty(0)

    def _auto_scale_pane(self, name: str) -> None:
        pane = self._panes.get(name)
        if pane is None:
            return
        x_range = pane.view.viewRange()[0]
        values = self._values_in_range(pane, x_range[0], x_range[1])
        if not values.size:
            values = self._values_in_range(pane, -0.5, max(0, len(self._timestamps) - 0.5))
        if not values.size:
            low, high = 0.0, 1.0
        else:
            low = float(np.min(values))
            high = float(np.max(values))
            span = high - low
            padding = span * 0.06 if span else max(abs(high) * 0.005, 0.01)
            low -= padding
            high += padding
        self._fitting = True
        try:
            pane.view.setYRange(low, high, padding=0.0, update=True)
        finally:
            self._fitting = False

    def _set_initial_ranges(self, auto_scale: bool) -> None:
        count = len(self._timestamps)
        if count:
            self._set_x_limits()
            self._panes["main"].view.setXRange(*self._latest_x_range(), padding=0.0)
        else:
            self._panes["main"].view.setXRange(-0.5, 0.5, padding=0.0)
        for pane in self._panes.values():
            self._auto_scale_pane(pane.name)
            if pane.name == "main":
                pane.auto_scale = auto_scale

    def _reset_full_view(self) -> None:
        count = len(self._timestamps)
        if count:
            self._panes["main"].view.setXRange(*self._latest_x_range(), padding=0.0)
        for pane in self._panes.values():
            pane.auto_scale = True
            self._auto_scale_pane(pane.name)

    def _latest_x_range(self) -> tuple[float, float]:
        count = self._candle_count
        if not count:
            return -0.5, 0.5
        visible = min(INITIAL_VISIBLE_BARS, count)
        return max(-0.75, count - visible - 0.75), count - 0.25

    def _go_to_latest(self) -> None:
        """Pan to the newest candle without changing zoom or price scale."""
        count = self._candle_count
        if not count:
            return
        view = self._panes["main"].view
        current = view.viewRange()[0]
        current_width = max(1.0, current[1] - current[0])
        width = min(current_width, float(MAX_VISIBLE_BARS), float(count))
        right = count - 0.25
        view.setXRange(right - width, right, padding=0.0)

    def _set_x_limits(self) -> None:
        maximum = max(1, min(MAX_VISIBLE_BARS, self._candle_count or 1))
        right = max(
            0.5,
            self._candle_count - 0.5 + (RIGHT_PADDING_BARS if self._candle_count else 0),
        )
        for pane in self._panes.values():
            pane.view.setLimits(
                xMin=-0.5,
                xMax=right,
                minXRange=1.0,
                maxXRange=float(maximum),
                minYRange=1e-9,
            )

    def _position_time_tag(self) -> None:
        if self._time_tag is None:
            return
        bottom = self._panes[self._pane_order[-1]]
        y_low = bottom.view.viewRange()[1][0]
        self._time_tag.setPos(self._hover_index, y_low)

    def _position_price_tag(self) -> None:
        if self._active_price_tag is None:
            self._price_tag_background.hide()
            self._price_tag.hide()
            return
        pane, price = self._active_price_tag
        x_right = pane.view.viewRange()[0][1]
        scene_point = pane.view.mapViewToScene(QtCore.QPointF(x_right, price))
        axis_geometry = pane.price_axis.geometry()
        axis_origin = pane.price_axis.mapToScene(QtCore.QPointF(0.0, 0.0))
        label_height = 22.0
        self._price_tag_background.setRect(
            QtCore.QRectF(
                axis_origin.x(),
                scene_point.y() - label_height / 2,
                axis_geometry.width(),
                label_height,
            )
        )
        tick_offset = (
            float(pane.price_axis.style["tickLength"])
            + float(pane.price_axis.style["tickTextOffset"][0])
            + 1.0
        )
        self._price_tag.setText(f"{price:,.2f}")
        self._price_tag.setPos(
            QtCore.QPointF(axis_origin.x() + tick_offset, scene_point.y())
        )
        self._price_tag_background.show()
        self._price_tag.show()

    def resizeEvent(self, event: QtGui.QResizeEvent) -> None:  # noqa: N802
        super().resizeEvent(event)
        QtCore.QTimer.singleShot(0, self._position_price_tag)

    def _ensure_time_tag(self) -> None:
        if hasattr(self, "_time_tag") and self._time_tag is not None:
            return
        self._time_tag = pg.TextItem(
            text="",
            color="#E4EAF0",
            fill=pg.mkBrush("#1A2229"),
            anchor=(0.5, 1.0),
            border=pg.mkPen("#40505E"),
        )
        self._time_tag.setZValue(100)
        pane = self._panes[self._pane_order[-1]]
        pane.plot.addItem(self._time_tag, ignoreBounds=True)
        self._time_tag_pane = pane.name
        self._time_tag.hide()

    def _mouse_moved(self, position: QtCore.QPointF) -> None:
        active_pane = None
        data_point = None
        for name, pane in self._panes.items():
            if pane.view.sceneBoundingRect().contains(position):
                active_pane = pane
                data_point = pane.view.mapSceneToView(position)
                break
        if active_pane is None or data_point is None or not self._timestamps:
            for pane in self._panes.values():
                pane.vertical_crosshair.hide()
                pane.horizontal_crosshair.hide()
            self._active_price_tag = None
            self._price_tag_background.hide()
            self._price_tag.hide()
            if getattr(self, "_time_tag", None) is not None:
                self._time_tag.hide()
            return

        index = int(round(data_point.x()))
        if index < 0 or index >= len(self._timestamps):
            for pane in self._panes.values():
                pane.vertical_crosshair.hide()
                pane.horizontal_crosshair.hide()
            self._active_price_tag = None
            self._price_tag_background.hide()
            self._price_tag.hide()
            if self._time_tag is not None:
                self._time_tag.hide()
            return
        self._hover_index = float(index)
        for pane in self._panes.values():
            pane.vertical_crosshair.setValue(index)
            pane.vertical_crosshair.show()
            if pane is active_pane:
                pane.horizontal_crosshair.setValue(data_point.y())
                pane.horizontal_crosshair.show()
            else:
                pane.horizontal_crosshair.hide()

        self._active_price_tag = (active_pane, float(data_point.y()))
        self._position_price_tag()

        stamp = datetime.fromisoformat(self._timestamps[index])
        self._ensure_time_tag()
        self._time_tag.setText(stamp.strftime("%d %b %Y · %H:%M:%S"))
        self._time_tag.show()
        self._position_time_tag()
        if active_pane.name == "main":
            self._show_ohlc(index)

    def _show_ohlc(self, index: int) -> None:
        stamp = datetime.fromisoformat(self._timestamps[index])
        values = self._ohlcv
        self._ohlc_time.setText(stamp.strftime("%d %b %Y  ·  %H:%M"))
        for key, column in (("O", "open"), ("H", "high"), ("L", "low"), ("C", "close")):
            self._ohlc_values[key].setText(f"{values[column][index]:,.2f}")
        close_color = _BULL if values["close"][index] >= values["open"][index] else _BEAR
        self._ohlc_values["C"].setStyleSheet(f"color: {close_color};")

    def _apply_data(self, payload: dict[str, Any]) -> None:
        self._timestamps = list(payload["timestamps"])
        self._set_timeframe(payload.get("timeframe", "unspecified"))
        self._candle_count = len(self._timestamps)
        self._ohlcv = self._read_candles(payload)
        self._x_indices = np.arange(self._ohlcv["open"].size, dtype=np.float64)
        self._set_candle_arrays(self._ohlcv)
        self._refresh_axis_timestamps()
        self._refresh_session_separators()
        for pane in self._panes.values():
            for name, spec in tuple(pane.plots.items()):
                cleared = {**spec, "x": [], "y": []}
                old = spec["item"]
                pane.plot.removeItem(old)
                item = self._make_plot_item(cleared)
                pane.plot.addItem(item, ignoreBounds=True)
                pane.plots[name] = {**cleared, "item": item}
        if self._timestamps:
            self._set_x_limits()
            self._panes["main"].view.setXRange(*self._latest_x_range(), padding=0.0)
        else:
            self._set_x_limits()
            self._panes["main"].view.setXRange(-0.5, 0.5, padding=0.0)
        if getattr(self, "_time_tag", None) is not None:
            self._time_tag.hide()
        for pane in self._panes.values():
            if pane.auto_scale:
                self._auto_scale_pane(pane.name)

    def _update_candle_arrays(self, candle: dict[str, Any], *, append: bool) -> None:
        previous_count = self._candle_count
        previous_x_range = self._panes["main"].view.viewRange()[0]
        follow_latest = previous_count > 0 and previous_x_range[1] >= previous_count - 1.25
        if append and self._candle_count == self._ohlcv["open"].size:
            capacity = self._ohlcv["open"].size * 2
            for key, values in tuple(self._ohlcv.items()):
                grown = np.empty(capacity, dtype=np.float64)
                grown[: self._candle_count] = values[: self._candle_count]
                self._ohlcv[key] = grown
            self._x_indices = np.arange(capacity, dtype=np.float64)
        if not append and not self._candle_count:
            raise ValueError("Cannot update a candle when chart data is empty.")
        index = self._candle_count if append else self._candle_count - 1
        for key in ("open", "high", "low", "close", "volume"):
            self._ohlcv[key][index] = float(candle[key])
        if append:
            self._timestamps.append(candle["timestamp"])
            self._candle_count += 1
            self._set_x_limits()
            self._refresh_axis_timestamps()
            if previous_count and (
                datetime.fromisoformat(self._timestamps[-2]).date()
                != datetime.fromisoformat(self._timestamps[-1]).date()
            ):
                self._add_session_separator(self._candle_count - 1)
            x_new = float(len(self._timestamps) - 1)
            for pane in self._panes.values():
                for spec in pane.plots.values():
                    spec["x"] = [*spec["x"], x_new]
                    spec["y"] = [*spec["y"], float("nan")]
                    self._replace_indicator(spec)
            if previous_count == 0:
                self._panes["main"].view.setXRange(-0.75, 0.25, padding=0.0)
            elif follow_latest:
                self._panes["main"].view.setXRange(
                    previous_x_range[0] + 1.0,
                    previous_x_range[1] + 1.0,
                    padding=0.0,
                )
        self._set_candle_arrays(self._ohlcv)
        self._refresh_axis_timestamps()
        if getattr(self, "_time_tag", None) is not None:
            self._time_tag.hide()
        for pane in self._panes.values():
            if pane.auto_scale:
                self._auto_scale_pane(pane.name)

    def handle_command(self, action: str, payload: Any) -> Any:
        """Apply one parent request on the Qt main thread."""
        if action == "set_data":
            self._apply_data(payload)
        elif action == "append_candle":
            self._update_candle_arrays(payload, append=True)
        elif action == "update_candle":
            self._update_candle_arrays(payload, append=False)
        elif action == "add_indicator":
            self._add_indicator(payload)
        elif action == "update_indicator":
            self._replace_indicator(payload)
        elif action == "remove_indicator":
            self._remove_indicator(payload)
        elif action == "resize_pane":
            pane = self._panes[payload["name"]]
            pane.height = int(payload["height"])
            self.graphics.ci.layout.setRowFixedHeight(
                self._pane_order.index(pane.name), pane.height
            )
        elif action == "remove_pane":
            self._remove_pane(payload)
        elif action == "set_title":
            self.setWindowTitle(payload)
            self.title_label.setText(payload)
        elif action == "set_auto_scale":
            pane = self._panes[payload["pane"]]
            pane.auto_scale = bool(payload["enabled"])
            if pane.auto_scale:
                self._auto_scale_pane(pane.name)
        elif action == "close":
            self._closing_from_command = True
            self.close()
        else:
            raise ValueError(f"Unknown chart command: {action!r}.")
        return True

    def _set_timeframe(self, timeframe: Any) -> None:
        value = str(timeframe).strip() if timeframe is not None else ""
        self._timeframe = value or "unspecified"
        self.subtitle_label.setText(f"{self._timeframe} timeframe")

    def closeEvent(self, event: Any) -> None:  # noqa: N802
        event.accept()
