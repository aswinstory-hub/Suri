"""Spawn and supervise the Qt child process used by Chart."""

from __future__ import annotations

import logging
import multiprocessing as mp
import queue
import threading
import time
from typing import Any

from Core._chart_protocol import (
    ChartCommand,
    ChartCommandError,
    ChartCommandTimeout,
    ChartProcessError,
    ChartResponse,
    ChartStartupError,
)


logger = logging.getLogger(__name__)


def _run_chart_process(
    snapshot: dict[str, Any],
    title: str,
    width: int,
    height: int,
    commands: Any,
    responses: Any,
) -> None:
    """Initialize Qt in the spawned process and handle commands on its UI loop."""
    started = False
    try:
        import pyqtgraph as pg
        from PySide6 import QtCore, QtGui, QtWidgets

        from Core._chart_window import ChartWindow

        pg.setConfigOptions(antialias=True, background="#0C0F12", foreground="#C6CDD6")
        app = QtWidgets.QApplication([])
        app.setApplicationName(title)
        app.setFont(
            QtGui.QFontDatabase.systemFont(QtGui.QFontDatabase.SystemFont.GeneralFont)
        )
        window = ChartWindow(snapshot, width=width, height=height)
        timer = QtCore.QTimer(window)

        def drain_commands() -> None:
            while True:
                try:
                    command = commands.get_nowait()
                except queue.Empty:
                    break
                except (EOFError, OSError, ValueError):
                    timer.stop()
                    app.quit()
                    return
                if not isinstance(command, ChartCommand):
                    continue
                try:
                    result = window.handle_command(command.action, command.payload)
                except Exception as exc:  # report command errors to the API caller
                    responses.put(
                        ChartResponse(
                            command.request_id,
                            "ack",
                            ok=False,
                            error_type=type(exc).__name__,
                            error_message=str(exc),
                        )
                    )
                    continue
                responses.put(
                    ChartResponse(command.request_id, "ack", result=result)
                )
                if command.action == "close":
                    timer.stop()
                    QtCore.QTimer.singleShot(0, app.quit)
                    return

        timer.timeout.connect(drain_commands)
        window.graphics.first_paint.connect(
            lambda: responses.put(ChartResponse(None, "ready"))
        )
        window.show()
        timer.start(12)
        started = True
        app.exec()
        timer.stop()
        if window.isVisible():
            window.close()
        responses.put(ChartResponse(None, "exited"))
    except Exception as exc:
        logger.exception("Chart child process failed")
        try:
            responses.put(
                ChartResponse(
                    None,
                    "process_error" if started else "startup_error",
                    ok=False,
                    error_type=type(exc).__name__,
                    error_message=str(exc),
                )
            )
        except (EOFError, OSError, ValueError):
            logger.debug("Unable to report chart process failure to its parent.")


