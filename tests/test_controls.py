"""Guards the UI -> monitor control path.

The bug this exists to prevent: buttons were connected straight to bound
methods of a QObject that had been moved to a worker thread. Qt turned those
into queued calls and posted them into an event loop that the monitor loop
never yields to, so clicks vanished with no error.
"""

import pathlib
import re
import sys
import threading
import time

sys.path.insert(0, "src")

from leakguard.controls import Controls  # noqa: E402

SRC = pathlib.Path("src/leakguard")
passed = []


def check(name, cond):
    assert cond, name
    passed.append(name)
    print(f"  ok  {name}")


print("A. control channel is Qt-free and thread-safe")
mod = (SRC / "controls.py").read_text()
check("controls.py imports nothing from PySide6", "PySide6" not in mod)
check("Controls does not subclass QObject",
      re.search(r"class Controls\((?!\s*\))", mod) is None)

c = Controls()
c.send("arm")
check("send/take round-trips", c.take() == ["arm"])
check("take drains the queue", c.take() == [])

c.send("arm")
c.send("clear")
check("commands keep their order", c.take() == ["arm", "clear"])

results = []


def hammer():
    for _ in range(200):
        c.send("arm")


threads = [threading.Thread(target=hammer) for _ in range(4)]
for t in threads:
    t.start()
for t in threads:
    t.join()
check("no commands lost under concurrent senders", len(c.take()) == 800)

print("B. a click reaches a running monitor loop from another thread")


class FakeMonitor:
    """Stands in for Monitor.run(): a loop that never returns."""

    def __init__(self, controls):
        self.controls = controls
        self.handled = []
        self.running = True

    def run(self):
        while self.running:
            for cmd in self.controls.take():
                self.handled.append((cmd, time.time()))
            self.controls.wake.wait(0.5)
            self.controls.wake.clear()

    def stop(self):
        self.running = False
        self.controls.wake.set()


ctl = Controls()
fm = FakeMonitor(ctl)
worker = threading.Thread(target=fm.run, daemon=True)
worker.start()
time.sleep(0.05)

sent = time.time()
ctl.send("arm")  # this is what the GUI thread does on click
deadline = time.time() + 2
while not fm.handled and time.time() < deadline:
    time.sleep(0.005)
check("Arm is handled by the busy loop (this used to hang forever)", bool(fm.handled))
latency = (fm.handled[0][1] - sent) * 1000
check(f"click handled promptly, not on the next poll ({latency:.0f}ms)", latency < 200)

ctl.send("disarm")
ctl.send("clear")
deadline = time.time() + 2
while len(fm.handled) < 3 and time.time() < deadline:
    time.sleep(0.005)
check("later commands also arrive", [h[0] for h in fm.handled] == ["arm", "disarm", "clear"])
fm.stop()
worker.join(timeout=2)
check("loop exits on stop", not worker.is_alive())

print("C. static guards against re-introducing the trap")
app = (SRC / "app.py").read_text()
check("app.py makes no moveToThread call", ".moveToThread(" not in app)
check("app.py runs the monitor on a plain thread", "threading.Thread" in app)

win = (SRC / "ui/main_window.py").read_text()
bad = re.findall(r"\.clicked\.connect\(\s*self\.monitor\.\w+", win)
check("no button connects directly to a monitor method", not bad)
check("buttons go through the control channel", "self.controls.send(" in win)

connects = re.findall(r"\.clicked\.connect\(([^)]+)\)", win)
check(
    f"every button targets a MainWindow handler ({len(connects)} buttons)",
    all(t.strip().startswith("self._") for t in connects),
)

print("D. monitor still exposes the request API used by tests and callers")
mon = (SRC / "monitor.py").read_text()
for name in ("request_arm", "request_disarm", "request_clear_block"):
    check(f"{name} present and delegates to controls",
          re.search(rf"def {name}\(self\):\s*\n\s*self\.controls\.send", mon) is not None)

print(f"\nALL {len(passed)} CHECKS PASS")
