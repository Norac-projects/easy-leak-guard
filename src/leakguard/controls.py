import threading


class Controls:
    """Command channel between the UI and the monitor loop.

    Deliberately not a QObject. The UI thread calls send() as an ordinary
    Python call, so a click can never be parked in a worker event loop that
    is busy running the monitor.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._pending = []
        self.wake = threading.Event()

    def send(self, command: str):
        with self._lock:
            self._pending.append(command)
        self.wake.set()

    def take(self) -> list[str]:
        with self._lock:
            items, self._pending = self._pending, []
        return items

    def pending(self) -> bool:
        with self._lock:
            return bool(self._pending)