class ChartSession:
    """Parent-side queue and process handle for one independent chart window."""

    def __init__(
        self,
        snapshot: dict[str, Any],
        title: str,
        width: int,
        height: int,
        *,
        startup_timeout: float = 20.0,
        command_timeout: float = 30.0,
    ) -> None:
        self._context = mp.get_context("spawn")
        self._commands = self._context.Queue()
        self._responses = self._context.Queue()
        self._request_lock = threading.RLock()
        self._next_request_id = 1
        self._command_timeout = command_timeout
        self._closed = False
        self._ready = False
        self._process = self._context.Process(
            target=_run_chart_process,
            args=(snapshot, title, width, height, self._commands, self._responses),
            name=f"SuriChart-{title[:24] or 'Chart'}",
            daemon=False,
        )
        try:
            self._process.start()
        except (OSError, RuntimeError) as exc:
            self._close_queues()
            raise ChartStartupError(f"Could not start the chart process: {exc}") from exc

        deadline = time.monotonic() + startup_timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                self.close(timeout=0.5)
                raise ChartStartupError(
                    f"Chart window did not start within {startup_timeout:g} seconds."
                )
            try:
                response = self._responses.get(timeout=min(remaining, 0.2))
            except queue.Empty as exc:
                if not self._process.is_alive():
                    self.close(timeout=0.5)
                    raise ChartStartupError(
                        "Chart process exited before the window opened."
                    ) from exc
                if time.monotonic() >= deadline:
                    self.close(timeout=0.5)
                    raise ChartStartupError(
                        f"Chart window did not start within {startup_timeout:g} seconds."
                    ) from exc
                continue
            if response.kind == "ready":
                self._ready = True
                return
            if response.kind in {"startup_error", "process_error"}:
                message = response.error_message or "Unknown Qt startup error."
                self.close(timeout=0.5)
                raise ChartStartupError(
                    f"Chart window failed to start ({response.error_type}): {message}"
                )
            if not self._process.is_alive():
                self.close(timeout=0.5)
                raise ChartStartupError("Chart process exited before the window opened.")

    @property
    def alive(self) -> bool:
        return self._process.is_alive()

    def request(
        self, action: str, payload: Any = None, *, timeout: float | None = None
    ) -> Any:
        """Send one command and synchronously return its acknowledgement."""
        with self._request_lock:
            if self._closed or not self._process.is_alive():
                raise ChartProcessError("The chart window process is not running.")
            request_id = self._next_request_id
            self._next_request_id += 1
            try:
                self._commands.put(ChartCommand(request_id, action, payload))
            except (EOFError, OSError, ValueError) as exc:
                raise ChartProcessError("Could not send a chart command.") from exc

            request_timeout = self._command_timeout if timeout is None else timeout
            deadline = time.monotonic() + request_timeout
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise ChartCommandTimeout(
                        f"Chart command {action!r} was not acknowledged within "
                        f"{request_timeout:g} seconds."
                    )
                try:
                    response: ChartResponse = self._responses.get(
                        timeout=min(remaining, 0.2)
                    )
                except queue.Empty as exc:
                    if not self._process.is_alive():
                        raise ChartProcessError(
                            f"Chart process exited before acknowledging {action!r}."
                        ) from exc
                    if time.monotonic() >= deadline:
                        raise ChartCommandTimeout(
                            f"Chart command {action!r} was not acknowledged within "
                            f"{request_timeout:g} seconds."
                        ) from exc
                    continue
                if response.request_id != request_id:
                    if response.kind == "process_error":
                        raise ChartProcessError(
                            "Chart process failed: "
                            f"{response.error_type}: {response.error_message}"
                        )
                    continue
                if response.kind != "ack":
                    raise ChartProcessError(
                        f"Unexpected response to chart command {action!r}: "
                        f"{response.kind!r}."
                    )
                if not response.ok:
                    raise ChartCommandError(
                        f"Chart command {action!r} failed "
                        f"({response.error_type}): {response.error_message}"
                    )
                return response.result

    def join(self) -> None:
        """Wait for the user to close the chart window."""
        self._process.join()

    def close(self, timeout: float = 5.0) -> None:
        """Request graceful close, then stop a child that does not exit."""
        with self._request_lock:
            if self._closed:
                return
            if self._process.is_alive() and self._ready:
                try:
                    self.request("close", timeout=min(timeout, self._command_timeout))
                except (ChartProcessError, ChartCommandError, ChartCommandTimeout):
                    logger.debug("Chart did not acknowledge graceful close.")
            self._process.join(timeout=max(0.0, timeout))
            if self._process.is_alive():
                logger.warning("Chart process did not exit; terminating it.")
                self._process.terminate()
                self._process.join(timeout=2.0)
            if self._process.is_alive() and hasattr(self._process, "kill"):
                logger.error("Chart process remained alive after terminate; killing it.")
                self._process.kill()
                self._process.join(timeout=2.0)
            self._closed = True
            self._close_queues()

    def _close_queues(self) -> None:
        for channel in (self._commands, self._responses):
            try:
                channel.cancel_join_thread()
                channel.close()
            except (AttributeError, OSError, ValueError):
                logger.debug("Chart IPC queue was already closed.")
