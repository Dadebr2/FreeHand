"""One stoppable scheduler poller per local Desktop service. No thread in ACP clients."""
from pathlib import Path
import threading


class ScheduleService:
    def __init__(self, profile: Path, interval: float = 5.0):
        self.profile = profile
        self.interval = interval
        self.active = threading.Event()
        self.stopped = threading.Event()
        self.thread = threading.Thread(target=self._poll, name="freehand-schedules", daemon=True)

    def start(self):
        self.thread.start()

    def close(self):
        self.stopped.set()
        if self.thread.is_alive():
            self.thread.join(timeout=0.25)

    def _poll(self):
        runner = None
        while not self.stopped.wait(self.interval):
            try:
                if not (self.profile / "schedules.json").is_file():
                    continue
                if runner is None:
                    from freehand.schedules_model import for_profile
                    runner = for_profile(self.profile)
                self.active.set()
                if not self.stopped.is_set():
                    runner.tick()
            except (OSError, ValueError):
                # A locked or unreadable profile should not disable later runs. The local
                # status command surfaces a readable error without logging task contents.
                pass
            finally:
                self.active.clear()
