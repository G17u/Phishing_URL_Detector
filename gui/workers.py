"""Run slow functions (like HTTP calls) without freezing the window.

The GUI runs in the "main thread". While that thread is busy waiting for
the network, it cannot repaint or react to clicks, so the window freezes.
run_async() runs the slow function in another thread and hands the result
back to the main thread through a signal.
"""
import sys

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal

from gui.api_client import ApiError


class _TaskSignals(QObject):
    # A QRunnable cannot have signals itself, so they live in a small QObject.
    succeeded = Signal(object)  # carries the function's return value
    failed = Signal(str)        # carries an error message


class _Task(QRunnable):
    def __init__(self, func, args):
        super().__init__()
        self.func = func
        self.args = args
        self.signals = _TaskSignals()
        self.setAutoDelete(False)  # we manage its lifetime (see _running)

    def run(self):
        # This method executes in the worker thread.
        try:
            result = self.func(*self.args)
        except ApiError as exc:
            self.signals.failed.emit(str(exc))
        except Exception as exc:
            self.signals.failed.emit(f"Unexpected error: {exc}")
        else:
            self.signals.succeeded.emit(result)


# Keeps running tasks alive: if Python garbage-collected a task before it
# emitted its signal, the result would be lost.
_running: set[_Task] = set()


def run_async(func, *args, on_success, on_error=None):
    """Call func(*args) in the background.

    on_success(result) or on_error(message) is later called in the main
    thread, so it is safe to touch widgets inside them.
    """
    task = _Task(func, args)
    _running.add(task)

    task.signals.succeeded.connect(on_success)
    task.signals.failed.connect(on_error or (lambda msg: print(msg, file=sys.stderr)))
    # Cleanup runs after the callbacks above (slots run in connection order).
    task.signals.succeeded.connect(lambda _: _running.discard(task))
    task.signals.failed.connect(lambda _: _running.discard(task))

    QThreadPool.globalInstance().start(task)
