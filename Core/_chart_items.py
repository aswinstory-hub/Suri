"""Efficient custom graphics items used by the chart window."""

from __future__ import annotations

import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt import QtCore, QtGui, QtWidgets


class CandlestickItem(pg.GraphicsObject):
    """Draw visible OHLC candles in batches without a widget per candle."""

    def __init__(self, bullish: str = "#31D17C", bearish: str = "#FF554A") -> None:
        super().__init__()
        self._x = np.empty(0, dtype=np.float64)
        self._open = np.empty(0, dtype=np.float64)
        self._high = np.empty(0, dtype=np.float64)
        self._low = np.empty(0, dtype=np.float64)
        self._close = np.empty(0, dtype=np.float64)
        self._bullish = QtGui.QColor(bullish)
        self._bearish = QtGui.QColor(bearish)
        self._bounds = QtCore.QRectF(0.0, 0.0, 1.0, 1.0)
        self._body_width = 0.66
        self.setZValue(10)
        # Qt otherwise supplies the full item bounds as exposedRect, making
        # visible-range culling ineffective for large histories.
        self.setFlag(
            QtWidgets.QGraphicsItem.GraphicsItemFlag.ItemUsesExtendedStyleOption,
            True,
        )

    def set_data(
        self,
        x: np.ndarray,
        open_values: np.ndarray,
        high_values: np.ndarray,
        low_values: np.ndarray,
        close_values: np.ndarray,
    ) -> None:
        """Replace the candle arrays and refresh item bounds."""
        arrays = [
            np.asarray(values, dtype=np.float64)
            for values in (x, open_values, high_values, low_values, close_values)
        ]
        lengths = {array.size for array in arrays}
        if len(lengths) != 1:
            raise ValueError("Candle arrays must all have the same length.")

        self.prepareGeometryChange()
        self._x, self._open, self._high, self._low, self._close = arrays
        if self._x.size:
            self._bounds = QtCore.QRectF(
                float(self._x[0]) - 0.5,
                float(np.min(self._low)),
                max(1.0, float(self._x[-1] - self._x[0] + 1.0)),
                max(1e-12, float(np.max(self._high) - np.min(self._low))),
            )
        else:
            self._bounds = QtCore.QRectF(0.0, 0.0, 1.0, 1.0)
        self.update()

    def boundingRect(self) -> QtCore.QRectF:  # noqa: N802 - Qt override
        return self._bounds

    def paint(
        self,
        painter: QtGui.QPainter,
        option: QtWidgets.QStyleOptionGraphicsItem,
        _widget: QtWidgets.QWidget | None = None,
    ) -> None:
        if not self._x.size:
            return

        visible = option.exposedRect
        first = max(0, int(np.searchsorted(self._x, visible.left() - 1.0)))
        last = min(self._x.size, int(np.searchsorted(self._x, visible.right() + 1.0)))
        if last <= first:
            return

        transform = painter.transform()
        pixels_per_price = abs(transform.m22())
        minimum_body_height = 1.0 / pixels_per_price if pixels_per_price else 1e-12
        bullish_wicks: list[QtCore.QLineF] = []
        bearish_wicks: list[QtCore.QLineF] = []
        bullish_bodies = QtGui.QPainterPath()
        bearish_bodies = QtGui.QPainterPath()
        bullish_count = 0
        bearish_count = 0

        for index in range(first, last):
            is_bullish = self._close[index] >= self._open[index]
            wick = QtCore.QLineF(
                float(self._x[index]),
                float(self._low[index]),
                float(self._x[index]),
                float(self._high[index]),
            )
            top = min(self._open[index], self._close[index])
            height = max(abs(self._close[index] - self._open[index]), minimum_body_height)
            body = QtCore.QRectF(
                float(self._x[index] - self._body_width / 2),
                float(top),
                self._body_width,
                float(height),
            )
            if is_bullish:
                bullish_wicks.append(wick)
                bullish_bodies.addRoundedRect(body, 0.07, 0.07)
                bullish_count += 1
            else:
                bearish_wicks.append(wick)
                bearish_bodies.addRoundedRect(body, 0.07, 0.07)
                bearish_count += 1

        painter.save()
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        for color, wicks, bodies, count in (
            (self._bullish, bullish_wicks, bullish_bodies, bullish_count),
            (self._bearish, bearish_wicks, bearish_bodies, bearish_count),
        ):
            if not count:
                continue
            pen = QtGui.QPen(color)
            pen.setCosmetic(True)
            painter.setPen(pen)
            painter.setBrush(QtGui.QBrush(color))
            painter.drawLines(wicks)
            painter.drawPath(bodies)
        painter.restore()
