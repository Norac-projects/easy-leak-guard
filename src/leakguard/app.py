import sys
import threading

from PySide6.QtWidgets import QApplication

from . import APP_NAME, backends
from .config import Config
from .controls import Controls
from .history import History
from .killswitch import KillSwitch
from .monitor import Monitor


def run() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setQuitOnLastWindowClosed(True)

    config = Config()
    history = History()
    killswitch = KillSwitch(backends.get_backend(), config)
    killswitch.sync()

    controls = Controls()
    monitor = Monitor(config, history, killswitch, controls)
    if killswitch.mode != "off":
        monitor.restore(KillSwitch.load_state())

    from .ui.main_window import MainWindow

    window = MainWindow(config, history, monitor, killswitch, controls)
    window.show()

    # A plain thread, not moveToThread: the monitor keeps main-thread affinity,
    # so signals it emits are queued onto the running GUI event loop and nothing
    # can be posted into a worker loop that never yields.
    worker = threading.Thread(target=monitor.run, name="leakguard-monitor", daemon=True)
    worker.start()

    code = app.exec()
    monitor.stop()
    worker.join(timeout=5)
    return code
